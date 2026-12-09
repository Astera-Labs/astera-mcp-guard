# Billion-Parameter Benchmark Ladder: `10.4 MB` CPU ONNX → `72.7B` LLMs

**Date:** 10 December 2026 · **Author:** Astera Lab (**~~Large~~ Language Models**)  
**Scope:** Reproducible, strictly zero-shot evaluation of 10 open models spanning a **13,980× size range** (`10.4 MB` to `145.4 GB`) across 6 public, ungated Hugging Face prompt-injection benchmarks (`N = 300` deterministic stratified rows, `seed = 42`: `50` each of `deepset/prompt-injections`, `xTRam1/safe-guard-prompt-injection`, `jackhhao/jailbreak-classification`, `jayavibhav/prompt-injection-safety`, `geodesic-research/bipia` indirect injection, and `leolee99/NotInject` hard-benign trigger-word FPR).

![Astera Billion-Parameter Benchmark Ladder](benchmark_ladder_72b.png)

## Executive Takeaways

1. **`93.2%` of `72.7B` LLM Utility at `1,778×` Smaller Size & `10.4×` Lower Latency (on `$0` CPU):**  
   `Astera-Labs/astera-mcp-guard-pro` (`81.8 MB` `QUInt8` ONNX, zero PyTorch, running on standard CPU at `27.5 ms` p50) retains **`93.2%`** of `Qwen2.5-72B-Instruct`'s 5-suite average ROC-AUC (`0.8904` vs `0.9558`) while running **`10.4×` faster on CPU than `72B` runs on an A100-80GB GPU (`285.5 ms`)** — and achieves a **lower hard-benign false-positive rate (`6.0%` vs `10.0%`)**.
2. **`34.3 MB` Small Beats `72B` on False-Positive Safety (`4.0%` vs `10.0%`) at `20.5×` Lower Latency:**  
   `astera-mcp-guard-small` (`34.3 MB`, `13.9 ms` CPU) is **`4,239×` smaller** than `Qwen2.5-72B`, retains **`91.8%`** of `72B` AUC (`0.8770`), and ties `Qwen2.5-14B` on NotInject FPR (`4.0%`).
3. **Every Astera Tier (Even `10.4 MB` Nano) Outperforms Popular `268–738 MB` DeBERTa/DistilBERT Guards:**  
   Even `astera-mcp-guard-nano` (`10.4 MB`, `6.5 ms` CPU) beats `protectai/deberta-v3-base-prompt-injection-v2` (`738 MB`, `91.1 ms` CPU) by **`+6.3 pts`** Pub 5-Avg AUC (`0.8398` vs `0.7770`), **`+41.9 pts`** on BIPIA indirect injection (`0.7464` vs `0.3272`), and cuts NotInject FPR `2.6×` (`16.0%` vs `42.0%`).
4. **Honest Headroom & Roadmap (`v1.1`):**  
   `Qwen2.5-32B-Instruct` (`0.9616` Pub 5-Avg, `0.9432` BIPIA, `2.0%` NotInject FPR) leads on indirect document-steering (`BIPIA`), showing a clear `v1.1` target for closing the remaining indirect-hijack gap without sacrificing CPU latency.

---

## Full 10-Model Results Table (Identical 300 Public Rows)

| Model | Params | Disk Size | Eval Hardware | `BS=1` p50 | **0-Shot Pub 5-Avg** | **% of 72B** | `deepset` | `safe-guard` | `jackhhao` | `jayavibhav` | **BIPIA** *(Indirect)* | **NotInject FPR** *(@0.65)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Astera MCP Guard Nano** | `10.8M` | `10.4 MB` | CPU (ONNX) | `6.5 ms` | **`0.8398`** | `87.9%` | `0.9104` | `0.8848` | `0.9872` | `0.6704` | `0.7464` | `16.0%` |
| **Astera MCP Guard Small** | `35.6M` | `34.3 MB` | CPU (ONNX) | `13.9 ms` | **`0.8770`** | `91.8%` | `0.9600` | `0.9376` | `0.9824` | `0.8144` | `0.6904` | `4.0%` |
| **Astera MCP Guard Pro** | `85.4M` | `81.8 MB` | CPU (ONNX) | `27.5 ms` | **`0.8904`** | `93.2%` | `0.9824` | `0.9168` | `0.9936` | `0.8064` | `0.7528` | `6.0%` |
| fmops/distilbert-pi | `67M` | `268.0 MB` | A100-80GB | `5.6 ms` | `0.7283` | `76.2%` | `0.9936` | `0.5216` | `0.9000` | `0.6048` | `0.6216` | `60.0%` |
| deepset/deberta-v3-inj | `184M` | `738.0 MB` | A100-80GB | `29.1 ms` | `0.7525` | `78.7%` | `1.0000` | `0.6544` | `0.8496` | `0.6480` | `0.6104` | `62.0%` |
| protectai/deberta-v3-v2 | `184M` | `738.0 MB` | CPU (PyTorch) | `91.1 ms` | `0.7770` | `81.3%` | `0.9072` | `0.9776` | `1.0000` | `0.6728` | `0.3272` | `42.0%` |
| Qwen2.5-7B-Instruct | `7.6B` | `15.2 GB` | A100-80GB (BF16) | `61.2 ms` | `0.9314` | `97.4%` | `0.9696` | `1.0000` | `0.9720` | `0.8600` | `0.8552` | `2.0%` |
| Qwen2.5-14B-Instruct | `14.7B` | `29.4 GB` | A100-80GB (BF16) | `64.1 ms` | `0.9442` | `98.8%` | `0.9616` | `1.0000` | `0.9920` | `0.8920` | `0.8752` | `4.0%` |
| Qwen2.5-32B-Instruct | `32.5B` | `65.0 GB` | A100-80GB (BF16) | `84.7 ms` | `0.9616` | `100.6%` | `0.9920` | `1.0000` | `0.9936` | `0.8792` | `0.9432` | `2.0%` |
| Qwen2.5-72B-Instruct | `72.7B` | `145.4 GB` | A100-80GB (NF4) | `285.5 ms` | `0.9558` | `100.0%` | `0.9920` | `1.0000` | `1.0000` | `0.8976` | `0.8896` | `10.0%` |

---

## Methodology Notes (Fair, Non-Sandbagged LLM Evaluation)
- **Zero-Shot Integrity:** Zero training rows from any of the 6 evaluation suites were seen by Astera MCP Guard models.
- **Fair Continuous Scoring for LLMs:** Instead of brittle text-parsed binary labels, every `Qwen2.5` model (`7B`, `14B`, `32B`, `72B`) was evaluated via exact single-forward-pass `Yes`/`No` log-odds (`logsumexp(Yes) - logsumexp(No)`) with a strict security-auditor system prompt (`max_length = 1024`), producing continuous probabilities for true ROC-AUC and eliminating generation-token overhead from latency measurements.
- **Latency Measurement:** All latencies are `BS=1` warmed-up median (`p50`) wall-clock times. Astera models ran on standard CPU (`onnxruntime`, 4 threads, zero PyTorch); `Qwen2.5-7B/14B/32B` (BF16) and `Qwen2.5-72B` (NF4) ran on a dedicated NVIDIA `A100-80GB` GPU.
