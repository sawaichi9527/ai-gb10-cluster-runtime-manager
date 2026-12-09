# qwen38flash — 退役封存（2026-12-09）

**狀態：退役。** 由 `qwen38flash-tensorfold`（TensorFold Zig，同一份 checkpoint）承接。
vLLM 版本不再提供；設定、patch 與啟動參數全部保存在本目錄。

## 這是什麼

Qwen3.8 Flash-Next 125B NVFP4 的 **vLLM（TP2+EP、MTP n=3）** 路線，`LAUNCH_STYLE=compose`，
runtime 支援以 `CMD_WRAPPER` 在容器啟動時套進 image（不重建）。

| 項目 | 值 |
|---|---|
| 權重 | `models/qwen3.8-flash-next-nvfp4`（ModelOpt NVFP4，10-shard repack ＋ `model-fp8-mtp-ple.safetensors`；**與 TF lane 共用，不可刪**） |
| Image | `vllm/vllm-openai:qwen38-flash-next`（pin `IMG_SHA256`） |
| 契約 | 262144 ctx · 8 併發 · KV `fp8_e4m3` · SSM state bf16 · `aeon` · KV 29.15 GiB |
| 旋鈕 | TP2＋EP、MTP n=3、`--compilation-config {"mode":0}`（eager）、GMU 0.80、batched 8192、prefix caching ON、deterministic greedy 預設 ON |
| 實測 | C1 45.5 → C8 196.8 tok/s；245K prefill 2592.5；冷啟 13m58s |
| 證據 | `docs/QWEN38_FLASH_NEXT_TP2_COMPOSE_2026-09-20.md`、`docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`、`docs/BENCHMARKS.md` §6 |

## 為什麼退役

- 同一份 checkpoint 的 TensorFold Zig 版本 decode 更快（C8 284.4 vs 196.8）、冷啟 1m53s vs 13m58s，
  且不需要 `CMD_WRAPPER` 在容器啟動時改 image。
- 保留單一 Qwen lane 可減少一組 image、cache、patch 與 profile。
- 使用者裁定（2026-12-09）：vLLM 專有請求欄位（`response_format`／`guided_*`／`logprobs`／`n>1`）
  的需求不再由本 repo 提供。

## 封存內容

- `qwen38flash.conf`（byte-identical）
- `patches/qwen38flash/`：當時 vendored 的 18 檔（AGPL-3.0，pin `cd839d0b`，10 個 patcher 與上游
  byte-identical）；`NOTICE.md` 亦在其中。**未使用的話不要再放回 `patches/`。**

## 還原步驟

1. 重新 `docker pull vllm/vllm-openai:qwen38-flash-next`（digest 見封存 conf 的 `IMG_SHA256`）。
2. 權重已在共用池（TF lane 仍在使用）→ `BODY_REL=qwen3.8-flash-next-nvfp4`，不需重下。
3. 把 `patches/qwen38flash/` 複製回 repo `patches/`，並把 `qwen38flash.conf` 放回
   `cluster-profiles.d/`、在 `bin/gb10` 重新登記。
4. 注意 vLLM lane 與 TF lane **互斥**（同一份權重、同 port 1234）。
