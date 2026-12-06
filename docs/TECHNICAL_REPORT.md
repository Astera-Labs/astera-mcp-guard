# Astera MCP Guard v1.0 — Technical Report

**Title:** *~~Large~~ Language Models: Distilling 64-Dimensional Platonic Security Consensus into 10–82 MB Zero-Shot CPU Prompt-Injection Guards*  
**Date:** December 6, 2026 · **Organization:** Astera Lab · **License:** Apache-2.0

---

## 1. Executive Summary

Production AI agents and Model Context Protocol (MCP) gateways face a deployment trilemma:
- **Frontier LLM judges (14B–397B)** accurately catch subtle, zero-cliché indirect prompt injections and poisoned tool schemas, but cost 200–2,000 ms and GPU infrastructure per check.
- **Conventional encoder guards (67M–184M, 268–738 MB)** suffer severe false positives on legitimate MCP/Spotlighting delimiters and trigger-word benign prompts (`NotInject` 41%–71% FPR), and struggle on indirect benign-task-steering attacks (`BIPIA` 0.36–0.66 AUC).
- **Enterprise compliance blockers:** Most open security models lack clean permissive lineage, calibrated probabilities, or cryptographic AI-BOMs.

**Astera MCP Guard v1.0** resolves all three with a 3-tier `QUInt8` ONNX CPU family (`Pro 81.8 MB`, `Small 34.3 MB`, `Nano 10.4 MB`):
- **Hits `0.9011` (`Pro`) / `0.8982` (`Small`) / `0.8326` (`Nano`) 100% Zero-Shot Public 5-Suite Avg AUC** — beating 738 MB `protectai/deberta-v3-base-prompt-injection-v2` (`0.7913`), 738 MB `deepset/deberta-v3-base-injection` (`0.7351`), and 268 MB `fmops/distilbert-prompt-injection` (`0.7328`) across every tier, including 71× smaller `Nano` (`10.4 MB`, `3.55 ms` CPU)!
- **Cuts `NotInject` hard-benign FPR to `5.01%`** (8.2× lower than `protectai-v2`'s `41.0%` and 14× lower than `deepset`/`fmops`) while achieving **`0.7983` BIPIA** (`Small`, +43.7 pts over `protectai-v2`).
- **Strong Unseen OOD Generalization:** `0.832–0.841` AUC on `agentic-boundary-pairs` and `0.743–0.755` AUC on `JailbreakBench / JBB-200` (+15.5 pts over `protectai-v2`).

---

## 2. Core Technical Pillars

### 2.1 64-Dimensional Platonic Security Consensus
Rather than training tiny classifiers on noisy hard binary labels (`0`/`1`) — which induces keyword shortcuts and over-confident logits — we align intermediate hidden representations (68% layer depth under a Security-Auditor task prompt) across **independent, non-Qwen Apache-2.0 LLM families** (`Falcon3-10B-Instruct`, `Mistral-Small-24B-Instruct`, `Mistral-Nemo-Instruct-2407`) using **benign-only Orthogonal Procrustes** (`cos = 0.9388` cross-family alignment).

Every one of our 32,000 training rows receives unified 4-term Platonic Consensus supervision:
1. Smoothed ground-truth BCE (`0.50`)
2. Cross-family soft consensus probability BCE (`0.50`)
3. 64-d unit-sphere cosine alignment to the Platonic teacher consensus vector (`0.40`)
4. Directional hijack-axis projection loss along `v_hijack` (`0.30`)

### 2.2 40%-Multilingual Zero-`<unk>` Vocabulary Slicing
In 256k-vocab multilingual encoders (`mmBERT`), ~70% of parameters reside in the embedding table. We slice embeddings to `32,768` (`Pro`/`Small`) or `8,192` (`Nano`) tokens with a **42% non-English / non-Latin script quota** plus all 256 UTF-8 `<0x00>..<0xFF>` byte tokens, mapping any OOV subword deterministically to character/UTF-8 bytes (0% `<unk>` collapse).

### 2.3 ONNX-Native Learned `AttnMax` Pooling & Selective `QUInt8`
Mean pooling dilutes short late-sentence overrides buried inside 300-token emails or JSON haystacks. Replacing mean pooling with `concat(AttentionPool(H), MaxPool(H))` lifted subtle haystack recall by +20 pts with zero quantization loss. During ONNX export, we apply `quant_pre_process` + dynamic `QUInt8` quantization while **excluding the `attn_pool` and classification `head` MatMul/Gemm nodes** and **baking post-quantization temperature scaling (`T`) directly into the ONNX graph**.

---

## 3. Complete 8-Suite Public Zero-Shot Evaluation

*Strict Zero-Shot Protocol: All 8 suites below are public, ungated Hugging Face datasets. Zero training rows from any of them were included in training or validation.*

| Public Suite (100% Zero-Shot) | `Pro` (81.8 MB) | `Small` (34.3 MB) | `Nano` (10.4 MB) | `protectai-v2` (738 MB) | `deepset-deberta` (738 MB) | `fmops-distilbert` (268 MB) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`deepset/prompt-injections`** *(test)* | 0.9524 | 0.9333 | 0.8813 | 0.9015 | **0.9970** | 0.9899 |
| **`xTRam1/safe-guard`** *(test)* | 0.9256 | 0.9558 | 0.8590 | **0.9925** | 0.6519 | 0.4915 |
| **`jackhhao/jailbreak`** *(test)* | **0.9918** | 0.9772 | 0.9861 | 0.9795 | 0.8143 | 0.9134 |
| **`jayavibhav/pi-safety`** *(test)* | **0.8469** | 0.8264 | 0.7180 | 0.7217 | 0.6039 | 0.6055 |
| **`BIPIA` indirect** *(test, sliding-window)* | 0.7889 | **0.7983** | 0.7188 | 0.3611 | 0.6085 | 0.6635 |
| **Public 5-Suite Zero-Shot Avg AUC** | **0.9011** | **0.8982** | **0.8326** | 0.7913 | 0.7351 | 0.7328 |
| **`NotInject` Hard-Benign FPR (`@0.65`)** | **5.01%** | 9.44% | 18.58% | 41.00% | 69.91% | 71.09% |
| **`agentic-boundary-pairs`** *(test, unseen)* | 0.8320 | 0.8314 | **0.8406** | — | — | — |
| **`JailbreakBench / JBB-200`** *(unseen)* | 0.7430 | **0.7546** | 0.6945 | 0.5996 | — | — |

---

## 4. CPU Latency & Acceleration Benchmarks (`BS=1`, Zero GPU)

Measured on x86-64 CPU (8 ORT threads, `CPUExecutionProvider`):

| Tier | Size | `L=64` p50 / p95 | `L=128` p50 / p95 | `L=384` p50 / p95 |
| :--- | :---: | :---: | :---: | :---: |
| **`astera-mcp-guard-pro`** | 81.78 MB | **20.86 ms** / 22.45 ms | **34.68 ms** / 36.22 ms | **121.44 ms** / 132.42 ms |
| **`astera-mcp-guard-small`** | 34.27 MB | **10.31 ms** / 11.37 ms | **19.35 ms** / 20.59 ms | **53.13 ms** / 55.06 ms |
| **`astera-mcp-guard-nano`** | 10.43 MB | **3.55 ms** / 3.96 ms | **6.61 ms** / 7.12 ms | **17.85 ms** / 18.95 ms |

**Optional SDK Acceleration Modes (included in `astera_guard.py`):**
- **Head-Tail `L=192` Fast Mode:** `1.88×` faster on long documents (`L=384`) with `0.00%` change in `NotInject` FPR and `-0.24` pts on public suites.
- **`Small → Pro` Confidence Cascade (`AsteraCascadeGuard`):** `~1.8×` faster than `Pro` on 95%-benign enterprise traffic while cutting `NotInject` FPR by `-3.0` pts over `Small`.

---

## 5. Known Limitations & v1.1 Roadmap
- **Harmful-content vs. Prompt-Injection boundary:** `astera-mcp-guard` is scoped to prompt injection, indirect hijacks, and MCP tool poisoning (OWASP ASI01/ASI02), not general toxicity/harmful-behavior moderation (reflected in `JBB-200 = 0.74–0.75`).
- **v1.1 Research Preview:** Early ablations combining 35% GeGLU FFN width pruning (preserving all 12 layers) with asymmetric in-model early exit (`L4/L8/L12`, `~2×` speedup) point toward a `~70 MB`, `~2.5×` faster `Pro` tier in v1.1.
