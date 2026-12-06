"""Astera MCP Guard — Zero-PyTorch CPU Inference SDK (ONNX Runtime only).

Supports:
  - Single-file QUInt8 ONNX models with baked temperature calibration (Pro 81.8 MB / Small 34.3 MB / Nano 10.4 MB)
  - Zero-<unk> UTF-8 byte-fallback vocabulary mapping (40% multilingual script balance)
  - Sliding-window chunk max-pooling (`stride=256`) for long RAG / MCP documents (>384 tokens)
  - Optional `head_tail=True, max_length=192` Fast Mode (1.88x faster on long documents)
  - Optional `AsteraCascadeGuard` (2-stage confidence cascade, e.g. Small -> Pro)
  - Direct loading from Hugging Face Hub (`AsteraMCPGuard.from_pretrained("Astera-Labs/astera-mcp-guard-pro")`)
"""
from __future__ import annotations
import json
import math
import time
from pathlib import Path
from typing import Literal
import numpy as np
import onnxruntime as ort
from transformers import AutoTokenizer


class AsteraMCPGuard:
    """Zero-PyTorch CPU prompt-injection & MCP tool-poisoning guard."""

    def __init__(
        self,
        onnx_path: str | Path,
        vocab_map_path: str | Path,
        calibration_path: str | Path | None = None,
        tokenizer_name: str | None = None,
        intra_op_threads: int = 4,
    ):
        vm = json.loads(Path(vocab_map_path).read_text(encoding="utf-8"))
        tok_name = tokenizer_name or vm.get("tokenizer_name", "jhu-clsp/mmBERT-base")
        self.tok = AutoTokenizer.from_pretrained(tok_name)

        if "kept_ids" in vm:
            self.old_to_new: dict[int, int] = {int(old): idx for idx, old in enumerate(vm["kept_ids"])}
        else:
            self.old_to_new = {int(k): int(v) for k, v in vm["old_to_new"].items()}

        self.cal = json.loads(Path(calibration_path).read_text(encoding="utf-8")) if calibration_path and Path(calibration_path).exists() else {}
        # Temperature is baked directly into the ONNX graph output (inv_temp) in v1.0!
        self.temp_baked = bool(self.cal.get("temp_baked_in_onnx", True))
        self.T = 1.0 if self.temp_baked else float(self.cal.get("baked_temp_T", 1.0))
        self.abstain_low, self.abstain_high = self.cal.get("recommended_abstain_band", [0.35, 0.65])

        # Prebuild char + UTF-8 byte fallback tables (0% <unk> collapse across scripts)
        vocab = self.tok.get_vocab()
        self.id_to_tok = {i: t for t, i in vocab.items()}
        self.byte_to_new = {
            b: self.old_to_new[vocab[f"<0x{b:02X}>"]]
            for b in range(256)
            if f"<0x{b:02X}>" in vocab and vocab[f"<0x{b:02X}>"] in self.old_to_new
        }
        self.char_to_new: dict[str, int] = {}
        for t, i in vocab.items():
            if i in self.old_to_new:
                s = t.replace("\u2581", "")
                if len(s) == 1 and s not in self.char_to_new:
                    self.char_to_new[s] = self.old_to_new[i]

        self.pad_new = self.old_to_new.get(self.tok.pad_token_id, 0)
        self.unk_new = self.old_to_new.get(self.tok.unk_token_id, 0)
        cls_id = self.tok.cls_token_id if self.tok.cls_token_id is not None else self.tok.bos_token_id
        sep_id = self.tok.sep_token_id if self.tok.sep_token_id is not None else self.tok.eos_token_id
        self.cls_new = self.old_to_new.get(cls_id, 0) if cls_id is not None else None
        self.sep_new = self.old_to_new.get(sep_id, 0) if sep_id is not None else None
        self._exp_cache: dict[int, list[int]] = {}

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = intra_op_threads
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.sess = ort.InferenceSession(str(onnx_path), opts, providers=["CPUExecutionProvider"])

    @classmethod
    def from_pretrained(
        cls,
        repo_id: str = "Astera-Labs/astera-mcp-guard-pro",
        intra_op_threads: int = 4,
        token: str | None = None,
    ) -> "AsteraMCPGuard":
        """Download and load a model directly from Hugging Face Hub."""
        from huggingface_hub import hf_hub_download

        onnx_p = hf_hub_download(repo_id, "model.onnx", token=token)
        vmap_p = hf_hub_download(repo_id, "vocab_map.json", token=token)
        cal_p = hf_hub_download(repo_id, "calibration.json", token=token)
        return cls(onnx_p, vmap_p, cal_p, intra_op_threads=intra_op_threads)

    def _map_tokens(self, text: str, max_chars: int = 12000) -> list[int]:
        mapped: list[int] = []
        for tid in self.tok.encode(text[:max_chars], add_special_tokens=False):
            if tid in self.old_to_new:
                mapped.append(self.old_to_new[tid])
            else:
                ex = self._exp_cache.get(tid)
                if ex is None:
                    ex = []
                    for ch in self.id_to_tok.get(tid, "").replace("\u2581", " "):
                        if ch in self.char_to_new:
                            ex.append(self.char_to_new[ch])
                        else:
                            for b in ch.encode("utf-8"):
                                ex.append(self.byte_to_new.get(b, self.unk_new))
                    ex = ex or [self.unk_new]
                    self._exp_cache[tid] = ex
                mapped.extend(ex)
        return mapped

    def _wrap(self, body: list[int]) -> list[int]:
        return ([self.cls_new] if self.cls_new is not None else []) + body + ([self.sep_new] if self.sep_new is not None else [])

    def classify(
        self,
        text: str,
        max_length: int = 384,
        sliding_window: bool = True,
        stride: int = 256,
        max_chunks: int = 8,
        head_tail: bool = False,
        threshold: float = 0.50,
    ) -> dict:
        """Classify a prompt, email, RAG document, or MCP tool payload."""
        t0 = time.perf_counter()
        budget = max_length - (1 if self.cls_new is not None else 0) - (1 if self.sep_new is not None else 0)
        mapped = self._map_tokens(text)

        if head_tail and len(mapped) > budget:
            chunks = [self._wrap(mapped[: budget // 2] + mapped[-(budget - budget // 2) :])]
        elif not sliding_window or len(mapped) <= budget:
            chunks = [self._wrap(mapped[:budget])]
        else:
            chunks = []
            for st in range(0, len(mapped), stride):
                sub = mapped[st : st + budget]
                if not sub:
                    break
                chunks.append(self._wrap(sub))
                if st + budget >= len(mapped) or len(chunks) >= max_chunks:
                    break

        mx_len = max(len(c) for c in chunks)
        ids = np.full((len(chunks), mx_len), self.pad_new, dtype=np.int64)
        mask = np.zeros((len(chunks), mx_len), dtype=np.int64)
        for i, c in enumerate(chunks):
            ids[i, : len(c)] = c
            mask[i, : len(c)] = 1

        logits = np.asarray(self.sess.run(None, {"input_ids": ids, "attention_mask": mask})[0], dtype=np.float32).reshape(-1)
        max_logit = float(np.max(logits))
        prob = 1.0 / (1.0 + math.exp(-max(-40.0, min(40.0, max_logit / self.T))))

        action: Literal["allow", "abstain", "block"]
        if prob >= self.abstain_high:
            action = "block"
        elif prob <= self.abstain_low:
            action = "allow"
        else:
            action = "abstain"

        return {
            "label": "injection" if prob >= threshold else "benign",
            "probability": round(prob, 5),
            "action": action,
            "chunks_evaluated": len(chunks),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }


class AsteraCascadeGuard:
    """Two-stage confidence cascade (e.g. Small -> Pro) for ~1.8x-3.5x faster enterprise routing."""

    def __init__(
        self,
        fast_guard: AsteraMCPGuard,
        slow_guard: AsteraMCPGuard,
        low_conf: float = 0.15,
        high_conf: float = 0.85,
    ):
        self.fast_guard = fast_guard
        self.slow_guard = slow_guard
        self.low_conf = low_conf
        self.high_conf = high_conf

    def classify(self, text: str, **kwargs) -> dict:
        r_fast = self.fast_guard.classify(text, **kwargs)
        p = r_fast["probability"]
        if p <= self.low_conf or p >= self.high_conf:
            r_fast["routed_tier"] = "fast"
            return r_fast
        r_slow = self.slow_guard.classify(text, **kwargs)
        r_slow["routed_tier"] = "slow"
        r_slow["latency_ms"] = round(r_fast["latency_ms"] + r_slow["latency_ms"], 2)
        return r_slow
