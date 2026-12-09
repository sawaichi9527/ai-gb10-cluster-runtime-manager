# dsv41flash-exl3-vllm — 退役封存（2026-12-09）

**狀態：退役。** 由 `dsv41flash` / `dsv41flash-256k8`（Mia TensorFold + EAQ v1 + ABLIT）
取代；同一批權重（LibertAIDAI 43-shard 2.9bpw）與 image 已從兩節點刪除。

## 這是什麼

DeepSeek-V4.1-Flash-1017 EXL3 2.9bpw 的 **vLLM 路線**，跑 MiaAI-Lab 的
`DeepSeek-v4.1-Flash-EXL3-2x-DGX-Sparks` kit（`LAUNCH_STYLE="kit"`），
`SPEC_METHOD=none`（DSpark 在此 pack 為負收益）。

| 項目 | 值 |
|---|---|
| 配方 repo | `MiaAI-Lab/DeepSeek-v4.1-Flash-EXL3-2x-DGX-Sparks` @ `6f7d159`（2026-09-19，此後無 commit） |
| Image | `ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks:2.9bpw`，digest `sha256:2f0cf3adc0f989c1d446be274df864eb799630175f604c3b22b71b7205971dce`（＝`:latest`） |
| 權重 | `LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`（43 shards、210.7 GB） |
| Engram | `deepseek-ai/DeepSeek-V4.1-Flash-1017` shards 47/48 |
| 設定 | context 262144、8 seqs、vision、prefix caching、`SPEC_METHOD=none` |
| 實測 | C1 24.2–24.9、C2 36.9、C8 79.3 tok/s（x00byte 旋鈕） |

## 為什麼退役

- 上游 kit 自 2026-09-19 無 commit、image digest 未變，基底只有
  `vllm/vllm-openai:deepseekv41-flash-0909`（無 1017 版）→ 無可升版本。
- 同一批權重下，Mia TensorFold/Zig（含 ABLIT）decode 快 2 倍以上、且能直接做去審查，
  因此只保留 TF 路線。

## 還原步驟（需要時）

1. 重新 pull image（上方 digest）：
   `docker pull ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks@sha256:2f0cf3ad…`
2. 重新下載權重 `LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`（~210 GB）：
   `HF_HOME=<dir> hf download LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`
   → `MODEL_HOST` 指到 hub 快照，`EXPECTED_SHARDS=43`。
3. Engram 不用重下（`models/deepseek-v4.1-flash-1017-engram` 仍在，新 lane 也在用）。
4. 把本目錄的 conf 複製回 `cluster-profiles.d/`，並在 `bin/gb10` 重新登記。
