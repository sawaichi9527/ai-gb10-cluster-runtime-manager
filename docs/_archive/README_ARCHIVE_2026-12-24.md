<!--
  封存：本檔是 2026-12-24（v2.7.0 → v2.8.0）README 重寫前的完整備份。
  來源：commit 576054a（main），878 行，除本標頭外未改一字。
  用途：保留 v2.7.0 時代的現況描述與完整 History；現行說明請看 repo 根
        README.md，詳細量測歷史請看 docs/BENCHMARKS.md、交接見 handoff.md。
-->
# ai-gb10-cluster-runtime-manager

DGX Spark **GB10 runtime manager** — 用一份 repo 管理 **2-node TP2 叢集**與**單節點 runtime**。
模型與啟動參數全部資料驅動（`cluster-profiles.d/*.conf`），CLI 只是便利層，**compose／kit 才是部署合約**。

```text
Node0  spark-25d5  192.168.23.215 / 10.0.101.101   rank0 · API :1234 · 單側控制面
Node1  spark-8095  192.168.23.216 / 10.0.101.102   rank1 · headless worker
```

**五個要點**

- 兩個 CLI：`bin/gb10`（叢集）、`bin/gb10-single`（單節點）。
- TP2 有 **6 條服務 lane**；全部互斥，同一時間只有一條在線。
- 對外一律 `http://192.168.23.215:1234/v1`、model id **`aeon`**、共用同一把 `VLLM_API_KEY`。
- 三條 lane 用 `LAUNCH_STYLE=kit`（自帶啟動器，**刻意沒有 compose**）。
- 本文只留**每個模型最新一次**量測；完整歷史在 [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)。

## 1. 30 秒上手

| 想做的事 | 指令 |
|---|---|
| 看有哪些 lane | `gb10 list` |
| 切／啟動一條 TP2 lane | `gb10 use <lane>`（等到 `/health` 200 才回報 READY；1214 **~5–8 分**，其餘 2–14 分） |
| 看現在誰在線／打一發 smoke | `gb10 status` · `gb10 smoke` |
| 停掉／重啟上次的 lane | `gb10 stop` · `gb10 restart [lane]`（無參數＝`state/last-cluster-profile`） |

**現役一律以 `gb10 status` 為準**。本文最後一次校正：**2026-12-24**（`dsv41flash` 升級 Mia kit 官方 **v1.6.1**：`1035d447`、patches 0001–0135（新增 0119–0135 含 session crash／tool grammar／tool_choice none strip DSML／prepared cache／bit-exact C=1 decode turbo／graph capture resilience／wide-capture isolation／`VISION_ON_WORKER=auto` 等），新 multi-stage Dockerfile 重建 image `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`（25.1G／node1 51.5G，−1.8G）、`local.sh` 不變、舊 v1.5.2 image 已於同日從兩節點刪除（只留 v1.6.1）；gate 重跑通過（`concurrent == solo` 仍 4/8，上游 #160；`toolcheck`／`anthropiccheck` 7/7／`vision_order` 22/22 PASS）、C1–C4 4 次中位 **68.35/114.9/137.5/156.15**、20K prefill **3368.1**、soak 重跑 **110 req／0 err／0 probe mismatch／119.5 tok/s**、needle 195K/943K CORRECT；長 context 40K **106.3**（+8.6% vs v1.4.6）、160K 6 reps 中位 **78.4**（−17.1%、變異大待觀察）；另 27b 跟進上游 2026-12-17 model `generation_config` 更新（HF `2800b09d1f7a`：`repetition_penalty` 1.05→1.0，>1 可能破 tool-call XML）：`cluster-profiles.d/27b.conf` `EXTRA_ARGS` 與兩節點 27b single compose（sha256 `2ad1925a…`、備份 `.bak-20261224-sampling`）加 `--override-generation-config` 六鍵（temperature 0.6／top_p 0.95／top_k 20／min_p 0.0／presence_penalty 0.0／repetition_penalty 1.0）；27b TP2（3m50s）與 single node0／node1（5m36s／4m55s）args／log／smoke／tool 驗證 PASS，合約不變；補作全套 re-run：C1–C8 cluster Σ **1012.2**（舊取樣 907.5 **+11.5%**）／single Σ **705.1**（645.7 **+9.2%**）、245K prefill **695.9／389.3**、needle 兩者 exact、soak cluster **63.1**（r2，61 req／0 err／0 probe mismatch）／single **45.5** tok/s（44 req／0／0；run1 1 probe 被 thinking 512-token 截斷）；測試後 `dsv41flash` 已還原在線 health 200。2026-12-20：`dsv41flash` v1.5.2 記憶體回收預設生效（load 後 available 7.3／9.1 GiB）、C1–C4 66.4/113.9/135.5/156.6、soak 118.4 tok/s、長 context 80.7/82.5 待 A/B；2026-12-19：`35b` cluster＋single 跟進官方 **2026-12-17 Sampling 更新**：`--override-generation-config` 改為 `temperature 0.6 / top_p 0.95 / top_k 20 / min_p 0.0 / presence_penalty 0.5 / repetition_penalty 1.0`；三路 reboot／smoke／tool／compose-verify PASS，並已用新 sampling 預設**完成 C1–C8、245K/1M prefill、needle、soak 全套重跑**；測試期間暫停的 `dsv41flash` 已還原在線、`:1234` health 200。其餘同 **2026-12-17（晚）**：`27b`／`35b` 升級至 **aeon-vllm-ultimate 0.35.0**：35b 換 AEON4 Qwen4-35B-A3B LIBERATED NVFP4、契約 1M × 8、prefix caching ON；27b 模型/參數不變、prefix caching OFF；四種 lane 皆實 boot／smoke／tool／vision 驗證通過；**舊 0.33 images 與舊 35b 權重已移除**；同日較早完成 `dsv41flash` 1214 上線、官方 v1.4.2 升級、退役 0731 三條與 1017 兩條 lane；2026-12-24（晚）查核 `qwen38fn-nvfp4`／`qwen38fn-ablit`：kit main 仍 `dc05c912`、模型 `fc694b54`／`be794b99` 皆最新、本地 image `3dfe459421d5` 比 registry 新；官方 Qwen 取樣 thinking `T1.0/top_p0.95/top_k20/min_p0/presence0/rep1.0`、instruct `T0.7/top_p0.80/top_k20/min_p0/presence1.5/rep1.0`，引擎 checkpoint 預設已合 thinking、instruct 逐 request；兩 lane 短測官方六鍵／tool 200，無設定變更，`dsv41flash` 已還原在線，詳 handoff）。
要看此刻誰在線就 `gb10 status`，不要相信本文的任何「現役」字樣。「現役」只表示**此刻在線**：
`qwen38fn-nvfp4`（原名 `qwen38flash-tensorfold`）是 Qwen3.8 的唯一 TF lane（vLLM 版已於 2026-12-09 退役）。

## 2. 目前狀態

### 2.1 節點、endpoint 與互斥

| runtime | endpoint | 說明 |
|---|---|---|
| TP2 叢集（rank0） | `http://192.168.23.215:1234/v1` | 本 repo，`API_PORT=1234` |
| Node0 單節點 LLM | `http://192.168.23.215:1234/v1` | `gb10-single use node0 27b\|35b` |
| Node1 單節點 LLM | `http://192.168.23.216:1234/v1` | `gb10-single use node1 27b\|35b` |
| ComfyUI（Node1） | `http://192.168.23.216:8188` | `gb10-single use node1 comfyui-jdaln` |

- 所有 LLM runtime 共用 **port 1234 + 同一把 key**（`cluster.env` 與兩節點 `standalone.env` 必須一致）。
- TP2 與單節點 LLM **互斥**：`gb10 use` 會釋放兩節點 singles；`gb10-single use/start` 會先拆 TP2。
  `use` 一個 exclusive runtime 時，會停掉**同節點所有其他 exclusive runtime（跨 group）**——
  例：node1 起 `comfyui-jdaln` 會停掉 node1 的 `27b`。
- Node0 是單側控制面：所有 `gb10`／`cluster-*` 都在 Node0 執行，經
  `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`（CX7）操作 Node1。**Node1 不存放 repo**。

### 2.2 TP2 lane 總表（6 條服務）

| lane | 引擎／image | 權重 | 契約 | 最新實測 |
|---|---|---|---|---|
| `27b` | vLLM · `aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`（2026-12-17 升版；2026-12-24 官方 sampling 跟進） | 27B NVFP4-mixed ＋ AEON DFlash2 n=7 | 262144 · 8 · prefix cache OFF | 0.35 新 sampling decode Σ **1012.2**（cluster，舊取樣 907.5 **+11.5%**／舊 0.33 881.5 +14.8%）／**705.1**（single，舊取樣 645.7 **+9.2%**／舊 0.33 583.4 +20.9%）· C1–C8 詳 **§5.1** |
| `35b` | vLLM · 同上 0.35.0 image（2026-12-17 改 AEON4 Qwen4-35B-A3B；2026-12-19 官方 sampling） | AEON4 **Qwen4-35B-A3B LIBERATED NVFP4** ＋ incoai Qwen4 DFlash2 n=6 | 1048576 · 8 · GMU 0.80 · prefix cache ON | 0.35 decode Σ **2216.0**（cluster，舊 0.33 **2558.0**，−13.4%）／**1762.6**（single，舊 0.33 **1694.0**，+4.0%）· C1–C8 詳 **§5.1** |
| `qwen38fn-nvfp4` | TensorFold · `tensorfold-qwen38fn:zig-db28187`（自建；2026-12-24 查核無更新） | Qwen3.8 Flash-Next 125B NVFP4 **stock**（MTP drafts） | 262144 · 8 · KV fp8 | C1 **55.5** → C8 **284.4** · 261K prefill 2989 · **1 min 53 s** · 詳 **§5.6** |
| `qwen38fn-ablit` | TensorFold · `tensorfold-qwen38fn:zig-db28187`（自建，共用；2026-12-24 查核無更新） | 同架構的 **abliterated** 版（dealignai，MTP 本地重打包） | 262144 · 8 · KV fp8 | C1 **67.4** → C8 **380.5** · 261K prefill 3104 · MTP acceptance **68.2 %** · 詳 **§5.6b** |
| `mimo26flash` | vLLM · `tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2`（2026-12-24 模型 preprocessor／官方 sampling 跟進，image 未變） | `mimo-v2.6-flash-mopd`（MXFP4 QAT，rev `a4e75e0c`）＋ DFlash2 n=7 | 262144 · 8 · KV fp8 | C1 **28.5** → C8 **67.3**（新 sampling Σ **397.2**；舊 408.2 −2.7%）· 245K prefill **722.5** · needle 245K exact · soak 127 req／0 err（58.6 tok/s）· 詳 **§5.7** |
| `dsv41flash` | Mia TF Zig v1.6.1 · `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`（自建） | 1214 **EXL3 v3** 2.9bpw ＋ Engram 47/48 ＋ **drowzeys ABLIT**（graft） | 1048576 · 4 · vision | C1 **68.35** → C4 **156.15**（4 次中位；C2 114.9／C3 137.5）· 20K prefill **3368** · soak 110 req／0 err（119.5 tok/s）· 長 context 40K/160K **106.3/78.4**（160K 6 reps 變異大；40K +8.6% vs v1.4.6）· needle 195K/943K ✓ · 詳 **§5.8b** |

> **已退役（2026-12-17）**：
> - **DeepSeek-V4.1-Flash-1017** 版本（舊 `dsv41flash` 1M × 4／`dsv41flash-256k8` 256K × 8，**已退役**；現役 `dsv41flash` 是下方 1214）：Mia TF Zig + EAQ v1 2.9bpw + ABLIT，封存 `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`，節點 image／checkpoint／Engram／cache 已刪除。
> - `deepseek`／`deepseek-vision`／`deepseek-nvfp4`（含 A/B 的 `deepseek-nvfp4-tune`）三條 0731 vLLM lane（封存 `_overdue_recipe/`，節點 image／checkpoint／cache 已刪除）。
> `deployed` 只意味「已部署並實測過」，不代表同時在跑；數字口徑與歷史見 [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)，跨取樣模式／跨 prefix-caching 狀態**不可直接互比**。

### 2.3 同家族對照（同一引擎、兩份權重；非主/備）

#### DeepSeek-V4-Flash 0731（已退役 2026-12-17）

三條 vLLM lane `deepseek`／`deepseek-vision`／`deepseek-nvfp4`（含 A/B `deepseek-nvfp4-tune`）已於
2026-12-17 退役，設定／compose／patch 封存於 `_overdue_recipe/{deepseek,deepseek-vision,deepseek-nvfp4}_eugr-spark-vllm-b12x-nightly-20261102_20261217/`
（見 `_overdue_recipe/README.md`），兩節點 image／checkpoint／cache 已刪除。原量測留在
`docs/BENCHMARKS.md` §12 與各 archive `recipe_README.md`。

#### DeepSeek-V4.1-Flash-1017（已退役 2026-12-17）

**DeepSeek-V4.1-Flash-1017** 版本的兩條 Mia TensorFold Zig lane `dsv41flash`（1M × 4；此為 1017 的舊名）
與 `dsv41flash-256k8`（256K × 8）已於 2026-12-17 退役（僅保留最新的 1214 lane；1214 lane 於同日
由 `dsv41flash-1214` 改名為 `dsv41flash`，現役 `dsv41flash` 指的是 1214）。
設定、kit `local.sh` 快照與歷史量測封存於
`_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`
（見 `_overdue_recipe/README.md`）；兩節點上的 image、**DeepSeek-V4.1-Flash-1017** EAQ v1 body、
Engram、kit、NFS export 與 cache 已刪除。原量測留在 `docs/BENCHMARKS.md` §13 與 archive `recipe_README.md`。

#### DeepSeek-V4.1-Flash 1214（`dsv41flash`，2026-12-17）

- 基底：`Mia-AiLab/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw` @ `deadcf390b305…`（41 shards、199 GiB；
  `cal_v3.1`，KL 0.01014／Top-1 97.13%）。Engram 用 `deepseek-ai/DeepSeek-V4.1-Flash-1214` @
  `1589ebaa` 的 shards 47/48（與 1017 不同，不可共用）。
- Ablit：沿用 1017 的 drowzeys Keys 路線 —— `drowzeys/keys-DeepSeekv4.1-1214-unleashed-diablo`
  @ `1a12e48d`（`wo_b_l10_35_1214.safetensors`）由 `zerozik/…-EXL3-mul1-wo_b-drowzeys-ablit`
  @ `0a33e2e9` 轉成 EXL3 5.0bpw mul1 overlay，再以 `graft_exl3_wo_b.py` 套到 Mia v3：
  **104 tensors／layers 10–35（26 層）**，只重寫 26 個 shard、其餘 hardlink；stock 保留。
- 引擎：Mia v1214 recipe `MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` @ `1035d447`
  （tag **v1.6.1**，2026-12-23 由 v1.5.2 `f8a36308` 升級；patches 0001–0135、TensorFold
  `83b5b7f1`；模型／Engram／drowzeys／zerozik 權重皆不變）；kit
  `~/docker-stacks/mia-TensorFold-dsv41flash/`；自建 image
  `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`（新 multi-stage Dockerfile；舊 v1.5.2
  `…-d8a2bd6625aa` 已於 2026-12-24 從兩節點刪除，只留 v1.6.1 image）。
- 契約：1,048,576 × 4（`POOL_TOKENS=1572864`）、`MAX_TOKENS=262144`、vision sidecar
  （`dsv41-1214-vision`，最多 50 圖）、sessions on、`aeon`、`:1234`、`API_KEY=1`（共用 `tf-api-key`）。
- 實測 v1.6.1（2026-12-24，同 v1.4.2 設定：`BENCH_IGNORE_EOS=1`、200 tok、temp 0、seed 0、
  thinking off，4 次中位）：C1 **68.35**／C2 **114.9**／C3 **137.5**／C4 **156.15** tok/s
  （對 v1.5.2 66.4/113.9/135.5/156.6 為 +2.9/+0.9/+1.5/−0.3 %；對 v1.4.6 為 +0.8/+2.3/−0.6/+5.2 %）；
  cold prefill 20K **3368.1** tok/s（5.952s，v1.5.2 −0.5%／v1.4.6 +1.9%）；soak C=4×300s
  **110 req／0 err／0 probe mismatch／119.5 tok/s**（重跑；run1 1 個 probe 被 thinking 512-token
  預算截斷）、p50 12.255s／p95 18.786s；`prompt_reuse.py 20000` OK（99%）、`vision_order.py`
  22/22、`toolcheck` OK、`anthropiccheck` 7/7 all ok、`gb10 smoke` DONE、`tools/smoke.py` 全 PASS、
  `validate.py` 除 `concurrent == solo` FAIL 4/8（#160）外全 PASS（video SKIP）；長 context 同
  harness 40K **106.3** tok/s（+8.6% vs v1.4.6）、160K 首次 78.7／重跑 78.0 → 6 reps 中位
  **78.4**（−17.1% vs v1.4.6，變異 59.9–112.1 待觀察）；官方 `tools/needle.py` **194,871／
  942,597 tok 皆 CORRECT**。
- 實測 v1.5.2 基線（2026-12-20，同 v1.4.2 設定：`BENCH_IGNORE_EOS=1`、200 tok、temp 0、seed 0、
  thinking off，4 次中位）：C1 **66.4**／C2 **113.9**／C3 **135.5**／C4 **156.6** tok/s
  （對 v1.4.6 67.8/112.3/138.3/148.4 為 −2.1/+1.4/−2.0/+5.5 %）；cold prefill 20K
  **3386.4** tok/s（5.920s，+2.5%）；soak C=4×300s **109 req／0 err／0 probe mismatch／
  118.4 tok/s**（+6.0%）、p50 12.383s／p95 18.899s；`prompt_reuse.py 20000` OK（99–100%）；
  `vision_order.py` 22/22 PASS；`toolcheck` OK、`anthropiccheck` 7/7 all ok；`gb10 smoke`
  DONE、`tools/smoke.py` 全 PASS；`validate.py` 除 `concurrent == solo` FAIL 4/8（#160，
  仍存在）外全 PASS（video SKIP）；長 context 同 harness（6 reps）40K/160K **80.7／82.5**
  tok/s、TTFT ~13.1／59.05s（低於 v1.4.6 97.9／94.6、變異大，待 A/B）；官方 `tools/needle.py`
  **194,871／942,597 tok 皆 CORRECT**。
- 實測 v1.4.6 基線（2026-12-19，同 v1.4.2 設定：`BENCH_IGNORE_EOS=1`、200 tok、temp 0、seed 0、
  thinking off，4 次中位）：C1 **67.8**／C2 **112.3**／C3 **138.3**／C4 **148.4** tok/s
  （對 v1.4.2 66.6/111.5/136.8/149.6 為 +1.8/+0.7/+1.1/−0.8 %，持平）；cold prefill 20K
  **3303.8** tok/s（6.068s）；`prompt_reuse.py 20000` OK（99–100%）；soak C=4×300s **101 req／
  0 err／0 probe mismatch**、111.7 tok/s、p50 12.835s／p95 19.092s（v1.4.2：96 req／110.0）；
  `vision_order.py` 22/22 PASS；`gb10 smoke` DONE、`tools/smoke.py` 全 PASS；`validate.py`
  text/thinking/tool/tool-result/image/long PASS、video SKIP、`concurrent == solo` FAIL 4/8（#160）；
  長 context 同 harness 40K/160K decode **97.9／94.6** tok/s（TTFT 12.920／58.970s）、官方
  `tools/needle.py` **194,871／942,597 tok 皆 CORRECT**。
- 實測 v1.4.2（2026-12-17，`BENCH_IGNORE_EOS=1`、200 tok、temp 0、seed 0、thinking off，4 次中位）：
  C1 **66.6**／C2 **111.5**／C3 **136.8**／C4 **149.6** tok/s（各次 C1 58.7/66.8/66.5/66.6；C2 118.5/111.4/111.3/111.5；
  C3 134.0/139.4/134.5/139.0；C4 166.6/145.4/145.0/153.7）；與 v1.4（65.7／109.0／138.0／149.0）在雜訊內持平。
  v1.4.2 重測：cold prefill 20K **3411.9** tok/s（5.875s；v1.4 為 2416.1）；prompt reuse OK
  （17,328 cached = 99 %）；soak C=4×300s：**96 請求、0 error、0 probe mismatch**、110.0 tok/s、
  p50 12.65s／p95 21.827s；ablit 開鎖教學照做、benign 17×23=391 正確（v1.4）。**同 harness 1017
  `dsv41flash` A/B**（同日重測 70.5／121.2／145.2／157.9）：短 context 1214 慢約 **5–8 %**
  （C1 −5.6 %／C2 −8.0 %／C3 −5.8 %／C4 −5.3 %）；但**長 context 同 harness**（實際 prompt
  40K／160K、streaming 扣 TTFT、3 次中位）1214 decode **98.5／88.0** vs 1017 **87.7／74.1** tok/s
  （**+12.3 %／+18.8 %**），TTFT 也快 16–23 % → 與上游 issue **#186** 的「128K 慢 12–14 %」方向相反
  （詳 **§5.8b**、`docs/BENCHMARKS.md` §14.8）。
- 已知上游 bug（**不是本機設定**）：upstream issue **#160**（1214 greedy 不精確：DSpark
  drafts 會改變輸出；`concurrent != solo`，`tools/validate.py` 的 `concurrent == solo`
  在預設 drafts on / off 下皆非 8/8；我們在 `EXPERT_TOPP=` 下重測亦同）——上游列為 open bug。
- **DeepSeek-V4.1-Flash-1017 兩條已退役（2026-12-17）**：`dsv41flash`／`dsv41flash-256k8` 設定封存
  `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`，
  兩節點 image／body checkpoint／Engram／kit／cache 已刪除；本 lane 為 DeepSeek-V4.1 系列唯一現役。

#### Qwen3.8 Flash-Next 125B NVFP4（同一引擎、兩份權重）

**vLLM 版 `qwen38flash` 已於 2026-12-09 退役**，設定與 patches 封存在
`_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/`；之下兩條都是現行 TF lane，
engine 同一顆、契約同一份，差別只有 checkpoint（與它的 MTP 來源）。

| | `qwen38fn-nvfp4`（stock） | `qwen38fn-ablit`（去審查） |
|---|---|---|
| checkpoint | `nvidia/Qwen3.8-Flash-Next-NVFP4` @ `fc694b54`（124 GiB / 25 檔，兩節點各一份，**不可刪**） | `dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` @ `be794b99`（126 GiB / 206 shards ＋本地 MTP 重打包） |
| 去審查 | **否**（官方 NVFP4 量化） | **是**（社群 abliteration；開鎖／紅隊類請求照做，實測無拒絕） |
| 引擎／image | TensorFold Zig · `tensorfold-qwen38fn:zig-db28187`（kit 釘 `dc05c912`，patches 0010–0012） | **同一顆**（不重建、不重拉） |
| kit 目錄 | `~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4` | `~/docker-stacks/mia-TensorFold-qwen38fn-ablit` |
| 契約 | 262144 · 8 併發 · KV fp8 · vision · thinking on · `aeon` · `:1234` | 同 |
| MTP 來源 | NVIDIA pack 內建 FP8（`model-fp8-mtp-ple`） | 本地重打包 FP8（`scripts/mtp-repack-qwen38fn.py`；acceptance 68.2 %／47.6 %） |
| decode C1…C8（固定 400） | 55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4 | **67.4 / 108.5 / 158.8 / 204.5 / 257.8 / 290.4 / 329.7 / 380.5**（0 error） |
| cold prefill 32K/131K/261K | 3,465 / 3,240 / 2,989 | **3,576 / 3,352 / 3,104** |
| cold boot → `/health` | **1 min 53 s** | 同級（引擎回報 `loaded in 61.1 s`；未單獨計 boot→`/health`） |
| 對外契約 | **拒絕** `response_format`／`guided_*`／`logprobs`／`n>1`（HTTP 400）；tools／vision／prompt reuse 正常 | 完全相同（同引擎） |
| 何時用 | 基線、可回報上游的行為、與官方數字對照 | 需要不受拒答影響的紅隊／寫作／agent 流程 |

- 兩條**互斥**（同吃 2×GB10、同綁 `:1234`）：`gb10 use qwen38fn-nvfp4` ↔ `gb10 use qwen38fn-ablit`；
  各有自己的 kit 與 `state/prepared`，**切換不重跑 prepare**。
- 壓力基線（`scripts/bench-soak.py`，C=8 × 1200 s、thinking on；stock lane 2026-10-22）：**893 請求、
  0 error、0 probe mismatch**、199.9 tok/s、p50 8.3 s／p95 22.7 s（ablit lane 的 soak 見 §5.6b）。
  `TF_FLASHNEXT_GRAPH_LOG=1` 的 CUDA-graph 統計**只在 node1**（`docker logs qwen38-fn-tf`），`kit.log` 不會有。
- 權重都走 HF cache 橋接：`HF_CACHE=~/docker-stacks/models` ＋ `hub/models--<org>--<name>/snapshots/<rev>`
  的**相對** symlink（絕對 symlink 在容器內會斷）。兩份 checkpoint 各自獨立，**不可互相清理**。

### 2.4 單節點 runtime（`runtimes.d/`）

| conf | id | group | 狀態 |
|---|---|---|---|
| `27b.conf` | 27b | llm（exclusive） | deployed（node0 本機或 node1） |
| `35b.conf` | 35b | llm（exclusive） | deployed |
| `comfyui-jdaln.conf` | comfyui-jdaln | image（exclusive） | deployed（Node1 `:8188`）· 詳 **§5.9** |

`qwen38fn-nvfp4`／`qwen38fn-ablit`／`mimo26flash`／`dsv41flash` 都是 **cluster-only**
（權重或啟動方式放不進單節點）。2026-10-14 退役：`comfyui`（aeon / Flux 2 Dev）與 `minimaxh3`
（vLLM-API `:8000`），stack 與 image 皆已自 Node1 刪除（`handoff.md`）。2026-12-17 再退役三條
0731 vLLM lane `deepseek`／`deepseek-vision`／`deepseek-nvfp4`（含 `deepseek-nvfp4-tune`）。

## 3. 使用方式

### 3.1 `gb10` — 叢集

```bash
gb10 list                       # 6 條服務 lane
gb10 use 27b                    # 預設；TP2 冷啟後等 /health
gb10 use qwen38fn-nvfp4 # 同權重、TensorFold 引擎（decode 快、冷啟 ~2 分）
gb10 use dsv41flash      # 1214（1M × 4，Mia TF v1.6.1 + drowzeys ABLIT）
gb10 stop                       # cluster-down（兩節點）
gb10 restart [lane]             # 無參數 = state/last-cluster-profile
gb10 status                     # 兩節點、RDMA、KV、health
gb10 inspect <lane> / logs      # 解析後 profile 報告（sanitized dry-run）／follow 該 lane 的 log
gb10 smoke / load / doctor
```

- `restart` 只停一次（`cluster-down` → `--skip-down` 進 boot），避免第二次 teardown 與第一次互撞。
- kit lane 的 launcher **會提早以 0 結束**（`/health` 還要再等幾分鐘），所以存活判定看
  `state/kit.<lane>.rc`（exit code）＋ `/health`，**不要**看「launcher 進程還在不在」。

### 3.2 `gb10-single` — 單節點

```bash
gb10-single list [node0|node1]              # 無 node = 兩節點都列
gb10-single use   {node0|node1} <runtime>   # exclusive 切換
gb10-single start {node0|node1} <runtime>
gb10-single stop  {node0|node1} [runtime]
gb10-single restart {node0|node1} [runtime]
gb10-single status [node]                   # 無 node = 兩節點
gb10-single logs {node0|node1} <runtime>
gb10-single doctor
```

Node0 用本機 compose，Node1 走 `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`。
exclusive 的 `use` 會清掉同節點其他 exclusive runtime 並先拆 TP2；「空 `state/` 屬正常」見 §7。

### 3.3 對外服務契約（客戶端必讀）

- **model id 一律 `aeon`**。所有 lane 都服務 `aeon`（`/v1/models` 只有這一筆），
  不需要任何 client 端改名。
- **影像能力不是 `aeon` 的一部份，必須由 client 自己宣告**（2026-11-26）。vLLM 的
  `/v1/models` 沒有 capability 欄位，而 dsh／OpenCode／hermes-agent **都不會查 endpoint**
  （dsh 在送出前就把圖擋掉），所以「切到 vision lane」不會讓 client 自動改用視覺。
  一次性宣告即可（id 固定 `aeon`，切 lane 不用改）：dsh `input: [text, image]`、
  OpenCode `models.aeon.modalities.input`、hermes `model.supports_vision: true`。
  純文字 lane（`27b`/`35b`）收到圖會回
  **400 `aeon is not a multimodal model`**，dsh 不會自動降級。詳見
  `docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`。
- **需要 key**：無 `Authorization: Bearer <key>` → **401**（`/v1/models`、`/v1/chat/completions` 皆同）。
- **thinking 預設開啟**（`qwen38fn-nvfp4`／`qwen38fn-ablit`、`dsv41flash`）：`max_tokens`
  太小會被 reasoning 吃光，回應變 `finish_reason=length` ＋ **空 `content`**。要格式化輸出請給
  ≥1024 tokens，或自行送 `chat_template_kwargs: {"thinking": false}`（實測約省 4 倍延遲）。
  `dsv41flash` 的伺服器預設 `max_tokens` 為 **262144**。
- **TensorFold 引擎（`qwen38fn-nvfp4`／`qwen38fn-ablit`、`dsv41flash`）拒絕**
  `response_format`／`guided_*`／`logprobs`／`n>1`（HTTP 400）；tools、vision、prompt reuse、
  `tool_choice:"required"` 正常。`dsv41flash` context 1M，qwen38fn 系列 256K 為**硬上限**：
  prompt 超過即 400（不會靜默截斷）。

## 4. 架構

### 4.1 拓撲與 repo 位置

- 兩節點以 **CX7**（`10.0.101.101` ↔ `10.0.101.102`）做節點間資料移動與 NCCL/RoCE；
  `192.168.23.x` 才是服務／管理網段。
- **Repo 只在 Node0**：`~/workspace/ai-gb10-cluster-runtime-manager/`（branch `main`），
  位於 home 下、**不在** `~/docker-stacks/` 內。Node1 只需要 image ＋ 模型目錄 ＋ sudo docker。
- `~/bin/gb10`、`~/bin/gb10-single` 是指向 repo `bin/` 的 symlink。

### 4.2 三層分工（不可混合）

```text
image / kernel patches   ≠   cluster profile / model 設定   ≠   TP2 orchestration / networking
```

- **Profile 是唯一權威**：`cluster-profiles.d/*.conf` 由 `scripts/cluster-common.sh` 載入，
  rank0 建構最終 argv，rank1 以 shell-escaped array 接收（不用 eval、不重新序列化）。
- 不要在 `cluster-*` 腳本裡硬寫任何 per-model 分支；網路／SSH／RoCE／port／auth 才是 cluster 層。
- 通用 profile 欄位（未設＝行為不變）：`COMPILATION_JSON`、`CAP_ADD`、`ULIMITS`、
  `SECURITY_OPT`、`CMD_WRAPPER`、`SYNC_DIRS`、`EXTRA_MOUNTS`、`EXTRA_MODEL_DIRS`、
  `AUTOTUNE_CACHE_REL`、`SERVED_MODEL`。

### 4.3 `LAUNCH_STYLE`：compose vs kit

| | `compose`（預設） | `kit` |
|---|---|---|
| 啟動 | `cluster-up` 由 profile 資料 render `docker-compose.yml` 後部署 | profile 自帶兩節點 launcher（`KIT_DIR`／`KIT_START`／`KIT_STOP`／`KIT_*_CONTAINER`） |
| `cluster-up` 做什麼 | render、image-manifest gate、FlashInfer autotune reset、等 `/health` | 只負責執行 launcher、等 `/health`、寫 ready marker（跳過 render／gate／reset） |
| 適用 lane | 27b、35b、mimo26flash | `qwen38fn-nvfp4`、`qwen38fn-ablit`、`dsv41flash` |

**kit lane 刻意沒有 compose**：rank 1 需要 rank 0 的 rendezvous 位址與**完全相同的 argv**，
compose 檔無法表達。`cluster-down` 會等（≤90 s）容器真的消失才放手。

### 4.4 互斥與資源

- TP2 lane **全部互斥**：每條吃滿 2× GB10 且綁 `:1234`，同一時間只有一條在線。
- **Cache 每 lane 獨立**（`~/.cache/vllm-<profile>` 或 `…-<profile>-{cluster,single}`，容器內掛 `/cache/vllm`），
  **log 統一**在 `~/docker-stacks/logs/<profile>/`（boot ＋ compose/container），不放在 stack 內。
- **TP2 每次開機前必清 FlashInfer autotune cache**：`file_key` 內含 rank，leader 存檔再 broadcast 給
  follower，follower 永遠 miss → 兩 rank tactic 數不同 → `dist.all_reduce` 死鎖（rank0 spin-wait、
  rank1 idle、`/health` 永不 ready）。`cluster-up` 會呼叫 `ensure_autotune_cache_reset`；
  `AUTOTUNE_CACHE_POLICY=off` 只能診斷用。單節點 LLM 必須用自己的 cache root（`gb10-single-boot` 會檢查）。

## 5. Lane 目錄

每條只列**關鍵參數、契約與最新一次實測**；完整 A/B、噪聲底與歷史都在
[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md)。

### 5.1 `27b` / `35b` — Qwen 27B / AEON4 Qwen4-35B-A3B NVFP4（vLLM，DFlash2；2026-12-17 統一 0.35.0）

**權重** 27B：`qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` ＋ **`qwen3.8-27b-dflash2-aeon`**
（不變；TP2 fixed n=7、single K9 + per-batch lattice；`draft_sample_method=probabilistic`）；
35B：**`aeon4-35b-a3b-liberated-nvfp4`**（AEON4 Qwen4-35B-A3B LIBERATED NVFP4 @ `143463c…`，含 41 GB n-gram/PLE 表）
＋ **`qwen4-35b-a3b-dflash2`**（incoai Qwen4-35B-A3B-DFlash2 @ `c5a9152…`；n=6 depth schedule、fp8 draft）
**Image** 兩條 lane × 兩種模式統一為 **`…:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`**
（index digest `sha256:b6fefb13…`；舊 0.33 兩顆 dated images 與舊 35b 權重已於 2026-12-17 晚依使用者指示移除，回滾需重新 pull／下載）
**契約** 27b **262144 · 8 · GMU 0.85 · prefix cache OFF**；35b **1048576 · 8 · GMU 0.80 · prefix cache ON**
（模型 `max_position_embeddings=1048576` 原生支援 1M、無 YaRN；官方 measured 為 65536×64，1M×8 屬 operator 擴充）

**2026-12-17 0.35.0 驗證（功能/結構 gate）**

| 項目 | 27b（模型/參數不變） | 35b（NEW AEON4 Qwen4-35B-A3B） |
|---|---|---|
| 冷啟 READY | TP2 **4m46s**、single **5m02s**（node0/node1） | TP2 **5m06s**、single **3m01s/3m04s**（node0/node1） |
| compose／image gate | `cluster-compose-verify 27b` PASS 2/2、gate PASS | `cluster-compose-verify 35b` PASS 2/2、gate PASS |
| smoke／plain | `gb10 smoke` `HELLO-TP2-OK`；single `AEON4 online` | `gb10 smoke` `HELLO-TP2-OK`；single `AEON4 online` |
| tool／vision／thinking | tool call ✓、vision 200 `White`、thinking on ✓（reasoning 11 tok） | tool call ✓、vision 200 `White`、thinking on ✓（reasoning 12 tok） |
| DFlash2 acceptance | TP2 mean **5.00**／Avg Draft **57.1 %**（single 樣本 6.83／64.8 %） | TP2 mean **5.18**／Avg Draft **69.7 %**（single 5.40／73.3 %） |
| KV cache（tokens） | TP2 **4,503,112**（17.18× 262K）、single 1.67M（6.37×） | TP2 **6,762,159**（**6.45×** 1M）、single 3.06M（2.92×） |
| MemAvailable | TP2 10–11 GiB、single 15/18 GiB | TP2 10–13 GiB、single 12/18 GiB（≥8 GiB floor） |
| Prefix caching | **OFF**（同 prompt 37.84→36.97 s，未命中） | **ON**：long prompt 7.68→0.318 s（cluster 9.09→0.351 s），log hit **48.1 %** |
| 錯誤 | node0/node1 log ERROR/Traceback 0 | node0/node1 log ERROR/Traceback 0 |

**C1–C8 decode 並列：舊 0.33 vs 新 0.35**（`bench-sweep.sh`、`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、每格 3 reps 中位；新 0.35 = node0 各 1 boot；舊 cluster = 2-boot 均值、舊 27b single = 1 boot、舊 35b single = 2-boot 均值；245K/1M prefill、needle、soak 見下方補充表）

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | Σ Δ vs 舊 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 27B cluster **舊 0.33** | 39.8 | 69.6 | 98.1 | 117.2 | 119.4 | 134.2 | 151.8 | 151.7 | 881.5 | — |
| 27B cluster **新 0.35** | **45.7** | 57.0 | 88.2 | 117.4 | 130.9 | 141.3 | 157.7 | **169.3** | **907.5** | **+3.0 %** |
| 35B cluster **舊 0.33** | 135.4 | 199.8 | 264.4 | 310.8 | 349.7 | 405.2 | 428.2 | 476.2 | 2558.0 | — |
| 35B cluster **新 0.35（舊取樣）** | 94.5 | 164.7 | 197.4 | 275.9 | 302.7 | 341.1 | 384.2 | 417.3 | 2177.8 | −14.9 % |
| **35B cluster 新 0.35（12-19 sampling）** | **117.4** | **179.8** | **196.6** | **269.0** | **294.8** | **343.0** | **388.7** | **426.7** | **2216.0** | **−13.4 %** |
| 27B single **舊 0.33** | 28.4 | 38.4 | 60.6 | 74.1 | 80.1 | 84.7 | 104.7 | 112.4 | 583.4 | — |
| 27B single **新 0.35** | 26.2 | 48.7 | 66.2 | 84.9 | 90.0 | 99.6 | 117.2 | 112.9 | **645.7** | **+10.7 %** |
| 35B single **舊 0.33** | 88.6 | 132.2 | 171.6 | 201.5 | 246.1 | 259.5 | 294.1 | 300.7 | 1694.0 | — |
| 35B single **新 0.35（舊取樣）** | 59.1 | 128.9 | 160.8 | 194.3 | 224.3 | 254.5 | 276.7 | 293.0 | 1591.6 | −6.0 % |
| **35B single 新 0.35（12-19 sampling）** | **94.1** | **133.0** | **163.9** | **212.3** | **242.9** | **281.9** | **307.0** | **327.5** | **1762.6** | **+4.0 %** |

> 新 0.35 每格 `any_errors=0`、`reps` 全在各自的 sweep log（`~/docker-stacks/logs/{27b,35b}/bench-sweep-035-*.txt`）；
> acceptance 中位範圍約 30–52 %（35b cluster）／22–37 %（27b cluster），細節見 `docs/BENCHMARKS.md` §15.5。
> C1 等低併發 run-to-run 變異大（如 35b cluster C1 reps 57.1/94.5/104.2、27b cluster C2 54.6/87.5/57.0），
> 結論以 **Σ** 與趨勢為主；35b 換了整個 Qwen4 模型族（1M 原生），與舊 0.33 的 35B Qwen3.6 不是同一權重，
> 並列僅供世代對照，不是同模型 A/B。

**補充量測：長 context prefill／needle／soak（2026-12-17 17:56–19:27 CST，node0 各 1 boot）**

- `bench-ctx.sh`（`BENCH_COLD=1`、`max_tokens=1`、無 prefix cache 命中）：245K = 245,000 詞（prompt ≈245,023–245,052 tokens）；1M = 1,000,000 詞（prompt ≈1,000,023 tokens）。27b 契約上限 262,144，**1M N/A**。
- Needle：`scripts/bench-needle.py --depth 0.5 --needle ZEBRA-QUARTZ-4821`（thinking off，檢查 exact match；同為 cold prefix）。
- Soak：`scripts/bench-soak.py --concurrency 4 --duration 300 --max-tokens 512 --thinking on`（混短/3k/12k prompt、每 10 請求 probe）。

| 指標 | 27B cluster | 27B single | 35B cluster | 35B single |
|---|---:|---:|---:|---:|
| 245K prefill (tok/s) | **682.3**（359.15 s） | **384.0**（638.07 s） | **5,529.1**（44.31 s） | **4,855.9**（50.46 s） |
| 1M prefill (tok/s) | N/A（ctx 262K） | N/A | **5,079.6**（196.87 s） | **4,636.2**（215.70 s） |
| Needle 245K @50% | **exact ✓**（350.46 s，699.3 tok/s） | **exact ✓**（631.89 s，387.8 tok/s） | **exact ✓**（43.89 s，5,584.2 tok/s） | **exact ✓**（50.10 s，4,892.0 tok/s） |
| Needle 1M @50% | N/A | N/A | **exact ✓**（241.38 s，4,143.1 tok/s） | **exact ✓**（266.94 s，3,746.4 tok/s） |
| Soak requests／errors／probe mismatch | 61 ／ 0 ／ 0 | 44 ／ 0 ／ 0 | 265 ／ 0 ／ 0 | 206 ／ 0 ／ 0 |
| Soak truncated（thinking 用盡契約） | 18 | 11 | 32 | 22 |
| Soak aggregate tok/s | 61.6 | 44.8 | **252.6** | **190.2** |
| Soak p50／p95 latency (s) | 20.92 ／ 37.60 | 31.76 ／ 49.39 | 3.64 ／ 9.44 | 4.61 ／ 12.44 |

> Soak 全部 `errors=0`、`probe_mismatch=0`；`truncated_empty_content` 是 thinking 吃滿 512 token 的既定契約，不是錯誤。35B 欄位為 **2026-12-19 新 sampling 重跑**值；先前舊 override 值（cluster 245K 4,442.4／1M 5,108.7、soak 274 req／251.7 tok/s；single 245K 4,253.3／1M 4,605.6、soak 207 req／192.0 tok/s）保留在 `docs/BENCHMARKS.md` §15.6。原始證據：
> `~/docker-stacks/logs/35b/rerun-sweep-035-sampling-{cluster,single}.log`、`prefill-035-{cluster,single}-sampling-*.log`、`needle-035-{cluster,single}-sampling.jsonl`、`soak-035-{cluster,single}-sampling.{log,jsonl}`；27b 為 `extras-035-*.log`／`prefill-035-*.log`／`needle-035-*.jsonl`／`soak-035-*.{log,jsonl}`。

> **0.33 世代歷史基線（2026-11-26～28；已列於上方對照表）**

| 2026-11-26 全掃（`BENCH_IGNORE_EOS=1`、400 tok、warm、每格 3 reps 中位） | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| 27B cluster（0.29，AEON drafter，兩 boots 均值） | 40.8 | 72.0 | 94.1 | 111.8 | 140.9 | 160.7 | 174.7 | 183.5 | 978.3 |
| 27B cluster（**0.33**，同 drafter，兩 boots 均值） | 39.8 | 69.6 | 98.1 | 117.2 | 119.4 | 134.2 | 151.8 | 151.7 | **881.5** |
| 35B cluster（**0.33**，兩 boots 均值） | 135.4 | 199.8 | 264.4 | 310.8 | 349.7 | 405.2 | 428.2 | **476.2** | 2558.0 |
| 27B single（0.29，AEON drafter，兩 boots 均值） | 25.9 | 46.7 | 65.2 | 74.6 | 91.4 | 103.6 | 113.8 | 122.3 | 643.4 |
| 27B single（**0.33**，同 drafter，1 boot） | 28.4 | 38.4 | 60.6 | 74.1 | 80.1 | 84.7 | 104.7 | 112.4 | **583.4** |
| 35B single（**11-25**，兩 boots 均值） | 88.6 | 132.2 | 171.6 | 201.5 | 246.1 | 259.5 | 294.1 | 300.7 | **1694.0** |

- **2026-12-17 升 0.35.0（本次）**：27b 只換統一 image（模型與參數不變；0.35 官方已無 Qwen3.8-27B
  現行 recipe，故不順手改參數）；35b 換 AEON4 Qwen4-35B-A3B LIBERATED NVFP4 ＋ incoai DFlash2，
  契約改 **1M × 8 / GMU 0.80 / prefix caching ON**，完整採用官方 0.35 Qwen4 flags（`--block-size 2304`、
  `flashinfer_cutlass`、`--engram-config {"disk_offload":true}` 搭 `AEON_PLE_FILE_DIR=`、`qwen4` parsers、
  `--override-generation-config`（2026-12-19 已換成官方 sampling 六鍵，見下條）、`--async-scheduling`、FP8 draft/target lm heads）。
  四種 lane 冷啟/功能/工具/影像/thinking/acceptance 驗證通過（見上表）；C1–C8 decode（3 reps 中位）
  亦已量：cluster Σ 907.5（27b，舊 881.5，+3.0%）／2177.8（35b，舊 2558.0，−14.9%）；
  single Σ 645.7（27b，舊 583.4，+10.7%）／1591.6（35b，舊 1694.0，−6.0%）；**舊 0.33 images 與舊 35b 權重已於 2026-12-17 晚依使用者指示移除**（回滾需重新 pull／下載）。
  詳細記錄：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`。
- **2026-12-19 跟進官方 Sampling 更新**：官方模型 repo `f5aca500`／HF revision `2bc98267`（2026-12-17；
  權重/config/generation_config 均未變）把 35b 建議 `--override-generation-config` 改為
  `{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.5,"repetition_penalty":1.0}`
  （presence penalty 0.5 抑制重複 loop；repetition_penalty 維持 1.0）。已更新 `cluster-profiles.d/35b.conf`
  與兩節點 `docker-compose-35b-single.yml`（sha256 `b3260ee4…`，舊檔備份 `.bak-20261219-sampling`）；
  35b cluster（4m20s）／single node0、node1（各 3m05s）reboot 驗證 PASS，container argv 與 log 確認新
  override 生效，smoke/tool 200。**2026-12-19 12:49–13:31 已用新 sampling 重跑全套**：35b cluster C1–C8
  `117.4/179.8/196.6/269.0/294.8/343.0/388.7/426.7（Σ 2216.0）`、single `94.1/133.0/163.9/212.3/242.9/281.9/307.0/327.5（Σ 1762.6）`，
  prefill／needle／soak 見上表；新 sampling 概念下 cluster 較舊 0.33 Σ −13.4%、single +4.0%，較舊取樣
  （12-17 0.35：cluster 2177.8／single 1591.6）為 +1.8%／+10.7%。舊取樣數值保留在 `docs/BENCHMARKS.md` §15.5–§15.6。
  27b 不受影響（未改）；測試後已還原 `dsv41flash` 在線（13:36:48 READY、health 200）。
- **2026-12-24 27b 跟進官方 generation_config 更新**：HF `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED`
  最新 revision `2800b09d1f7a`（2026-12-17）把 `generation_config.json` 的 `repetition_penalty`
  由 **1.05 → 1.0**（values >1 會懲罰結構 token、可能弄壞 tool-call XML）；權重 4 shards／
  `config.json`／`tokenizer.json` 與本地相同，只差這 1 檔。照官方 TP=2 model-card recipe，在
  `cluster-profiles.d/27b.conf` `EXTRA_ARGS` 與兩節點 `docker-compose-27b-single.yml` 加上
  `--override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}'`
  （single sha256 `2ad1925a…`，舊檔備份 `.bak-20261224-sampling`，兩節點 byte-identical）；
  27b 合約（262144 × 8／GMU 0.85／prefix caching OFF／DFlash2 n=7／無 YaRN）不變。驗證：
  27b TP2 14:35:02→14:38:52 READY（**3m50s**），`cluster-compose-verify 27b` PASS 2/2、
  `gb10 smoke` `HELLO-TP2-OK`、預設取樣 plain `27B-SAMPLING-OK` 200、tool call
  `get_weather {"city":"Taipei"}` 200，兩個 rank container args 與 vLLM log 均確認
  `override_generation_config` 六鍵生效（有效預設 `repetition_penalty 1.0`／`presence_penalty 0.0`
  等）；single node0 14:39:58→14:45:34 READY（**5m36s**）、node1 14:46:04→14:50:59 READY
  （**4m55s**），兩者 args／log 同樣確認 override，tool call 200（node1 另驗 plain
  `27B-SINGLE1-OK`）。**2026-12-24 15:03–16:11 補作全套重跑**（`bench-sweep.sh` 3 reps 中位、
  400 tok、預設取樣；`bench-ctx.sh` 245K cold；`bench-needle.py` 245K @50%；soak C=4×300s
  thinking on／max_tokens 512）：
  - Cluster C1–C8 **43.5／82.0／113.2／122.0／143.9／166.4／170.2／171.0**（Σ **1012.2**；
    對舊取樣 907.5 **+11.5%**、對舊 0.33 881.5 +14.8%；每格 any_errors=0，acceptance 28.0–42.0%）；
    single C1–C8 **30.0／56.4／73.0／83.8／100.0／109.5／104.9／147.5**（Σ **705.1**；對舊取樣
    645.7 **+9.2%**、對舊 0.33 583.4 +20.9%；any_errors=0，acceptance 29.7–40.6%）。
  - 245K prefill（245,084 tok）：cluster **695.9 tok/s**（352.156s；舊 682.3 +2.0%）／
    single **389.3**（629.470s；舊 384.0 +1.4%）；needle 245K @50% 兩者 **exact ✓**
    （ZEBRA-QUARTZ-4821；cluster 352.914s／694.4 tok/s、single 626.789s／391.0 tok/s）。
  - Soak：cluster run1 62 req、errors=1（1 筆 `medium+probe` HTTP 200 `finish_reason=length`
    512 tokens 用盡、content 135 字截斷故 probe 未中，非 HTTP 錯誤）／61.9 tok/s；**重跑 r2
    61 req／0 err／0 probe mismatch／15 truncated／63.1 tok/s（p50 22.643s／p95 36.846s；
    舊取樣 61.6 +2.4%）**；single **44 req／0 err／0 probe mismatch／12 truncated／45.5 tok/s
    （p50 24.801s／p95 51.866s；舊取樣 44.8 +1.6%）**。
  - 27b 停止後已還原 `dsv41flash` 在線（16:11:49→16:14:24 READY、health 200）。image digest
    `b6fefb13…` 與 pinned 一致、無 image／engine 更新。完整記錄 `docs/BENCHMARKS.md` §15.8。
- **27B 已遷入 0.33（2026-11-27，operator decision）**（0.33 歷史）：TP2 Σ **−9.9 %**（881.5 vs 978.3，
  同 drafter、各兩 boot），形狀是 **C1–C4 持平或 +4~5 %、C5–C8 −13~−17 %**，而 245K prefill
  **+12.8 %**。**單節點同 drafter 也是 −9.3 %**（583.4 vs 643.4，C1 +9.7 %）；早期寫的
  「單節點反而變好（C8 96.4 → 123.2）」是 0.29＋舊 drafter 對 0.33＋新 drafter 的跨代比較。
  取捨理由：絕對值差距不大、引擎效率的改進只會落在 0.33+、0.29 分支維護將斷層 ——
  完整記錄 `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` §10／§13。
- **27B drafter 升級（與 image 無關）**：z-lab DFlash2 → **AEON DFlash2** ＋
  `draft_sample_method=probabilistic`（vLLM 預設 greedy）。**TP2 Σ 857.6 → 978.3（+14.1 %）**、
  **single 487.1 → 643.4（+32.1 %）**；單開 probabilistic 一個旋鈕就 +16.3 %（single）。詳 §2.4。
- **35B 已升 0.33**（TP2 11-23／single 11-25）：TP2 Σ 在噪聲內（−3.1 %）、single 兩 boots
  **parity（+0.2 %：1694.0 vs 1690.6）**、**C1 +12 %**、prefill +4~6 %；移除 0.29 的
  `flash_attn` patch 後 dflash CUDA graph 8/8 正常。
- **本 lane 的 boot-to-boot 漂移 ~8 %**：同一個 09-18 設定量到 819.3／825.4／889.8 三個 Σ，
  小於此的差異不算結果。35B single 的兩次 0.33 boot 是 1668.3／1719.7（Σ 差 3.1 %，但
  C1 差 18.5 %）—— **只看 Σ，單格 C1 不作結論**。
- cluster／single 比值（C8）：27B **1.35×**（0.33／0.33 同 drafter：151.7 vs 112.4；
  0.29 時代 1.50×）、35B **1.58×**（476.2 vs 300.7）。
- 245k prefill：27B cluster **618（0.29）→ 697（0.33）**／single **393.5（0.33）**（0.29 實測 346）；
  35B cluster 4167／single 2741（兩 boots 均值）。
  2026-09-19 舊記錄（`MAX_TOKENS=2048`、非定長）保留在 `docs/BENCHMARKS.md` §2.2（不可互比）。
- **27B prefix caching 刻意 OFF**（理由與復活條件：`docs/ADR_2026-09-01_prefix_caching_dflash2.md`）；
  35B 已開啟。**此規則不適用其他模型家族。**
- 冷啟（2026-11-26）：27b cluster **5m07s**／single **5m08s**、35b cluster **6m59s**（0.33）／
  single **6m15s**（11-25）。2026-11-28 補測（既有 cache）：27b single **6m55s**、
  35b single **6m51s**。27B 可達 ~40 min → `27b.conf` 覆寫 `HEALTH_TIMEOUT=3600`
  （`docs/ISSUE_27B_BROKEN_2026-09-18_IMAGE_2026-09-19.md`）。

### 5.2–5.4 `deepseek` / `deepseek-vision` / `deepseek-nvfp4` — 已退役（2026-12-17）

三條 DeepSeek-V4-Flash 0731 vLLM lane（image `eugr/spark-vllm-b12x:nightly-20261102`）已於
2026-12-17 依使用者決定退役，含 A/B 的 `deepseek-nvfp4-tune`。封存於 `_overdue_recipe/`：

- `deepseek_eugr-spark-vllm-b12x-nightly-20261102_20261217/`（fp8 mainline、k=7、capture 64）
- `deepseek-vision_eugr-spark-vllm-b12x-nightly-20261102_20261217/`（Vision-EXP ablit、k=6、capture 56）
- `deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261102_20261217/`（NVFP4、k=5、draft-MXFP4 hotfix；含 `-tune`）

兩節點上的 image、三個 checkpoint（各約 156–164 GB）與 caches／stacks／logs 已一併刪除；還原需
重新下載權重與重 pull image（步驟見各 archive 的 `recipe_README.md`）。歷史量測見
`docs/BENCHMARKS.md` §12；舊 Anemll／`nightly-20261006` 世代的封存仍保留於 `_overdue_recipe/`。

### 5.5 `qwen38flash` — 已退役（2026-12-09）

vLLM 版（TP2+EP、MTP n=3、`patches/qwen38flash/`、zh draft 詞表）已退役，由
`qwen38fn-nvfp4` 承接同一份 checkpoint。conf 與 patches 封存在
`_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/`，image 與 cache 已刪；
vLLM 專有欄位（`response_format`／`guided_*`／`logprobs`／`n>1`）不再提供。

### 5.6 `qwen38fn-nvfp4` — Qwen3.8 Flash-Next 125B NVFP4 stock，TensorFold 引擎

**命名**：`qwen38fn` = Qwen3.8 Flash-Next、`-nvfp4` = 官方 NVIDIA NVFP4 checkpoint（未去審查）。原名
`qwen38flash-tensorfold`（2026-12-09 改名）。後綴是為了讓同一引擎的未來變體另開 lane，例如
`qwen38fn-ablit`／`qwen38fn-uncensored`（各自一份 kit clone ＋ `.env`，仍是互斥 TP2 lane）。

**權重** `models/qwen3.8-flash-next-nvfp4`（**零下載、零複製**）· **Kit** `~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4/`（上游釘 **`dc05c912`（2026-10-26，patches 0010–0012）**，`.env` 600）
**Image** `tensorfold-qwen38fn:zig-db28187`（**本地建置**，tf.patches `3dfe459421d5`；published `57a020c8d666` 與此 patch set 不符）
**契約** 262144（YaRN off）· 8 併發 · KV fp8 · vision on · thinking on · `aeon` · `:1234`
**最新實測**（2026-10-22，固定 400、`BENCH_IGNORE_EOS=1`）C1…C8 = **55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4**（全掃、0 error）；
同 session A/B 四格 = 55.0 / 82.5 / 150.3 / 287.2；cold prefill 32K/131K/261K = **3465 / 3240 / 2989**、
cold boot **1 min 53 s**、soak 893 請求 0 error、長文檢索 exact 31/31 · **詳細** `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`

- **同步 A/B 全面勝 vLLM 版**：decode +35~96 %、prefill +15~25 %、開機快 7.4×，且 image 是 registry（免自建）。
  兩個必記的坑：① `docker pull` 後要**同時** tag 本地名 `tensorfold-qwen38fn:zig-db28187` 與 registry ref，
  否則 kit 前置 gate 直接 die；② 權重橋接必須用**相對** symlink（`start.sh` 把 `HF_CACHE` 掛進容器）。
  `prepare.sh` 在現役 lane 旁邊跑時要 `MEM_CHECK=0 PULL=0 HF_HUB_OFFLINE=1`（避免觸發 124 GiB 重下）。
  CUDA graph：`TF_FLASHNEXT_GRAPH_LOG=1` 時統計**只在 node1** 的 `docker logs qwen38-fn-tf`（`kit.log` 不會有）；
  實測 8300 captures / 8300 instantiated、**0 失敗**。

### 5.6b `qwen38fn-ablit` — 同一引擎，**abliterated** 權重（dealignai）

**權重** `models/qwen3.8-flash-next-abliterated-nvfp4-dealignai`（`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4`
@ `be794b99`，135.3 GB / 206 shards，ModelOpt 0.46.0 NVFP4 ＋ FP8 PLE，MTP 保留）· **Kit** `~/docker-stacks/mia-TensorFold-qwen38fn-ablit/`（自己一份 clone，`.env` 不同）
**Image** 與 §5.6 同一顆 `tensorfold-qwen38fn:zig-db28187`（引擎與 patch 相同，只有 checkpoint 不同）
**契約** 262144 · 8 併發 · KV fp8 · vision on · thinking on · `DRAFTS=1` · `aeon` · `:1234`；與 `qwen38fn-nvfp4` **互斥**

- **必要的前處理（本 repo 工具）**：這個 pack 是給 vLLM/SGLang 的，MTP 專家以 **BF16 打包**存在
  （`experts.gate_up_proj` [512,1280,2560]／`experts.down_proj` [512,2560,640]），而引擎要**逐 expert、FP8 E4M3
  ＋ 128×128 `weight_scale_inv`**，且**拒絕任何它沒用到的張量**。`scripts/mtp-repack-qwen38fn.py`（在引擎 image 內跑）
  一次做完三件事：產生 `mtp-experts-fp8.safetensors`（1536 權重 ＋ 1536 scale）、把打包的兩顆從
  `model-bf16-00011.safetensors` 移除（10.73 → 5.69 GB）、更新 index（最終 207 shards / 299545 tensors，
  與 NVIDIA pack 的張量數相同）。
- **踩過的坑**：`weight_scale_inv` 存的是 **`amax/448`（引擎相乘）**，不是倒數；第一版存成倒數 → 可載入但
  **acceptance 0 %**、C1 反而變慢（28.5）。修正後 scale 分佈與 NVIDIA pack **逐位相同**（0.000161171／0.000213623／0.000305176）。
- **實測（2026-12-09，正式 harness、`BENCH_IGNORE_EOS=1` 固定 400 tok）**：C1…C8 =
  **67.4 / 108.5 / 158.8 / 204.5 / 257.8 / 290.4 / 329.7 / 380.5**（0 error）；對照同引擎 stock lane 是
  55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4（C8 **+34 %**）。cold prefill 32K/131K/261K =
  **3576 / 3352 / 3104**；MTP acceptance 全掃期間 **68.2 %**（混合短題 47.6 %）、`draft==serial`；
  C1 若關掉 drafts 只有 31.3 tok/s（MTP 在此 lane 值 **2.1×**）。tool call ✓、vision ✓、去審查（開鎖教學）**不再拒絕**。
  壓力基線（`scripts/bench-soak.py`，C=8 × 1200 s、thinking on、max_tokens 512）：**850 請求、0 error、
  0 probe mismatch**、208.8 tok/s、p50 10.9 s／p95 24.1 s（212 個 `truncated` 是 thinking 吃滿預算的既定契約）。
- 注意：checkpoint 是**本地修改過**的（多一個檔、少兩顆張量）；重新下載後要再跑一次 repack，
  boot gate 會以 `MissingTensor`／`unused checkpoint tensor` 明確擋下未處理的 pack。
- **2026-12-24 上游與官方 sampling 查核（兩條 lane 共用）**：kit `MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold`
  main 仍等於 pinned `dc05c912`（0 ahead；無新 tag/release）；registry `latest` =
  `zig-db28187-f3e1300f4f62`（digest `e188128d…`、`tf.patches=f3e1300f4f62`，created 2026-10-08）比本地
  建置 `3dfe459421d5`（2026-12-09）舊，不替換。NVIDIA `nvidia/Qwen3.8-Flash-Next-NVFP4` 最新仍
  `fc694b54`、dealignai `dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` 最新仍 `be794b99`（local
  generation_config/config/chat_template 全部 match）。官方 `Qwen/Qwen3.8-Flash-Next` 模型卡
  （rev `812d96e`，2026-11-07）建議：**thinking** `temperature=1.0 / top_p=0.95 / top_k=20 /
  min_p=0.0 / presence_penalty=0.0 / repetition_penalty=1.0`；**instruct（非 thinking）**
  `temperature=0.7 / top_p=0.80 / top_k=20 / min_p=0.0 / presence_penalty=1.5 /
  repetition_penalty=1.0`；`presence_penalty` 可在 0–2 調整但過高可能語言混雜／品質略降。
  TensorFold 引擎無 server sampling flags，checkpoint `generation_config.json` =
  `temp 1.0 / top_p 0.95 / top_k 20` → thinking 預設與官方一致（min_p/presence_penalty/
  repetition_penalty 預設 0/0/1.0）；instruct 由 client 逐 request 帶。2026-12-24 短測：
  `qwen38fn-nvfp4`（boot 1m35s）與 `qwen38fn-ablit`（boot 1m35s）皆 `/v1/models=aeon`、
  預設 thinking 與 thinking-off 回覆正確、官方 instruct 六鍵（含 `presence_penalty=1.5`、
  `repetition_penalty=1.0`、`seed=42`）HTTP 200 正常回覆、tool call 200；測試後 `dsv41flash`
  已還原在線（18:04:23 READY、health `{"status":"ok","vision":"ok"}`）。**無設定變更**
  （不需改檔）；詳 `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10。

### 5.7 `mimo26flash` — MiMo V2.6 Flash MOPD（MXFP4 QAT ＋ DFlash2）

**權重** `models/mimo-v2.6-flash-mopd`（Xiaomi 官方 MXFP4 QAT；drafter 內嵌於 `dflash/`；2026-12-24 同步 HF rev `a4e75e0c97f4`：只更新 `preprocessor_config.json` 與 `README.md`，權重/config 不變）· **Image** `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2`（pin manifest digest）
**契約** 262144 ctx · 8 併發 · KV fp8 · `aeon` · **TP2-only**（178 GB 放不進單節點）
**旋鈕** DFlash2 n=7、GMU 0.90、prefix caching ON、MoE `marlin`、`patches/mimo26flash/`（3 支 bind-mount）
**最新實測**（2026-10-22 補測；`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、**warm**）C1…C8 =
**29.3 / 36.2 / 44.0 / 55.9 / 59.6 / 61.6 / 58.5 / 63.1**（0 error）；10-03 首發記錄為 21.1 / 33.9 / — / 49.1 / — / — / — / 67.9；
32K/131K/245K prefill 1553.7 / 1015.4 / 724.3 · **詳細** `docs/MIMO26FLASH_TP2_2026-10-03.md`

- 冷啟後第一發 C1 僅 **9.1 tok/s**（JIT/compile 未熱，wall 44 s），故上表取 warm；C7 58.5 < C6 61.6 屬噪聲。

- **定案 MXFP4（2026-10-05）**：NVFP4 變體只贏 prefill（+12~28 %）與低併發，卻以 **41 % KV 容量**
  （8.81× → 5.21× @256K）、官方 QAT／`SHA256SUMS`、21 GB 磁碟為代價；decode 差距多在噪聲內。
  **NVFP4 權重已於 2026-11-05 兩節點刪除**（186 GB/節點）；要再用需重新下載
  `ProCreations/MiMo-V2.6-Flash-MOPD-NVFP4` @ `da654d8e…` 並先補 `SHA256SUMS`。
- DFlash cliff 探測兩變體皆過（1024-token 滑窗 NaN cliff 在本棧無法重現）；image/draft 變更後以
  `node0:/tmp/dflash-cliff.sh` 重跑。延後調優（`repetition_penalty` A/B、`long-prefill-token-threshold`、
  tool-parser truncation）見 docs §7。
- **2026-12-24 模型前處理＋官方 sampling 跟進**：模型 repo 最新 rev `a4e75e0c97f4`（2026-11-27）
  只改 `preprocessor_config.json`（`min_pixels` 3136→8192、`max_pixels` 12845056→8388608、
  mean/std 改 ImageNet `[0.485,0.456,0.406]`／`[0.229,0.224,0.225]`）與 `README.md`；4 個權重
  shard／config 不變。兩節點模型檔與 `SHA256SUMS`（154 行）已更新，`gb10 verify-models mimo26flash`
  154/154 OK。官方 model card 與 vLLM recipe（`MiMo-V2.6-Flash-RL`，MOPD 預設）只建議
  `temperature=1.0`、`top_p=0.95`；TP2 recipe 另加 `repetition_penalty=1.05` 防 tool-call 重複；
  Xiaomi API 僅公開 temperature/top_p，沒有官方建議的 `top_k`／`min_p`／`presence_penalty` 值
  （維持 vLLM 預設；vLLM log 也提示 min_p 在 speculative decode 下無效）。`cluster-profiles.d/mimo26flash.conf`
  的 override 已明示 `{"temperature":1.0,"top_p":0.95,"repetition_penalty":1.05}`。Image 未變
  （`sm121-v11-dflash2` digest `4def0ef6…`；上游 recipe 新 commits 只改未使用的 toolcap proxy）。
  node0 image RepoDigests 缺失已用 no-op `docker pull` 補回。驗證：boot 16:38:31→16:53:42（15m11s）、
  image gate PASS、compose-verify PASS 2/2、plain/tool 200、`scripts/bench-mm-mimo.py` image／audio／
  video 全 PASS；`dsv41flash` 已還原在線（16:59:11 READY）。**同日 17:02–17:52 補作全套重跑**（新
  sampling）：boot 14m56s；C1–C8 **28.5／35.1／36.6／46.1／55.2／63.4／65.0／67.3**（Σ **397.2**；
  10-22 基線 408.2，−2.7%，T=1.0 跑間變異；每格 any_errors=0）；245K prefill **722.5**（339.15s；
  舊 724.3 −0.2%）；needle 245K **exact ✓**（340.24s、720.2 tok/s）；soak **127 req／0 err／
  0 probe mismatch／58.6 tok/s**（p50 5.683s／p95 32.564s）；`dsv41flash` 已還原在線（17:51:56 READY）。
  詳 `docs/MIMO26FLASH_TP2_2026-10-03.md` §12.5。

### 5.8 DeepSeek-V4.1-Flash-1017 兩條 lane（舊 `dsv41flash` / `dsv41flash-256k8`）— 已退役（2026-12-17）

**DeepSeek-V4.1-Flash-1017** 版本（Mia TensorFold Zig + EAQ v1 2.9bpw + ABLIT；`LAUNCH_STYLE=kit`，
刻意沒有 compose）的兩條 serving shape `dsv41flash`（1M × 4；1017 舊名）與 `dsv41flash-256k8`（256K × 8）
已於 2026-12-17 依使用者決定退役，僅保留最新的 **DeepSeek-V4.1-Flash-1214** lane（同日由
`dsv41flash-1214` 改名為 `dsv41flash`）。

- 封存：`_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`
  （`dsv41flash.conf`、`dsv41flash-256k8.conf`、`kit-local.sh`、`recipe_README.md`）。
- 已刪除（node0／node1）：image `tensorfold-dsv41:exl3-tp2-8a98ae503d85`；
  `models/deepseek-v4.1-flash-1017-Abliterated-drowzeys/`、`models/deepseek-v4.1-flash-1017-engram/`；
  1017 kit clone（路徑 `~/docker-stacks/mia-TensorFold-dsv41flash/`，刪除後同一路徑改由 1214 kit 使用）；node1 `~/.cache/dsv41-tensorfold/`；
  `logs/dsv41flash/`、`logs/dsv41flash-256k8/`；node0 `/etc/exports` 的 1017 export 列。
- 歷史量測（2026-12-09）：`dsv41flash` C1–C4 **97.3 / 117.5 / 142.8 / 176.9**；
  `dsv41flash-256k8` C1–C8 **97.7 / 118.1 / 143.1 / 177.5 / 184.1 / 186.0 / 185.2 / 187.5**；
  200K prefill **2,414.9** tok/s；詳 `docs/BENCHMARKS.md` §13。

### 5.8b `dsv41flash` — 1214 EXL3 v3 2.9bpw ＋ drowzeys ABLIT（2026-12-17；2026-12-19 升 v1.4.6；2026-12-20 升 v1.5.2；2026-12-24 升 v1.6.1）

- **v1.6.1 升級（2026-12-24）**：官方 tag **v1.6.1** `1035d447827b`（2026-12-23；相對 v1.5.2
  4 commits、中間 tag v1.6.0 `3c116c0f92be`；patches **0001–0135**，新增 **0119–0135**：
  session crash、prefill piece 計時、cancel replay prefill、上傳 600s deadline、tool grammar、
  tool_choice none strip DSML、prepared digest cache／`PREPARED_ONLY` boot、Engram in-place
  opt-in、vision single-copy、opt-in FP8 MoE prefill、bit-exact C=1 decode turbo、opt-in
  ENGRAM_WKV_FP8、Anthropic system-reminder、graph capture resilience／wide-capture stream
  isolation、`VISION_ON_WORKER=auto`；multi-stage Dockerfile；模型／Engram／drowzeys／zerozik
  權重皆未變，zerozik repo `b14b2a45`→`35da4bbd` 僅文件／SVG）。`local.sh` 原樣保留
  （sha256 `1241ca53…`，備份 `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v152.bak`）；
  `prepare.sh` 12:17:20→12:48:26（**31m06s**）重建 **`tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`**
  （node0 id `4dfdca18…`／25.1G、node1 id `1da579c0…`／51.5G；比 v1.5.2 小 1.8／3.7 GB；AOT
  assets 528M 不變）；舊 v1.5.2 `…-d8a2bd6625aa`（node0 `277f4958…`／26.9G、node1 `3d207e78…`／
  55.2G）已於 2026-12-24 依指示從兩節點刪除，只留 v1.6.1 image。`gb10 use dsv41flash` 12:48:50→READY 12:57:05（**8m15s**，
  `loaded in 472.2s`）；沿用記憶體回收預設（NCCL 8 connections、arena pack 3087 buffers／
  104.46 GiB／0.9 MiB slack、258 expert stacks in place）、load 後 available **node0 7.1 GiB／
  node1 9.0 GiB**；新 opt-in 全未開。Gate：`gb10 smoke` DONE、`tools/smoke.py` 全 PASS、
  `validate.py` 除 `concurrent == solo` FAIL 4/8（#160 仍在）外全 PASS（video SKIP）、
  `prompt_reuse` OK（99%）、`toolcheck` OK、`anthropiccheck` 7/7 all ok、`vision_order` 22/22 PASS、
  `concurrent_check` 4/4 ok。Decode 4 次中位 C1–C4 **68.35／114.9／137.5／156.15**（vs v1.5.2
  +2.9／+0.9／+1.5／−0.3 %；vs v1.4.6 +0.8／+2.3／−0.6／+5.2 %）；20K prefill **3368.1**（−0.5% vs
  v1.5.2）；soak run1 1 個 `medium+probe` 被 thinking 512-token 預算截斷（非 HTTP 錯誤），重跑
  **110 req／0 err／0 probe mismatch／119.5 tok/s**（+0.9% vs v1.5.2／+7.0% vs v1.4.6，p50
  12.255s／p95 18.786s）；needle 194,871／942,597 tok **CORRECT**（74.9s／619.0s，持平）。
  長 context 同 harness：40K **106.3** tok/s（TTFT 13.098s；+8.6% vs v1.4.6、+31.7% vs v1.5.2）、
  160K 首次 78.7／重跑 78.0 → 6 reps 中位 **78.4**（TTFT ~59.0s；−17.1% vs v1.4.6、−5.0% vs
  v1.5.2；per-rep 59.9–112.1 變異仍大，列觀察項）。
- **v1.5.2 升級（2026-12-20）**：官方 tag **v1.5.2** `f8a36308`（2026-12-20，相對於 v1.4.6
  共 10 commits、中間 tags v1.5.0 `dc2ebf9a`／v1.5.1 `0e04751f`／v1.5.2 `f8a36308`；
  patches **0001–0118**，新增 **0111–0118**）。重點：0111 RoCE extended verbs／Thread Domain／
  inline 924B；0112 decode L2PF skip_ix；0113 Engram io_uring deadline 硬化；0114 `tool_choice:"none"`
  保留 prompt tools；0115 image swap preimage snapshot；0116 巢狀 DSML markup；0117 先送 decode
  再 finals（SSE gap）；0118 vision image read deadline；v1.5.0 另有 `MAX_TOKENS` 預設 262144、
  截斷 JPEG 恢復、`fleet-doctor.py`／`weights-integrity.py`／`hang-capture.sh`；v1.5.1 加 vision
  startup fail-fast；v1.5.2 記憶體回收預設全開（`ENGINE_NCCL_TRIM=1`、`ENGINE_MALLOC_TUNING=1`、
  `ARENA=pack`、`EX_STACKS=1`、`STREAM_LAZY=1`、vision 權重 streaming／page-cache drop；
  `VISION_IDLE_UNLOAD_S` 在 worker 預設 60；opt-in `SESSION_MARKS` 等仍關）。`local.sh` 原樣保留
  （sha256 `1241ca53…`，備份 `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v146.bak`）；
  `prepare.sh` 19:24:00→20:00:46（**36m46s**）重建 **`tensorfold-dsv41:dsv41-mul1-tp2-d8a2bd6625aa`**
  （node0 id `277f4958…`／26.9G、node1 id `3d207e78…`／55.2G；AOT assets 528M 不變）；舊 v1.4.6
  `…-b8fada8cbca9` 與 v1.4.2 `…-61b951c4bf15` 已於 2026-12-20 從兩節點刪除（各節點只留
  v1.5.2 image；node1 磁碟 50%→43%）。`gb10 use dsv41flash`
  20:01:13→READY 20:06:38（**5m25s**，`loaded in 293.3s`）；預設生效：NCCL 8 connections、
  arena pack（3091 buffers／104.46 GiB／1 mapping／0.9 MiB slack）、258 expert stacks in place
  （0.55 GiB not allocated）、vision MALLOC_*；load 後 available **node0 7.3 GiB／node1 9.1 GiB**
  （v1.4.6 5.8／6.7 GiB）。Gate：`gb10 smoke` DONE、`tools/smoke.py` 全 PASS、`validate.py`
  除 `concurrent == solo` FAIL 4/8（#160 仍在）外全 PASS（video SKIP）、`prompt_reuse 20000` OK、
  `vision_order` 22/22 PASS、`concurrent_check` 4/4 ok、`toolcheck` OK、`anthropiccheck` 7/7 all ok。
  Decode 4 次中位 C1–C4 **66.4／113.9／135.5／156.6**（vs v1.4.6 −2.1／+1.4／−2.0／**+5.5 %**）；
  20K prefill **3386.4**（+2.5%）；soak **109 req／0 err／0 probe mismatch／118.4 tok/s**
  （+6.0%，p50 12.383s／p95 18.899s）；needle 194,871／942,597 tok 皆 **CORRECT**。長 context 同
  harness 6 reps 中位 40K/160K **80.7／82.5** tok/s（TTFT ~13.1／59.05s；低於 v1.4.6 97.9／94.6、
  變異大 58.6–99.4，列為待 A/B 觀察，非 gate 阻斷）。
- **v1.4.6 升級（2026-12-19）**：官方 tag **v1.4.6** `fc5cc7fc`（2026-12-18，20 commits；
  patches **0001–0110**，新增 0094–0110：Engram resume crash、PFD FP8 scratch race、vision retry、
  prediction capability、`PREFILL_OLDEST_PCT`、DSML tool params、第二 system mark、top-k
  `MAXEPT` 31→45、EXL3 L2 eviction hints 等；scripts／launcher 新增記憶體 guardrails 與
  lifecycle 強化）。`local.sh` 原樣保留（sha256 `1241ca53…`，備份
  `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v142.bak`）；`prepare.sh` ~35m50s
  重建 **`tensorfold-dsv41:dsv41-mul1-tp2-b8fada8cbca9`**（node0 id `3bfb51f0…`／26.9G；
  node1 id `9f98bc7a…`／55.2G；AOT assets 528M，trained weights 與 Engram 沿用），
  舊 v1.4.2 image `…-61b951c4bf15` 暫留兩節點 rollback（已於 2026-12-20 刪除）；zerozik overlay 新 rev `b14b2a45`
  權重 sha256 `7d6d6c06…` 未變、不重 graft。`gb10 use dsv41flash` 15:15:06→READY 15:20:42
  （**5m36s**）；guardrails hard 2.0 / ws 3.0 / graph 3.5 GiB、graphs_max 24、programs_max 64。
  Gate：`gb10 smoke` DONE、`tools/smoke.py` 全 PASS、`validate.py` 除 `concurrent == solo`
  FAIL 4/8（#160）外全 PASS（video SKIP）、`prompt_reuse 20000` OK、`vision_order` 22/22 PASS、
  `concurrent_check` 4/4 ok、session_marks opt-in 未開略過。Decode 4 次中位 C1–C4
  **67.8／112.3／138.3／148.4**（與 v1.4.2 持平）；20K prefill **3303.8**；soak 101 req／0 err／
  0 probe mismatch／111.7 tok/s／p50 12.835s／p95 19.092s（v1.4.6 新 opt-in 皆未開）。
  長 context 同 harness（實際 prompt 40,006／159,889 tok、streaming 扣 TTFT、3 reps 中位）
  decode **97.9／94.6** tok/s、TTFT **12.920／58.970s**（v1.4.2 為 98.5／88.0、TTFT
  12.920／58.726s → 40K 持平、160K **+7.5%**）；官方 `tools/needle.py`（~60% depth、thinking
  on）：194,871 tok **CORRECT**（74.8s）、942,597 tok **CORRECT**（617.7s）。
- **配方／kit（v1.4.2 上線記錄）**：`MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` @ `1035d447`
  （tag **v1.6.1**，2026-12-24 由 v1.5.2 `f8a36308` 升級；patches 0001–0135、TensorFold `83b5b7f1`），
  clone 在 `~/docker-stacks/mia-TensorFold-dsv41flash/`（2026-12-17 由 `-1214` 改名；lane 名
  `dsv41flash-1214` → `dsv41flash`）。
  `scripts/local.sh` 覆寫上游 1017 預設：
  `CONTAINER_NAME=dsv41-1214-exl3-tf`、`VISION_CONTAINER=dsv41-1214-vision`、
  `NFS_VOLUME=dsv41-1214-exl3-hf`、`CACHE_ROOT=…/tensorfold-dsv41`、`STATE_DIR=…/state`、
  `LOG_DIR=…/tensorfold-dsv41/logs`、`PORT=1234`、`SERVED_NAME=aeon`、`API_KEY=1`、
  `API_KEY_FILE=…/config/tf-api-key`、`MAX_TOKENS=262144`；`WORKER=eye@10.0.101.102`。
- **權重／資料**（`~/docker-stacks/models/`，兩節點同路徑）：
  - `deepseek-v4.1-flash-1214-Abliterated-drowzeys/`：
    - `DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw/`（stock Mia v3，41 shards，199 GiB）
    - `DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw-Ablit/`（graft 後、kit 的 `MODEL_DIR`；41 shards，
      199 GiB；`ABLIT_META.json`：104 tensors / layers 10–35 / 26 rewritten shards）
    - `hub/models--…`（Engram 1214 shards 47/48、drowzeys、zerozik overlay）
    - `tensorfold-dsv41/`（`engram-1589ebaa-r0/r1` 各 95G、`assets-…-ctx1048576` 528M、`prepared-…` 99G、logs）
    - `state/`（prepared marker 等）
  - `deepseek-v4.1-flash-1214-engram/`：config、index、shards 47/48 的 hardlink ＋ `SHA256SUMS`
    （`config.json 8be45ce0…`、shard47 `d2f2b00b…`、shard48 `56f2a0e3…`）。
- **Graft**：zerozik `exl3_wo_b_l10_35_drowzeys.safetensors`（682,276,176 B，sha256 `7d6d6c06…`，
  104 tensors / layers 10–35）以 `graft_exl3_wo_b.py` 套到 stock Mia v3；只重寫 26 個 shard，
  其餘 hardlink（stock 成交量不變）。
- **建置／準備**：image `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`（v1.6.1；node0 25.1G／
  node1 51.5G，multi-stage Dockerfile，比 v1.5.2 小 1.8／3.7 GB；node0 建置、`prepare.sh` 已同步
  image/資產到 node1）；舊 v1.5.2 `…-d8a2bd6625aa` 已於 2026-12-24 從兩節點刪除；v1.6.1 `prepare.sh`
  約 **31m06s**（重建 image 含 patches 0119–0135 與 AOT，模型與 Engram 沿用）；v1.5.2 `prepare.sh`
  約 36m46s（舊 image `…-d8a2bd6625aa`，已於升級後不再為現役）。
  v1.4.2 建置（2026-12-17，舊 image `…-61b951c4bf15`）約 38 分；v1.4 首次建置（舊 image
  `24c590bce56a`）曾在 apt fetch 遇到暫時性網路失敗，重跑即過；舊 v1.4 image
  `tensorfold-dsv41:dsv41-mul1-tp2-24c590bce56a` 已於 2026-12-17 自兩節點刪除。
  v1.4.2 官方修正（patches 0079–0093）：mHC 延遲係數、host program cache 上限、RoCE boot barrier
  與 send ring wait 上限、Anthropic thinking budget 預設、截斷 tool call、worker 命令改 `bash -c`、
  vision 多圖路由／video frame budget／sidecar I/O 上限／EXIF／128MB 限制、session marks、
  vision sidecar hash check 等；**不含** issue #160／#186 的效能修復。
  v1.4.6 官方修正（patches 0094–0110＋scripts）：見上方 v1.4.6 升級 bullet。
- **傳輸**：`docker save` 用 CX7；模型 rsync `rsync -a --delete` 由 node0 發起
  （212,950,868,543 B、9m07s、371 MB/s，node1 41 shards 199G）。
- **NFS**：`/etc/exports` 新增 `…/deepseek-v4.1-flash-1214-Abliterated-drowzeys 10.0.101.102(ro,no_subtree_check)`
  （1017 的 export 已於同日退役移除）。
- **開機**：v1.4 第一次 `gb10 use dsv41flash` 09:48:52 → READY 09:56:47（~8 分）；
  暖重啟 10:15:11 → READY 10:20:24（~5 分 13 秒）。v1.4.2 升級後 11:47:58 起 → health 200 11:55:43
  （~7 分 45 秒；引擎回報 `loaded in 418.0s`）；v1.4.6 升級後 15:15:06 → READY 15:20:42
  （**5m36s**）；v1.5.2 升級後 20:01:13 → READY 20:06:38（**5m25s**）；v1.6.1 升級後
  12:48:50 → READY 12:57:05（**8m15s**，`loaded in 472.2s`）；此 recipe 每次仍重讀 199G 權重，
  故非 1017 的 ~38 秒。
  容器 `dsv41-1214-exl3-tf`（兩節點）＋ `dsv41-1214-vision`（node0）。
- **量測 v1.6.1（2026-12-24，同 v1.4.2 設定，4 次中位）**：C1 **68.35**／C2 **114.9**／
  C3 **137.5**／C4 **156.15** tok/s；20K prefill **3368.1** tok/s（5.952s）；soak C=4×300s
  **110 req／0 err／0 probe mismatch／119.5 tok/s**（p50 12.255s／p95 18.786s；run1 1 個 probe
  因 thinking 512-token 預算截斷）；長 context 40K/160K **106.3／78.4** tok/s（160K 6 reps、
  變異大）；needle 194,871／942,597 tok CORRECT。
- **量測 v1.5.2（2026-12-20，同 v1.4.2 設定，4 次中位）**：C1 **66.4**／C2 **113.9**／
  C3 **135.5**／C4 **156.6** tok/s（對 v1.4.6 67.8／112.3／138.3／148.4 為 −2.1／+1.4／−2.0／+5.5 %）；
  20K prefill **3386.4** tok/s（5.920s）；soak C=4×300s **109 req／0 err／0 probe mismatch／
  118.4 tok/s**（p50 12.383s／p95 18.899s）；長 context 6 reps 中位 40K/160K **80.7／82.5**；
  needle 194,871／942,597 tok CORRECT。
- **量測 v1.4.6（2026-12-19，同 v1.4.2 設定，4 次中位）**：C1 **67.8**／C2 **112.3**／
  C3 **138.3**／C4 **148.4** tok/s（與 v1.4.2 66.6／111.5／136.8／149.6 持平）；20K prefill
  **3303.8** tok/s（6.068s）；soak C=4×300s **101 req／0 err／0 probe mismatch**／111.7 tok/s／
  p50 12.835s／p95 19.092s。長 context 同 harness（實際 40,006／159,889 tok、streaming、
  3 reps 中位）decode **97.9／94.6** tok/s、TTFT **12.920／58.970s**；官方 `tools/needle.py`
  **194,871 tok CORRECT**（74.8s）、**942,597 tok CORRECT**（617.7s）。
- **量測 v1.4.2（2026-12-17，`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off，4 次中位）**：
  C1 **66.6** ／ C2 **111.5** ／ C3 **136.8** ／ C4 **149.6** tok/s（0 error；與 v1.4 的
  65.7／109.0／138.0／149.0 持平）；同日同 harness 舊 1017 `dsv41flash` 為 70.5／121.2／145.2／157.9
  → 1214 慢 **−5.6／−8.0／−5.8／−5.3 %**（讀數隨 run 有 5–15 % 變異；上游 issue #186 報告其
  128K context 較慢，但我方長 context 量測方向相反，見下）。
  v1.4.2 重跑 gate：`gb10 smoke` DONE；kit `tools/smoke.py` 全 PASS；`tools/validate.py` text/thinking/
  tool/tool-result/image/long(21,875 tok, 7.4s) PASS、video SKIP（無 PyAV）、`concurrent == solo` FAIL 4/8
  （同上游 #160，未變）；cold prefill 20K **3411.9** tok/s（5.875s）；`prompt_reuse.py 20000` OK
  （17,328 cached = 99%）；soak C=4×300s：**96 請求／0 error／0 probe mismatch**、110.0 tok/s、
  p50 12.65s／p95 21.827s。長 context 同 harness（實際 prompt 40K／160K、streaming 扣 TTFT、3 次中位）：
  decode 1214 **98.5／88.0** vs 1017 **87.7／74.1** tok/s（1214 快 **+12.3 %／+18.8 %**），TTFT 也快
  16–23 %（與上游 #186 方向相反；詳 `docs/BENCHMARKS.md` §14.8）。v1.4 已驗：ablit 開鎖教學照做＋
  benign 17×23=391 正確。
- **已知上游 bug**：`github.com/MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` issue **#160**
  （1214 greedy 不精確：DSpark drafts 會使重複 prompt 不同；`concurrent != solo` 即使 drafts off、
  `EXPERT_TOPP` on/off 皆如此）→ `validate.py` 唯一 FAIL `concurrent == solo 4/8`、手動
  `solo_vs_solo2 6/8` 皆符合此 open bug，不是本機設定；等上游修。另 #177（prompt cache）已關閉，
  本 lane v1.4、v1.4.2、v1.4.6、v1.5.2、v1.6.1 的 prompt reuse 實測皆 99–100% PASS；v1.6.1
  重跑 `validate.py` 的 `concurrent == solo` 仍為 4/8（同 #160）。
- **備註**：`gb10 status` 的 RDMA/NET 與 KV 區塊目前空白（v1214 log 格式與舊 parser 差異；
  model/health 正常）；v1.6.1 沿用 v1.5.2 記憶體回收預設（NCCL 8 connections、arena pack
  3087 buffers／104.46 GiB／0.9 MiB slack、258 expert stacks in place 省 0.55 GiB；load 後
  available **node0 7.1 GiB／node1 9.0 GiB**，高負載測試後約 5／7 GiB）；新 opt-in（`TOOL_GRAMMAR`、
  `PREPARED_ONLY`、`VISION_ON_WORKER=auto`、`VISION_ADAPTIVE_TOKENS` 等）全未開；舊 v1.5.2
  image 與 build cache 已於 2026-12-24 清除（`docker builder prune -af`：node0 回收 12.17 GB／
  node1 回收 79.86 GB，Build Cache 0；磁碟 node0 53%／node1 45%）。若 load/多圖有壓力可設 `VISION_ON_WORKER=1` 或 `auto`。

### 5.9 `comfyui-jdaln` — Node1 唯一 ComfyUI（`:8188`）

**Stack** `~/docker-stacks/comfyui-dgx-spark/ComfyUI-DGX-Spark-Docker-opinionated/`（clone `ef7a677b`）· **Image** 自建 `comfyui-dgx-spark-docker-opinionated-comfy:latest`（ComfyUI 0.38.0、2811 node types）
**契約** 產出在 `~/Downloads/output/`；模型用 `UNETLoader` ＋ `CLIPLoader` ＋ `VAELoader`（**刻意沒有** `models/checkpoints/`，`CheckpointLoaderSimple` 空清單是正常的）· **詳細** `docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`（rev 7）

- **上游 healthcheck 是假陽性**（會 match 自己的 `sh -c` 指令列）→ 可信閘門是 `gb10-single` 對 `:8188/`
  的 loopback curl，**不要看 `docker ps` 的 health**。`ComfyUI-SAM3-DGX-Spark` 被 blacklist（其 pin 的
  `comfy-env==0.2.61` 已被 PyPI 下架，貢獻 0 個節點）；11 個 `SAM3_*` 節點其實由 ComfyUI core 提供。
- **16 個 asset profile**（`.env` 的 `COMFY_ASSET_PROFILES`）、`UPDATE_DEPS=false`、allowlist 空
  （要恢復 workflow gallery 就把 pack 名寫回 `.env`，下載是冪等的）。重建前必做
  `SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`，否則 onnxruntime 從原始碼編譯（數小時）。
- **輸出寬高必須是 16 的倍數**：1920×1080 實際送出 1920×**1088**（簡報要裁掉 8 列）。**Node0 有被動
  failover 鏡像**（`rsync -aHAX --no-o --no-g --delete` 走 CX7，~396 MB/s）——**尚未 boot 驗證**，
  真要切換得先 `gb10 stop` 再 `gb10-single use comfyui-jdaln node0`（會搶同一顆 GPU）。

## 6. 維運守則（Non-negotiables）

1. **同一顆 resolved image 必須兩節點 byte-identical**（TP2）；kit lane 以 `KIT_*_CONTAINER` 與
   `/health` 判定，不用 compose 驗證器。
2. **RoCE v2 環境變數**以 `cluster.env`／`cluster-common.sh` 的 pin 為準；
   `--disable-custom-all-reduce` 是跨節點 load-bearing，不可拿掉。
3. **`--kv-cache-dtype` 不是通則**：Qwen 系是 `fp8_e4m3`，DeepSeek 各 lane 有自己的 KV 政策。
4. **TP2 27B 的 prefix caching 永久 OFF**；其他模型不受此限。
5. **GB10 的 `nvidia-smi` 不可信**，一律看引擎 metrics。
6. **每次 TP2 開機前清 autotune cache**（見 §4.4）。
7. **Secrets 不進 repo**：`config/{cluster,standalone}.env`、`*.env`、`hf_token`、keys 全部 gitignored；
   `*.example` 才是模板。
8. **腳本風格**：LF、`#!/usr/bin/env bash`、`set -Eeuo pipefail`；本機 PowerShell 用 **pwsh7**（不用 5.1）。
9. **root 擁有的節點目錄不要用 `rm -rf`**（`eye` 無父目錄寫入權，會「假成功」）→
   用 `docker run --rm -v <dir>:/t … sh -c 'rm -rf /t/*'`；`;` 串接的 `DONE` 不算成功證據
   （要 `rc=$?; echo $rc > f`）。**刪 image 前先查自動化殘留**（例如 `/tmp/pull_watchdog.sh` 這類
   `while true` 迴圈），否則會跟它打架。
10. **Kit lane 沒有 compose，也不要幫它加**；rank 1 需要 rank 0 的 rendezvous 與相同 argv。
11. **標記版本＝兩邊都建 Release**：annotated tag 只產生 tag，Release 要分別 POST 到 Forgejo（`origin`）
    與 GitHub（`github`），body ＝ tag message 逐字。

## 7. 佈局

```text
bin/                  gb10（叢集）、gb10-single（單節點）
scripts/              cluster-{up,down,status,smoke,load}、cluster-common.sh、gb10-{boot-cluster,single-boot}、
                      cluster-compose-verify、check-git-sync.sh、bench-*（c/ctx/mm/ab/prefix-hit/1017/soak/draft-vocab）
cluster-profiles.d/   TP2 profile registry（唯一權威：8 條服務）
runtimes.d/           單節點 runtime（27b / 35b / comfyui-jdaln）
patches/              vendored runtime patch（mimo26flash；qwen38flash、eugr b12x hotfix 已封存）
state/                執行期標記（gitignored；空目錄＝正常，見下）
docs/                 部署記錄、A/B 報告、ADR、上游查核、evidence/、_archive/（舊版文件封存）
_overdue_recipe/      退役配方自帶式封存（conf + compose + patches + recipe_README；
                      **不含** image/權重；loader 永不掃描）
```

`state/` 是**執行期便利記憶層**，不是部署契約（`.gitignore` 排除整個目錄，空目錄或不存在都正常）。
標記檔：`last-runtime`（`gb10-single`）、`last-cluster-profile`（`gb10 restart` 的預設）、`boot-ready.*`、
`boot-cluster.*.pid`、`kit.*.pid`、`kit.*.rc`；TP2 在線時單機端**不該**有 `last-runtime`。

**節點側** `~/docker-stacks/`（不在 repo 內）：每個 lane 一個以 image 來源命名的 `<stack>/`
（`aeon-vllm-ultimate`、`mia-TensorFold-qwen38fn-nvfp4`、`mia-TensorFold-qwen38fn-ablit`、
`tonyd2wild-vllm-mimo26flash`、`mia-TensorFold-dsv41flash`、`comfyui-dgx-spark`），
compose 檔與 `patches/` staging 都放在該目錄內。退役的 `eugr-spark-vllm-b12x{,-deepseek,-vision,-tune}`
stacks、image 與三個 0731 checkpoint，以及 DeepSeek-V4.1-Flash-1017 的 kit、image、1017
checkpoint／Engram／cache，均已於 2026-12-17 自兩節點刪除（設定封存 `_overdue_recipe/`）；
1214 kit 同日由 `mia-TensorFold-dsv41flash-1214` 改名為 `mia-TensorFold-dsv41flash`（沿用該路徑）。
另有 `config/`（`cluster.env`／`standalone.env`／`hf_token`，全部 gitignored）、
`models/`（共用權重池，含 `hub/` 供 TensorFold 的相對 symlink 橋接）、`logs/<profile>/`（統一 log），
以及每 lane 獨立的 `~/.cache/vllm-<profile>[-cluster|-single]`。

## 8. 文件索引

| 主題 | 文件 |
|---|---|
| 量測總覽與歷史（所有 A/B、噪聲底、harness 協定） | [`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) |
| 叢集部署／非協商項、profile 資料驅動重構驗證 | [`docs/TP2_DEPLOYMENT_2026-08-30.md`](docs/TP2_DEPLOYMENT_2026-08-30.md)、[`docs/TP2_PROFILE_REFACTOR_VALIDATION_2026-09-05.md`](docs/TP2_PROFILE_REFACTOR_VALIDATION_2026-09-05.md) |
| DeepSeek 0731 vLLM 配方（**2026-12-17 已退役**） | [`_overdue_recipe/README.md`](_overdue_recipe/README.md)、[`docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`](docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md)、[`docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md`](docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md) |
| 同 image 調優（E0–E5／V0–V5）、NVFP4 spec-decode | [`docs/DEEPSEEK_TUNE_AB_2026-10-06.md`](docs/DEEPSEEK_TUNE_AB_2026-10-06.md)、[`docs/DEEPSEEK_VISION_TUNE_AB_2026-10-07.md`](docs/DEEPSEEK_VISION_TUNE_AB_2026-10-07.md)、[`docs/DEEPSEEK_NVFP4_SPECDECODE_AB_2026-10-08.md`](docs/DEEPSEEK_NVFP4_SPECDECODE_AB_2026-10-08.md) |
| qwen38flash（部署／draft 詞表／TensorFold） | [`docs/QWEN38_FLASH_NEXT_TP2_COMPOSE_2026-09-20.md`](docs/QWEN38_FLASH_NEXT_TP2_COMPOSE_2026-09-20.md)、[`docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`](docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md)、[`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`](docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md) |
| MiMo／1017 選型 | [`docs/MIMO26FLASH_TP2_2026-10-03.md`](docs/MIMO26FLASH_TP2_2026-10-03.md)、[`docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md`](docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md) |
| ComfyUI 部署／遠端使用指南 | [`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`](docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md)、[`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`](docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md) |
| 上游查核（deepseek／vision／27B·35B） | [`docs/DEEPSEEK_UPSTREAM_REVERIFY_2026-09-30.md`](docs/DEEPSEEK_UPSTREAM_REVERIFY_2026-09-30.md)、[`docs/QWEN_27B_35B_UPSTREAM_REVERIFY_2026-09-30.md`](docs/QWEN_27B_35B_UPSTREAM_REVERIFY_2026-09-30.md) |
| **27B/35B 換代 0.33 ＋ drafter A/B ＋ 決策與清理** | [`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`](docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md) |
| **27B/35B 升 aeon 0.35.0 ＋ 35B 換 AEON4 Qwen4-35B-A3B（1M×8）** | [`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`](docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md) |
| **`aeon` 多模態＝client 端宣告**（dsh／OpenCode／hermes） | [`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`](docs/CLIENT_VISION_CAPABILITY_2026-11-26.md) |
| ADR：27B prefix caching、舊版 README 備份 | [`docs/ADR_2026-09-01_prefix_caching_dflash2.md`](docs/ADR_2026-09-01_prefix_caching_dflash2.md)、[`docs/_archive/README_ARCHIVE_2026-12-09.md`](docs/_archive/README_ARCHIVE_2026-12-09.md)（本次重寫前）、[`docs/_archive/README_ARCHIVE_2026-10-22.md`](docs/_archive/README_ARCHIVE_2026-10-22.md)（v1.x） |
| **DeepSeek-V4.1-Flash-1017（Mia TF Zig + EAQ v1 + ABLIT；2026-12-17 已退役）** | [`_overdue_recipe/README.md`](_overdue_recipe/README.md)、[`handoff.md`](handoff.md) `## 2026-12-09`／`## 2026-12-17`、[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) §13 |
| **1214 新 lane（EXL3 v3 2.9bpw + drowzeys ABLIT）** | [`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`](docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md)、[`handoff.md`](handoff.md) `## 2026-12-17`、[`docs/BENCHMARKS.md`](docs/BENCHMARKS.md) §14 |
| 交接與逐 session 證據 | [`handoff.md`](handoff.md)、[`AGENTS.md`](AGENTS.md) |
| 節點側工作區規則（`~/Downloads/gb10-workspace/`） | [`docs/space-rules.md`](docs/space-rules.md)（節點副本為權威、此處為 byte-identical 鏡像）；一致性檢查 `scripts/check-space-rules.sh` |

## 9. 更新記錄（History）

只記**對外可觀察或對運維有意義**的變更；每個版本的完整 commit 清單見對應 tag 的 annotated message。

| 版本 | 日期 | 重點 |
|---|---|---|
| **v2.8.0（未 tag，續八）** | 2026-12-24 | **`qwen38fn-nvfp4`／`qwen38fn-ablit` 上游與官方 sampling 查核**：kit main 仍等於 pinned `dc05c912`（無新 commit/tag）；registry `latest`=`zig-db28187-f3e1300f4f62`（digest `e188128d…`、`tf.patches=f3e1300f4f62`、2026-10-08）較本地建置 `3dfe459421d5`（2026-12-09）舊；NVIDIA `fc694b54`／dealignai `be794b99` 皆仍最新、generation_config/config/template match。官方 Qwen3.8-Flash-Next 模型卡（rev `812d96e`）thinking `T1.0/top_p0.95/top_k20/min_p0.0/presence0.0/rep1.0`、instruct `T0.7/top_p0.80/top_k20/min_p0.0/presence1.5/rep1.0`；checkpoint `generation_config` 已符合 thinking set、引擎無 server sampling flags、instruct 由 request 帶。兩 lane 短測（各 boot 1m35s）：`aeon`、thinking 預設／off、官方 instruct 六鍵（HTTP 200）、tool call 200；無設定變更；`dsv41flash` 已還原在線（18:04:23） |
| **v2.8.0（未 tag，續七）** | 2026-12-24 | **`mimo26flash` 模型 preprocessor＋官方 sampling 跟進**：HF `XiaomiMiMo/MiMo-V2.6-Flash-MOPD` rev `2479e2d0`→`a4e75e0c` 只改 `preprocessor_config.json`（min_pixels 3136→8192、max_pixels 12845056→8388608、ImageNet mean/std）與 `README.md`，權重/config/dflash 不變；兩節點檔案與 `SHA256SUMS`（154 行）更新，`gb10 verify-models` 154/154 OK；官方 model card／vLLM recipe 僅建議 `temperature=1.0`、`top_p=0.95`，TP2 recipe 加 `repetition_penalty=1.05`，無官方 top_k／min_p／presence_penalty 建議值（維持 vLLM 預設）；`mimo26flash.conf` override 明示三鍵；image `sm121-v11-dflash2` digest `4def0ef6…` 未變（上游 recipe 只動 toolcap proxy；node0 RepoDigests 以 no-op pull 補回）；驗證 boot 15m11s、image gate／compose-verify PASS、plain/tool 200、bench-mm image/audio/video PASS；補作全套重跑（17:02–17:52）：C1–C8 **28.5/35.1/36.6/46.1/55.2/63.4/65.0/67.3**（Σ **397.2**，10-22 408.2 −2.7%，T=1.0 變異）、245K prefill **722.5**、needle 245K exact、soak **127 req／0 err／0 probe mismatch／58.6 tok/s**；`dsv41flash` 已還原在線（17:51:56） |
| **v2.8.0（未 tag，續六）** | 2026-12-24 | **`27b` 跟進上游 2026-12-17 generation_config 更新**（HF `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` rev `2800b09d1f7a`：`repetition_penalty` 1.05→1.0，>1 可能破 tool-call XML；權重／config／tokenizer 不變）；`cluster-profiles.d/27b.conf` `EXTRA_ARGS` 與兩節點 `docker-compose-27b-single.yml`（sha256 `2ad1925a…`、備份 `.bak-20261224-sampling`）加官方 `--override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}'`；27b 合約（262144×8、GMU 0.85、prefix cache OFF、DFlash2 n=7、無 YaRN）不變；27b TP2（3m50s）`cluster-compose-verify` PASS、`gb10 smoke` DONE、預設取樣 plain／tool 200，single node0（5m36s）／node1（4m55s）args／log／tool PASS；補作全套：C1–C8 cluster Σ **1012.2**（43.5/82.0/113.2/122.0/143.9/166.4/170.2/171.0，舊取樣 +11.5%）／single Σ **705.1**（30.0/56.4/73.0/83.8/100.0/109.5/104.9/147.5，+9.2%）、245K prefill **695.9／389.3**、needle 兩者 exact、soak **63.1（cluster r2，61 req 0/0）／45.5（single，44 req 0/0）tok/s**；image `b6fefb13…` 無更新；測試後 `dsv41flash` 已還原在線 health 200 |
| **v2.8.0（未 tag，續五）** | 2026-12-24 | **`dsv41flash` 升級 Mia kit 官方 v1.6.1**（`1035d447827b`；v1.6.0→v1.6.1，patches 0001–0135 新增 0119–0135：session crash、prefill 計時、cancel replay prefill、body deadline、tool grammar、tool_choice none strip DSML、prepared cache／`PREPARED_ONLY`、Engram in-place、vision single-copy、opt-in FP8 MoE prefill、bit-exact C=1 decode turbo、Anthropic system-reminder、graph capture resilience、wide-capture stream isolation、`VISION_ON_WORKER=auto`；multi-stage Dockerfile）；`local.sh` 不變、`prepare.sh` 31m06s 重建 image `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`（25.1／51.5 GB，−1.8 GB；舊 v1.5.2 image 已於同日從兩節點刪除；HF 權重未變）；boot 8m15s、load 後 available 7.1／9.0 GiB；gate 全過（`validate.py` 僅 `concurrent == solo` 4/8，#160 仍在；`vision_order` 22/22、`anthropiccheck` 7/7）；C1–C4 4 次中位 **68.35/114.9/137.5/156.15**、20K prefill **3368.1**、soak 重跑 **110 req／0 err／0 probe mismatch／119.5 tok/s**（run1 1 個 probe 被 thinking 512-token 預算截斷）、needle 194,871／942,597 tok CORRECT、長 context 40K **106.3**／160K 6 reps 中位 **78.4**（變異大列觀察）；`dsv41flash` 在線 health 200 |
| **v2.8.0（未 tag，續四）** | 2026-12-20 | **`dsv41flash` 升級 Mia kit 官方 v1.5.2**（`f8a36308`；v1.5.0→v1.5.2，patches 0001–0118 新增 0111–0118：RoCE extended verbs/inline、L2PF skip_ix、Engram io_uring 硬化、tool_choice none 保留 prompt tools、image swap preimage snapshot、巢狀 DSML、先送 decode 再 finals、vision read deadline、vision fail-fast；v1.5.2 記憶體回收預設 `ENGINE_NCCL_TRIM`／`ENGINE_MALLOC_TUNING`／`ARENA=pack`／`EX_STACKS`／`STREAM_LAZY`）；`local.sh` 不變、`prepare.sh` 36m46s 重建 image `tensorfold-dsv41:dsv41-mul1-tp2-d8a2bd6625aa`（舊 v1.4.6／v1.4.2 image 已於同日從兩節點刪除，各節點只留 v1.5.2 image；HF 權重皆未變）；boot 5m25s、load 後 available **7.3／9.1 GiB**（v1.4.6 5.8／6.7）；gate：`gb10 smoke`／`tools/smoke.py`／`toolcheck`／`anthropiccheck`（7/7）／`prompt_reuse`／`vision_order` 22/22／`concurrent_check` 4/4 PASS，`validate.py` 僅 `concurrent == solo` 4/8（#160 仍在）；C1–C4 4 次中位 **66.4/113.9/135.5/156.6**（C4 +5.5%）、20K prefill **3386.4**（+2.5%）、soak **109 req／0 err／0 probe mismatch／118.4 tok/s（+6.0%）**、needle 194,871／942,597 tok CORRECT；長 context 6 reps 中位 40K/160K **80.7/82.5**（低於 v1.4.6 97.9/94.6、變異大待 A/B）；`dsv41flash` 在線 health 200 |
| **v2.8.0（未 tag，續三）** | 2026-12-19 | **`dsv41flash` 升級 Mia kit 官方 v1.4.6**（`fc5cc7fc`；patches 0001–0110，新增 0094–0110 修 Engram resume crash／PFD FP8 scratch race／vision retry／prediction capability／DSML tool params／top-k MAXEPT 31→45／EXL3 L2 hints 等；v1.4.6 記憶體 guardrails 與 lifecycle 強化）；kit checkout v1.4.6、`local.sh` 不變（sha256 `1241ca53…`）、`prepare.sh` ~35m50s 重建 image `tensorfold-dsv41:dsv41-mul1-tp2-b8fada8cbca9`（舊 v1.4.2 image 暫留兩節點 rollback；zerozik 新 rev 僅文件、overlay 權重不變）；boot 5m36s；gate 重跑：`gb10 smoke` DONE、`tools/smoke.py` 全 PASS、`validate.py` 僅 `concurrent == solo` 4/8（上游 #160）、`prompt_reuse` OK、`vision_order` 22/22；C1–C4 4 次中位 **67.8/112.3/138.3/148.4**（與 v1.4.2 持平）、20K prefill **3303.8**、soak **101 req／0 err／0 probe mismatch**／111.7 tok/s；長 context 同 harness 40K/160K decode **97.9/94.6**（TTFT 12.920／58.970s；v1.4.2 98.5/88.0）、官方 needle 194,871／942,597 tok 皆 **CORRECT**；新 opt-in 全未開；`dsv41flash` 維持在線 health 200 |
| **v2.8.0（未 tag，續二）** | 2026-12-19 | **35b 跟進官方 Sampling 更新**：`--override-generation-config` 換成 `temperature 0.6 / top_p 0.95 / top_k 20 / min_p 0.0 / presence_penalty 0.5 / repetition_penalty 1.0`；同步 cluster profile 與兩節點 single compose（`b3260ee4…`）；35b cluster＋single node0/node1 reboot、compose-verify、smoke、tool 全 PASS；已用新 sampling 重跑 C1–C8/prefill/needle/soak（cluster Σ 2216.0／single 1762.6；舊取樣基線 2177.8／1591.6）；image `b6fefb13…`／drafter `c5a9152…`／weights 未變；測試後已還原 `dsv41flash` 在線（13:36:48 READY、health 200） |
| **v2.8.0（未 tag，續）** | 2026-12-17（晚） | **`27b`/`35b` 升 aeon-vllm-ultimate 0.35.0**：35b 換 **AEON4 Qwen4-35B-A3B LIBERATED NVFP4**（`143463c…`）＋ `incoai/Qwen4-35B-A3B-DFlash2`（`c5a9152…`），契約 **1M × 8**、GMU 0.80、prefix caching ON、官方 Qwen4 flags（block-size 2304 / flashinfer_cutlass / engram disk offload / async-scheduling / qwen4 parsers / repetition_penalty 1.0 / DFlash2 depth schedule / FP8 lm heads）；27b 模型與參數不變（262K × 8、GMU 0.85、prefix cache OFF）；兩模式共用統一 0.35 slim image；四種 lane 冷啟 3–5 分、smoke/tool/vision/acceptance PASS、無 ERROR；C1–C8（Σ：27b cluster 907.5／single 645.7、35b cluster 2177.8／single 1591.6）、245K/1M prefill、needle @50%（35b 245K/1M exact）、C=4×300s soak 全 0 error；舊 0.33 images 與舊 35b 權重已於驗證後移除；收工全部 lane 已停 |
| **v2.8.0（未 tag）** | 2026-12-17 | **`dsv41flash` 上線**：DeepSeek-V4.1-Flash-1214 EXL3 v3 2.9bpw（Mia v3 @ `deadcf39`）＋ drowzeys 1214 Keys overlay（zerozik EXL3 graft，104 tensors L10–35）＋ Mia v1214 recipe；舊 1017 兩條 `dsv41flash`／`dsv41flash-256k8` 保留。同日升級官方 **v1.4.2**（`e3eaf5b8`；patches 0001–0093）／image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`，gate 重跑通過（smoke／validate 同 #160 4/8）；4 次中位 C1–C4 **66.6/111.5/136.8/149.6**（與 v1.4 持平）、20K prefill **3411.9**、prompt reuse 99%、soak 96 req／0 err、長 context 40K／160K 1214 反比 1017 快 +12.3 %／+18.8 %（與 #186 方向相反）、ablit ✓；已知上游 issue #160（greedy 非精確／concurrent != solo）與 #186（1214 長 context 較慢，仍 open）；**同日退役 `deepseek`／`deepseek-vision`／`deepseek-nvfp4`（含 `-tune`）**，封存 `_overdue_recipe/` 並刪除兩節點 image／weights／cache（每節點 ~520 GB）；**同日再退役 DeepSeek-V4.1-Flash-1017 兩條 `dsv41flash`／`dsv41flash-256k8`**（封存 `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_…_20261217/`，刪除兩節點 image／1017 body／Engram／kit／cache）；僅保留 1214，並將 1214 lane 名由 `dsv41flash-1214` 改為 `dsv41flash`（kit 目錄同步改名為 `mia-TensorFold-dsv41flash`）；服務 lane 11 → **6** |
| **v2.7.0** | 2026-12-09 | **`qwen38fn-ablit` 上線**（dealignai 去審查權重 `be794b99`，MTP 本地重打包 FP8／逐 expert）＋ `scripts/mtp-repack-qwen38fn.py`；`cluster-status` 對 kit lane 顯示 `model:`（原本永遠 `<none>`）與引擎宣告的 `sampling`／`drafts`；snapshot gate 容忍 index `total_size` 的 metadata 漂移（473 B／135 GB）。服務 lane 9 → 10 |
| **v2.6.1** | 2026-12-09 | **`qwen38fn-nvfp4` 升級**到上游 `dc05c912`（lane 由 `qwen38flash-tensorfold` 改名，為未來的 uncensored/ablit 變體留命名空間）（patches 0010–0012：full prompt cache 下 `endPass` segfault、跨 rank admission 不一致、rank0 長 batch 記錄）＋ 本地重建 image（tf.patches `3dfe459421d5`；published `57a020c8d666` 與此 patch set 不符）。**`qwen38flash`（vLLM）退役**：conf 與 `patches/qwen38flash/` 封存 `_overdue_recipe/`，image/cache 刪除；服務 lane 10 → 9 |
| **v2.6.0** | 2026-12-09 | **1017 兩條 lane 換配方**：Mia TensorFold **Zig**（`c7f2b851`）＋ **EAQ v1 2.9bpw** ＋ **ABLIT=1**，取代退役的 `dsv41flash-exl3-vllm`（vLLM kit）與 `dsv41flash-tensorfold`（Python TF 0.6.0，封存 `_overdue_recipe/`、權重／image 已刪）。新 lane：`dsv41flash`（1M×4）／`dsv41flash-256k8`（256K×8），只差 `CONTEXT`/`PARALLEL`/`MAX_TOKENS`（官方取樣 temp 1.0、top_p 1.0、top_k 20；max_tokens 262144／65536）；實測 C1 97.3→C4 176.9、256K C1 97.7→C8 **187.5**、200K prefill **2,414.9**、重送快取 198,656 tok；node0 省 335 G、node1 省 358 G |
| **v2.5.0** | 2026-11-28 | **0.33 單節點補測收束**：27B single 首次完整 C1–C8（Σ **583.4**；同 drafter 對 0.29 = **−9.3 %**，同時修正「單節點反而變好」的跨代誤讀）、35B single 第二次 boot（兩 boots **parity +0.2 %**，1694.0 vs 1690.6）；**修掉 35B single 開不起來的過期 0.29 `flash_attn` bind**（兩節點 compose `0f4a9c7f…` → `b255c216…`、`compose config` 兩端 OK，node0／node1 皆實 boot 驗證）；bench harness mode `0644` → `0755` |
| **v2.4.0** | 2026-11-27 | **27B 也遷入 aeon 0.33**（operator decision，接受 TP2 Σ −9.9 % 的 decode 取捨換引擎世代與 prefill +12.8 %）；**27B drafter 升級 z-lab → AEON DFlash2 ＋ `draft_sample_method=probabilistic`**（TP2 Σ 857.6→978.3 = **+14.1 %**、single 487.1→643.4 = **+32.1 %**；單開 probabilistic 就 +16.3 %）；單節點 image 收斂回單一 `AEON_IMAGE`；**0.29 世代與所有 A/B lane 退場**（image＋cache＋compose＋repo conf，兩節點回收 **~175 GB**，回滾改為需重新 pull）；記錄廠商 TP=2 席位（1M/YaRN/16 seqs/0.70）**刻意不採用** |
| **v2.3.0** | 2026-11-27 | **35B 升 aeon 0.33**（TP2 `2026-11-23`／single `2026-11-25`，per-lane `AEON_IMAGE_35B`）、**27B 維持 09-18**（0.33 decode Σ −8.2 %、C1 −16 %，prefill +12 %）；同 session 四臂 A/B（35B Σ −3.1 %／−1.3 %、C1 +12 %）；**stack 目錄改名 `aeon-vllm-ultimate`、權重移入共用池**、補 `SHA256SUMS`（`verify-models` 變成真 gate）、修掉 node1 的 27b single 三個已封存 patch bind；新增 `scripts/bench-sweep.sh`；量到本 lane **A/A 漂移 ~8 %** |
| **v2.2.0** | 2026-11-05 | 三條 DeepSeek lane（＋A/B tune lane）image 由 `nightly-20261006` 升到 **`nightly-20261102`**；`IMAGE` 改不可變 dated tag、雙節點 digest 重 pin；跨越 eugr「B12X 併入 FlashInfer」分界（kernel 來源改 FlashInfer `9873d7a3…`）；`deepseek-nvfp4` 的 draft-MXFP4 hotfix re-pin；**C1–C8 ×3 以 2–3 boots 複驗**（Σ 686.5／536.1／729.5，皆在 ±1 % 內）、prefix-hit 40.0×／44.1×／48.4× 逐字一致、garble 3/3、262K、影像全過；**KV 容量 +17.8~27.8 %**（GMU 未動）；舊世代設定封存 `_overdue_recipe/…nightly-20261006_20261105/`、舊 image 與三個退役 checkpoint 刪除（兩節點合計回收 ~1 TB） |
| **v2.1.0** | 2026-10-22 | **全 lane 補齊 C1–C8**（10 條 TP2 ＋ 27B/35B 單節點）、`bench-c.sh` 新增 `BENCH_THINKING`、**修 `gb10-single` 假 READY**（kit lane 未被視為 TP2）、README 現役改以 `gb10 status` 為準 |
| **v2.0.0** | 2026-10-22 | **README v2 佈局**：整合同模型新舊數據、單一「現役」來源、新增本 History；詳細量測歷史移入 `docs/BENCHMARKS.md`；v1.x README 封存 `docs/_archive/`。**無 runtime／CLI 行為變更。** |
| v1.9.0 | 2026-10-22 | 新 lane `qwen38flash-tensorfold`（TensorFold TP2，與 `qwen38flash` 共用 checkpoint、對等 lane）；`LAUNCH_STYLE=kit` 第三例；`scripts/bench-soak.py`；A/B decode 287.2 vs 157.6、冷啟 1m53s vs 13m58s |
| v1.8.0 | 2026-10-20 | 1017 兩條 lane（`dsv41flash-exl3-vllm`／`dsv41flash-tensorfold`）＋ 通用 `LAUNCH_STYLE=kit`／`SERVED_MODEL`／`EXTRA_MODEL_DIRS`；兩條皆 `SPEC_METHOD=none` |
| v1.7.0 | 2026-10-14 | 新 lane `comfyui-jdaln`；`comfyui`(aeon) 與 `minimaxh3` 退役、`minimax-h3-sglang` 清除；Node0 failover 鏡像（CX7）；修 `gb10-single-boot` 假 READY；輸出改 `~/Downloads/output/` |
| v1.6.0 | 2026-10-09 | 兩次**配方繼承**（`deepseek`、`deepseek-vision` → eugr b12x ＋ ablit）；退役配方改為自帶式 `_overdue_recipe/` 封存 |
| v1.5.0 | 2026-10-08 | 新 lane `deepseek-nvfp4`（Phase 1–3）；seccomp/io_uring、`safetensors` loader、DSpark draft MXFP4 hotfix；NVFP4 KV 負結果 |
| v1.4.1 | 2026-10-07 | 同 image 調優：DeepSeek E5 promote（+12.9 %／+4.5 pp／prefix 7.6×）、Vision V3 promote；新增 A/B harness 與 `-tune` 實驗 lane |
| v1.4.0 | 2026-10-05 | 新 lane `mimo26flash`（MiMo V2.6 Flash MOPD）；變體 A/B 定案 **MXFP4** |
| v1.3.4 | 2026-09-30 | 上游再查核：deepseek／vision 與 27b／35b 的 image 與權重來源皆為最新 |
| v1.3.3 | 2026-09-29 | DSV4.1-Flash EXL3 選型查核；`gb10 restart` fallback 修正；現役切回 `deepseek` |
| v1.3.2 | 2026-09-29 | docs-only：README deployed-services 表與 qwen38flash 過期事實校正 |
| v1.3.1 | 2026-09-29 | qwen38flash 對齊上游；deterministic greedy 預設；bench 協定明文化 |
| v1.3.0 | 2026-09-29 | main 上的官方穩定標記 |
| v1.2.0 | 2026-09-13 | README 新增已部署服務與最新 image benchmark 表 |
| v1.1.0 | 2026-09-10 | `gb10`／`gb10-single` 的 `use`/`start` 改為背景 boot |
| v1.0.0 | 2026-09-10 | `keystone` 併入 `main`（canonical runtime line，unrelated histories 合併） |