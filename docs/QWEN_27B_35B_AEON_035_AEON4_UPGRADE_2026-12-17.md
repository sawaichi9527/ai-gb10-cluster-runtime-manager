# Qwen 27B / 35B — aeon-vllm-ultimate 0.35.0 ＆ AEON4 Qwen4-35B-A3B upgrade（2026-12-17 晚）

> 狀態：**已部署並完成各 lane 的結構化驗證、C1–C8 decode sweep、245K/1M prefill、needle、soak**（35b single node0/node1、35b TP2 cluster、27b TP2 cluster、27b single node0/node1）；舊 0.33 images 與舊 35b 權重已於 2026-12-17 晚依使用者指示移除。
>
> 範圍：`27b` / `35b` 兩種模式（TP2 cluster、single node0/node1）。Image 由 aeon 0.33
> 兩顆 dated tag 統一升到 **vLLM 0.35.0 slim**；35b 權重由 Qwen3.6-35B-A3B（heretic）
> 換成 **AEON4 Qwen4-35B-A3B LIBERATED NVFP4**；27b 權重與參數不變。
>
> 上游來源（2026-12-16 檢查）：
> - Image: https://github.com/AEON-7/vllm-ultimate-dgx-spark （README／AGENTS.md）
> - 35b 模型: https://github.com/AEON-7/AEON4-35B-A3B-LIBERATED 及
>   https://huggingface.co/AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4

## 1. 上游事實（2026-12-16 頁面）

| 項目 | 值 |
|---|---|
| Image | `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8` |
| Index digest（`RepoDigests` pin） | `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e` |
| arm64 manifest digest | `sha256:d3ea3824e6c9cb9dcf12d30bf10da8fc698f4ec904c16548c4c9a1dc62e4a7d7` |
| config digest | `sha256:5faa3addad04459a19698fbf3d5c87f1a8fcf99575858fe3b3a65c7cc7b50dda` |
| layers（壓縮） | 4 層共 **5,725,282,231 B**：`1d1cd1fe…` 5,678,217,575；`91cf4a91…` 7,447；`ec4cd6f5…` 23,517,022；`d9112690…` 23,525,805；config 13,322 B |
| 引擎 | vLLM `0.35.0+aeon.sm121a`、torch `2.14.0+cu130`、transformers `5.20.2`（arm64/GB10 only） |
| 35b body | `AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` @ `143463c67b3bdce6f350287525394b31481279a2`（約 65.96 GB，含 41 GB n-gram/PLE 表；`Qwen4MoeForConditionalGeneration`，`max_position_embeddings=1048576`） |
| 35b drafter | `incoai/Qwen4-35B-A3B-DFlash2` @ `c5a9152602aa9af9165e518f1df3aa09688217fe`（790,630,934 B） |
| 27b | 不變：`qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` + `qwen3.8-27b-dflash2-aeon` |

### 官方 0.35 Qwen4 recipe（35b 採用；官方 measured 單 Spark S7）

- env：`AEON_DRAFT_LMHEAD_FP8=1`、`AEON_TARGET_LMHEAD_FP8=1`、`AEON_PLE_FILE_DIR=`（空字串）
- flags：`--trust-remote-code --moe-backend flashinfer_cutlass --block-size 2304
  --async-scheduling --reasoning-parser qwen4 --tool-call-parser qwen4 --enable-auto-tool-choice
  --override-generation-config '{"repetition_penalty":1.0}'
  --engram-config '{"disk_offload": true}' --enable-prefix-caching`
- DFlash2：`{"method":"dflash","model":"/drafter","num_speculative_tokens":6,
  "num_speculative_tokens_per_batch_size":[[1,1,6],[2,2,5],[3,3,4],[4,24,3],[25,64,2]],
  "quantization":"fp8"}`
- 官方 measured：`--max-model-len 65536 --max-num-seqs 64 --max-num-batched-tokens 16384
  --gpu-memory-utilization 0.80`；TP2 配方官方標「derived, not yet benchmarked／validated」。
- 官方要求維持 ≥8 GiB MemAvailable（watchdog floor），n-gram 表需放在每節點本地 NVMe 且留 ≥20 GiB page cache。

## 2. 決策（2026-12-17，使用者裁定）

1. **兩條 lane × 兩種模式都用新統一 image**（0.35.0）。
2. **35b 契約改為 1M × 8**（`--max-model-len 1048576`、`--max-num-seqs 8`；模型原生 1M，無 YaRN）；
   GMU 先採官方 measured `0.80`（後續若記憶體餘裕穩定可再評估調高）。
3. **Prefix caching**：35b **ON**（官方 recipe）；27b **維持 OFF**（依既有 ADR／operator decision，待未來 qwen4-27b 再評估）。
4. **27b**：模型與全部運維參數不變（262144 · 8 · GMU 0.85、TRITON_ATTN、fp8 KV、qwen3 parsers、TP2 fixed n=7 probabilistic / single K9+lattice）。
5. **35b TP2 採官方 derived 配方先實作並驗證**；若 boot／acceptance 失敗則停用並回報。
6. **舊資產先保留、後續移除**：舊 0.33 images（11-23 / 11-25）與舊 35b 權重（`qwen3.6-35b-a3b-heretic-nvfp4`、`qwen3.6-35b-a3b-dflash`）先保留至驗證完成，**已於 2026-12-17 晚依使用者指示從兩節點移除**（見 §5.7）。
7. 官方 0.35 頁面沒有現行 Qwen3.8-27B recipe（舊 recipe 已從頁面移除，標「not measured on 0.35」），因此 27b 只換 image 並做相容性驗證，不順手改參數。
8. 官方配方**沒有** max output tokens 設定：`--max-model-len` 是 context、`--max-num-batched-tokens` 是 prefill 批次預算；
   模型 `generation_config.json` 只有取樣參數，無 `max_new_tokens`；輸出長度由 client 的 `max_tokens` 控制（官方 smoke 用 16）。

## 3. 佈局與檔案變更

| 路徑 | 變更 |
|---|---|
| `cluster-profiles.d/35b.conf` | 新 image + digest pin；`BODY_REL="aeon4-35b-a3b-liberated-nvfp4"`、`DRAF_REL="qwen4-35b-a3b-dflash2"`；`MAXLEN=1048576`、`NUMSEQ=8`、`GMU=0.80`；見下方 flags；`DISPLAY_NAME="AEON4 35B-A3B LIBERATED NVFP4 (Qwen4, 1M)"` |
| `cluster-profiles.d/27b.conf` | 只換 image + digest pin；其餘欄位與模型不變 |
| `scripts/cluster-common.sh` | `IMG` fallback 更新為 0.35.0 tag + 註解 |
| `bin/gb10` | `list` 顯示 35b 新模型名 |
| `runtimes.d/35b.conf` | `DISPLAY_NAME`／`ALIASES`（加 `aeon4-35b`） |
| 兩節點 `~/docker-stacks/config/standalone.env` | `AEON_IMAGE` → 0.35.0 tag；兩節點 byte-identical（sha256 `52a36d9b…`） |
| 兩節點 `~/docker-stacks/aeon-vllm-ultimate/docker-compose-35b-single.yml` | 重寫為官方單 Spark S7 參數（見 §4）；2026-12-19 再更新 sampling override（sha256 `b3260ee4…`、備份 `.bak-20261219-sampling`；初版備份 `.bak-20261217-v035`）；兩節點 byte-identical |
| 兩節點 `docker-compose-27b-single.yml` | 2026-12-17 內容不變（只透過 `AEON_IMAGE` 換 image；sha256 `eea955b6…`）；2026-12-24 加 sampling override（sha256 `2ad1925a…`、備份 `.bak-20261224-sampling`） |
| 節點模型池 | node0/node1 各自 `~/docker-stacks/models/aeon4-35b-a3b-liberated-nvfp4`（62G，34 檔）＋ `qwen4-35b-a3b-dflash2`（755M，6 檔），含 `.hf_revision`、`SHA256SUMS` |
| 兩節點 image store | 新 image 已載入；`RepoDigests` 皆 `ghcr.io/aeon-7/aeon-vllm-ultimate@sha256:b6fefb13…` |

### 35b cluster profile 實際 flags / env

- `QUANTIZATION=none`（checkpoint config 自帶 `modelopt_mixed`）、`KV_DTYPE=bfloat16`、`MOE_BACKEND=flashinfer_cutlass`（無 attention backend）
- `SPEC_CONFIG` 原樣帶 `method=dflash, model=/drafter, n=6, depth schedule, quantization=fp8`
- `REASONING_PARSER=qwen4`、`TOOL_CALL_PARSER=qwen4`、`ENABLE_AUTO_TOOL_CHOICE=true`
- `ENABLE_CHUNKED_PREFILL=true`、`ENABLE_PREFIX_CACHING=true`
- `EXTRA_ARGS`: `--override-generation-config '{"repetition_penalty":1.0}'`、`--async-scheduling`、`--block-size 2304`、`--engram-config '{"disk_offload": true}'`、`--distributed-executor-backend mp`
- 保留 TP2 RoCE 保護：`--disable-custom-all-reduce`（builder 預設）、`--compilation-config` 帶 `pass_config.fuse_allreduce_rms=false`、`VLLM_ALLREDUCE_USE_FLASHINFER=0`、`VLLM_USE_FLASHINFER_SAMPLER=0`；舊 NCCL env（`NCCL_IB_HCA=rocep1s0f0:1`、GID 3、`enp1s0f0np0`）不變
- `EXTRA_ENV`: `VLLM_CACHE_ROOT=/cache/vllm`、`AEON_DRAFT_LMHEAD_FP8=1`、`AEON_TARGET_LMHEAD_FP8=1`、`AEON_PLE_FILE_DIR=`（空）

## 4. 下載／image 匯入紀錄

- Image 直拉測試：node1 `docker pull` 在 GHCR 單連線僅 ~20–40 KB/s（逾 10 分鐘無進度），已停；改由 node0 用 GHCR registry API 以 256 連線 parallel range 抓 arm64 manifest／config／4 layers（14:10–14:35:42，速率約 6 MB/s），**4 layers + config 全數 sha256 驗證通過**。
- 14:38 node0 組 Docker archive 並 `docker load`（2m17s）；14:40 經 CX7 `cat tar | ssh node1 docker load`（1m12s）；兩節點 `RootFS.Layers` 皆為
  `sha256:c62728f8… / sha256:9a288044… / sha256:f246dfbb… / sha256:1605fa05…`。
- 兩節點 `docker pull` no-op 補 `RepoDigests`（node0 即時、node1 4.7 s）；`IMG_SHA256` gate 兩節點 PASS。
- 模型下載（node0 `hf_parallel_download.py`，64 連線 ranged、32 MiB chunk、可續傳）：
  14:00:27 開始（66,749,887,553 B，含 drafter），15:58:35 完成，15:59:05 全檔 sha256 驗證 + 寫入 `SHA256SUMS`；
  平均 9.41 MB/s。
- CX7 rsync：16:07:51–16:09:48，兩目錄共 75 files、62G + 755M，`--no-o --no-g` 保持 eye 擁有；`gb10 verify-models 35b` 於 node0/node1 全數 PASS（34/34 + 6/6）。
- 檔案版本 pin 寫在兩模型目錄 `.hf_revision`（body `143463c…`、drafter `c5a9152…`）。

## 5. 驗證證據（2026-12-17 16:11–16:51 CST）

### 5.1 四種 lane 冷啟與基本 gate

| Lane | Boot 起訖 | READY 耗時 | Compose/gate | `/health` 200 | `/v1/models` | `gb10 smoke` |
|---|---|---|---|---|---|---|
| 35b single node0 | 16:11:33 → 16:14:34 | **3m01s** | single compose config OK | ✅ | `aeon`, max_model_len 1048576 | —（自測 plain `AEON4 online`） |
| 35b single node1 | 16:15:36 → 16:18:40 | **3m04s** | config OK、compose sha 同 node0 | ✅ | `aeon` | —（自測 plain `AEON4 online`） |
| 35b TP2 cluster | 16:27:38 → 16:32:44 | **5m06s** | `cluster-compose-verify 35b` **PASS 2/2 rank**、image gate PASS | ✅ | `aeon`, max_model_len 1048576 | ✅ `HELLO-TP2-OK` |
| 27b TP2 cluster | 16:34:00 → 16:38:46 | **4m46s** | `cluster-compose-verify 27b` **PASS 2/2 rank**、image gate PASS | ✅ | `aeon`, max_model_len 262144 | ✅ `\n\nHELLO-TP2-OK` |
| 27b single node0 | 16:39:29 → 16:44:31 | **5m02s** | compose 不變、config OK | ✅ | `aeon`, max_model_len 262144 | —（自測 plain `AEON4 online`） |
| 27b single node1 | 16:46:18 → 16:51:20 | **5m02s** | compose 不變、config OK | ✅ | `aeon` | —（自測 plain `AEON4 online`） |

收工時：`gb10 stop` 已停 TP2，`gb10-single stop` 已停 node0/node1 single；兩節點無容器、`:1234` health 000。

### 5.2 35b 功能測試（single node0；key 僅在節點 env）

- plain (`chat_template_kwargs.enable_thinking=false`)：HTTP 200、0.12 s、`content='AEON4 online'`、finish=stop。
- math：`17*23` → `391`（thinking off 0.10 s；thinking on 0.16 s，reasoning_tokens=12）。
- tool call：`get_weather` → `{"city":"Taipei"}`，finish=tool_calls（qwen4 tool parser 正常）。
- vision probe（1×1 PNG data URI）：HTTP 200，答 `White`。
- prefix cache：同一 20k-ish prompt 首次 **7.68 s** → 第二次 **0.318 s**；log `Prefix cache hit rate: 48.1%`（35b cluster 9.09 s → 0.351 s、同 48.1%）。
- DFlash2 acceptance（single node0）：Mean acceptance length **5.40**、Avg Draft acceptance **73.3 %**（後續區間 59.5 %）；cluster：Mean **5.18**、Avg Draft **69.7 %**。
- KV cache：single node0 **3,059,572 tokens**（1M request 最大併發 2.92×）、single node1 **3,065,876 tokens**；cluster node0 **6,762,159 tokens**（**6.45×** 1M 請求）。
- 記憶體 available：single node0 12 GiB / node1 18 GiB；cluster node0 13 GiB / node1 10 GiB（皆 ≥ 官方 8 GiB watchdog floor）。
- log ERROR/Traceback：0（node0/node1 均無）。node1 35b single health/plain 驗證通過（`AEON4 online` 200）。
- 確認實際 argv/env 含全部官方 Qwen4 flags、`AEON_PLE_FILE_DIR=` 空、`AEON_DRAFT_LMHEAD_FP8=1`、`AEON_TARGET_LMHEAD_FP8=1`；vLLM log 解析 `EngramConfig(disk_offload=True)`。
- **注意容量語意**：1M × 8 是「單 request 最多 1M、最多 8 併發」；KV 容量 6.76M tokens（TP2）／3.06M（single）代表同時最多約 6.45／2.92 個「滿 1M」請求，8 個同時滿 1M 會排隊／preempt，屬硬體 KV 上限，非設定錯誤。

### 5.3 27b 功能測試（模型/參數不變、只換 0.35 image）

- cluster：plain `AEON4 online`、`17*23 → 391`（thinking on reasoning 11 tokens）、tool call OK、vision 200 `White`、`gb10 smoke` `HELLO-TP2-OK`。
- DFlash2 acceptance（cluster）：Mean **5.00**、Avg Draft **57.1 %**（early request 區間）；KV **4,503,112 tokens**（262K request 最大併發 **17.18×**）；available node0 11 GiB / node1 10 GiB。
- single node0：plain 0.234 s、math 391、thinking on 1.02 s（reasoning 40）、tool call OK、KV **1,668,672 tokens**（6.37×）、available 15 GiB；acceptance 樣本 Mean 6.83 / Avg Draft 64.8 %（early）。
- single node1：health 200、plain `AEON4 online` 0.247 s、KV **1,660,688 tokens**（6.34×）、available 18 GiB。
- prefix cache（刻意 OFF）：同 long prompt 兩次 37.84 s vs 36.97 s（沒有命中）；符合 27b ADR。
- log ERROR/Traceback：0（node0/node1）。
- 35b/27b TP2 log：`Using ['PYNCCL'] all-reduce backends`（PYNCCL dispatch），rank0/rank1 都 join；`gb10 status` RDMA/NET/部分欄位因 0.35 log 格式為空（KV 由 `GPU KV cache size` 行成功解析），非功能問題。

### 5.4 未做／限制

- 已跑 C1–C8 decode sweep（§5.5）＋ 245K/1M prefill、245K/1M needle @50%、C=4×300s soak（§5.6）；尚未跑更長 soak（>300 s）與更多 reps 的複驗。
- 35b TP2 是官方標示 derived、not yet benchmarked 的配置；本輪驗證 boot、2 rank、功能、acceptance、記憶體、prefill/needle/soak（§5.5–§5.6）；更多 reps 複驗待補。
- 舊 0.33 images（`2026-11-23-v0.33.0-omni-dflash2`、`2026-11-25-…-ngram-disk`）與舊 35b 模型目錄於 2026-12-17 晚依使用者指示移除；現存僅 0.35.0 image、`aeon4-35b-a3b-liberated-nvfp4`、`qwen4-35b-a3b-dflash2` 與舊 `docker-compose-35b-single.yml.bak-20261217-v035` 備份。
- 27b single 在 0.35 上的 single compose 未改；node0 與 node1 都實 boot 過。

### 5.5 C1–C8 decode sweep（2026-12-17 17:05–17:44 CST；與舊 0.33 並列）

協定：`scripts/bench-sweep.sh <lane> 035-<mode>`、`BENCH_IGNORE_EOS=1`、`MAXT=400`、預設取樣、每格
`REPS=3` 取中位、`PREFILL_RUNS=0`（本輪只量 decode）。新 0.35 四臂皆為 node0 各 1 boot；
舊 0.33 列取自 `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`／README §5.1
（cluster 兩 boot 均值、27b single 1 boot、35b single 兩 boots 均值）。**35b 權重也已換成 Qwen4
模型族，與舊 Qwen3.6 35B 非同一模型，僅供世代對照。** 每格 `any_errors=0`。

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | ΔΣ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 27B cluster 舊 0.33 | 39.8 | 69.6 | 98.1 | 117.2 | 119.4 | 134.2 | 151.8 | 151.7 | 881.5 | — |
| 27B cluster 新 0.35 | **45.7** | 57.0 | 88.2 | 117.4 | 130.9 | 141.3 | 157.7 | **169.3** | **907.5** | **+3.0 %** |
| 35B cluster 舊 0.33 | 135.4 | 199.8 | 264.4 | 310.8 | 349.7 | 405.2 | 428.2 | 476.2 | 2558.0 | — |
| 35B cluster 新 0.35 | 94.5 | 164.7 | 197.4 | 275.9 | 302.7 | 341.1 | 384.2 | 417.3 | **2177.8** | **−14.9 %** |
| 27B single 舊 0.33 | 28.4 | 38.4 | 60.6 | 74.1 | 80.1 | 84.7 | 104.7 | 112.4 | 583.4 | — |
| 27B single 新 0.35 | 26.2 | 48.7 | 66.2 | 84.9 | 90.0 | 99.6 | 117.2 | 112.9 | **645.7** | **+10.7 %** |
| 35B single 舊 0.33 | 88.6 | 132.2 | 171.6 | 201.5 | 246.1 | 259.5 | 294.1 | 300.7 | 1694.0 | — |
| 35B single 新 0.35 | 59.1 | 128.9 | 160.8 | 194.3 | 224.3 | 254.5 | 276.7 | 293.0 | **1591.6** | **−6.0 %** |

- 新 0.35 各格 reps 與 acceptance：
  - 35B cluster：C1 reps `[57.1, 94.5, 104.2]`、…、C8 `[391.4, 417.3, 429.9]`；acceptance 36.0%（C1）→51.9%（C6）→47.4%（C8）。
  - 27B cluster：C1 `[23.8, 45.7, 54.3]`、C2 `[54.6, 87.5, 57.0]`、…、C8 `[160.1, 171.6, 169.3]`；acceptance 21.8–32.7%。
  - 35B single：C1 `[55.9, 79.2, 59.1]`、…、C8 `[292.0, 310.0, 293.0]`；acceptance 38.9–49.3%。
  - 27B single：C1 `[23.5, 26.2, 28.0]`、…、C8 `[112.9, 125.2, 110.8]`；acceptance 22.8–36.5%。
- 每個 sweep 的原始 evidence：`~/docker-stacks/logs/35b/bench-sweep-035-{cluster,single}-20261217-*.txt`、
  `~/docker-stacks/logs/27b/bench-sweep-035-{cluster,single}-20261217-*.txt`。
- 判讀：27b 升 0.35 後 decode 變化在雜訊內到 +10.7 %（cluster Σ +3.0%、single +10.7%，形狀與舊版一致：C5–C8 較高）。
  35b 因換成 Qwen4-35B-A3B（1M 原生）且走 1M×8 契約，cluster Σ −14.9%、single Σ −6.0%；C1 等低併發
  格 run-to-run 變異大（3 reps 中位），可再以更多 reps／warm 複驗。

### 5.6 長 context prefill／needle／soak（2026-12-17 17:56–19:27 CST，node0 各 1 boot）

- `bench-ctx.sh`（`BENCH_COLD=1`、`max_tokens=1`、單次）：245,000 詞 → prompt 245,023–245,052 tokens；
  1,000,000 詞 → prompt 1,000,023 tokens。27b 上限 262,144 → 1M N/A。
- Needle：`scripts/bench-needle.py --depth 0.5 --needle ZEBRA-QUARTZ-4821`（thinking off、exact match）。
- Soak：`scripts/bench-soak.py --concurrency 4 --duration 300 --max-tokens 512 --thinking on`（混短/3k/12k）。

| 指標 | 27B cluster | 27B single | 35B cluster | 35B single |
|---|---:|---:|---:|---:|
| 245K prefill (tok/s) | **682.3**（359.15 s） | **384.0**（638.07 s） | **4,442.4**（55.16 s） | **4,253.3**（57.61 s） |
| 1M prefill (tok/s) | N/A | N/A | **5,108.7**（195.75 s） | **4,605.6**（217.13 s） |
| Needle 245K @50% | **exact ✓**（350.46 s，699.3 tok/s） | **exact ✓**（631.89 s，387.8 tok/s） | **exact ✓**（45.79 s，5,351.8 tok/s） | **exact ✓**（51.08 s，4,798.2 tok/s） |
| Needle 1M @50% | N/A | N/A | **exact ✓**（240.86 s，4,152.2 tok/s） | **exact ✓**（268.51 s，3,724.6 tok/s） |
| Soak requests／errors／probe mismatch | 61 ／ 0 ／ 0 | 44 ／ 0 ／ 0 | 274 ／ 0 ／ 0 | 207 ／ 0 ／ 0 |
| Soak truncated | 18 | 11 | 29 | 17 |
| Soak aggregate tok/s | 61.6 | 44.8 | **251.7** | **192.0** |
| Soak p50／p95 (s) | 20.92 ／ 37.60 | 31.76 ／ 49.39 | 3.30 ／ 9.34 | 4.66 ／ 12.26 |

- 所有 soak `errors=0`、`probe_mismatch=0`；truncated 是 thinking 吃滿 512 token 的契約，不是錯誤。
- 證據：`~/docker-stacks/logs/{27b,35b}/extras-035-{cluster,single}-*.log`、`prefill-035-*.log`、`needle-035-*.jsonl`、`soak-035-*.jsonl`。
- 新增通用工具 `scripts/bench-needle.py`（commit `a14b46b`）；四臂結束後容器均已停止。

### 5.7 舊 0.33 資產移除（2026-12-17 晚，依使用者指示）

- 兩節點 `docker image rm`：
  - `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-11-23-v0.33.0-omni-dflash2`
  - `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-11-25-v0.33.0-omni-dflash2-ngram-disk`
  - node0 刪除 21 個 layer blob；node1 Untagged + Deleted `sha256:71c2b82b…` 與 `sha256:4749bd06…`
- 兩節點 `rm -rf`：
  - `~/docker-stacks/models/qwen3.6-35b-a3b-heretic-nvfp4`（22G）
  - `~/docker-stacks/models/qwen3.6-35b-a3b-dflash`（905M）
- 清理後兩節點 image list 只剩 0.35.0；models 目錄不再有 `qwen3.6-35b-*`；兩節點無容器。
  磁碟：node0 `1.8T used / 1.8T avail / 51%` → `1.8T / 1.8T / 50%`（avail 1.8T 四捨五入不變）；
  node1 `1.6T / 2.0T / 45%` → `1.5T / 2.0T / 43%`。
- 保留：`docker-compose-35b-single.yml.bak-20261217-v035`（compose 備份檔，非權重）；另新增 `.bak-20261219-sampling`。

### 5.8 2026-12-19 官方 Sampling 更新跟進

- 官方模型 repo commit `f5aca500`／HF `2bc98267`（2026-12-17）將建議 override 改為
  `{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.5,"repetition_penalty":1.0}`
  （`repetition_penalty` 1.0、`presence_penalty` 0.5）；image/drafter/weights/config 未變。
- 已更新 `cluster-profiles.d/35b.conf`（commit `0fe8a4f`）＋兩節點 single compose（sha256 `b3260ee4…`）；
  35b cluster boot **4m20s**、single node0/node1 各 **3m05s**；`cluster-compose-verify 35b` PASS 2/2、
  `gb10 smoke` `HELLO-TP2-OK`、plain/tool 200；argv/log 顯示六鍵 override 生效，ERROR 0。
- 原在線 `dsv41flash` 測試後已還原（READY 04:03:39、health 200）。
- **新 sampling 全套重跑（2026-12-19 12:49–13:31）**：
  - 35b cluster C1–C8 `117.4 / 179.8 / 196.6 / 269.0 / 294.8 / 343.0 / 388.7 / 426.7`（**Σ 2216.0**；舊取樣 2177.8 +1.8%／舊 0.33 2558.0 −13.4%）；
    single `94.1 / 133.0 / 163.9 / 212.3 / 242.9 / 281.9 / 307.0 / 327.5`（**Σ 1762.6**；舊取樣 1591.6 +10.7%／舊 0.33 1694.0 +4.0%）；全格 `any_errors=0`。
  - cluster prefill 245K **5,529.1 tok/s**（44.31 s）／1M **5,079.6**（196.87 s）；needle 245K/1M 均 **exact ✓**（43.89 s／241.38 s）；
    soak **265 req／0 err／0 probe mismatch／32 truncated／252.6 tok/s／p50 3.643 s／p95 9.437 s**。
  - single prefill 245K **4,855.9**（50.46 s）／1M **4,636.2**（215.70 s）；needle 245K/1M **exact ✓**（50.10 s／266.94 s）；
    soak **206 req／0 err／0 probe mismatch／22 truncated／190.2 tok/s／p50 4.613 s／p95 12.444 s**。
  - 證據：`~/docker-stacks/logs/35b/rerun-sweep-035-sampling-{cluster,single}.log`、`prefill-035-{cluster,single}-sampling-*.log`、`needle-035-{cluster,single}-sampling.jsonl`、`soak-035-{cluster,single}-sampling.{log,jsonl}`。
  - 還原 `dsv41flash`：13:31:33→13:36:48 READY、health 200（node0/node1 containers 恢復在線）。
- **§5.5–§5.6 的 35b 數據為 2026-12-17 舊 override 基線**，現行值為上方新 sampling 重跑；27b 當時不受影響（後續 2026-12-24 另行跟進，見 §5.9）。

### 5.9 2026-12-24 27b 官方 generation_config 更新跟進

- 上游 HF `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` 最新 revision
  `2800b09d1f7a`（2026-12-17 00:23 UTC，commit `generation_config: repetition_penalty 1.0 (values >1 break
  tool-call XML)`）：`generation_config.json` 的 `repetition_penalty` 1.05 → 1.0；4 個 safetensors
  shards、`config.json`、`tokenizer.json` 均與本地相同（sha256 一致）。
- 本地 27b model dir 未動（`generation_config.json` 仍 1.05）；改以 runtime override 跟進：
  `cluster-profiles.d/27b.conf` `EXTRA_ARGS` 加
  `--override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}'`
  （commit `a60ca1e`），兩節點 `docker-compose-27b-single.yml` 同步加同組 flag（sha256
  `2ad1925a…`、舊檔備份 `.bak-20261224-sampling`、兩節點 byte-identical）。27b 契約
  （262144 × 8、GMU 0.85、prefix caching OFF、DFlash2 n=7、無 YaRN）不變。
- 驗證（14:35–14:54 CST）：27b TP2 boot **3m50s**；`cluster-compose-verify 27b` PASS 2/2；
  `gb10 smoke` DONE；預設取樣 plain `27B-SAMPLING-OK` 200、tool call 200；兩個 rank 容器 args
  與 vLLM log 確認 override 六鍵生效（有效預設 `repetition_penalty 1.0 / presence_penalty 0.0 /
  temperature 0.6 / top_p 0.95 / top_k 20 / min_p 0.0`）。Single node0 boot **5m36s**、node1 boot
  **4m55s**；兩者容器 args／log 確認 override，tool call 200（node1 另驗 plain `27B-SINGLE1-OK`）。
  快速 decode C1 41.3／C4 180.3 tok/s（單次 sanity，非正式 sweep）。
- **補作全套重跑（2026-12-24 15:03–16:11 CST）**：
  - Cluster boot 14:58:26→15:03:06（4m40s）；single node0 boot 15:32:01→15:37:17（5m16s）。
  - Sweep（`bench-sweep.sh`、`BENCH_IGNORE_EOS=1`、400 tok、3 reps 中位、預設取樣、每格 `any_errors=0`）：
    - cluster C1–C8 **43.5／82.0／113.2／122.0／143.9／166.4／170.2／171.0**、Σ **1012.2**
      （對舊取樣 907.5 **+11.5%**、對舊 0.33 881.5 +14.8%；acceptance 28.0–42.0%）。
    - single C1–C8 **30.0／56.4／73.0／83.8／100.0／109.5／104.9／147.5**、Σ **705.1**
      （對舊取樣 645.7 **+9.2%**、對舊 0.33 583.4 +20.9%；acceptance 29.7–40.6%）。
  - 245K prefill（`BENCH_COLD=1`、`bench-ctx.sh 245000 1`，prompt 245,084 tok）：cluster
    **695.9 tok/s**（352.156s；舊 682.3 +2.0%）／single **389.3 tok/s**（629.470s；舊 384.0 +1.4%）。
  - Needle 245K @50%（`bench-needle.py --words 245000 --depth 0.5`、thinking off）：cluster
    **exact ✓**（245,062 tok、352.914s、694.4 tok/s）／single **exact ✓**（626.789s、391.0 tok/s）；
    `ZEBRA-QUARTZ-4821`。
  - Soak C=4×300s（thinking on、max_tokens 512）：cluster run1 62 req、errors=1（1 筆
    `medium+probe` HTTP 200、`finish_reason=length`、512 tokens 用盡、content 135 字截斷 →
    probe token 缺失，非 HTTP 錯誤）／61.9 tok/s；重跑 r2 **61 req／0 err／0 probe mismatch／
    15 truncated／63.1 tok/s**（p50 22.643s／p95 36.846s；舊取樣 61.6 +2.4%）；single
    **44 req／0 err／0 probe mismatch／12 truncated／45.5 tok/s**（p50 24.801s／p95 51.866s；
    舊取樣 44.8 +1.6%）。
  - 證據：`~/docker-stacks/logs/27b/bench-sweep-035-sampling27-{cluster,single}-*.txt`、
    `rerun-sweep-035-sampling-27b-{cluster,single}.log`、`prefill-035-sampling27-{cluster,single}-245000.log`、
    `needle-035-sampling27-{cluster,single}.{jsonl,log}`、`soak-035-sampling27-cluster{,-r2}.{log,jsonl}`、
    `soak-035-sampling27-single.{log,jsonl}`。
- 27b 停機後已還原 `dsv41flash` 在線：16:11:49 → 16:14:24 READY、health 200、node0/node1 容器在線。
- 上游 image／35b 無新變更：GHCR `:latest` = pinned digest `b6fefb13…`；35b HF latest `2bc98267`
  僅 docs/assets 新增，weights/config 未變；35b sampling 已於 12-19 套用。

## 6. 回滾

1. Repo：`git revert` 本次升級 commit（或把 `cluster-profiles.d/{27b,35b}.conf` 的 `IMAGE`/`IMG_SHA256` 改回 0.33：TP2 11-23 `sha256:71c2b82b…`、single 11-25 `sha256:4749bd06…`；35b 的 `BODY_REL/DRAF_REL` 改回 `qwen3.6-35b-a3b-heretic-nvfp4`/`qwen3.6-35b-a3b-dflash`、MAXLEN 262144、GMU 0.80 等）。
2. 節點：`standalone.env` `AEON_IMAGE` 改回 `2026-11-25-v0.33.0-omni-dflash2-ngram-disk`；`docker-compose-35b-single.yml` 由 `.bak-20261217-v035` 還原（兩節點）；`docker-compose-27b-single.yml` 不變。
3. 舊 0.33 images 與 old 35b 權重已於 2026-12-17 晚從兩節點刪除；回滾需重新 pull 兩顆 0.33 image
   （digest `71c2b82b…`／`4749bd06…`）並重新下載 old 35b 權重（`AEON-7/Qwen3.6-35B-A3B-heretic-NVFP4` @ `a4837491…`、
   `AEON-7/AEON-DFlash-Qwen3.6-35B-A3B` @ `7f5324ae…`）。

## 7. 2026-12-26 上游再查核（無更新）

- **Image `ghcr.io/aeon-7/aeon-vllm-ultimate`**：`:latest` 與 pinned dated tag
  `2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8` 同 digest
  `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e`（== `IMG_SHA256`）；
  tags list 最新 dated tag 仍為 `2026-12-15-…`（30 tags，無新 tag）。`edge`＝`sha256:ac63ec51…`
  是 2026-08-17 的舊 0.27.1 圖（非新版）。Image repo `AEON-7/vllm-ultimate-dgx-spark` 最後 push
  2026-12-16、最新 release 仍 `v0.35.0-aeon-dflash2-qwen4`。
- **35b recipe repo `AEON-7/AEON4-35B-A3B-LIBERATED`**：`main` 自 `f5aca500`（2026-12-17 sampling）
  後多 4 commits（2026-12-25/26：Quick Start 分段、架構圖、AMD R9700 ROCm compose、文件），
  **無 serving flag 變更**；新增 `compose/nvfp4-tp2.yaml` 釘同 image digest `b6fefb13…`、同
  model rev `143463c…`，sampling（`presence_penalty 0.5`／`repetition_penalty 1.0`）與 flags
  （`--block-size 2304`、`--moe-backend flashinfer_cutlass`、`--engram-config '{"disk_offload": true}'`、
  `--async-scheduling`、DFlash2 schedule、FP8 lm heads）皆與現行 `cluster-profiles.d/35b.conf` 一致。
- **HF 模型**：
  - 35b body `AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4`：最新 `643f0ce8564c8002f8bc62292a867a70f3afe74c`
    （2026-12-26）vs 本地 pin `143463c67b3bdce6f350287525394b31481279a2`；樹狀比對僅改
    `README.md`、`AGENTS.md`、`README-tokenizer.md`、`.gitattributes` 與新增 `assets/*`，
    **0 個 safetensors／config／index 變更**。本地 `.hf_revision` 不需更新。
  - 35b drafter `incoai/Qwen4-35B-A3B-DFlash2`：最新
    `c5a9152602aa9af9165e518f1df3aa09688217fe` == pinned。
  - 27b body `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED`：最新
    `2800b09d1f7ae23d264d265fdba8fc69097e83ff` == pinned（2026-12-17）。
  - 27b drafter `AEON-7/AEON-DFlash2-Qwen3.8-27B`：最新
    `f9e5c246a83792c5849418ad53e32d05dcabd7c3`（2026-12-14）為 YAML metadata 更新；後續
    commits 皆卡片／metadata，`model.safetensors` 仍 v1.0（2026-10-05）。
- **結論／動作**：無更新、無設定變更；未重啟任何 lane、未重跑 benchmark。

## 8. 2026-12-30 35b 上游再查核（image／配方無新變更；HF 僅 docs）

- **Docker image `ghcr.io/aeon-7/aeon-vllm-ultimate`**：`:latest` digest 仍
  `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e`（== `IMG_SHA256`）；
  30 個 tags 無新增，最新 dated tag 仍 `2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`；
  `edge`＝`sha256:ac63ec51…`（舊 2026-08-17 v0.27.1）。Image repo `AEON-7/vllm-ultimate-dgx-spark`
  最後 push 仍 2026-12-16、releases 仍 `v0.35.0-aeon-dflash2-qwen4`／`v0.27.1-aeon-dspark`。
- **35b 配方 `AEON-7/AEON4-35B-A3B-LIBERATED`**：`main` 仍 `50c83bcc24af`（pushed_at 2026-12-26
  06:17 UTC，自 12-26 查核後**無新 commit**）；無 tags／releases。相對 sampling 基準 `f5aca500`
  共 ahead 5 個 commit（12-25/26），全部為 Quick Start／AGENTS／README／`assets/arch-*.png`／
  `compose/` 新增與 `docs/`；`recipes/spark-{single,shared}-nvfp4.sh` 僅改 `max-model-len`
  65536→262144（R9700 131072）與單 Spark 綁 `127.0.0.1`，**TP2 serving flags／sampling 未變**；
  `compose/nvfp4-tp2.yaml` 仍釘 image digest `b6fefb13…`、body rev `143463c…`、drafter rev
  `c5a91526…`，與現行 `cluster-profiles.d/35b.conf` 一致。
- **HF 模型**：
  - 35b body `AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` 最新 `cf67998e82a7`（2026-12-26 06:18 UTC：
    「Update README and AGENTS.md for 256k Spark and 128k R9700 context defaults」）vs 本地 pin
    `143463c67b3b`；樹狀 diff 僅 `.gitattributes`／`README-tokenizer.md`／`README.md` 變更＋新增
    `AGENTS.md`、`assets/*`，**0 個 safetensors／config／index／tokenizer 變更**（`config.json`
    84,671 B、`generation_config.json` 201 B、`model.safetensors.index.json` 14,729,845 B 不變）
    → 權重與執行契約不變，本地 pin 維持有效；文件講的 256k 是 Spark 單機預設，本 lane 1M×8 不變。
  - 35b drafter `incoai/Qwen4-35B-A3B-DFlash2` 最新 `c57d1bbcaafd`（2026-12-26 21:55 UTC：
    「Update SGLang command」）vs pin `c5a9152602aa`；僅 `README.md` 變更（2726→2695 B），
    `model.safetensors` 790,326,328 B／`config.json` 2,072 B 不變。
- **結論／動作**：無功能更新（image／配方／權重皆未變）；無 profile／模型／image 變更，未重啟
  任何 lane、未重跑 benchmark。

## 9. 2026-12-30 27b 上游再查核（無更新）

- **Image**：與 35b 共用 `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`
  （digest `sha256:b6fefb13…` == pinned），本日 §8 查核確認無新 tag／digest；image repo
  `AEON-7/vllm-ultimate-dgx-spark` 最後 push 仍 2026-12-16、releases 未變。
- **配方**：27b 沒有獨立 recipe repo／官方 0.35 recipe（官方 0.35 頁面已移除 Qwen3.8-27B recipe，
  見 §5 註記），配方資訊在 body 模型卡內；body repo 最新 revision 仍 `2800b09d1f7a`（2026-12-17
  「generation_config: repetition_penalty 1.0」），與 pinned 相同 → 模型卡與 sampling 建議未變
  （`temperature 0.6 / top_p 0.95 / top_k 20 / min_p 0.0 / presence_penalty 0.0 / repetition_penalty 1.0`，
  已於 12-24 套用）。
- **模型**：
  - body `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` 最新
    `2800b09d1f7ae23d264d265fdba8fc69097e83ff`（lastModified 2026-12-17）== pinned；無新 commit。
  - drafter `AEON-7/AEON-DFlash2-Qwen3.8-27B` 最新 `f9e5c246a83792c5849418ad53e32d05dcabd7c3`
    （lastModified 2026-12-14）== pinned；無新 commit。
- **結論／動作**：無更新；無設定變更，未重啟任何 lane、未重跑 benchmark。
