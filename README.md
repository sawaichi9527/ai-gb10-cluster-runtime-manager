# ai-gb10-cluster-runtime-manager

DGX Spark **GB10 runtime manager** — 用一份 repo 管理 **2-node TP2 叢集**與**單節點 runtime**。
模型與啟動參數全部資料驅動（`cluster-profiles.d/*.conf`），CLI 只是便利層，**compose／kit 才是部署合約**。

```text
Node0  spark-25d5  192.168.23.215 / 10.0.101.101   rank0 · API :1234 · 單側控制面
Node1  spark-8095  192.168.23.216 / 10.0.101.102   rank1 · headless worker（CX7；不存放 repo）
```

**版本：v2.8.0（2026-12-24）**
本 README 取代 v2.7.0 世代首頁；舊版全文封存於
[`docs/_archive/README_ARCHIVE_2026-12-24.md`](docs/_archive/README_ARCHIVE_2026-12-24.md)。
完整量測歷史在 [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)，逐次操作紀錄在 [`handoff.md`](handoff.md)，
維護規則在 [`AGENTS.md`](AGENTS.md)。

## 1. 快速上手

| 想做的事 | 指令 |
|---|---|
| 看有哪些 lane | `gb10 list` |
| 切／啟動一條 TP2 lane | `gb10 use <lane>`（等 `/health` 200 才回報 READY） |
| 看現在誰在線／打一發 smoke | `gb10 status` · `gb10 smoke` |
| 停掉／重啟上次的 lane | `gb10 stop` · `gb10 restart [lane]`（預設 `state/last-cluster-profile`） |
| 單節點 runtime | `gb10-single use {node0\|node1} <runtime>` · `gb10-single status` |
| 模型完整性檢查 | `gb10 verify-models <lane>`（`--full` 可要求完整 sha256） |

> **現役一律以 `gb10 status` 為準**；本文只列目前設定與最新快照。舊版升級紀錄、歷史瓶頸與完整 A/B
> 請看封存 README、`docs/BENCHMARKS.md` 與 `handoff.md`。

## 2. 目前狀態

### 2.1 Endpoint、模型 id 與互斥

| runtime | endpoint | 說明 |
|---|---|---|
| TP2 叢集 | `http://192.168.23.215:1234/v1` | 6 條 lane；rank0 在 Node0、rank1 在 Node1 |
| Node0 單節點 LLM | `http://192.168.23.215:1234/v1` | `27b`／`35b` single |
| Node1 單節點 LLM | `http://192.168.23.216:1234/v1` | `27b`／`35b` single |
| ComfyUI（Node1） | `http://192.168.23.216:8188` | `comfyui-jdaln`；Node0 有被動 failover 鏡像（未 boot 驗證） |

- **Model id 一律 `aeon`**；所有 lane 共用 **port 1234** 與同一把 `VLLM_API_KEY`
  （`config/cluster.env`、兩節點 `config/standalone.env` 必須一致）。無 Bearer key → 401。
- **TP2 全部互斥**：任兩條 lane 不能同時在線；TP2 與單節點 LLM 也互斥。Node0 是唯一控制面，
  Node1 只透過 `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102` 操作。
- **Vision 是 client 端宣告**：`aeon` 的 `/v1/models` 沒有 capability 欄位，dsh／OpenCode／hermes-agent
  必須各自一次性宣告 `image`（id 固定 `aeon`）。`27b`／`35b` 是純文字，收到圖回 400；
  `qwen38fn-nvfp4`／`qwen38fn-ablit`／`mimo26flash`／`dsv41flash` 支援影像（`mimo26flash` 另有
  audio／video；`dsv41flash` 經 vision sidecar）。細節：[`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`](docs/CLIENT_VISION_CAPABILITY_2026-11-26.md)。

### 2.2 TP2 服務 lane（6 條）

| lane | 引擎／image | 模型／權重 | 契約 |
|---|---|---|---|
| `27b` | vLLM · `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-…-lmfp8`（digest `b6fefb13…`） | `qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` ＋ `qwen3.8-27b-dflash2-aeon` | 262144 · 8 · KV fp8 · GMU 0.85 · prefix cache OFF · DFlash2 n=7 |
| `35b` | vLLM · 同上 0.35.0 image | `aeon4-35b-a3b-liberated-nvfp4` ＋ `qwen4-35b-a3b-dflash2` | 1048576 · 8 · KV bf16 · GMU 0.80 · prefix cache ON · DFlash2 schedule n=6 |
| `qwen38fn-nvfp4` | TensorFold Zig · 本地 `tensorfold-qwen38fn:zig-db28187`（`tf.patches=3dfe459421d5`；kit `dc05c912`） | `nvidia/Qwen3.8-Flash-Next-NVFP4` @ `fc694b54`（stock，非去審查） | 262144 · 8 · KV fp8 · vision on · thinking on · MTP `DRAFTS=1` |
| `qwen38fn-ablit` | TensorFold Zig · 同上一顆本地 image | `dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` @ `be794b99`（本地 MTP repack） | 262144 · 8 · KV fp8 · vision on · thinking on · `DRAFTS=1` |
| `mimo26flash` | vLLM · `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2`（digest `4def0ef6…`） | `XiaomiMiMo/MiMo-V2.6-Flash-MOPD` rev `a4e75e0c`（MXFP4 QAT；內嵌 DFlash drafter） | 262144 · 8 · KV fp8 · GMU 0.90 · prefix cache ON · vision／audio／video |
| `dsv41flash` | Mia TF Zig **v1.6.1+patch 0136**（`ca808fb5`，patches 0001–0136）· 本地 `tensorfold-dsv41:dsv41-mul1-tp2-fc426bea2c73` | 1214 EXL3 v3 2.9bpw＋drowzeys ABLIT overlay＋Engram 47/48 | 1048576 · 4 · `MAX_TOKENS` 262144 · pool 1572864 · vision sidecar |

- **Kit lanes**（自帶兩節點 launcher、**刻意沒有 compose**）：`qwen38fn-nvfp4`、`qwen38fn-ablit`、`dsv41flash`；
  其餘三條為 **compose lanes**。每條都有自己的 `KIT_DIR`／stack 目錄與 cache 根。
- **單節點 runtime**（`runtimes.d/`）：`27b`、`35b`（Node0／Node1）、`comfyui-jdaln`（Node1 `:8188`；
  16 個 asset profile、輸出 `~/Downloads/output/`，**寬高必須 16 的倍數**；見
  [`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`](docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md)）。
- **已退役**：`deepseek`／`deepseek-vision`／`deepseek-nvfp4`（0731）、DeepSeek-V4.1-Flash-1017 的
  `dsv41flash`／`dsv41flash-256k8`、舊 `comfyui`／`minimaxh3` 世代。封存與回滾見
  [`_overdue_recipe/README.md`](_overdue_recipe/README.md)、[`handoff.md`](handoff.md) 與舊版 README。

### 2.3 取樣與推論契約

| lane | 伺服器預設／override | 非 thinking／instruct 覆寫 | 備註 |
|---|---|---|---|
| `27b` | `temperature 0.6` / `top_p 0.95` / `top_k 20` / `min_p 0.0` / `presence_penalty 0.0` / `repetition_penalty 1.0` | 請求可覆寫 | thinking on；官方 TP=2 six-key override（上游 `generation_config` 2026-12-17 起 `rep 1.0`） |
| `35b` | `temperature 0.6` / `top_p 0.95` / `top_k 20` / `min_p 0.0` / `presence_penalty 0.5` / `repetition_penalty 1.0` | 請求可覆寫 | thinking on；AEON4 Qwen4 官方 sampling |
| `qwen38fn-nvfp4`／`qwen38fn-ablit` | checkpoint `temperature 1.0` / `top_p 0.95` / `top_k 20`（引擎預設 `min_p 0.0`、`presence_penalty 0.0`、`repetition_penalty 1.0`） | 請求可覆寫：`temperature`／`top_p`／`top_k`／`min_p`／`seed`；關 thinking：`chat_template_kwargs {"enable_thinking": false}`。官方 instruct 建議 `T0.7`／`top_p 0.80`／`top_k 20`／`min_p 0.0`／`presence_penalty 1.5`／`rep 1.0`（`presence_penalty`／`repetition_penalty` 未列 engine 文件，僅實測 HTTP 200 接受） | TensorFold 無 server sampling flags；拒絕 `response_format`／`guided_*`／`logprobs`／`n>1` |
| `mimo26flash` | `--generation-config auto` ＋ override `temperature 1.0` / `top_p 0.95` / `repetition_penalty 1.05` | 請求可覆寫 | thinking 預設 off；官方只建議 temperature／top_p，其餘維持 vLLM 預設 |
| `dsv41flash` | checkpoint／recipe 預設 | 請求可覆寫 | thinking on；`chat_template_kwargs` 可關 thinking；預設 `max_tokens` 262144 |

- `dsv41flash`／`qwen38fn-*` 的 thinking 預設開啟：太小的 `max_tokens` 會被 reasoning 吃光而回空 `content`
  （`finish_reason=length`）。需要格式化輸出時請給足 token，或由 client 帶
  `chat_template_kwargs: {"enable_thinking": false}`。`qwen38fn-*` 的官方 instruct 建議值見上表；
  engine 文件（kit `README.md` "Thinking and sampling"）明列可請求覆寫的只有
  `temperature`／`top_p`／`top_k`／`min_p`／`seed`，`presence_penalty`／`repetition_penalty` 僅確認 API 回 200。
- 官方 sampling 查核紀錄：
  [`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`](docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md)、
  [`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`](docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md) §10、
  [`docs/MIMO26FLASH_TP2_2026-10-03.md`](docs/MIMO26FLASH_TP2_2026-10-03.md) §12。

### 2.4 最新量測快照

#### C1–C8 decode

| lane／模式 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 備註 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **27b cluster** | **43.5** | **82.0** | **113.2** | **122.0** | **143.9** | **166.4** | **170.2** | **171.0** | **1012.2** | 2026-12-24 官方 sampling 重跑 |
| **27b single（node0）** | **30.0** | **56.4** | **73.0** | **83.8** | **100.0** | **109.5** | **104.9** | **147.5** | **705.1** | 同上；single node0 |
| **35b cluster** | **117.4** | **179.8** | **196.6** | **269.0** | **294.8** | **343.0** | **388.7** | **426.7** | **2216.0** | 2026-12-19 官方 sampling 重跑 |
| **35b single（node0）** | **94.1** | **133.0** | **163.9** | **212.3** | **242.9** | **281.9** | **307.0** | **327.5** | **1762.6** | 同上；single node0 |
| **qwen38fn-nvfp4** | **55.5** | **90.6** | **129.0** | **150.9** | **176.7** | **212.6** | **246.9** | **284.4** | **1346.6** | 2026-10-22 全掃 |
| **qwen38fn-ablit** | **67.4** | **108.5** | **158.8** | **204.5** | **257.8** | **290.4** | **329.7** | **380.5** | **1797.6** | 2026-12-09 全掃；MTP acceptance 68.2 % |
| **mimo26flash** | **28.5** | **35.1** | **36.6** | **46.1** | **55.2** | **63.4** | **65.0** | **67.3** | **397.2** | 2026-12-24 官方 sampling 重跑 |
| **dsv41flash** | **68.35** | **114.9** | **137.5** | **156.15** | — | — | — | — | — | C1–C4 only（`PARALLEL=4`） |

> 協定：27b／35b／mimo26flash 為 3 reps 中位、400 tok、`BENCH_IGNORE_EOS=1`、預設取樣；qwen38fn 兩條為
> 全掃 3 reps 中位、400 tok、`BENCH_IGNORE_EOS=1`、預設取樣；dsv41flash 為 4 reps 中位、200 tok、temp 0、
> seed 0、thinking off。single 均在 node0 量測；每格 `any_errors=0`。前版基線、噪聲底與各次 reps 見
> [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)（27b §15.5–§15.8、dsv41flash §14.8–§14.11、qwen38fn §7／§7b、
> mimo §8.3）。

#### Prefill／needle／soak

| lane／模式 | cold prefill（tok/s） | needle | soak | 備註 |
|---|---|---|---|---|
| `27b` cluster | 245K **695.9** | 245K **exact ✓** | C=4×300s：**61 req／0 err／0 probe mismatch／63.1 tok/s** | r2；r1 1 筆 probe 被 thinking 512-token 預算截斷 |
| `27b` single | 245K **389.3** | 245K **exact ✓** | C=4×300s：**44 req／0 err／0 probe mismatch／45.5 tok/s** | node0 |
| `35b` cluster | 245K **5529.1**／1M **5079.6** | 245K、1M **exact ✓** | C=4×300s：**265 req／0 err／0 probe mismatch／252.6 tok/s** | |
| `35b` single | 245K **4855.9**／1M **4636.2** | 245K、1M **exact ✓** | C=4×300s：**206 req／0 err／0 probe mismatch／190.2 tok/s** | node0 |
| `qwen38fn-nvfp4` | 32K／131K／261K **3465／3240／2989** | 32K ×5 深度 **exact 5/5** | C=8×1200s：**893 req／0 err／0 probe mismatch／199.9 tok/s** | soak 後回歸 283.0 tok/s |
| `qwen38fn-ablit` | 32K／131K／261K **3576／3352／3104** | — | C=8×1200s：**850 req／0 err／0 probe mismatch／208.8 tok/s** | MTP acceptance 68.2 %（C8 全掃） |
| `mimo26flash` | 245K **722.5** | 245K **exact ✓** | C=4×300s：**127 req／0 err／0 probe mismatch／58.6 tok/s** | 0 truncated |
| `dsv41flash` | 20K **3368.1** | 195K／943K **CORRECT**（`tools/needle.py`） | C=4×300s：**110 req／0 err／0 probe mismatch／119.5 tok/s** | r2；r1 1 筆 probe 被 512-token 預算截斷 |

- **長 context（dsv41flash，streaming 扣 TTFT，實測 prompt 40,006／159,889 tok）**：

| 版本 | 40K decode（tok/s） | 160K decode（tok/s） | 40K TTFT | 160K TTFT |
|---|---:|---:|---:|---:|
| `dsv41flash` v1.6.1（40K 3 reps／160K 6 reps 中位） | **106.3** | **78.4** | 13.10 s | ~59.0 s |

  160K 單流變異仍大（59.9–112.1 tok/s），列為待 A/B 觀察；v1.4.6 基線與完整比較見
  [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) §14.8–§14.11。

#### 啟動時間（最近一次冷啟 → READY）

| lane | 最近一次 | 備註 |
|---|---:|---|
| `27b` cluster／single node0 | 4m40s／5m16s | 2026-12-24 |
| `35b` cluster／single node0 | 4m20s／3m05s | 2026-12-19 |
| `qwen38fn-nvfp4`／`qwen38fn-ablit` | 1m35s／1m35s | 2026-12-24 短測 |
| `mimo26flash` | 14m56s | 2026-12-24 重跑 |
| `dsv41flash` | 8m15s（暖還原 2m35s） | v1.6.1 2026-12-24 |

## 3. 使用方式

### 3.1 `gb10`（叢集）

```bash
gb10 list                    # 6 條服務 lane
gb10 use 27b                 # 或 qwen38fn-nvfp4 / qwen38fn-ablit / mimo26flash / dsv41flash / 35b
gb10 stop                    # cluster-down（兩節點）
gb10 restart [lane]          # 停一次再起（預設 state/last-cluster-profile）
gb10 status                  # 兩節點、RDMA、KV、health
gb10 inspect <lane> / logs   # profile 報告（sanitized dry-run）／follow log
gb10 smoke / load / doctor
gb10 verify-models [--full] [profile]
```

- Kit lane 的 launcher 可能在 `/health` 前就以 0 結束；存活判定是 `state/kit.<lane>.rc`＋`/health`，
  不要看 launcher 進程是否還在。`gb10 restart` 只 teardown 一次（`--skip-down` 進 boot），避免兩次拆除互撞。
- 實測 / 操作注意（kit image tag、相對 symlink、同路徑 mirror、`MEM_CHECK=0 PULL=0 HF_HUB_OFFLINE=1`
  等）見 [`AGENTS.md`](AGENTS.md) 與各 lane 部署文件，不再在首頁重複。

### 3.2 `gb10-single`（單節點）

```bash
gb10-single list [node0|node1]
gb10-single use   {node0|node1} <runtime>   # exclusive switch（會先拆 TP2）
gb10-single start {node0|node1} <runtime>
gb10-single stop  {node0|node1} [runtime]
gb10-single restart {node0|node1} [runtime]
gb10-single status [node0|node1]
gb10-single logs {node0|node1} <runtime>
gb10-single doctor
```

- Exlusive 的 `use` 會停掉同節點其他 exclusive runtime（跨 group；Node1 起 `comfyui-jdaln` 會停 Node1 的 `27b`）。
- `qwen38fn-*`／`mimo26flash`／`dsv41flash` 都是 **cluster-only**；Node0／Node1 single 只跑 `27b`／`35b`
  與 Node1 的 `comfyui-jdaln`。

## 4. 架構與維運守則

- **三層分工**：image／kernel patch ≠ profile／模型設定 ≠ TP2 orchestration／networking。
  Profile 是唯一權威；不要在 `cluster-*` 腳本硬寫 per-model 分支。通用欄位：`COMPILATION_JSON`、
  `CAP_ADD`、`ULIMITS`、`SECURITY_OPT`、`CMD_WRAPPER`、`SYNC_DIRS`、`EXTRA_MOUNTS`、
  `EXTRA_MODEL_DIRS`、`AUTOTUNE_CACHE_REL`、`SERVED_MODEL`。
- **`LAUNCH_STYLE`**：`compose`（預設：`27b`、`35b`、`mimo26flash`）由 `cluster-up` render compose、
  跑 image-manifest gate、清 autotune cache；`kit`（`qwen38fn-nvfp4`、`qwen38fn-ablit`、`dsv41flash`）
  由 profile 指向自帶 launcher，**沒有也不應加 compose**（rank1 需要 rank0 的 rendezvous 與相同 argv）。
- **每次 TP2 開機前清 FlashInfer autotune cache**：`file_key` 內含 rank，leader 存檔再 broadcast 會讓
  follower 永遠 miss → 兩 rank tactic 數不同 → `dist.all_reduce` 死鎖。`cluster-up` 已自動執行
  （`AUTOTUNE_CACHE_POLICY=clear|off`）；single LLM 必須用自己的 cache root。
- **Cache 每 lane 獨立、log 統一**：`~/.cache/vllm-<profile>[-cluster|-single]`；log 在
  `~/docker-stacks/logs/<profile>/`。`state/` 是執行期便利層（gitignored；空目錄正常）。
- **單節點 compose 是部署合約**：兩個節點的 `docker-compose-27b-single.yml`／`35b-single.yml` 必須
  byte-identical（27b `2ad1925a…`、35b `b3260ee4…`），且都讀 `${AEON_IMAGE}`；改完先比 hash。
- **Secrets 不進 repo**：`config/{cluster,standalone}.env`、各 stack `.env`、HF token／key 全部 gitignored；
  `*.example` 才是模板。腳本 LF、`#!/usr/bin/env bash`、`set -Eeuo pipefail`；Windows PowerShell 用 **pwsh7**（不用 5.1）。
- **刪除／清理**：root 擁有的節點目錄不能直接用 `rm -rf`（`eye` 無父目錄寫入權會假成功）；先查 image／
  container／watchdog 殘留，並記錄實際 rc。`gb10 status` 的 vLLM v1214 RDMA/KV 欄位目前仍空白（log 格式差異），
  GB10 的 `nvidia-smi` 不可信，一律看引擎 metrics。
- **版本Release**：annotated tag 只建立 tag；每個正式版必須分別在 **Forgejo（`origin`）與 GitHub（`github`）**
  建立 Release（`name`＝tag、`body`＝annotated tag message 逐字、`draft=false`、`prerelease=false`、
  `target_commitish=main`）。詳細操作與踩過的坑見 [`AGENTS.md`](AGENTS.md) 的 release 條文。

## 5. 佈局

```text
bin/                  gb10（叢集）、gb10-single（單節點）
scripts/              cluster-{up,down,status,smoke,load}、cluster-common.sh、cluster-compose-verify、
                      gb10-{boot-cluster,single-boot}、bench-*、mtp-repack-qwen38fn.py、check-space-rules.sh 等
cluster-profiles.d/   TP2 profile registry（唯一權威：6 條服務 lane）
runtimes.d/           單節點 runtime（27b、35b、comfyui-jdaln）
patches/              vendored runtime patch（mimo26flash；其餘已封存）
state/                執行期標記（gitignored；空目錄正常）
docs/                 部署紀錄、量測總表、ADR、上游查核、evidence/、_archive/（舊版 README 等）
_overdue_recipe/      退役配方封存（conf＋compose＋patch＋recipe_README；不含 image／權重）
```

- 節點側 `~/docker-stacks/<stack>/`（以 image 來源命名）：`aeon-vllm-ultimate`、`mia-TensorFold-qwen38fn-nvfp4`、
  `mia-TensorFold-qwen38fn-ablit`、`tonyd2wild-vllm-mimo26flash`、`mia-TensorFold-dsv41flash`、`comfyui-dgx-spark`；
  compose 與 patch staging 都在各自 stack 目錄內。
- 共用 `~/docker-stacks/models/`（含 `hub/` 供 TensorFold 相對 symlink 橋接）、`~/docker-stacks/config/`、
  `~/docker-stacks/logs/<profile>/`；`~/Downloads/output/` 是 ComfyUI 輸出（不在鏡像內）。
- 退役的 `deepseek*`、DeepSeek-V4.1-Flash-1017、舊 `comfyui`／`minimaxh3` 已自兩節點刪除，封存於
  [`_overdue_recipe/`](_overdue_recipe/README.md)；歷史備份與更早 README 見 `docs/_archive/`。
- 節點側工作區規則（`~/Downloads/gb10-workspace/`）見 [`docs/space-rules.md`](docs/space-rules.md)。

## 6. 文件索引

| 主題 | 文件 |
|---|---|
| 完整量測、A/B、噪聲底與原始證據索引 | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) |
| 27b／35b：0.35.0／AEON4 Qwen4-35B-A3B（1M×8）、sampling 更新與全套重跑 | [`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`](docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md) |
| 27b／35b：0.33 升級、drafter 升級與決策歷史 | [`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`](docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md) |
| qwen38fn-nvfp4／qwen38fn-ablit：TensorFold 部署、MTP repack、官方 sampling 查核（§10） | [`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`](docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md) |
| mimo26flash：部署、模型 preprocessor＋official sampling 查核與全套重跑（§12） | [`docs/MIMO26FLASH_TP2_2026-10-03.md`](docs/MIMO26FLASH_TP2_2026-10-03.md) |
| dsv41flash（1214）：EXL3／ABLIT／Engram、v1.4.2→v1.5.2→v1.6.1 與 patch 0136 升級與量測 | [`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`](docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md) |
| ComfyUI：部署與遠端使用指南、33 個 asset profile（生圖＋影片 preset＋SCAIL-2 NVFP4/INT8／`comfyui-video.py` headless CLI） | [`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`](docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md)、[`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`](docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md) |
| ComfyUI jdaln v1.3.0 生圖／生影片工作流 HTML 清單（83 條） | [`docs/COMFYUI_JDALN_WORKFLOWS_V130_2026-12-30.html`](docs/COMFYUI_JDALN_WORKFLOWS_V130_2026-12-30.html) |
| Client vision 宣告（dsh／OpenCode／hermes） | [`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`](docs/CLIENT_VISION_CAPABILITY_2026-11-26.md) |
| 27B prefix caching 決策（永久 OFF） | [`docs/ADR_2026-09-01_prefix_caching_dflash2.md`](docs/ADR_2026-09-01_prefix_caching_dflash2.md) |
| 逐次 session／營運交接與歷史決策 | [`handoff.md`](handoff.md) |
| 維護規則、recovery／release 注意事項 | [`AGENTS.md`](AGENTS.md) |
| 節點工作區規則 | [`docs/space-rules.md`](docs/space-rules.md) |
| 舊版 README 封存 | [`docs/_archive/README_ARCHIVE_2026-12-24.md`](docs/_archive/README_ARCHIVE_2026-12-24.md)（本次之前）、[`docs/_archive/README_ARCHIVE_2026-12-09.md`](docs/_archive/README_ARCHIVE_2026-12-09.md)、[`docs/_archive/README_ARCHIVE_2026-10-22.md`](docs/_archive/README_ARCHIVE_2026-10-22.md) |
| 退役配方封存 | [`_overdue_recipe/README.md`](_overdue_recipe/README.md) |

## 7. 更新記錄

| 版本 | 日期 | 重點 |
|---|---|---|
| **v2.8.0（正式）** | 2026-12-24 | 自 v2.7.0 後累積：`27b`／`35b` 升 **aeon-vllm-ultimate 0.35.0**（35b 換 AEON4 Qwen4-35B-A3B LIBERATED NVFP4，1M×8、GMU 0.80、prefix cache ON；27b 模型／契約不變）；跟進 35b（12-19）與 27b（12-24）官方 sampling 並補跑全套 C1–C8／prefill／needle／soak；新增 `scripts/bench-needle.py`；新 1214 lane `dsv41flash`（Mia TF v1.4.2→v1.4.6→v1.5.2→**v1.6.1**，patches 0001–0135，舊 1017 兩條 lane 退役）並完成各次驗證、舊 image／build cache 清除；`mimo26flash` 跟進模型 preprocessor＋官方 sampling（rev `a4e75e0c`）與全套重跑；`qwen38fn-*` 上游／官方 sampling 查核（無變更）；**README 重寫並封存舊版到 `docs/_archive/README_ARCHIVE_2026-12-24.md`**。細節見 `handoff.md`、`docs/BENCHMARKS.md` 與各 lane 部署文件。 |
| v2.7.0 | 2026-12-09 | 新增 `qwen38fn-ablit` 去審查 sibling lane（dealignai checkpoint＋本地 MTP repack），同引擎同 image；`cluster-status` 顯示 kit lane 模型／sampling／drafts；索引 `total_size` 容忍修正。見封存 `README_ARCHIVE_2026-12-09.md`／`handoff.md`。 |
| v2.6.0 | 2026-12-09 | 1017 兩條 lane 換配方：Mia TensorFold Zig＋EAQ v1 2.9bpw＋ABLIT，取代退役的 vLLM／Python TF 舊 1017 配方；見封存 `README_ARCHIVE_2026-12-09.md`／`docs/BENCHMARKS.md`。 |
| v1.0.0–v2.5.0 | 2026-08～11 | 0.27→0.35 世代、27B/35B/DeepSeek/MiMo/ComfyUI 歷史與退役紀錄：見 `docs/_archive/`（含 [`README_ARCHIVE_2026-10-22.md`](docs/_archive/README_ARCHIVE_2026-10-22.md)）、`handoff.md`、`docs/BENCHMARKS.md`。 |
