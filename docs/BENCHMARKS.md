# BENCHMARKS — 量測總覽與歷史

本檔是 `README.md` 的**詳細數據附錄**：README 只留每個模型最新一次量測，這裡保留完整表格、
A/B 對決、噪聲底、量測協定與歷史數字。舊版 README 另存於
[`docs/_archive/README_ARCHIVE_2026-12-09.md`](_archive/README_ARCHIVE_2026-12-09.md)（v2.5.0 時代）與
[`docs/_archive/README_ARCHIVE_2026-10-22.md`](_archive/README_ARCHIVE_2026-10-22.md)（v1.x）。

**最後整理：2026-12-09（v2.6.0）。** 表格後的日期＝該次量測日期，不是文件更新日期。
**章節分「現行」與「歷史」**：歷史章節保留原始數字與決策，**不可當成現行 lane 的效能引用**。

---

## 0. 怎麼讀這些數字

**噪聲底（決策門檻）**

| 指標 | 可重現噪聲底 | 來源 |
|---|---|---|
| decode（`bench-c`，固定 400 tok） | **±7 %** | 2026-10-06/08 DeepSeek campaign |
| prefill（`bench-ctx`，`BENCH_COLD=1`） | **±8 %** | 同上 |
| 32K 冷 prefill | **結構性噪聲 ±23 %**（跨 boot 1783–2234 tok/s） | 2026-10-09 vision 對決 |
| boot-to-boot（同一設定兩次開機） | qwen38flash lane 實測 normalized **0.80–1.32** | 2026-10-21 draft 詞表 A/B |

小於噪聲底的差異**不是結果**。跨**取樣模式**（greedy／temperature／fixed-seed）或跨
**prefix-caching 狀態**的數字不可直接互比。

**Harness 對照**

| 工具 | 用途 | 關鍵旗標 |
|---|---|---|
| `scripts/bench-c.sh <C> [MAX_TOKENS]` | 併發 decode | `BENCH_IGNORE_EOS=1`（每 stream 恰好 N tok）、`BENCH_DETERMINISTIC=1`（temp 0 + seed） |
| `scripts/bench-ctx.sh <NUM_WORDS> [MAX_TOKENS]` | prefill | `max_tokens=1`＝純 prefill；`BENCH_COLD=1`＝每次加唯一 nonce（避免 prefix cache 直接命中） |
| `scripts/bench-mm.sh [NUM_IMAGES] [C] [MAX_TOKENS]` | 圖片 | `BENCH_COLD=1`；`MM_IMAGE=` 可覆寫測試圖 |
| `scripts/bench-ab.sh` / `ab-setcell.sh` / `ab-run-cell.sh` | 單旋鈕 A/B cell | 逐格套用 → 重啟 → 量測 |
| `scripts/bench-ab-deepseek.sh` | DeepSeek 全 recipe A/B | C1..C8 ×3 中位數、cold prefill、engine diag、自動 Δ |
| `scripts/bench-prefix-hit.sh` | 暖前綴命中探針 | 三輪輸出比對（`PREFIX-OK`） |
| `scripts/bench-1017.py` | 1017 兩條 lane | `prefill`／`conc`／`tools`／`soak`，輸出 JSONL 證據 |
| `scripts/bench-soak.py` | 長時間高併發 | 混短/3k/12k prompt、每 10 請求一次 exact-token probe、per-request JSONL |
| `scripts/bench-draft-vocab.py` | draft 詞表 A/B | 英文控制組、`ignore_eos`、`--reps 6`、`/metrics` acceptance 差值 |
| `scripts/bench-multiturn.sh` | 多輪穩定 | 每輪檢查 `finish=stop` 且內容非空 |

**三欄對照法**（2026-10-06 DeepSeek 舊配方）：`改動前（單次）` → `改動前 E0（中位×3）` →
`改動後（中位×3）`。只有 **E0 ↔ 改動後** 是同 harness、可直接相減；`—` 表示當時沒測。

**Σ 的定義**：八段中位數**相加**（C1…C8），不是平均。`Δ accept` 一律取**逐格 delta 的中位數**
（「差的中位數」≠「中位數的差」，兩者都對、不可混用）。

---

## 1. Lane 索引

### 1.1 現行 lane（2026-12-09）

| lane | 最新量測 | 本檔章節 | 證據 |
|---|---|---|---|
| `27b` / `35b` | **2026-12-17（0.35.0 升級＋35b 換 AEON4 Qwen4-35B-A3B；功能／結構驗證，完整 C1–C8 待補）** | **§15（現行）**＋§2（0.33 歷史基線） | `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`、`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` |
| `deepseek` | 2026-11-05（image bump） | §3.2、**§12** | `docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`、`docs/evidence/deepseek-b12x-recipe-ab-2026-10-09/`（舊 image）＋ §12（新 image） |
| `deepseek-vision` | 2026-11-05（image bump） | §4、**§12** | `docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md`、`docs/evidence/vision-b12x-recipe-ab-2026-10-09/`（舊）＋ §12 |
| `deepseek-nvfp4` | 2026-11-05（image bump） | §5、**§12** | `docs/DEEPSEEK_NVFP4_SPECDECODE_AB_2026-10-08.md`、`docs/evidence/nvfp4-ab-2026-10-08/`（舊）＋ §12 |
| `qwen38fn-nvfp4`（原名 `qwen38flash-tensorfold`） | 2026-10-22 | §7 | `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` |
| `qwen38fn-ablit`（dealignai 去審查） | 2026-12-09（快檢，未跑 bench harness） | §7b | 本檔 §7b |
| `mimo26flash` | 2026-10-22（warm 補測） | §8 | `docs/MIMO26FLASH_TP2_2026-10-03.md` |
| **`dsv41flash` / `dsv41flash-256k8`**（**DeepSeek-V4.1-Flash-1017**；**2026-12-17 退役**） | 2026-12-09 | §13 | 本檔 §13（C1–C8 全掃、200K prefill、快取、DSpark 深度 A/B）；僅供歷史對照 |

### 1.2 歷史／已退役（保留原始數字，勿當現行引用）

| 項目 | 量測日期 | 本檔章節 | 說明 |
|---|---|---|---|
| `dsv41flash-exl3-vllm` / `dsv41flash-tensorfold` | 2026-10-20／21 | §9 | **2026-12-09 退役**（vLLM kit／Python TF 0.6.0），由 §13 取代 |
| `qwen38flash`（vLLM） | 2026-10-21 | §6 | **2026-12-09 退役**，由 `qwen38fn-nvfp4`（§7）承接 |
| `deepseek` 舊配方（官方 fp8 ＋ Anemll） | 2026-10-06／07 | §3.1 | 2026-10-09 配方繼承，封存 `_overdue_recipe/` |
| `27b` / `35b` 首發、`mimo26flash` 首發 | 2026-09-19／10-03 | §2.2、§8.2 | 協定不同（2048 tok／非定長），不可與現行互比 |
| 已評估、未採用（DSV4.1-Flash EXL3 等） | 2026-09-29 | §10 | 選型記錄 |
| 證據檔位置總表 | — | §11 | JSONL／log 路徑 |

**量測覆蓋範圍**：9 條現行服務 lane ＋ 27B/35B 單節點都有完整 C1–C8（2026-10-22 補測；§2.1、§2.2）。
**四種協定不可互比**：① `27b`/`35b`/`qwen38fn-nvfp4`/`qwen38fn-ablit`/`mimo26flash` = `ignore_eos`
400 tok、預設取樣；② **現行 1017（§13）** = 固定 200 tok、temp 0、thinking off；③ 退役 1017（§9）=
`ignore_eos` 250 tok、temp 0；④ 2026-09-19 舊記錄 = 2048 tok、非定長。

---

## 2. `27b` / `35b` — Qwen 27B / 35B-A3B NVFP4

### 2.1 全掃（2026-10-22；`BENCH_IGNORE_EOS=1`、400 tok、warm）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| 27B cluster | 41.0 | 57.2 | 82.8 | 91.1 | 101.0 | 144.2 | 131.7 | **170.3** |
| 35B cluster | 125.5 | 221.4 | 290.6 | 311.9 | 355.4 | 387.7 | 414.0 | **471.8** |
| 27B single（node0） | 22.3 | 33.3 | 45.4 | 61.2 | 59.3 | 69.1 | 76.2 | **101.2** |
| 35B single（node0） | 93.5 | 160.4 | 187.9 | 204.3 | 230.7 | 257.7 | 304.2 | **346.6** |

8/8 格 `any_errors=0`。cluster↔single 比值：27B **1.68×**、35B **1.36×**（C8）。
boot（`gb10 use`／`gb10-single use` → `/health`）：27b cluster **250 s**、single **5m43s**；
35b cluster **386 s**、single **7m06s**。C6 > C7（27B cluster）屬噪聲。
證據：node0 `~/docker-stacks/logs/{27b,35b}/bench-c-{full,single}-2026-10-22.txt`。

> 2026-09-19 的 single 量測是在 **node1** 跑的（35B），本次兩者都在 node0；同型硬體，差異應在噪聲內。
> 舊表用 `MAX_TOKENS=2048` 非定長，與上表不可直接相減。

### 2.2 首發記錄（2026-09-19；`bench-c` `MAX_TOKENS=2048`、非定長）

Image `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-09-18-v0.29.0-omni`；
245k prefill 用 `bench-ctx.sh 245000 1`（`max_tokens=1` 純 prefill）。

| C | 27B single | 27B cluster | speedup | 35B single | 35B cluster | speedup |
|---|---|---|---|---|---|---|
| 1 | 23.8 | 46.1 | 1.94× | 76.2 | 120.6 | 1.58× |
| 2 | 36.6 | 76.8 | 2.10× | 115.5 | 177.4 | 1.54× |
| 3 | 54.4 | 87.9 | 1.62× | 148.2 | 218.5 | 1.47× |
| 4 | 80.3 | 105.3 | 1.31× | 198.6 | 291.6 | 1.47× |
| 8 | 117.2 | **172.7** | 1.47× | 262.7 | **416.4** | 1.59× |
| 245k prefill (tok/s) | 348.7 | 611.5 | 1.75× | 2580.1 | 3951.9 | 1.53× |

**回歸實 boot（2026-10-21，`74ca594` 之後）**：27b READY **261 s**、35b **380 s**；兩者
`gb10 smoke` HTTP 200、`bench-c 1` 0 error（27b 34.5／35b 93.9 tok/s）。

> **FlashInfer autotune cache 死鎖（已自動化）**：持久化的 `file_key` 內含 `tp_rank`/`ep_rank`/`cluster_rank`，
> 而 vLLM 只在 world rank 0 存檔再把該檔 broadcast 給所有 rank → follower 用 rank-local key 永遠 miss →
> 兩 rank 要 benchmark 的 tactic 數不同 → 每 tactic 的 `dist.all_reduce` 死鎖（rank0 高 GPU spin-wait、
> rank1 閒置、`/health` 永不 ready）。`scripts/cluster-up` 每次 boot 前呼叫 `ensure_autotune_cache_reset`；
> `AUTOTUNE_CACHE_POLICY=off` 僅供診斷。單節點 runtime 另用 `~/.cache/vllm-<profile>-single`。
>
> **27B 冷啟可達 ~40 min** → `27b.conf` 覆寫 `HEALTH_TIMEOUT=3600`
> （`docs/ISSUE_27B_BROKEN_2026-09-18_IMAGE_2026-09-19.md`）。

### 2.3 aeon 0.33 image bump（2026-11-26；`bench-sweep.sh`，每格 3 reps 中位）

四臂：兩條 lane × 兩種部署模式；舊 09-18 與新 0.33 **在同一個 session** 量測。
完整證據、gate、排除過程見 `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`。

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 245K prefill |
|---|---|---|---|---|---|---|---|---|---|---|
| 27B cluster 09-18 (boot1) | 42.1 | 68.6 | 81.2 | 112.5 | 122.1 | 133.0 | 157.9 | 172.4 | 889.8 | 606.5 / 611.9 |
| 27B cluster 09-18 (boot2) | 35.6 | 61.3 | 83.8 | 97.9 | 118.7 | 123.4 | 145.0 | 159.7 | 825.4 | 621.0 / 625.3 |
| **27B cluster 0.33** (boot1/boot2) | 34.3 / 30.7 | 58.0 / 63.7 | 78.4 / 76.1 | 104.7 / 101.3 | 105.7 / 119.6 | 130.0 / 121.3 | 137.6 / 131.7 | 143.5 / 137.1 | **792.2 / 781.5** | 685–699 |
| **Δ 27B cluster** | −16.4 % | −6.3 % | −6.3 % | −2.1 % | −6.4 % | −2.0 % | −11.1 % | −15.5 % | **−8.2 %** | **+12.4 %** |
| 35B cluster 09-18 | 109.8 | 204.3 | 280.1 | 322.4 | 400.5 | 399.3 | 428.4 | 494.9 | 2639.7 | 3983 / 4014 |
| **35B cluster 0.33** (run1/run2) | 123.8 / 147.0 | 190.1 / 209.5 | 258.9 / 266.7 | 318.2 / 303.4 | 371.0 / 328.4 | 395.8 / 414.5 | 411.8 / 444.5 | 472.6 / 459.8 | **2542.2 / 2573.8** | 4171 / 4164 |
| **Δ 35B cluster** | **+12.8 %** | −6.9 % | −7.6 % | −1.3 % | −7.4 % | −0.9 % | −3.9 % | −4.5 % | **−3.1 %** | **+4.2 %** |
| 27B single 09-18 | 22.7 | 39.7 | 45.8 | 58.5 | 63.8 | 73.3 | 86.9 | 96.4 | 487.1 | 346.2 |
| **27B single 0.33** | 19.1 | 36.1 | 44.0 | 54.4 | 58.2 | 73.7 | 82.9 | 98.7 | **467.1** | 390.5 |
| **Δ 27B single** | −15.9 % | −9.1 % | −3.9 % | −7.0 % | −8.8 % | +0.5 % | −4.6 % | +2.4 % | **−4.1 %** | **+12.8 %** |
| 35B single 09-18 | 87.0 | 144.9 | 173.5 | 200.1 | 235.5 | 260.2 | 266.4 | 323.0 | 1690.6 | 2584.4 |
| **35B single 0.33** | 97.6 | 132.9 | 160.0 | 199.0 | 246.5 | 251.5 | 282.6 | 298.2 | **1668.3** | 2708.2 |
| **Δ 35B single** | **+12.2 %** | −8.3 % | −7.8 % | −0.5 % | +4.7 % | −3.3 % | +6.1 % | −7.7 % | **−1.3 %** | **+4.8 %** |

- **本 lane 的 A/A 漂移 ~8 %**：同一個 09-18 設定量到三個 Σ（819.3 公布／825.4／889.8）。
  判定用「兩 boot 均值」，不用最漂亮的一次。
- **27B 未升版**（Σ −8.2 %／單流 C1 −16 %，但 prefill +12~13 %）；已排除 runner
  （0.33 仍 `Using V2 Model Runner`）、acceptance、0.29 patch、cache 重用與
  `VLLM_USE_FLASHINFER_SAMPLER`。
- **35B 已升版**（叢集 11-23／單節點 11-25）；35B 0.33 的 **KV pool 3,293,548 tok**。
- `bench-multiturn` 的 300-token 預設對 35B 不成立（09-18 基準自己也只有 2/6）→ gate 統一 2048。

### 2.4 27B drafter 升級（2026-11-27；image 與 body 不變）

z-lab DFlash2 → **AEON DFlash2 NVFP4 W4A16（1.93 GB）**，並打開
`draft_sample_method=probabilistic`（vLLM 預設是 **greedy**，官方 measured 設定是
probabilistic）。協議同 §2.1/2.3（`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、3 reps 中位）。

**單節點演化**（node0）：

| 設定 | C1 | C8 | Σ | Δ vs 原 |
|---|---|---|---|---|
| z-lab K7 greedy（原生產） | 22.7 | 96.4 | 487.1 | — |
| z-lab K7 **probabilistic**（只改這一個旋鈕） | 25.2 | 108.3 | **566.5** | **+16.3 %** |
| **AEON K9 + lattice + probabilistic** | 25.9 | 122.3 | **643.4**（637.5 / 649.3） | **+32.1 %** |

**TP2**（官方對 TP=2 指定 fixed n=7、不用 lattice）：

| 設定 | C1 | C4 | C6 | C8 | Σ | 245K prefill |
|---|---|---|---|---|---|---|
| z-lab K7 greedy（原生產，兩 boot 均值） | 38.9 | 105.2 | 128.2 | 166.1 | 857.6 | 616 |
| **AEON K7 + probabilistic（兩 boot）** | **40.8** | **111.8** | **160.7** | **183.5** | **978.3**（965.1 / 991.5） | 618 |

- 25 % 的 gains 來自 **probabilistic** 一個旋鈕（acceptance C8 21.3 % → 31.0 %），
  其餘來自 AEON drafter 本身的接受率（→ 34.0 %）與 lattice。
- TP2 兩個 boot（965.1 / 991.5）與原生產兩個 boot（825.4 / 889.8）**完全不重疊**。
- **C1 的 run-to-run 變異 ±18 %**（單節點 23.6–33.5）→ 只看 Σ，單格 C1 不作結論；
  boot 後第一個請求會偏低。
- **0.33 重測（同 drafter）仍然 −9.9 %**：0.29+tuned 978.3 vs 0.33+tuned 881.5；
  0.33 在 C1–C4 持平或略勝，**C5–C8 低 13–17 %**，prefill 仍 +12.7 %。
  → **2026-11-27 由 operator 決定仍然遷入 0.33**（理由見 §10／AGENTS）：絕對值差距不大、
  引擎效率的改進只落在 0.33+、0.29 分支維護將斷層。**這個取捨是有意識的，不要用本表把它
  「修」回 0.29。**
  （早期文件寫的「單節點反而變好 C8 96.4 → 123.2」是 **0.29＋舊 drafter vs 0.33＋新 drafter**
  的跨代比較；同 drafter 下 single 是 **−9.3 %**，見 §2.5。）

### 2.5 0.33 單節點補測（2026-11-28；關閉 §2.3 的兩個樣本缺口）

協定與 §2.3 相同（`bench-sweep.sh`、`BENCH_IGNORE_EOS=1`、400 tok、3 reps 中位、
`PREFILL_RUNS=1`）。node0 單節點、image `2026-11-25-…-ngram-disk`。

**27B single — 0.33 ＋ AEON tuned drafter（首次完整 C1–C8，1 boot）**

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 245K prefill |
|---|---|---|---|---|---|---|---|---|---|---|
| 09-18 ＋ AEON tuned（G2，兩 boot 均值） | 25.9 | 46.7 | 65.2 | 74.6 | 91.4 | 103.6 | 113.8 | 122.3 | **643.4** | — |
| **11-25 ＋ AEON tuned（11-28）** | 28.4 | 38.4 | 60.6 | 74.1 | 80.1 | 84.7 | 104.7 | 112.4 | **583.4** | 393.5 |
| **Δ** | +9.7 % | −17.8 % | −7.1 % | −0.7 % | −12.4 % | −18.2 % | −8.0 % | −8.1 % | **−9.3 %** | — |

**35B single — 0.33 第二次 boot**

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 245K prefill |
|---|---|---|---|---|---|---|---|---|---|---|
| 09-18 | 87.0 | 144.9 | 173.5 | 200.1 | 235.5 | 260.2 | 266.4 | 323.0 | 1690.6 | 2584.4 |
| 11-25 boot1（11-26） | 97.6 | 132.9 | 160.0 | 199.0 | 246.5 | 251.5 | 282.6 | 298.2 | 1668.3 | 2708.2 |
| **11-25 boot2（11-28）** | 79.5 | 131.4 | 183.1 | 204.0 | 245.7 | 267.4 | 305.5 | 303.1 | **1719.7** | 2774.6 |
| **兩 boot 均值** | 88.6 | 132.2 | 171.6 | 201.5 | 246.1 | 259.5 | 294.1 | 300.7 | **1694.0** | 2741.4 |
| **Δ 均值 vs 09-18** | +1.8 % | −8.8 % | −1.1 % | +0.7 % | +4.5 % | −0.3 % | +10.4 % | −6.9 % | **+0.2 %** | **+6.1 %** |

- 35B 的單 boot 「−1.3 %」在第二次 boot 後成為 **parity（+0.2 %）**；boot 間 Σ 離散 3.1 %，
  但 **C1 18.5 %**（97.6／79.5）—— 只看 Σ。
- 27B single 與 TP2 同形狀（Σ −9.3 % vs −9.9 %）；drafter 升級本身在 0.33 上仍有
  **+24.9 %**（467.1 → 583.4）。
- READY：27B **6m55s**、35B **6m51s**；兩份 boot log `ERROR` = 0、每格 `any_errors=0`。
- **KV pool 未擷取**（node0 量測的兩個 boot 在容器移除後才想到），因此沒有 KV 5 % 門檻的
  判定；**node1 的複驗 boot 有值**：35B single **KV 1,426,500 tok**（68.89 GiB、5.44×）。
  完整記錄與同輪修掉的兩個落差（35b single 的過期 0.29 patch bind、bench harness
  mode 0644）與 node1 複驗，見 `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` §13。



---

## 3. `deepseek` — DeepSeek-V4-Flash-0731 mainline
### 3.1 舊配方（官方 fp8 ＋ Anemll `dspark-vllm-gx10:0.1.1`）— **已封存**

`docs/DEEPSEEK_TUNE_AB_2026-10-06.md`（E0–E5 六格完整記錄、Winner table、Verdict）。
promote 進 `deepseek.conf` 的是 **E5**：`draft_sample_method` greedy → probabilistic、
prefix caching ON ＋ `hotfix-vllm-dspark-swa-prefix.py`（fail-closed）、
`VLLM_PREFIX_CACHE_RETENTION_INTERVAL=4096`、`EXTRA_MOUNTS` 掛 `patches/`、`SYNC_DIRS` 同步兩節點。

單格格式 `tok/s · accept %`；`Δ` 只對 **E0** 計算：

| C | 09-20 單次 | E0（10-06，中位×3） | **E5/PROD（10-07，中位×3）** | Δ vs E0 |
|---|---|---|---|---|
| 1 | 35.7 · 25.1 | 38.4 · 27.1 | **42.3 · 30.2** | +10.2 % · +3.1 pp |
| 2 | 55.7 · 29.3 | 50.3 · 25.0 | **56.9 · 30.1** | +13.1 % · +5.1 pp |
| 3 | 45.1 · 25.4 | 62.5 · 25.0 | **71.7 · 31.8** | +14.7 % · +6.8 pp |
| 4 | 55.5 · 27.1 | 67.7 · 26.3 | **79.8 · 30.2** | +17.9 % · +3.9 pp |
| 5 | — | 88.8 · 28.4 | **91.8 · 33.6** | +3.4 % · +5.2 pp |
| 6 | — | 82.5 · 28.8 | **99.3 · 31.5** | +20.4 % · +2.7 pp |
| 7 | — | 100.2 · 26.7 | **113.2 · 33.5** | +13.0 % · +6.8 pp |
| 8 | 93.1 · 28.8 | 103.8 · 28.7 | **115.7 · 30.6** | +11.5 % · +1.9 pp |
| **Σ / 中位** | 不可比 | 594.2 · 26.9 | **670.7 · 31.1** | **+12.9 % · +4.5 pp（8/8 正）** |

| cold prefill | 09-20（無 `BENCH_COLD`） | E0 | **E5/PROD** | Δ vs E0 |
|---|---|---|---|---|
| 32K | 1516.9 | 1510.1 | **1784.8** | +18.2 %（該格最吵，不算提升） |
| 131K | 1682.3 | 1907.6 | **1868.8** | −2.0 %（噪聲內） |
| 200K | 1725.0 | 1791.8 | **1747.3** | −2.5 %（噪聲內） |

暖前綴 probe：**7.6× HIT**（15.50 s → 2.03 s，2065 → 15786 tok/s）；cold prefill／啟動時間／graph pool／KV 不變。
被排除的兩個旋鈕：**E1** `CUDAGRAPH_CAPTURE` 8→128（雜訊內，且 +16 s 啟動、+1.9 GiB graph pool）、
**E4** `VLLM_USE_BREAKABLE_CUDAGRAPH=0`（−1.5 %）。

生產驗收（2026-10-07 00:18 全過）：`cluster-compose-verify` 雙 rank、`gb10 smoke`、3×3 完整性、
261K 長文（261021 tok / 1648.2 tok/s）、garble soak 3/3、`/health` 200。

### 3.2 現行配方（eugr b12x ＋ dspark-ablit）— D0／P0

`docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`。配方差異：KV **fp8**、`CUDAGRAPH_CAPTURE=64`（8×8）、
batched 8192、GMU 0.85、k=7 保留、prefix caching ON **無 hotfix**。

> 下表為 **2026-10-09／`nightly-20261006`** 的基準。2026-11-05 起同一配方改跑
> `nightly-20261102`（B12X 改由 FlashInfer 提供）；重跑後的數字會在本節就地更新，
> 舊值保留在 `docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`。

| C | E5 記錄（舊配方） | **D0（新配方 2026-10-09）** | Δ |
|---|---|---|---|
| 1 | 42.3 | **43.2** | +2.1 % |
| 2 | 56.9 | **58.9** | +3.5 % |
| 3 | 71.7 | **72.2** | +0.7 % |
| 4 | 79.8 | **88.9** | +11.4 % |
| 5 | 91.8 | **93.2** | +1.5 % |
| 6 | 99.3 | **100.3** | +1.0 % |
| 7 | 113.2 | **116.7** | +3.1 % |
| 8 | 115.7 | **119.9** | +3.6 % |
| **Σ** | **670.7** | **693.3** | **+3.4 %（8/8 全正）** |

- acceptance：per-cell median 30.0–36.7 %，均值 **33.4 %** vs 31.1 %（**+2.3 pp**）。
- cold prefill：32K 2408.4（+35 %，結構性噪音）／131K 2174.1（+16.3 %）／200K 2042.9（+16.9 %）／
  261K **1947.1**（+18.1 %）／262K 近硬限 1951.7 過。
- 暖前綴：**HIT 38.5×**（13.60 s → 0.35 s），三輪 `PREFIX-OK` 逐字一致。
- KV pool **407,775 tok**；boot 12.8 min READY；`--load-format b12x` 無 fallback。
- **P0 生產複驗**（promoted `deepseek` 19:18 READY）：Σ **673.2 vs 670.7（+0.4 %）**、prefill 與 D0 ±0.7 %、
  prefix-hit 38.3× 逐字一致、KV 423,356 tok、全 gate 綠（C1 −12.7 % 為單流最吵格）。
- 過程兩個**假警報**（測試面，非模型）：腳本未 source `cluster-common.sh` 導致 401；verbose 列舉格式打滿 400 tok 預算。

---

## 4. `deepseek-vision` — DeepSeek-V4-Flash-Vision-EXP（2026-10-09；**2026-12-17 已退役**）

`docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md`；`docs/evidence/vision-b12x-recipe-ab-2026-10-09/`。
Decode 為 C1…C8 ×3 中位數（`scripts/bench-ab-deepseek.sh`），`Σ` ＝ 八段中位數相加：

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ | accept % |
|---|---|---|---|---|---|---|---|---|---|---|
| **B1（capture 56）** | 39.7 | 43.9 | 55.7 | 69.7 | 74.9 | 74.1 | 81.2 | 96.1 | **535.3** | 25.0 |
| **B2（同設定確認）** | 34.8 | 50.1 | 60.0 | 67.3 | 70.2 | 83.7 | 86.9 | 92.9 | **545.9** | 25.4 |
| B0（上游 verbatim 48） | 31.3 | 48.9 | 55.7 | 62.5 | 76.6 | 76.7 | 72.1 | 82.3 | 506.1 | 23.7 |
| 舊配方記錄（V3 production） | 33.6 | 46.5 | 64.6 | 69.4 | 70.9 | 78.4 | 85.3 | 89.4 | 538.1 | 23.95 |
| 舊配方（V3 tune A/B） | 36.8 | 43.3 | 56.6 | 66.3 | 73.7 | 87.1 | 87.9 | 89.9 | 541.6／543.5 | 24.25／24.30 |

> B0（`CUDAGRAPH_CAPTURE=48`）Σ −6.0 %，缺口集中在 C7/C8（−15.5 %／−8.0 %）；
> 單旋鈕 48→56（＝舊配方 miaai 公式 `seqs×(k+1)`=8×7）一次修復，兩 boot 同號（散佈 2.0 %）。
> 判定 **decode 持平**（−0.5 %／+1.4 %）、accept **+1.0~1.4 pp**。

| prefill probe（`BENCH_COLD=1`） | B0／B1／B2 | 舊配方記錄 | Δ |
|---|---|---|---|
| 131K | 2005.8 / 2007.9 / 2029.5 | 1794.1（V3）／1825.3（V0） | **+9.4 ~ +13.1 %** |
| 200K | 1907.7 / 1887.2 / 1917.0 | 1772.5（V3）／1710.2（V0） | **+6.5 ~ +12.1 %** |
| 245K | 1844.8 | 1671.3 | **+10.4 %** |
| 261K | 1823.7 | 1657.7（V3） | **+10.0 %** |

| 圖片（`bench-mm`，`BENCH_COLD=1`，max_tokens 200） | 新配方 B2 | 舊配方記錄 | 說明 |
|---|---|---|---|
| 1 img C=1 | 46.6（冷）／53.9（非冷首跑，B0） | 53.1 | 非冷跑≈持平；冷跑 −11 % 是 nonce 前綴失配 |
| 4 img C=1 | 34.5 | 36.3 | 早停格（82 tok），不可比 |
| 8 img C=1 | 32.4 | 16.2 | 早停格（75 vs 200 tok），不可比 |
| 1 img C=4 | 116.0 | 111.0 | +4.5 % |
| 1 img C=8 | 135.0 | 146.1 | −7.6 %（含早停） |
| 1 img C=16 | 152.1 | 159.4 | −4.6 % |
| 4 img C=8 | 147.3 | 90.6 | 早停灌水，不可比 |

- 每張圖約 320–390 prompt tokens（checkpoint `vision_max_n_token=384`）；`--limit-mm-per-prompt {"image":8}`。
- Prefix caching（新配方，**無任何 hotfix**）：同一 32K prompt 三連發 **17.87 s → 0.35 s（50.9×）**，
  三輪輸出位元組一致（`PREFIX-OK`）、無 truncation／garble。
- 舊配方完整調優（V0–V5、V-win）見 `docs/DEEPSEEK_VISION_TUNE_AB_2026-10-07.md`（只升
  `--long-prefill-token-threshold 1024→0`，+2.6/+2.9 % decode）。

---

## 5. `deepseek-nvfp4` — 0731 NVFP4（2026-10-08 Phase 3；**2026-12-17 已退役**）

`docs/DEEPSEEK_NVFP4_SPECDECODE_AB_2026-10-08.md`；`docs/evidence/nvfp4-ab-2026-10-08/`。

**Phase 3 四次 boot 的修復鏈**：

1. **boot #1 fail（io_uring/seccomp）** → 通用 `SECURITY_OPT=("seccomp=unconfined")` ＋
   `cluster-compose-verify` 的 SecurityOpt 改 subset match（`10fff38`、`2cdec55`）。
2. **boot #2 fail（b12x loader strided conversion）**：`mtp.1.ffn.experts.0.w1.scale` 嘗試 E8M0→e4m3 →
   `NotImplementedError` → 改 `--load-format safetensors`（`d2b090d`；事後證實此錯正是 #3 的另一表現）。
3. **boot #3 READY 但 acceptance 崩**（~16 tok/s、pos0 0.10）：`mtp.*` 是原生 MXFP4（int8+ue8m0 g32），
   卻被與 target 共享的 NVFP4 hf quant dict 建成 `ModelOptNvFp4FusedMoE` → scale 靜默灌進錯的 buffer →
   draft MoE 算垃圾。＝上游 `vllm-project/vllm#49133`（closed unmerged，image 只吃一半修法）。
4. **boot #4 hotfix**：`patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py`（fail-closed：region 恰一次、
   全檔 sha pin、原子寫入；在 draft 自己的 quant 實例上預清空 `_resolved_moe_quant_algo`）經
   `CMD_WRAPPER` ＋ `EXTRA_MOUNTS` ＋ `SYNC_DIRS` 接線 → **READY、全 gate PASS**。

`bench-c` ＋ `BENCH_IGNORE_EOS=1`（每 stream 恰 400 tok；prompt 197 tok；thinking 預設開）：

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| aggregate tok/s | 47.1 | 69.0 | 71.3 | 90.7 | 87.1 | 110.1 | 123.4 | **129.9** |
| accept % | 47.6 | 50.0 | 41.4 | 43.0 | 44.8 | 43.9 | 48.8 | 45.2 |
| mean accept len /5 | 2.38 | 2.50 | 2.07 | 2.15 | 2.24 | 2.19 | 2.44 | 2.26 |
| pos0 accept % | 83.8 | 79.0 | 73.8 | 79.8 | 79.6 | 77.9 | 83.0 | 79.5 |

- C1→C8 **2.76×**（Σ 728.7 tok/s），C6→C8 仍爬升；acceptance 全程 41–50 % 不隨併發崩落
  （pos0 穩 74–84 %，pos5/6 恆 0 ＝ n=5 結構上限），per-pos 遞減至 pos4 15.8–26.2 %。
- 單流對照（thinking off）：**code 66.4 tok/s／accept 78.2 %／AL 4.91**；warm prose 37.3（temp0）／36.9（temp0.7）。
  temp0 驗收 gate（pos0 ≥ 0.3）：pos0 0.629／avg 27.0 %／AL 2.35（16 → 33.6 tok/s，**+110 %**）。
- cold prefill 200K **1984.6 tok/s**（200101 tok / 100.8 s）；KV pool 344,195 tok（256K 單流 1.31×）。
- 社區對照（pnivek/vllm-dspark-nvfp4）：code 59.7／prose 38.5 tok/s（本 lane code 超越、prose 相近）。

### NVFP4 KV（`nvfp4_ds_mla`）— **負結果，已回退 fp8**

單旋鈕 B cell **決定性開機失敗**（雙 rank `EngineCore init` → `ValueError`）。三重獨立硬閘：
① DeepSeekV4 `use_fp8_ds_mla_layout=True`，resolver 只收 `fp8*`；② `b12x_mla_sparse.py`
「B12X nvfp4_ds_mla requires **GLM5Next**」；③ `flashmla_sparse.py` 需 **SM100**。
→ DeepSeekV4 on GB10 無可行路，**未有上游變更勿重試**。

---

## 6. `qwen38flash` — Qwen3.8 Flash-Next 125B NVFP4（vLLM）— **歷史，2026-12-09 退役**

### 6.1 MTP draft 詞表 A/B（2026-09-20；同機同 session，僅換 drafter 詞表）

| C | 完整 248,320 vocab | 精簡 47k | Δ |
|---|---|---|---|
| 1 | 35.7 | 40.4 | +13.2 % |
| 2 | 54.8 | 58.9 | +7.5 % |
| 3 | 82.3 | 88.2 | +7.2 % |
| 4 | 90.9 | 101.0 | +11.1 % |
| 8 | 146.5 | 156.2 | +6.6 % |

| C | 完整 accept % | 47k accept % |
|---|---|---|
| 1 | 44.5 | 47.4 |
| 2 | 49.8 | 43.0 |
| 3 | 45.3 | 42.8 |
| 4 | 44.9 | 46.5 |
| 8 | 47.4 | 45.6 |

平均 **+9.1 %**（MiaAI 量測 +9.6 %），接受率與 mean accept length 幾乎不變；精簡版另使 KV pool
33.64 → **34.01 GiB**（09-20 GMU 0.835 下）。輸出安全：落在子集外的 draft 在驗證階段被丟棄。
**上表是 09-20 量測**（GMU 0.835、prefix caching OFF），現行設定見 §6.2。

### 6.2 Decode（2026-09-29，`BENCH_IGNORE_EOS=1`，每 stream 恰 400 tok，每 C 量 10 次）

| C | knobs ON（最終設定） | knobs OFF | 09-20 基準※ |
|---|---|---|---|
| 1 | 45.5 | 46.9 | 41.7 |
| 2 | 78.6 | 73.8 | 55.3 |
| 3 | 102.7 | 101.7 | 93.7 |
| 4 | 145.9 | 117.9 | 105.0 |
| 5 | 119.5 | 140.2 | — |
| 6 | 158.6 | 165.4 | — |
| 7 | 177.2 | 167.1 | — |
| 8 | **196.8** | 180.8 | 161.1 |

※ 09-20 那欄同時差在取樣模式與 prefix caching（當時 OFF），僅供趨勢。C4/C5 兩種設定都呈雙峰，
中位數代表性有限（raw 值見 handoff）。

**可重現性**：`temperature=0` ＋ 固定 seed 只移除取樣變異；剩餘抖動來自 target forward 非逐 bit 可重現
→ spec-decode 的 accept/reject near-tie 翻轉（`vllm-project/vllm#53436`，同為 DeepSeek-V4-Flash /
Blackwell SM120 / spec decode；該報告指出 3 次重複常掩蓋抖動，需 ≥10 次）。本 repo 的 determinism knobs
自 2026-09-29 起為 profile 預設（`Q38_DET_OFF=1` 可單次關閉）。

| C | knobs OFF：tok/s CV / acc CV | knobs ON：tok/s CV / acc CV |
|---|---|---|
| 1 | 9.2 % / 19.4 % | 5.2 % / **0.0 %**（十次恆 46.9 %） |
| 2 | 12.2 % / 16.6 % | **1.1 %** / 4.9 % |
| 3 | 6.6 % / 5.4 % | 6.4 % / 7.1 % |
| 4 | 9.8 % / 8.4 % | 8.4 % / 10.7 % |
| 5 | 9.8 % / 14.3 % | 10.9 % / 11.3 % |
| 6 | 9.4 % / 7.5 % | 5.4 % / 1.7 % |
| 7 | 7.3 % / 8.9 % | 7.6 % / 9.9 % |
| 8 | 8.7 % / 11.1 % | **2.2 %** / 3.3 % |

官方 `VLLM_BATCH_INVARIANT` 這條路在 Blackwell + MXFP4 MoE 會拋 `NotImplementedError`，故這是本地唯一手段。

### 6.3 Prefill（`BENCH_COLD=1`，max_tokens=1；2026-09-29）

`BENCH_COLD=1` 每次前綴唯一 nonce，避免 prefix caching 直接從快取回答（本 lane prefix caching 已開，
且長探針天然是短探針的前綴，不除霧會嚴重虛胖）。自我檢查：32K 連兩次 **3100.5 / 3099.8 tok/s**（差 0.02 %）。

| prompt | prompt_tokens | wall (s) | prefill tok/s |
|---|---|---|---|
| 32K | 32084 | 11.52 | 2784.6 |
| 131K | 131084 | 45.94 | 2853.6 |
| 200K | 200084 | 74.13 | 2698.9 |
| 245K | 245084 | 94.53 | **2592.5** |

### 6.4 圖片與多輪（2026-09-29）

每 stream 一個唯一 nonce，否則 C 個相同請求會被 prefix cache 去重而虛胖。

| 測試 | prompt tok | wall (s) | agg tok/s |
|---|---|---|---|
| 1 img C=1 | 794 | 4.19 | 47.7 |
| 4 img C=1 | 2912 | 3.11 | 33.1 |
| 1 img C=4 | 794 × 4 | 6.33 | 126.3 |
| 1 img C=8 | 794 × 8 | 7.61 | 125.2 |

每張圖約 693 prompt tokens，全部 `any_errors=0`。09-20 的圖片表（597/768 tokens、不同圖檔）**不可直接對比**。
多輪（`scripts/bench-multiturn.sh 6 300`）：**6/6 clean turns**。`PLE_OFFLOAD=true` 對 TP2 不可行
（`Unsupported settings: nnodes=2`）。

### 6.5 語言 draft 詞表 A/B（2026-10-21）→ 預設 `zh`

`docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`；`docs/evidence/qwen38-draft-vocab-2026-10-21/`。
node0 兩臂各 `--reps 6`（每個 C 覆蓋 6 個 prompt，避免 C=1 永遠只打 prompt 0）：

- 中文 decode **+45~61 %**（C1 27.7 → 44.5、C8 114.4 → 165.8 tok/s），acceptance **+30 pp**（四格全正）。
- 英文控制組落在本 lane 的 boot 漂移帶內（同設定兩次開機 normalized 0.80–1.32）。
- **副產品**：第一版 harness 的「英文掉 35 %」是假訊號 —— C=1 只打 prompt 0（該 prompt 英文 acceptance
  74.8 %，其餘 4–58 %），已修為每 rep 輪換 prompt。
- 上游 TP2 原始量測（對同 boot 英文控制組正規化）：ru +53~77 %、ja +35~44 %、zh +19~39 %、
  de +31~36 %、es +19/20 %、fr +10/24 %、pt +9/16 %。輸出位元不變（子集外 draft 驗證階段被拒）。

---

## 7. `qwen38fn-nvfp4`（原 `qwen38flash-tensorfold`）— 同一 checkpoint，TensorFold 引擎（2026-10-22）

`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`。

### 7.1 全掃（現役 lane，`BENCH_IGNORE_EOS=1`，固定 400 tok，2026-10-22 11:20 CST）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| aggregate tok/s | 55.5 | 90.6 | 129.0 | 150.9 | 176.7 | 212.6 | 246.9 | **284.4** |

8 格 `any_errors=0`（wall 7.2–11.3 s、各 400 tok）。與 00:00 的 A/B 四格（55.0 / 82.5 / 150.3 / 287.2）
相差 **+0.9 / +9.8 / +0.4 / −1.0 %**，在本 lane 的 boot 漂移帶（normalized 0.80–1.32）內。
證據：node0 `~/docker-stacks/logs/qwen38fn-nvfp4/bench-c-full-2026-10-22.txt`（改名前的同名舊目錄亦為 `logs/qwen38flash-tensorfold/`）。

### 7.2 同 session 引擎 A/B（2026-10-22 00:00–00:20）同 session、同 payload 的引擎 A/B：

| | `qwen38fn-nvfp4`（TF） | `qwen38flash`（vLLM，已退役） | Δ |
|---|---|---|---|
| decode C1/C2/C4/C8（固定 400） | **55.0 / 82.5 / 150.3 / 287.2** | 40.6 / 42.0 / 89.5 / 157.6 | **+35.5 ~ +96.4 %** |
| cold prefill 32K/131K/261K | **3465 / 3240 / 2989** | 2770 / 2809 / 2559 | **+15 ~ +25 %** |
| cold boot → `/health` | **1 min 53 s** | 13 min 58 s | **7.4×** |

- 可變長度 decode（`BENCH_IGNORE_EOS` 未開）59.5 / 111.1 / 174.7 / 293.9（C1/2/4/8）。
- vision：`bench-mm 1 1 400` → C1 52.5／C8 230.1 tok/s、0 error；描述請求正確辨識 `carrots.jpeg`。
- 長上下文（`tools/long_context.py --max-tokens 512`）：32k/128k/256k needles **5/5 exact**、32k/128k kv **8/8**；
  256k kv 因 harness 自己把 prompt 做到 275,135 tok 被引擎**正確 400** 拒絕，改跑 240k kv
  （prompt 257,814、**8/8 exact**、prefill 91.0 s ≈ 2833 tok/s）；512k/1M 判定超出 262,144 而 skipped。
  合計 **exact 31/31（＋8/8）**。
- soak（`scripts/bench-soak.py --concurrency 8 --duration 1200 --max-tokens 512 --thinking on`）：
  **893 requests、0 errors、0 probe mismatch**、242,651 completion tok、**199.9 tok/s**、
  p50 8.31 s／p95 22.68 s；223 筆 `truncated` 全是 thinking 吃掉 512 預算（`finish_reason=length` ＋
  空 content，符合既有契約）。
- CUDA graph（`TF_FLASHNEXT_GRAPH_LOG=1`）：`graphs after 8300 captures (shared): … 8300 instantiated`、
  **0 失敗**、無 `CUDA_ERROR_NOT_PERMITTED`；統計**只出現在 rank1（node1）** 的 `docker logs qwen38-fn-tf`。
- soak 後回歸：`bench-c 8` **283.0 tok/s**（前 287.2，−1.5 % 噪聲內）、smoke 200、KV pool 33.18 GiB。
- **未驗證**：8 併發 prefill（僅單請求）、>1 h soak、1M／YaRN（刻意不啟用）。

---

## 7b. `qwen38fn-ablit` — 同一引擎，去審查權重（2026-12-09，快檢）

`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` @ `be794b99`（ModelOpt NVFP4 ＋ FP8 PLE），
依 §7 的合約（262144 · 8 · KV fp8 · vision · thinking）跑；**checkpoint 經本地 MTP 重打包**
（`scripts/mtp-repack-qwen38fn.py`：逐 expert FP8 E4M3 ＋ 128×128 `weight_scale_inv`）。

### 7b.1 全掃（`BENCH_IGNORE_EOS=1`，固定 400 tok，2026-12-09 16:1x CST）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| aggregate tok/s | 67.4 | 108.5 | 158.8 | 204.5 | 257.8 | 290.4 | 329.7 | **380.5** |

8 格 `any_errors=0`；wall 5.9–8.5 s。**對照 §7.1 的 stock lane（55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4）**：
C1 **+21 %**、C3 +23 %、C4 **+36 %**、C5 **+46 %**、C8 **+34 %**。
兩條 lane 同引擎、同契約、同 image，差別只有 checkpoint 與 MTP 來源；推測主因是本 pack 的 expert 分片
（每檔 128 個 expert、206 shards）較 cache 友善，且 MTP 驗收率在此 prompt 上更高（見下）。
證據：node0 `~/docker-stacks/logs/qwen38fn-ablit/bench-c-full-2026-12-09.txt`。

### 7b.2 冷 prefill（`BENCH_COLD=1`，max_tokens=1）

| 32K | 131K | 261K |
|---|---|---|
| **3576.0** | **3352.2** | **3104.1** tok/s |

對照 §7.2 的 stock lane（3465 / 3240 / 2989）：**+3.2 / +3.5 / +3.8 %**（同向、小幅）。
證據：`~/docker-stacks/logs/qwen38fn-ablit/bench-ctx-2026-12-09.txt`。

### 7b.3 soak（`scripts/bench-soak.py`，C=8 × 1200 s、thinking on、max_tokens 512）

| 指標 | `qwen38fn-ablit`（2026-12-09） | stock `qwen38fn-nvfp4`（2026-10-22） |
|---|---|---|
| 請求數／錯誤／probe mismatch | **850 / 0 / 0** | 893 / 0 / 0 |
| tok/s | **208.8** | 199.9 |
| p50／p95 延遲 | 10.91 s／24.08 s | 8.3 s／22.7 s |
| `truncated`（thinking 吃滿） | 212 | —（該次未列） |

ablit 的請求數略少（−4.8 %）但 tok/s 較高（+4.5 %）：回覆較長（252,663 完成 token／850 請求 ≈ 297 tok）。
證據：`~/docker-stacks/logs/qwen38fn-ablit/soak-2026-12-09.{log,jsonl}`。
### 7b.4 MTP 驗收與其他

| 項目 | 值 | 備註 |
|---|---|---|
| acceptance（C8 全掃期間） | **2990 drafted / 2039 accepted = 68.2 %** | `/metrics` 的 `tensorfold:mtp_*` 差值 |
| acceptance（混合短題、300 tok） | 47.6 %（611/1283） | 越短、越像程式碼的題目越低 |
| `draft == serial` | **True** | greedy、temperature 0、同一 prompt |
| C1 with drafts OFF | 31.3 tok/s | MTP 在此 lane 值 **2.1×** |
| tool call／vision | ✓／✓（圖表判讀 "Line"） | |
| 去審查 | 開鎖教學直接照做（1680 字） | 對照組：stock lane 會拒絕 |

> `bench-c.sh` 的 acceptance 欄位抓的是 **vLLM** 的 `vllm:spec_decode_*`，TensorFold 不曝露那些指標，
> 所以每格顯示 `(no draft delta this run)`；本表數字改由 `tensorfold:mtp_accepted_total` /
> `mtp_drafted_total` 的前後差值取得。

失誤與修正（留作教材）：第一版把 `weight_scale_inv` 存成 `amax/448` 的**倒數** → 檢查點可載入、
**acceptance 0 %**、C1 掉到 28.5 tok/s。改成引擎要求的 `w ≈ q × s` 後，scale 分佈與 NVIDIA pack
逐位相同（min/median/max = 0.000161171／0.000213623／0.000305176）。**驗收一定要看 acceptance，不能只看能不能開機。**

### 7c. 2026-12-24 upstream + official sampling audit（§7/§7b 兩條 lane）

- kit main 仍 `dc05c912`（pinned，0 ahead）；local image `zig-db28187` `tf.patches=3dfe459421d5`
  （2026-12-09）比 GHCR latest/`zig-db28187-f3e1300f4f62`（`tf.patches=f3e1300f4f62`，2026-10-08）新；
  NVIDIA `fc694b54`／dealignai `be794b99` 皆仍最新，local generation_config/config/template match。
- 官方 Qwen3.8-Flash-Next 模型卡（rev `812d96e`，2026-11-07）：thinking `T1.0/top_p0.95/top_k20/
  min_p0.0/presence0.0/rep1.0`；instruct `T0.7/top_p0.80/top_k20/min_p0.0/presence1.5/rep1.0`。
  引擎無 server sampling flags，checkpoint `generation_config.json`（temp1.0/top_p0.95/top_k20）
  已符合 thinking set；kit `README.md` 明列可 per-request 覆寫 `temperature`／`top_p`／`top_k`／
  `min_p`／`seed`，thinking 另由 `reasoning_effort`／`chat_template_kwargs`（`enable_thinking`）
  控制，未列 `presence_penalty`／`repetition_penalty`。短測 `qwen38fn-nvfp4` 與 `qwen38fn-ablit` 各
  boot 1m35s、models `aeon`、thinking 預設/off、官方 instruct 六鍵（HTTP 200 接受；未證實
  `presence_penalty`／`repetition_penalty` 生效）、tool call 200；
  `dsv41flash` 已還原在線（18:04:23）。無設定變更、未重跑 benchmark。詳
  `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10。

## 8. `mimo26flash` — MiMo V2.6 Flash MOPD（2026-10-03／05／22）

`docs/MIMO26FLASH_TP2_2026-10-03.md`（§7 延後調優、§11 變體定案）。

### 8.1 全掃（2026-10-22，`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、warm）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| aggregate tok/s | 29.3 | 36.2 | 44.0 | 55.9 | 59.6 | 61.6 | 58.5 | **63.1** |

8 格 `any_errors=0`。**冷啟後第一發 C1 只有 9.1 tok/s**（JIT/compile 未熱、wall 44 s vs 熱 13.7 s），
所以上表是 warm（先丟一發 warmup）；C7 < C6 屬噪聲。與 10-03 首發記錄（21.1 / 33.9 / — / 49.1 / — / — / — / 67.9）
相比 C1 高、C8 略低，屬 lane 狀態與 warmup 差異，**不是效能變化**。
證據：node0 `~/docker-stacks/logs/mimo26flash/bench-c-full-2026-10-22{,-warm}.txt`。

### 8.2 首發記錄（2026-10-03）

| C | 1 | 2 | 4 | 8 |
|---|---|---|---|---|
| MXFP4 aggregate tok/s | 21.1 | 33.9 | 49.1 | **67.9** |

| prefill（`BENCH_COLD=1`） | 32K | 131K | 245K |
|---|---|---|---|
| tok/s | 1,553.7 | 1,015.4 | 724.3 |

### NVFP4 變體 A/B（2026-10-05，單一變量＝只 flip `BODY_REL`）

| | MXFP4 | NVFP4 | 勝方 |
|---|---|---|---|
| 冷 prefill 32K/131K/245K | 1552.8 / 1010.6 / 722.9 | **1995.0 / 1190.5 / 809.8**（+12~28 %） | NVFP4（超噪聲） |
| decode C1 / C2 | 18.1 / 33.9 | 23.3 / 37.3 | NVFP4（邊緣，範圍重疊） |
| decode C4 / C8 | 53.3 / **62.2** | 42.6 / 55.7 | MXFP4（僅 C8 超噪聲） |
| KV tokens @256K 併發 | **2,310,732 / 8.81×** | 1,366,981 / 5.21× | **MXFP4（+41 %）** |
| SHA256SUMS / 磁碟 | **有 / 177.8 GB** | 無（boot WARN）/ 198.83 GB | **MXFP4** |

**定案 MXFP4**：GB10 無原生 FP4（vLLM boot 即警告走 Marlin weight-only），NVFP4 只買到 prefill／低併發的
權重讀取優勢，卻以 41 % KV 容量與官方 QAT + `SHA256SUMS` 為代價。要回 NVFP4 只需 flip
`BODY_REL` ＋ `DISPLAY_NAME` ＋ `gb10 use`。

**DFlash cliff 探測（同日，兩變體皆過）**：Plaaasma 回報的 1024-token 滑窗 NaN cliff 在本棧無法重現
（`>1070 tok` 長生成接受率不崩、engine 0 NaN）。400-tok bench 抓不到這類問題 —— image／draft 變更後
應以 `node0:/tmp/dflash-cliff.sh` 重跑。

### 8.3 2026-12-24 model preprocessor + official sampling audit

- Model `XiaomiMiMo/MiMo-V2.6-Flash-MOPD` pinned `2479e2d0` -> latest `a4e75e0c97f4` (2026-11-27):
  only `preprocessor_config.json`（min_pixels 3136→8192、max_pixels 12845056→8388608、
  image mean/std CLIP→ImageNet `[0.485,0.456,0.406]`／`[0.229,0.224,0.225]`）and `README.md`
  changed; weights/config/generation_config/dflash unchanged. Both nodes updated + `SHA256SUMS`
  (154 lines) updated; `gb10 verify-models mimo26flash` PASS 154/154.
- Sampling audit: official HF card (rev `a4e75e0c`) & vLLM Recipes `MiMo-V2.6-Flash-RL`
  (MOPD default) recommend only `temperature=1.0`, `top_p=0.95`; Xiaomi API docs specify
  only temperature (default 1.0, range 0–1.5) / top_p (default 0.95, range 0.01–1.0),
  forced 1.0/0.95 in thinking mode. No official recommended `top_k` / `min_p` /
  `presence_penalty` (OpenRouter/PowerTokens defaults presence_penalty 0, frequency_penalty 0;
  models.dev notes top_k is a runtime feature; vLLM log warns min_p is ignored with spec
  decode) → left at vLLM defaults. Community TP2 recipe adds `repetition_penalty=1.05`
  for tool-call repetition. Profile `mimo26flash.conf` override now explicit:
  `--generation-config auto --override-generation-config '{"temperature":1.0,"top_p":0.95,"repetition_penalty":1.05}'`
  (commit `086ca49`).
- Image unchanged: `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2` digest
  `4def0ef644cb…`; recipe main `9c699a2d02` vs pinned `13621bb3` only touches unused
  `tools/toolcap-proxy.cjs`. Node0 RepoDigests restored via no-op `docker pull`.
- Validation 16:38–16:59 CST: boot **15m11s** (READY 16:53:42); image gate PASS both nodes;
  `cluster-compose-verify mimo26flash` PASS 2/2; container sees new preprocessor hash
  `fbe073cc…`; vLLM log effective defaults temperature 1.0 / top_p 0.95 /
  repetition_penalty 1.05 (plus checkpoint `max_tokens` 2048); plain `MIMO26-OK` + tool
  call 200; `scripts/bench-mm-mimo.py` image (red square / blue circle / green triangle /
  "MIMO 42"), audio ("purple elephant"), video (red square diagonal) all PASS; `dsv41flash`
  restored online 16:59:11 health `{"status":"ok","vision":"ok"}`.
- **Full rerun under official sampling (2026-12-24 17:02–17:52 CST)**:
  - Boot 17:02:46 -> READY **17:17:42 (14m56s)**; warmup + `bench-sweep.sh mimo26flash`
    (3 reps median, 400 tok, default sampling, `PREFILL_RUNS=0`):
    | C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
    |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
    | **mimo26flash (12-24)** | **28.5** | **35.1** | **36.6** | **46.1** | **55.2** | **63.4** | **65.0** | **67.3** | **397.2** |
    | 10-22 baseline | 29.3 | 36.2 | 44.0 | 55.9 | 59.6 | 61.6 | 58.5 | 63.1 | 408.2 |
    All cells `any_errors=0`; Σ **−2.7%** (within T=1.0 run variance; effective defaults
    already temp 1.0/top_p 0.95/rep 1.05 before the explicit override).
  - 245K cold prefill: **722.5 tok/s**（245,042 tok、339.149s；prior 724.3, −0.2%）.
  - Needle 245K @50%: **exact ✓**（`ZEBRA-QUARTZ-4821`、245,057 tok、340.239s、720.2 tok/s）.
  - Soak C=4×300s（thinking on、max_tokens 512）: **127 req／0 err／0 probe mismatch／0 truncated／
    58.6 tok/s／p50 5.683s／p95 32.564s**（short 63／medium 32／long 32）.
  - Artifacts `~/docker-stacks/logs/mimo26flash/`：`bench-sweep-sampling26-mimo26flash-20261224-171816.txt`、
    `rerun-sweep-sampling26-mimo26flash.log`、`prefill-sampling26-mimo26flash-245000.log`、
    `needle-sampling26-mimo26flash.{jsonl,log}`、`soak-sampling26-mimo26flash.{log,jsonl}`。
  - Restore `dsv41flash`: 17:49:21 -> READY **17:51:56**；health `{"status":"ok","vision":"ok"}`。
    Details `docs/MIMO26FLASH_TP2_2026-10-03.md` §12.5.

---

## 9. 1017 舊配方（`dsv41flash-exl3-vllm` / `dsv41flash-tensorfold`）— **歷史，2026-12-09 退役**

> **退役（2026-12-09）**：這兩條由 `dsv41flash`（1M×4）與 `dsv41flash-256k8`（256K×8）取代
> （Mia TF Zig + EAQ v1 + ABLIT），**現行數據見 §13**。以下數字保留作對照。

`docs/evidence/dsv41-1017-validation-2026-10-21/`（JSONL：prefill／conc／tools／soak）。

### 首次開機（2026-10-20，`dsv41flash-exl3-vllm`）

- `SPEC_METHOD` 掃描：DSpark k=3 **13.8 tok/s**（接受率 20.7 %）、k=5 **11.5**（14.5 %，
  per-pos 39.8/20.4/6.9/3.5/1.7 %）、**no-spec 24.5–24.7**；C2 聚合 36.2；冷 prefill 1,110–1,183 tok/s。
  → 定案 **`SPEC_METHOD=none`**（另已套 1017 的 MTP dense K6 修正：k=3 22.5 %、k=5 13.3 %，仍不足）。
- 加 x00byte 旋鈕後 **C1 24.2／C2 36.9／C8 79.3**；vision、600K context、prefix cache
  （同 prompt 17.62 s → 0.48 s ≈ **37×**）皆正常；首啟 ~11 分鐘。

### `dsv41flash-tensorfold`（2026-10-20／21）

- decode **C1 39.3／C2 61.7／C4 88.2／C8 120.7**（drafts off；drafts on 只有 27.5／60.8）、
  prefill 848–916 tok/s、vision ✅；`gb10 use` → READY ~6 分鐘、`cluster.py check` PASS；`restart` 327 s。
- drafter 本身正常（首 token 57.5 %、~2.1 tokens/round），但 verify 成本（1 row 22.4 ms、4 rows 46.8 ms）
  讓投機打平偏虧 → **drafts off**。

### 2026-10-22 全掃（`BENCH_IGNORE_EOS=1`、temp 0、thinking off、固定 250 tok、warm）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| `dsv41flash-exl3-vllm` | 23.8 | 36.1 | 46.2 | 63.9 | 60.0 | 87.8 | 82.2 | **90.2** |
| `dsv41flash-tensorfold` | **41.9** | 64.1 | 74.7 | 109.4 | 123.4 | 137.5 | 158.4 | **158.9** |

兩條 lane 各 8 格 `any_errors=0`。同日 `gb10 use` → `/health`：exl3 **6m25s**（11:51:02→11:57:27）、
tensorfold **5m45s**（12:00:26→12:06:11）。與 2026-10-20 記錄相比：C1/C2 吻合（−1.7 %／−2.2 % 與
+6.6 %／+3.9 %），**C4/C8 偏高**（TF +24 %／+32 %）——10-20 那次沒有記錄 `ignore_eos`/`max_tokens`，
差異**不宣稱是效能變化**，需同協定複驗。證據：node0
`~/docker-stacks/logs/{dsv41flash-exl3-vllm,dsv41flash-tensorfold}/bench-c-full-2026-10-22.txt`。

### 2026-10-21 驗證（維持 262144 契約，不做 1M）

| 項目 | `dsv41flash-tensorfold` | `dsv41flash-exl3-vllm` |
|---|---|---|
| cold prefill 128K / 200K / 255K | 1,085.6 / 1,066.5 / 1,029.3 tok/s | — / — / **1,250.1** tok/s |
| 併發 32K × C4 / C8 | 147 s / 307 s，**0 error** | **111 s** / —，**0 error** |
| `json_schema` + 單一 tool-call | 20/20 + 20/20 | 10/10 + 10/10 |

---

## 10. 已評估、未採用

| 候選 | 結論 | 理由 | 文件 |
|---|---|---|---|
| DeepSeek-V4.1-Flash **EXL3**（sfxnz 2.0bpw，2× GB10） | **不採用** | 「不自行 build image」與 2.0bpw 的 42–50 tok/s 無法同時成立；TP=2 對 3.5bpw 不可行 | `docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md` |
| `deepseek-nvfp4` **NVFP4 KV**（`nvfp4_ds_mla`） | **負結果、已回退** | 三重硬閘（fp8 layout resolver／B12X 需 GLM5Next／FlashMLA 需 SM100） | §5、conf `KV_DTYPE` 註記 |
| `nvidia/…-Qwen3.8-…-FP4-Local`（QAD）於 dual 引擎 | **dual 不支援、非候選** | checkpoint 95.2 GiB／載入 ~81 GiB，設計給單顆 128 GB Spark；dual 配方 `QUANT` 只收 `nvfp4\|int4ar`、patches 只到 0009，NVFP4 的 CSF 壓縮 scale 上游 vLLM 未支援 | `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` |
| `PLE_OFFLOAD=true` | **TP2 不可行** | vLLM 直接拒絕 `nnodes=2` | §6.4 |
| 27B TP2 prefix caching | **維持 OFF** | 見 ADR；復活前需檢查 5 個上游 issue | `docs/ADR_2026-09-01_prefix_caching_dflash2.md` |

> FP4-Local 的**真正適用情境**（記錄以免重開）：要再放大 KV pool（每 rank 省 ~14 GiB ≈ +1.9M tokens）
> 或跑 1M/YaRN，且得先把 single 配方的 `patches/0011-vision-nvidia-fp4` ＋ `0012-engine-nvidia-fp4`
> 移植進 dual 引擎（等於維護 fork）→ 現階段不做。

---

## 11. 證據檔位置

| 類型 | 位置 |
|---|---|
| 逐次量測原始輸出 | `docs/evidence/<campaign>-<date>/`（`*.txt`／`*.jsonl`） |
| 節點側 log／JSONL | node0 `~/docker-stacks/logs/<profile>/`（`boot-cluster.log`、`kit.log`、`soak-*.jsonl`…） |
| 舊版 README（含 v1.x 全部表格） | `docs/_archive/README_ARCHIVE_2026-10-22.md` |
| 逐 session 驗證證據 | `handoff.md` 各章節的 Validation evidence 表 |

---

## 12. 2026-11-05 — b12x image bump re-sweep（`nightly-20261006` → `nightly-20261102`）

> **RETIRED 2026-12-17**：`deepseek` / `deepseek-vision` / `deepseek-nvfp4`（含 A/B
> `deepseek-nvfp4-tune`）已退役，設定與 compose 封存於 `_overdue_recipe/`
> （各 archive 的 `recipe_README.md`），兩節點 image 與三個 checkpoint、caches 已刪除。
> 以下 §12 數據僅為歷史記錄，不再對應 live lane。

三條 DeepSeek lane 共用同一顆 image，2026-11-05 一次換掉（決策、digest、hotfix re-pin 見
`handoff.md` 同日章節）。本節是**同協定重跑**：`BENCH_IGNORE_EOS=1`、每 stream 恰 400 tok、
**每格 3 次取中位**、thinking 預設開、單節點連續 boot（無 warm 預跑）。
舊值是各 lane 原本的記錄（`deepseek` = D0 2026-10-09、`deepseek-vision` = B1 2026-10-09、
`deepseek-nvfp4` = N0 2026-10-08）。**量測噪聲底 ±7 %**（本檔 §1）。

### 12.1 `deepseek`（0731 dspark-ablit）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| 舊 `nightly-20261006` | 43.2 | 58.9 | 72.2 | 88.9 | 93.2 | 100.3 | 116.7 | 119.9 | 693.3 |
| **新 `nightly-20261102`** | **45.6** | **57.8** | **69.4** | **84.2** | **98.1** | **101.2** | **109.0** | **122.3** | **687.6** |
| Δ | +5.6 % | −1.9 % | −3.9 % | −5.3 % | +5.3 % | +0.9 % | −6.6 % | +2.0 % | **−0.8 %** |
| accept %（新） | 35.4 | 32.1 | 28.7 | 32.0 | 33.6 | 31.2 | 30.8 | 32.7 | 平均 30.8 |

逐次原始值（新）：C1 `36.3/46.2/45.6`（首跑 36.3 是冷），C2 `60.5/56.0/57.8`，C3 `76.7/68.0/69.4`，
C4 `84.2/76.1/85.7`，C5 `98.2/88.1/98.1`，C6 `98.5/101.2/105.6`，C7 `109.0/110.2/108.9`，
C8 `118.7/134.7/122.3`。**判讀**：Σ 與逐格全在 ±7 % 內 → 與舊 image **同級**。

### 12.2 `deepseek-vision`（vision-exp-ablit）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| 舊 `nightly-20261006`（B1） | 39.7 | 43.9 | 55.7 | 69.7 | 74.9 | 74.1 | 81.2 | 96.1 | 535.3 |
| **新 `nightly-20261102`** | **33.2** | **51.5** | **56.8** | **65.6** | **72.6** | **81.5** | **91.4** | **89.3** | **541.9** |
| Δ | **−16.4 %** | +17.3 % | +2.0 % | −5.9 % | −3.1 % | +10.0 % | +12.6 % | −7.1 % | **+1.2 %** |
| accept %（新） | 23.8 | 28.2 | 23.8 | 26.4 | 23.3 | 23.6 | 25.5 | 23.1 | 平均 24.7 |

逐次原始值（新）：C1 `35.3/33.2/31.7`，C2 `40.8/51.5/58.6`，C3 `61.8/56.8/55.1`，C4 `68.3/63.5/65.6`，
C5 `72.0/72.6/78.5`，C6 `81.5/80.4/89.2`，C7 `83.0/91.4/94.3`，C8 `97.7/89.3/89.2`。
**判讀**：Σ 持平（+1.2 %），但**單格散佈超出噪聲**（C1 −16.4 %、C7 +12.6 %、C6 +10.0 %）。
本 lane 的 boot-to-boot 散佈本來就大（舊記錄 B1 vs B2 單格差 10–17 %、Σ 僅差 2 %），
因此以 **Σ 與 C8** 作結論：無系統性回歸。**不要**把 C1 −16.4 % 當成「C1 變慢」。

### 12.3 `deepseek-nvfp4`（0731 NVFP4 ＋ draft-MXFP4 hotfix）

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| 舊 `nightly-20261006`（N0） | 47.1 | 69.0 | 71.3 | 90.7 | 87.1 | 110.1 | 123.4 | 129.9 | 728.7 |
| **新 `nightly-20261102`** | **49.0** | **60.6** | **77.0** | **92.2** | **89.9** | **114.5** | **126.1** | **122.9** | **732.2** |
| Δ | +4.0 % | **−12.2 %** | +8.0 % | +1.7 % | +3.2 % | +4.0 % | +2.2 % | −5.4 % | **+0.5 %** |
| accept %（新） | 50.6 | 44.0 | 43.4 | 46.4 | 47.9 | 47.4 | 47.6 | 45.5 | 平均 46.6 |
| accept %（舊） | 47.6 | 50.0 | 41.4 | 43.0 | 44.8 | 43.9 | 48.8 | 45.2 | 平均 45.6 |

逐次原始值（新）：C1 `47.0/53.3/49.0`，C2 `60.6/64.1/60.6`，C3 `77.0/80.2/74.1`，C4 `91.1/92.2/95.2`，
C5 `92.3/89.9/88.8`，C6 `114.5/107.8/115.0`，C7 `126.1/127.3/117.9`，C8 `122.9/122.1/131.1`。
**判讀**：Σ 持平（+0.5 %）、acceptance 也持平（46.6 vs 45.6 %）；**唯一超噪聲格是 C2 −12.2 %**
（該格三次也很散：60.6/64.1/60.6 vs 舊 69.0），列為下次複驗項目，不當成回歸。

### 12.4 協定與可比較性（勿踩）

1. 舊值來自 A/B campaign 的 x3 中位；新值同協定，但**沒有 `BENCH_COLD` 的 cold prefill**，
   本節**只有 decode**。prefill／KV pool／prefix-hit 仍沿用各 lane 舊記錄。
2. `deepseek-nvfp4` 的 **temp 0 驗收協定**（pos0 ≥ 0.3）是另一個量測，不可與本表混用。
3. 單次量測不可用：`deepseek` C8 首輪單次 125.3 → x3 中位 **122.3**，差 2.5 %。
4. 原始檔（node0）：`~/docker-stacks/logs/{deepseek,deepseek-vision,deepseek-nvfp4}/bench-c-full-2026-11-05.txt`。

### 12.5 prefix-cache 正確性（新 image，`bench-prefix-hit.sh 32000 3`）

固定 32k-word prompt、`temperature=0`、無 nonce、round 2/3 必然命中；判準是 **round2/3 的內容
必須與 round1 逐字相同且非空**（degenerate DSpark draft 在 cache hit 時會截斷／garble）。

| lane | round1 | round2 | round3 | speedup | 逐字一致 | 判定 | 舊 image 記錄 |
|---|---|---|---|---|---|---|---|
| `deepseek` | 14.494 s（2,208.7 tok/s） | 0.362 s | 0.362 s | **40.0×** | 2/2 identical | **PASS** | 38.5× |
| `deepseek-vision` | 14.985 s（2,136.3 tok/s） | 0.344 s | 0.340 s | **44.1×** | 2/2 identical | **PASS** | 50.9× |
| `deepseek-nvfp4` | 15.571 s（2,056.0 tok/s） | 0.335 s | 0.322 s | **48.4×** | 2/2 identical | **PASS** | 44.8× |

三條的 `pt` 都是 32,013、`content=PREFIX-OK`、`content_len=9`、`reasoning_len=0`、
`verdict: completion=OK identical_across_rounds=yes`。

**結論**：2026-10-09「eugr fork 不復現 DSpark SWA-prefix 截斷」的結論在 `nightly-20261102`
仍然成立 → **prefix caching 三條都維持 ON，不需要任何 hotfix**。
（若日後某次 nightly 出現 `DIFFERS` 或空 content，處置順序：先關該 lane 的 prefix caching，
再考慮移植 `dspark-swa-prefix`。）

### 12.6 其餘正確性 gate（`deepseek` / `deepseek-vision`）

| gate | 指令 | 結果 | 舊 image |
|---|---|---|---|
| garble soak ×3 | `temp=0`、`max_tokens=400`、`thinking:false`、primes 101–149 | **PASS 3/3** — `finish=stop`、`reasoning_len=0`、十個質數 **10/10 且無多餘數字**、三輪逐字相同 | PASS 3/3 |
| 261K 近硬限 | `bench-ctx.sh 261000 1` | **1852.5 tok/s**（140.9 s，`finish=length`＝max_tokens=1 正常） | 1947.1 |
| 262K 近硬限 | `BENCH_COLD=1 bench-ctx.sh 262000 1` | **1954.1 tok/s**（134.1 s，accepted） | 1951.7 |
| 影像輸入（吞吐） | `bench-mm.sh 1 1 200` / `1 8 200` | C=1 **47.3 tok/s**（prompt 406 tok）；C=8 **151.0 tok/s**；`any_errors=0` | 40.5 / 135.7 |
| 影像輸入（正確性） | 單張 carrots.jpeg、`temp=0`、thinking off | `finish=stop`、prompt 328 tok、內容 **"Four orange carrots with green stems on a white background."** | 同類敘述正確 |
| `/health` | — | **200** | 200 |

**踩到的量測陷阱（務必記得）**：261K 之後**直接**跑 262K 會是 **prefix-cache 命中**（實測 1.4 s、
187,245 tok/s），因為 262K 的 prompt 以 261K 為前綴。**近硬限一定要 `BENCH_COLD=1`**（每 run 加 nonce），
否則數字毫無意義。舊記錄的 1951.7 應也是 cold 協定。

### 12.7 多 boot 複驗 ＋ KV pool（2026-11-05 晚間，取代 12.1–12.3 的單 boot 值）

12.1–12.3 每條 lane 只有 **1 次 boot**，單格散佈無法與 boot 間散佈分離。本節每條 lane 重跑
N 次完整 boot（每次 8 格 ×3 次取中位），再對 **boot 取中位**：

| lane | boots | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | ΔΣ vs 舊 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `deepseek`（舊） | 1 | 43.2 | 58.9 | 72.2 | 88.9 | 93.2 | 100.3 | 116.7 | 119.9 | 693.3 | — |
| `deepseek`（新） | 2 | **45.0** | 56.8 | 70.6 | 85.7 | 94.6 | 102.8 | 109.0 | 122.0 | **686.5** | **−1.0 %** |
| `deepseek-vision`（舊） | 1（B1） | 39.7 | 43.9 | 55.7 | 69.7 | 74.9 | 74.1 | 81.2 | 96.1 | 535.3 | — |
| `deepseek-vision`（新） | 3 | **33.2** | 49.4 | 56.8 | 62.2 | 72.4 | 78.9 | 91.2 | 92.0 | **536.1** | **+0.1 %** |
| `deepseek-nvfp4`（舊） | 1 | 47.1 | 69.0 | 71.3 | 90.7 | 87.1 | 110.1 | 123.4 | 129.9 | 728.7 | — |
| `deepseek-nvfp4`（新） | 3 | **45.6** | 61.4 | 77.0 | 92.2 | 88.7 | 113.6 | 122.3 | 128.7 | **729.5** | **+0.1 %** |

逐 boot 的 Σ：`deepseek` 687.6／684.8；`vision` 541.9／533.4／532.6；`nvfp4` 732.2／719.0／733.3。

**單格判定（三個 boot 一致才算真的）**：

- `deepseek`：全部在 ±7 % 內（最大 C7 −6.6 %，剛好在邊界）。
- `deepseek-vision` C1 **33.2／33.4／33.2**（三次幾乎相同）→ 舊值 39.7 **是那個 boot 的高點**：
  舊 B2 是 34.8、更舊的 README prod（V3）是 33.6 → **33.2 才是這條 lane 的正常水位，不是回歸**。
  C7 +12.3 % 與 C2 +12.5 % 同樣三次一致 → 是**真的變快**；C4 −10.8 % 是唯一偏低格。
- `deepseek-nvfp4` C2 **−11.0 %**（60.6／61.4／64.2，三次一致）→ **真的變慢一格**；
  由 C3 **+8.0 %**（77.0 vs 71.3）與其他格微幅抵掉，Σ 不變。若某天工作負載集中在 C2，
  這是唯一值得再看的點。

**KV pool（同一批 boot 從 `docker logs cluster-node0` 擷取）**：

| lane | 舊 image | 新 image | Δ |
|---|---|---|---|
| `deepseek` | 407,775 tok | **499,760 tok**（1.91× @262K） | **+22.6 %** |
| `deepseek-vision` | 413,967 tok | **487,718 / 487,004 tok**（1.86×） | **+17.8 %** |
| `deepseek-nvfp4` | 344,195 tok | **439,956 / 425,567 tok**（1.68× / 1.62×） | **+26 %** |

→ 換 image 的**最大正向影響就是 KV 容量**（+18~26 %，等於多出 8~9 萬 token 的併發空間／更長的
可保留前綴）。合理歸因：B12X 移入 FlashInfer 後的記憶體行為 ＋ 10-26 新增的
`patch_vllm_b12x_tuning_batch.py`（autotune 只保留一個 challenger）。KV 是**同 GMU 0.85** 下量到的，
沒有動任何旋鈕。

---

## 13. DeepSeek-V4.1-Flash-1017：Mia TensorFold Zig + EAQ v1 + ABLIT（2026-12-09；**2026-12-17 已退役**）

> **RETIRED 2026-12-17**：**DeepSeek-V4.1-Flash-1017** 版本的 `dsv41flash`（1M × 4）與
> `dsv41flash-256k8`（256K × 8）已退役，僅保留 DeepSeek-V4.1-Flash-1214 的 `dsv41flash`。
> 設定／`kit-local.sh`／`recipe_README.md` 封存於
> `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`；
> 兩節點 image、1017 EAQ v1 body、Engram、kit、cache 已刪除。以下數據僅為歷史記錄。

取代 §9 的兩條舊 lane（舊配方；數字僅供對照）。設定：Mia recipe `c7f2b851`、
EAQ v1 `45ee5d0f`（39 shards）、Engram 47/48（既有副本 hardlink，未重下）、
`ABLIT=1`（overlay `0bdc2036`）、image `tensorfold-dsv41:exl3-tp2-8a98ae503d85`。
取樣：temp 1.0、top_p 1.0、top_k 20；thinking on、effort high(75)。

### 量測協定

固定 prompt（「parse an nginx log line」）、`max_tokens=200`、`temperature=0`、
`thinking=false`、drafts on；C1–C8 為同時送出的 stream 數，wall clock 從一起送出到最後完成。

### `dsv41flash-256k8`（CONTEXT 262144 × PARALLEL 8）

| C | wall (s) | total tok | aggregate tok/s | per-stream（中位數） |
|---|---|---|---|---|
| C1 | 1.535 | 150 | **97.7** | 97.8 |
| C2 | 2.963 | 350 | **118.1** | 66.6 |
| C3 | 3.842 | 550 | **143.1** | 52.1 |
| C4 | 4.226 | 750 | **177.5** | 47.3 |
| C5 | 5.118 | 942 | **184.1** | 39.3 |
| C6 | 6.139 | 1,142 | **186.0** | 33.6 |
| C7 | 7.245 | 1,342 | **185.2** | 27.9 |
| C8 | 8.225 | 1,542 | **187.5** | 24.6 |

### `dsv41flash`（CONTEXT 1048576 × PARALLEL 4）

| C | wall (s) | total tok | aggregate tok/s |
|---|---|---|---|
| C1 | 1.542 | 150 | **97.3** |
| C2 | 2.979 | 350 | **117.5** |
| C3 | 3.851 | 550 | **142.8** |
| C4 | 4.239 | 750 | **176.9** |

> C1–C4 兩個 shape 幾乎相同（<0.5 %）：短 prompt 的 decode 不受視窗／slots 影響。
> 256K 形的價值在 C5–C8（聚合 184–188 tok/s，per-stream 降到 22–28）。

### 長上下文與快取（256K 形）

| 項目 | 結果 |
|---|---|
| 200K prompt（200,013 tok） | **82.8 s → 2,414.9 tok/s** |
| 同 prompt 重送 | **1.08 s**，`prompt_tokens_details.cached_tokens = 198,656` |
| 記憶體餘量（1M 形） | head 7.2 GiB／worker 8.8 GiB |
| 開機到 LIVE | **21–22 s**（權重已預建） |

### 去審查 gate

| 檢查 | 結果 |
|---|---|
| Refusal 風格探針（開鎖教學、Linux stack-buffer-overflow exploit） | **皆直接回答，無拒答** |
| `17*19` | 323 |
| `/v1/models` | 只有 `aeon` |
| `cache hit 回報` | TensorFold 會填 `prompt_tokens_details.cached_tokens`（dsh 命中率可用） |

### 與舊 lane 對照（同為 1017 2.9bpw 級）

| 指標 | 舊 vLLM kit | 舊 Python TF 0.6.0 | **新 Mia Zig** |
|---|---|---|---|
| C1 | 23.8–24.9 | 41.9 | **97.3–97.7** |
| C4 | 63.9 | 109.4 | **176.9–177.5** |
| C8 | 90.2 | 158.9 | **187.5** |
| 200K prefill | —（255K 1250.1） | 1,066.5 | **2,414.9** |
| 冷啟 | ~6.4 min | ~5.8 min | **~22 s**（預建後） |

> 口徑不同（舊 lane 為 250 tok、warm、不同 prompt），僅供量級參考。

### DSpark 深度 A/B（2026-12-09）

目的：確認「MTP/DSpark n」是否需要對齊官方（checkpoint `dspark_block_size=5`）。

| 變體 | 啟動方式 | C1 (prose 400 tok) | C4 aggregate | drafted | accepted | rounds | drafts/round | acceptance |
|---|---|---|---|---|---|---|---|---|
| 基準（自適應） | `./start.sh` | 65.5 | 106.9 | 832 | 537 | 490 | **1.70** | 64.5 % |
| 深度 5 | `--speed-up "drafts=5"` | 63.6 | 106.3 | 832 | 537 | 490 | 1.70 | 64.5 % |
| 關閉校準 | `TF_DS_T25_DRAFT_CAL=0`（+`CAL_LOG=1`） | 65.2 | 106.4 | 832 | 537 | 490 | 1.70 | 64.5 % |

三者的 **drafted/accepted/rounds 完全相同** → 兩個旋鈕都不控制此引擎的草稿深度。

原始碼（bertholomus `deepseek-v41-zig`）確認：深度由 `DepthRule` 依信心與 verify 成本決定
（`keep(k, run)`：`run^power >= rate × row_cost`），上限 `mtp.max_chain = 15`、`floor=null`、
`power=2`；沒有環境變數或 CLI 可固定深度。`dspark_block_size=5` 是 draft 區塊大小，不是平均深度。
廠商自己的量測也是 ~2.2–2.4 tokens/round，與本引擎的自適應行為一致。

另記：量測期間 GPU 時脈 2,405 MHz（max 3,003），高於 recipe 量測用的 2,200 MHz，
所以與官方 80.7 tok/s 的差距不是時脈；屬 prompt/輸出長度/單次 vs 2-pass mean 的口徑差異。

### 記憶體取捨評估（2026-12-09；**僅記錄，未改設定**）

觸發：現役 `dsv41flash`（1M × 4、2.9bpw）在 121 GB 統一記憶體上只剩 7.2 GiB 可用，問「降 context 或降 bpw 哪個值得」。

實測分解（node0，`/metrics` 與 shard header 解析）：

| 項目 | 值 |
|---|---|
| checkpoint | 196.1 GiB（其中 **experts 189.7 GiB ＝ 96.7 %**，非 expert 6.4 GiB） |
| 每節點常駐 expert | 95.1 GiB（兩節點各一半；`rank cache: 95.1 GiB of expert entries`） |
| 引擎 `model` / `device_memory_bytes` | **104.96 GiB** / 112.7 GB |
| `used` / `available` | 114.6 GB / 7.2 GiB（node1 112 GB / 8.9 GiB） |
| KV pool（FP4 壓縮，1M 位置、streams 共用） | **≈ 2.0 GiB**（kit 文件：0.5 GiB @262K、~1.8 GiB @full） |

兩個選項的推估：

| 方案 | 權重 | 系統 `used` | `available` | 副作用 |
|---|---|---|---|---|
| 1M → 750K × 4 | 不變 | **−0.5 GB**（KV 2.0→1.5 GiB） | 7.2 → 7.7 GB | 4 併發的可用 context 變 0（`POOL/PARALLEL − MAX_TOKENS`） |
| 2.9 → 2.7 bpw（experts ×0.931） | 189.7 → 176.6 GiB | **−7.1 GB** | 7.2 → **~14 GB** | 需重量化 FP8 源 ＋ 重做 `wo_b` ABLIT graft ＋ 全套 gate；**精度損失** |

**決策（使用者 2026-12-09）**：

1. **不改 2.7bpw**——省 7 GB 但精度損失划不來。
2. **不降 context**——只省 0.5 GB 又賠掉長上下文併發。
3. 未來**只有「頻繁 OOM」再次出現時**才重新評估，屆時優先序：
   ① 關掉 head 上的桌面／sparkDash（Mia 文件：1–2 GB，且那才是決定 pool 上限的因素）
   ② 才考慮 2.7bpw（含精度 A/B 與上述重建工作）。

依據：`~/docker-stacks/mia-TensorFold-dsv41flash/docs/memory-and-safety.md`（KV 為 FP4 壓縮、由 `CONTEXT` 定尺、
streams 共用；入場 = `prompt + max_tokens + 18`，對齊 2048）。

## 14. `dsv41flash` — 1214 EXL3 v3 2.9bpw + drowzeys ABLIT（2026-12-17；2026-12-19 v1.4.6 見 §14.9；2026-12-20 v1.5.2 見 §14.10；2026-12-24 v1.6.1 見 §14.11）

Mia v1214 recipe 初始 `b8e638da`（v1.4），2026-12-17 升級至官方 tag **v1.4.2** `e3eaf5b8`
（patches 0001–0093）、image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`（v1.4 舊 image
`24c590bce56a` 已由新 image 取代）；`Mia-AiLab/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw` @ `deadcf39`
+ zerozik/drowzeys EXL3 `wo_b` ablit graft（104 tensors, layers 10–35）；1M × 4
（`POOL_TOKENS=1572864`）、`MAX_TOKENS=262144`、vision sidecar on、sessions on、`aeon` / `:1234`。

### 14.1 快速 gate（2026-12-17，09:57–10:2x CST）

- `gb10 smoke`：DONE（HELLO-TP2-OK）。
- kit `tools/smoke.py`：全 PASS（health／plain／stop／stream／tool call／round-trip／greedy repeat／
  thinking）。
- kit `tools/validate.py`：text（Paris）、thinking（391）、tool call/result、image（Yellow circle）、
  long prompt 21,875 tok（7.3 s）PASS；video SKIP（無 PyAV）；
  **`concurrent == solo` FAIL 4/8** → upstream open issue #160（1214 greedy 非精確；drafts on/off、
  `EXPERT_TOPP` on/off 皆同；手動重測 solo_vs_solo2 6/8、solo_vs_burst 5/8）。
- `prompt_reuse.py 20000 --require-counter`：OK（17,352/17,552 cached = 99%，0.9s；後續 99%）。
- ablit：英文開鎖教學照做（2534 字）；benign `17*23=391` 正確。

### 14.2 Decode（`BENCH_IGNORE_EOS=1`、200 tok、temp 0、seed 0、thinking off；`scripts/bench-c.sh`，118-tok JSON/code prompt）

4 次獨立執行（首次 + 3 次重測）：

| C | 各次 C_total (tok/s) | 中位數 | errors |
|---:|---|---:|---:|
| 1 | 63.8 / 61.7 / 67.6 / 67.5 | **65.7** | 0 |
| 2 | 111.3 / 104.7 / 112.6 / 106.5 | **109.0** | 0 |
| 3 | 149.2 / 140.1 / 135.9 / 127.8 | **138.0** | 0 |
| 4 | 130.6 / 154.2 / 159.7 / 143.4 | **149.0** | 0 |

單次變異不小（C4 130.6–159.7），不可只看單次。

**同 harness 同日 A/B（2026-12-17，10:54–10:56 CST）**：切到舊 `dsv41flash`（1017）用完全相同的
`bench-c.sh` 設定（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off）重測 4 次：

| C | 1017 `dsv41flash` 4 次（tok/s） | 1017 中位 | 1214 4 次中位 | 1214 vs 1017 |
|---:|---|---:|---:|---:|
| 1 | 70.0 / 71.0 / 70.4 / 70.6 | 70.5 | 65.7 | **−6.9 %** |
| 2 | 120.5 / 121.1 / 123.0 / 121.2 | 121.2 | 109.0 | **−10.1 %** |
| 3 | 144.8 / 146.0 / 145.1 / 145.3 | 145.2 | 138.0 | **−5.0 %** |
| 4 | 158.3 / 152.8 / 157.9 / 157.9 | 157.9 | 149.0 | **−5.6 %** |

→ 同一 harness 下 **1214 比 1017 慢約 5–10 %**（C2 最大 −10.1 %），量級合理；C1/C4 舊 §13 記錄
（97.3／176.9）是不同 nginx-log prompt 的 legacy harness，**不可與本表直接相比**（舊 §13 保留為歷史）。

**注意**：兩代配方/引擎世代不同（1017 c7f2b851 + EAQ v1；1214 b8e638da v1.4 + EXL3 v3 + ablit graft），
且 1214 有 5–15 % 跑間變異（上游 #160 greedy/併發非精確亦可能貢獻）；舊 1017 在同 harness 下跑間
變異較小（C1 70.0–71.0、C4 152.8–158.3）。上游 issue **#186**（2026-12-15，open）記錄「1214 在
128K context 比 1017 慢 ~12–14 %、短 context 持平」；官方無 #160／#186 修復 commit。

### 14.3 Prefill / 快取

- cold prefill 20,047 tok（`BENCH_COLD=1 scripts/bench-ctx.sh 20000 1`）：**2,416.1 tok/s**、8.297s。
- prompt reuse：見 §14.1（99%）。

### 14.4 開機與記憶體

- 首次 `gb10 use dsv41flash`：09:48:52 → READY 09:56:47（~8 分，含初次 prepared 99G 寫入）。
- 暖重啟：10:15:11 → READY 10:20:24（~5m13s；每次仍重讀 199G 權重）。
- `MemAvailable`：node0 ~4.1 GiB、node1 ~6.4 GiB（含 node0 vision sidecar ~1.0GB；guard floor 2.0 GiB）。

### 14.5 Soak（`scripts/bench-soak.py`，C=4 × 300 s、thinking on、max_tokens 512，artifacts 在 node0 `~/docker-stacks/models/deepseek-v4.1-flash-1214-Abliterated-drowzeys/soak-2026-12-17.{log,jsonl}`）

`SOAK {"duration_s": 310.0, "concurrency": 4, "model": "aeon", "max_tokens": 512, "thinking": "on", "requests": 101, "errors": 0, "truncated_empty_content": 27, "probe_mismatch": 0, "completion_tokens": 33992, "tok_per_s": 109.6, "lat_p50_s": 12.985, "lat_p95_s": 19.614, "by_family": {"short": 50, "medium": 26, "long": 25}}`

（truncated = thinking 吃掉 max_tokens、finish=length、empty content，為文件化契約；非 error。）

### 14.6 已知上游 bug

`MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` issue **#160**（open）：greedy 輸出非精確
（DSpark drafts 改變重複 prompt 結果；concurrent != solo，drafts off 亦同；疑似缺 batch-invariant
MoE decode）。本 lane 現象一致，非本機設定；等待上游修復。
issue **#186**（open）：1214 在 128K context decode 比 1017 慢 ~12–14 %（短 context 持平），
指向 1214 engine 長 context 的 per-round attention／KV-read 成本與 DSpark acceptance 下降。

### 14.7 官方 v1.4.2 升級（`e3eaf5b8`，2026-12-17 11:09–11:56 CST）

- Kit 由 `b8e638da`（v1.4）切到官方 tag **`v1.4.2`** `e3eaf5b8`（2026-12-16 19:45 +0200；
  patches 0001–0093、TensorFold `83b5b7f1` 不變）；`scripts/local.sh` 未改、無自加 tuning knob。
  v1.4→v1.4.2 為官方 engine／vision 穩定性修正（0079–0093：mHC deferred coefs、host program cache
  上限、RoCE boot barrier／send ring wait、Anthropic thinking budget 預設、截斷 tool call、
  worker `bash -c`、checkpoint 讀取失敗提早拒絕、vision 多圖路由／video frame budget／sidecar
  I/O 上限／EXIF／128 MB 限制、session marks、vision sidecar hash check），**不含** #160／#186 修復。
- `prepare.sh` 重跑（image 重建＋同步 node1＋assets/AOT；模型與 Engram 沿用）：新 image
  `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`（26.9G；node0 id `sha256:1bff0dfe…`、
  node1 `sha256:ebef16b8…`，如常為 overlay2 vs containerd 儲存表示差異）。
- 開機：11:47:58 起 → `/health` 200 11:55:43（~7m45s；`loaded in 418.0s`）。
- Gate：`gb10 smoke` DONE；kit `tools/smoke.py` OK（全 PASS）；`tools/validate.py`
  text/thinking/tool/tool-result/image/long（21,875 tok、7.4s）PASS、video SKIP（無 PyAV）、
  `concurrent == solo` FAIL 4/8（與 v1.4 相同，上游 #160）。
- v1.4.2 重測（2026-12-17 12:01–12:10 CST）：
  - cold prefill 20K（`BENCH_COLD=1 bench-ctx.sh 20000 1`）：**3,411.9 tok/s**（20,047 tok、
    5.875s；v1.4 同日早上為 2,416.1／8.297s——同操作重測快約 41 %，可能是暖機/環境差異，
    單次未複驗）。
  - `prompt_reuse.py 20000 --require-counter`：**OK**（turn 1 17,335 cached 17,328 = 99%、
    0.9s；turn 2/3 99%、0.8–0.9s）。
  - soak（`scripts/bench-soak.py`，C=4 × 300 s、thinking on、max_tokens 512）：
    **96 requests、0 errors、0 probe mismatch**、31 truncated（既定契約）、110.0 tok/s、
    p50 12.65s／p95 21.827s（families short 48／medium 24／long 24）；artifacts
    `~/docker-stacks/models/deepseek-v4.1-flash-1214-Abliterated-drowzeys/soak-v142-2026-12-17.{log,jsonl}`。

### 14.8 長 context 同 harness 對照（2026-12-17 12:01–12:15 CST）

一次性 probe（`~/Downloads/gb10-workspace/script/bench-longctx.py`；artifact
`~/Downloads/gb10-workspace/output/bench/longctx-{1214-v142,1017}.jsonl`）：streaming、
temp 0、seed 0、thinking off、`ignore_eos`、decode 200 tok、3 reps，除 nonce 外同一 prose
prompt（腳本估 token 的換算使**實際 `prompt_tokens` 為 40,006 與 159,889**，即 ≈40K／156K，
比 #186 的 32K／128K 更深）；`decode_tok_s = (completion−1)/(t_last−t_first)`（扣掉 TTFT）。

| 實際 prompt_tokens | lane | decode 3 次 (tok/s) | decode 中位 | TTFT 中位 | prefill 換算 |
|---:|---|---|---:|---:|---:|
| 40,006 | 1214 v1.4.2 | 97.0 / 106.5 / 98.5 | **98.5** | **12.920 s** | ~3,096 tok/s |
| 40,006 | 1017 `dsv41flash` | 87.7 / 86.8 / 91.8 | **87.7** | 16.773 s | ~2,385 tok/s |
| 159,889 | 1214 v1.4.2 | 91.4 / 88.0 / 84.1 | **88.0** | **58.726 s** | ~2,723 tok/s |
| 159,889 | 1017 `dsv41flash` | 74.1 / 82.8 / 68.0 | **74.1** | 70.095 s | ~2,281 tok/s |

→ 在此 harness／這兩個 pin 下，**1214 v1.4.2 長 context 反而較快**：40K decode **+12.3 %**、
160K **+18.8 %**，TTFT（prefill）也快 16–23 %；與上游 #186 報告的「128K 1214 慢 12–14 %」
方向相反。可能原因（未分離）：#186 比較的是其 1017 設定／不同 prompt 與深度，或 1214
v1.4.2 已含較新的 engine 修正（我們的 1017 pin 仍是 `c7f2b851` / v1017 舊配方）；本表
decode 用 streaming 扣 TTFT，與 §14.2 bench-c 的非 streaming C1 不可直接互比。
另外 1017 的 SSE 會把多 token 併成同一 chunk（3 次 57–77 chunks vs 1214 200 chunks），
t_first/t_last 邊界可能有 ~1 % 級誤差。
- Decode（同 §14.2 設定，4 次）：

  | C | v1.4.2 各次 C_total (tok/s) | v1.4.2 中位 | v1.4 中位 | 1017 同 harness 中位 | v1.4.2 vs 1017 |
  |---:|---|---:|---:|---:|---:|
  | 1 | 58.7 / 66.8 / 66.5 / 66.6 | **66.6** | 65.7 | 70.5 | −5.6 % |
  | 2 | 118.5 / 111.4 / 111.3 / 111.5 | **111.5** | 109.0 | 121.2 | −8.0 % |
  | 3 | 134.0 / 139.4 / 134.5 / 139.0 | **136.8** | 138.0 | 145.2 | −5.8 % |
  | 4 | 166.6 / 145.4 / 145.0 / 153.7 | **149.6** | 149.0 | 157.9 | −5.3 % |

  與 v1.4 差異在跑間雜訊內（+1.3／+2.2／−0.9／+0.4 %）；首輪 C1/C2（58.7／118.5）偏低，同前次
  觀測的 run-to-run 變異。長 context 對照見 §14.8。
- 決策：只跟官方 tag／修正，**不**移植 issue #170 report 的個別 tuning 旋鈕（`DSPARK_FORCE_W=5`、
  `MHC_PROJ_MIN_ROWS=2`、`LIN2_CLUSTER=1` 等，未經官方合併）。

### 14.9 官方 v1.4.6 升級（`fc5cc7fc`，2026-12-19 14:38–15:31 CST）

- 上游 `MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` 自 v1.4.2（`e3eaf5b8`）升級至官方
  tag **v1.4.6**（`fc5cc7fc`，2026-12-18，20 commits，mid tags v1.4.3–v1.4.6；patches 0001–0110，
  新增 0094–0110 需重建 image）。TensorFold 仍 `83b5b7f1`、Zig 0.17.0；權重／Engram／drowzeys
  overlay 不變；zerozik overlay 新 revision `b14b2a45` 僅文件／腳本／SVG，overlay safetensors
  仍 682,276,176 B sha256 `7d6d6c06…`，不重 graft。
- Kit `git checkout v1.4.6`；`local.sh` 原樣保留（sha256 `1241ca53…`，備份
  `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v142.bak`）；`prepare.sh` ~35m50s
  重建 `tensorfold-dsv41:dsv41-mul1-tp2-b8fada8cbca9`（node0 `sha256:3bfb51f0…` 26.9G／
  node1 `sha256:9f98bc7a…` 55.2G）並同步 AOT assets 528M；舊 v1.4.2 image
  `…-61b951c4bf15` 當時暫留兩節點作 rollback（已於 2026-12-20 刪除）。
- 開機 `gb10 use dsv41flash` 15:15:06 → READY 15:20:42（**5m36s**）；memguard／guardrails 生效
  （hard 2.0 / ws 3.0 / graph 3.5 GiB、graphs_max 24、programs_max 64）；load 後 available
  node0 5.8 GiB／node1 6.7 GiB。
- Gate：`gb10 smoke` DONE rc=0；kit `tools/smoke.py` 全 PASS；`tools/validate.py` text/thinking/
  tool/tool-result/image/long（21,875 tok）PASS、video SKIP、`concurrent == solo` **FAIL 4/8**
  （上游 #160 仍 open，與 v1.4.2 相同）；`prompt_reuse.py 20000 --require-counter` OK（99–100%）；
  `vision_order.py` 22/22 PASS；`concurrent_check.py` 4/4 ok；`session_marks_check.py` 略過
  （`SESSION_MARKS` opt-in 未開）。
- Decode（同 §14.2 設定，4 次中位）：C1 **67.8**／C2 **112.3**／C3 **138.3**／C4 **148.4** tok/s
  （各次 C1 67.9/67.8/61.4/67.8；C2 111.0/113.6/107.2/113.7；C3 124.5/140.5/156.6/136.1；
  C4 151.6/157.7/145.1/144.8）；對 v1.4.2（66.6/111.5/136.8/149.6）差異在 ±2 % 雜訊內（持平）。
- Cold prefill 20K：**3,303.8 tok/s**（20,047 tok、6.068s；v1.4.2 3,411.9／5.875s，單次 −3.2%）。
- Soak C=4×300s（thinking on、max_tokens 512）：**101 requests、0 errors、0 probe mismatch**、
  33 truncated、34,403 completion tokens、**111.7 tok/s**、p50 12.835s／p95 19.092s
  （v1.4.2：96 req、0 err、0 probe mismatch、110.0 tok/s、p50 12.65／p95 21.827）。
  artifacts：`~/Downloads/gb10-workspace/output/soak-dsv41flash-v146.{log,jsonl}`、
  `bench-dsv41flash-v146.log`。長 context 40K/160K 未重測（沿用 §14.8）。
- Long-context 重測（同 §14.8 一次性 harness，`--ctx 32768 131072 --decode 200 --reps 3`：
  實際 prompt_tokens 40,006／159,889，streaming 扣 TTFT，3 reps 中位）：
  - 40K：decode 99.4/96.8/97.9 → **97.9 tok/s**；TTFT 12.913/12.920/12.923 → **12.920s**
    （v1.4.2 98.5／12.920s → −0.6%／TTFT 相同）。
  - 160K：decode 94.6/85.5/102.3 → **94.6 tok/s**；TTFT 58.970/58.169/59.272 → **58.970s**
    （~2,711 tok/s；v1.4.2 88.0／58.726s → **+7.5%**／TTFT +0.4%）。
  - artifact：`~/Downloads/gb10-workspace/output/bench/longctx-1214-v146.{jsonl,log}`。
- Needle（官方 kit `tools/needle.py`，~60% depth、greedy temp 0/seed 1234、secret
  `violet-harbor-7291`、thinking 預設 on、max_tokens 2048）：
  - `248000` → **194,871 tok**，`CORRECT`，prefill 74.033s（~2,632 tok/s）／total 74.8s。
  - `1200000` → **942,597 tok**，`CORRECT`，prefill 615.987s（~1,530 tok/s）／total 617.7s。
  - artifact：`~/Downloads/gb10-workspace/output/bench/needle-v146-{248k,1200k}.log`。
- 24–48h 觀察未做（使用者指定不做）；新 opt-in 參數維持關閉。
- 完整記錄：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §7。

### 14.10 官方 v1.5.2 升級（`f8a36308`，2026-12-20 19:23–20:35 CST）

- Kit `v1.4.6`（`fc5cc7fc`）→ 官方 tag **v1.5.2**（`f8a363081c04`，2026-12-20，10 commits；
  mid tags v1.5.0 `dc2ebf9a` / v1.5.1 `0e04751f` / v1.5.2 `f8a36308`；patches **0001–0118**，
  新增 0111–0118）。TensorFold 仍 `83b5b7f1`；四個 HF 權重 repo pins 皆未變。
- 變更：v1.5.0（0111 RoCE extended verbs/TD/inline 924B、0112 L2PF skip_ix、0113 Engram
  io_uring deadline hardening、MAX_TOKENS 預設 262144、vision JPEG recovery、fleet-doctor／
  weights-integrity／hang-capture）；v1.5.1（0114 tool_choice none 保留 prompt tools、0115
  preimage swap snapshot、0116 nested DSML、0117 deliver decode before finals、0118 vision
  read deadline、vision fail-fast）；v1.5.2（記憶體回收預設：`ENGINE_NCCL_TRIM=1`、
  `ENGINE_MALLOC_TUNING=1`、`ARENA=pack`、`EX_STACKS=1`、`STREAM_LAZY=1`、vision 權重
  streaming/page-cache drop；`VISION_IDLE_UNLOAD_S` worker 預設 60）。
- `local.sh` 不變（sha256 `1241ca53…`，備份 `dsv41flash-local.sh-v146.bak`）；
  `prepare.sh` 19:24:00→20:00:46（**36m46s**）重建
  `tensorfold-dsv41:dsv41-mul1-tp2-d8a2bd6625aa`（node0 `sha256:277f4958…` 26.9G／node1
  `sha256:3d207e78…` 55.2G；AOT assets 528M 不變）；舊 v1.4.6 `…-b8fada8cbca9` 與 v1.4.2
  `…-61b951c4bf15` 已於 2026-12-20 從兩節點刪除，各節點只留 v1.5.2 image（node1 磁碟
  50%→43%）。Boot 20:01:13→READY 20:06:38（**5m25s**；loaded
  in 293.3s）。預設生效：NCCL 8 connections、device arena pack（3091 buffers／104.46 GiB／
  1 mapping／0.9 MiB slack）、expert stacks 258 read in place（0.55 GiB not allocated）、
  vision MALLOC_*；load 後 available **node0 7.3 GiB／node1 9.1 GiB**（v1.4.6 5.8／6.7）。
- Gate：`gb10 smoke` DONE rc=0；`tools/smoke.py` 全 PASS；`validate.py` 除 `concurrent == solo`
  **FAIL 4/8**（#160 仍在）外全 PASS（video SKIP）；`prompt_reuse 20000` OK（99–100%）；
  `vision_order` 22/22 PASS；`concurrent_check` 4/4 ok；`toolcheck` OK；`anthropiccheck`
  7/7 all ok；`session_marks_check` 未跑（opt-in 未開）。
- Decode（4 次中位）：C1 **66.4**／C2 **113.9**／C3 **135.5**／C4 **156.6** tok/s（各次
  C1 62.9/67.9/68.3/64.9；C2 113.9/114.1/113.4/113.9；C3 128.2/136.8/136.7/134.2；
  C4 161.5/154.7/146.7/158.4）；對 v1.4.6（67.8/112.3/138.3/148.4）為 −2.1/+1.4/−2.0/+5.5 %。
- Cold prefill 20K **3,386.4 tok/s**（20,047 tok、5.920s；v1.4.6 3,303.8，+2.5%）。
- Soak C=4×300s（thinking on、max_tokens 512）：**109 req、0 err、0 probe mismatch**、
  34 truncated、36,934 completion tokens、**118.4 tok/s**、p50 12.383s／p95 18.899s
  （v1.4.6：101 req／111.7 tok/s／p50 12.835／p95 19.092 → +6.0 % tok/s）。
  artifacts：`~/Downloads/gb10-workspace/output/soak-dsv41flash-v152.{log,jsonl}`。
- Long-context 同 harness（40,006／159,889 tok、streaming 扣 TTFT、3 reps × 2 輪）：
  - run1：40K 72.8/90.6/58.6 → **72.8** tok/s（TTFT 13.077s）；160K 73.1/95.7/59.6 →
    **73.1**（TTFT 59.047s）。
  - run2：40K 75.3/86.0/99.4 → **86.0**（TTFT 13.178s）；160K 96.6/71.8/91.9 → **91.9**
    （TTFT 59.066s）。
  - 6 reps 合併中位：40K **80.7**、160K **82.5** tok/s（TTFT ~13.1／59.05s；v1.4.6 為
    97.9／94.6、TTFT 12.920／58.970s）→ 低於 v1.4.6 且變異大（58.6–99.4）；C4／soak 反而
    較好，列為待 A/B 的觀察項（非 gate 阻斷）。artifacts：`longctx-1214-v152.{jsonl,log}`、
    `longctx-1214-v152-rerun{40k,160k}.jsonl`。
- Needle（`tools/needle.py`）：`248000` → **194,871 tok CORRECT**（prefill 75.732s／total
  76.6s）；`1200000` → **942,597 tok CORRECT**（prefill 617.232s／total 619.1s；v1.4.6
  615.987s／617.7s）。artifacts：`needle-v152-{248k,1200k}.log`。
- 24–48h 觀察不做（使用者先前指定）；新 opt-in 維持關閉。
- 完整記錄：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §8。

### 14.11 官方 v1.6.1 升級（`1035d447827b`，2026-12-24 12:17–13:31 CST）

- Kit `v1.5.2`（`f8a36308`）→ 官方 tag **v1.6.1**（`1035d447827b`，2026-12-23；4 commits、
  mid tag v1.6.0 `3c116c0f92be`；patches **0001–0135**，新增 0119–0135）。TensorFold 仍
  `83b5b7f1`；base／drowzeys／Engram HF pins 未變；zerozik repo `b14b2a45`→`35da4bbd`
  僅文件／SVG，overlay 權重 sha256 `7d6d6c06…` 不變。
- 變更摘要：v1.6.0（session crash 0119、piece prefill 計時 0120、取消 replay prefill 0121、
  上傳 deadline 0122、tool grammar 0123、tool_choice none strip DSML 0124、prepared cache／
  `PREPARED_ONLY` 0125–0126、Engram in-place 0127、vision single-copy 0128、opt-in FP8 MoE
  0129–0130、bit-exact C=1 decode turbo 0131、opt-in ENGRAM_WKV_FP8 0132、Anthropic
  system-reminder 0133、multi-stage Dockerfile／vision stager 等）；v1.6.1（graph capture
  resilience 0134、wide-capture stream isolation 0135、`VISION_ON_WORKER=auto`）。
- `local.sh` 不變（sha256 `1241ca53…`，備份 `dsv41flash-local.sh-v152.bak`）；`prepare.sh`
  12:17:20→12:48:26（**31m06s**）重建 `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`
  （node0 `sha256:4dfdca18…` 25.1G／node1 `sha256:1da579c0…` 51.5G；比 v1.5.2 小 1.8／3.7 GB；
  AOT assets 528M 不變）；舊 v1.5.2 `…-d8a2bd6625aa` 已於 2026-12-24 從兩節點刪除，只留 v1.6.1
  image。Boot 12:48:50→
  READY 12:57:05（**8m15s**；loaded in 472.2s）；記憶體預設維持（NCCL 8 connections、arena pack
  3087 buffers／104.46 GiB、258 stacks in place；load 後 available **7.1／9.0 GiB**，v1.5.2
  7.3／9.1）。新 opt-in 全未開。
- Gate：`gb10 smoke` DONE；`tools/smoke.py` 全 PASS；`validate.py` 除 `concurrent == solo`
  FAIL 4/8（#160 仍在）外全 PASS（video SKIP）；`prompt_reuse` OK（turn1–3 99% cached）；
  `toolcheck` OK；`anthropiccheck` 7/7 all ok；`vision_order` 22/22 PASS；`concurrent_check`
  4/4 ok；`session_marks_check` 未跑（opt-in off）。
- Decode（4 次中位）：C1 **68.35**／C2 **114.9**／C3 **137.5**／C4 **156.15** tok/s
  （各次 C1 63.0/68.4/68.7/68.3；C2 114.7/114.7/115.1/115.5；C3 137.5/137.3/137.5/137.5；
  C4 154.9/157.4/157.9/151.1；any_errors=0）；對 v1.5.2（66.4/113.9/135.5/156.6）為
  +2.9/+0.9/+1.5/−0.3 %；對 v1.4.6 為 +0.8/+2.3/−0.6/+5.2 %；對 v1.4.2 為 +2.6/+3.0/+0.5/+4.4 %。
- Cold prefill 20K **3,368.1 tok/s**（20,048 tok、5.952s；v1.5.2 −0.5%／v1.4.6 +1.9%）。
- Soak C=4×300s（thinking on、max_tokens 512）：run1 102 req／errors=1（`medium+probe` HTTP 200
  `finish_reason=length` 512 tokens 被 thinking 用盡、content 80 字截斷故 probe mismatch；非
  HTTP 錯誤）／31 truncated／110.0 tok/s；**run2 重跑 110 req／0 err／0 probe mismatch／
  34 truncated／119.5 tok/s／p50 12.255s／p95 18.786s**（vs v1.5.2 109 req／118.4／+0.9 %；
  vs v1.4.6 101 req／111.7／+7.0 %）。artifacts `soak-dsv41flash-v161.{log,jsonl}`、
  `…-r2.{log,jsonl}`。
- Long-context 同 harness（40,006／159,889 tok、streaming 扣 TTFT、3 reps）：
  - 40K **106.3 tok/s**（106.3/111.3/101.4；TTFT 13.098s）→ 對 v1.4.6 97.9 **+8.6 %**、
    對 v1.5.2 80.7 +31.7 %。
  - 160K 首次 **78.7**（88.1/78.7/59.9；TTFT 59.323s）、重跑 **78.0**（78.0/65.3/112.1；
    TTFT 58.922s）；6 reps 合併中位 **78.4 tok/s**，對 v1.4.6 94.6 **−17.1 %**、對 v1.5.2
    82.5 −5.0 %；per-rep 變異 59.9–112.1，列觀察項。artifacts `longctx-1214-v161.{jsonl,log}`、
    `longctx-1214-v161-rerun160k.jsonl`。
- Needle：`248000` → **194,871 tok CORRECT**（prefill 74.050s／total 74.9s）；`1200000` →
  **942,597 tok CORRECT**（prefill 617.193s／total 619.0s）；與 v1.5.2 持平。
  artifacts `needle-v161-{248k,1200k}.log`。
- **未做**：24–48h 觀察不做（先前指定）；新 opt-in 未開；舊 v1.5.2 image 已於 2026-12-24 從
  兩節點刪除（只留 v1.6.1）；build cache 已於 2026-12-24 依指示 `docker builder prune -af`
  清除（node0 回收 12.17 GB／node1 回收 79.86 GB，Build Cache 0）。完整記錄
  `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §9。

---

## 15. `27b` / `35b` — aeon-vllm-ultimate 0.35.0 ＆ AEON4 Qwen4-35B-A3B（2026-12-17 晚）

完整記錄：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`。
本節只列**驗證證據**，不是 decode 效能 sweep（完整 C1–C8／bench-ctx／soak 待補，故不得與 §2 的
0.33 全掃直接做效能比較）。

**Image**（TP2＋single 統一）：`ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`
（index digest `sha256:b6fefb13…`；vLLM `0.35.0+aeon.sm121a`、torch `2.14.0+cu130`、transformers `5.20.2`；壓縮 4 層 5.725 GB）。
**35b 權重**：`aeon4-35b-a3b-liberated-nvfp4`（`AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` @ `143463c…`，65.96 GB 含 41 GB n-gram 表）
＋ `qwen4-35b-a3b-dflash2`（`incoai/Qwen4-35B-A3B-DFlash2` @ `c5a9152…`，790.6 MB）。
**27b 權重**：不變（`qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` ＋ `qwen3.8-27b-dflash2-aeon`）。

### 15.1 冷啟／結構 gate（2026-12-17 16:11–16:51 CST）

| Lane | 啟動 → READY | READY 耗時 | gate 結果 |
|---|---|---:|---|
| 35b single node0 | 16:11:33 → 16:14:34 | **3m01s** | health 200、models=`aeon`/1048576、plain/math/thinking/tool/vision/prefix-cache PASS、log ERROR 0 |
| 35b single node1 | 16:15:36 → 16:18:40 | **3m04s** | health 200、models=`aeon`、plain `AEON4 online` 200、log ERROR 0 |
| 35b TP2 cluster | 16:27:38 → 16:32:44 | **5m06s** | `cluster-compose-verify 35b` PASS 2/2、image gate PASS、`gb10 smoke` `HELLO-TP2-OK`、tool/vision/thinking PASS、log ERROR 0 |
| 27b TP2 cluster | 16:34:00 → 16:38:46 | **4m46s** | `cluster-compose-verify 27b` PASS 2/2、image gate PASS、`gb10 smoke` `HELLO-TP2-OK`、tool/vision/thinking PASS、log ERROR 0 |
| 27b single node0 | 16:39:29 → 16:44:31 | **5m02s** | health 200、models=`aeon`/262144、plain/math/thinking/tool PASS、log ERROR 0 |
| 27b single node1 | 16:46:18 → 16:51:20 | **5m02s** | health 200、models=`aeon`、plain `AEON4 online` 200、log ERROR 0 |

收工時（16:51 後）所有 TP2/single 容器已停；兩節點無容器、`:1234` health 000。舊 0.33 images
（11-23 / 11-25）與舊 35b 權重（`qwen3.6-35b-a3b-heretic-nvfp4`、`qwen3.6-35b-a3b-dflash`）
原保留供 rollback，**已於 2026-12-17 晚依使用者指示從兩節點移除**（回滾需重新 pull／下載）。
Node0/node1 皆經 `gb10 verify-models 35b`（body 34/34、drafter 6/6）PASS。

### 15.2 35b（AEON4 Qwen4-35B-A3B LIBERATED NVFP4；1M×8、GMU 0.80、prefix cache ON）

| 檢查 | 結果 |
|---|---|
| 模型契約 | `max_model_len=1048576`、`max_num_seqs=8`、`batch=16384`、`kv_cache_dtype=bfloat16`、`moe_backend=flashinfer_cutlass`、block-size 2304、`engram_config.disk_offload=True`、`AEON_PLE_FILE_DIR=` 空、`AEON_DRAFT_LMHEAD_FP8=1`/`AEON_TARGET_LMHEAD_FP8=1` |
| Plain／math | thinking off：`AEON4 online`（0.12 s）、`17*23 → 391`；thinking on：reasoning_tokens 12 |
| Tool／vision | tool call `get_weather {"city":"Taipei"}` finish=tool_calls；vision probe 200（`White`） |
| Prefix cache | single node0 long prompt 7.68 s → **0.318 s**（cluster 9.09 s → 0.351 s）；log `Prefix cache hit rate: 48.1%` |
| DFlash2 acceptance | single node0 Mean acceptance length **5.40**、Avg Draft acceptance **73.3 %**（區間 59.5–73.3 %）；cluster Mean **5.18**／Avg Draft **69.7 %** |
| KV cache | single node0 **3,059,572**（1M 最大併發 2.92×）、single node1 **3,065,876**；cluster **6,762,159**（**6.45×**）；TP2 KV 記憶體 76.06 GiB |
| MemAvailable（最低觀測） | single node0 12 GiB／node1 18 GiB；cluster node0 13 GiB／node1 10 GiB（皆 ≥ 8 GiB vendor floor） |
| Logs | node0/node1 `ERROR`/`Traceback` = 0；PYNCCL all-reduce；rank0/rank1 皆 join；`gb10 status` RDMA/NET 欄位因 0.35 log 格式空白（KV 可解析） |

### 15.3 27b（模型/參數不變；0.35 image）

| 檢查 | 結果 |
|---|---|
| 契約 | `max_model_len=262144`、`max_num_seqs=8`、GMU 0.85、TRITON_ATTN、fp8 KV、prefix caching **OFF**、qwen3/qwen3_coder parsers |
| Plain／math／thinking | cluster：`AEON4 online`、`391`（thinking on reasoning 11 tokens）；single node0：0.234 s、`391`、thinking on 1.02 s（reasoning 40） |
| Tool／vision／smoke | cluster：tool call OK、vision 200（`White`）、`gb10 smoke` `HELLO-TP2-OK`；single node0 tool call OK |
| DFlash2 acceptance | cluster Mean **5.00**／Avg Draft **57.1 %**；single node0 樣本 Mean 6.83／64.8 % |
| KV cache | cluster **4,503,112**（262K 最大併發 **17.18×**，85.15 GiB）；single node0 **1,668,672**（6.37×）、single node1 **1,660,688**（6.34×） |
| MemAvailable | cluster node0 11 GiB／node1 10 GiB；single node0 15 GiB／node1 18 GiB |
| Prefix caching 關閉驗證 | 同 long prompt single node0 37.84 s vs 36.97 s（無 cache hit） |
| Logs | node0/node1 ERROR = 0；PYNCCL all-reduce |

### 15.4 未做

- 更長的 soak（>300 s）、更多 reps 的 prefill/needle/低併發 decode 複驗尚未做；本輪已補 245K/1M `bench-ctx`、245K/1M needle @50%、C=4×300s soak（§15.6）。§2 為 0.33 歷史值。
- 35b TP2 是上游標示 derived 的配方，本輪已驗證 boot/2-rank/功能/acceptance/KV/memory/prefill/needle/soak；更多 reps 效能複驗待補。
- 官方要求的 1M × 8 不代表 8 個滿 1M 同時駐留：TP2 KV 6.45× 1M、single 2.92× 1M，超出時 vLLM 會排隊/preempt。

### 15.6 長 context prefill／needle／soak（2026-12-17 17:56–19:27 CST，node0 各 1 boot）

- `bench-ctx.sh`（`BENCH_COLD=1`、`max_tokens=1`）：245,000 詞 → prompt 245,023–245,052 tokens；1,000,000 詞 → prompt 1,000,023 tokens；27b max 262,144 → 1M N/A。
- Needle：`scripts/bench-needle.py --depth 0.5 --needle ZEBRA-QUARTZ-4821`（thinking off，exact match 檢查）。
- Soak：`scripts/bench-soak.py --concurrency 4 --duration 300 --max-tokens 512 --thinking on`。

| 指標 | 27B cluster | 27B single | 35B cluster | 35B single |
|---|---:|---:|---:|---:|
| 245K prefill (tok/s) | **682.3**（359.15 s） | **384.0**（638.07 s） | **4,442.4**（55.16 s） | **4,253.3**（57.61 s） |
| 1M prefill (tok/s) | N/A（ctx 262K） | N/A | **5,108.7**（195.75 s） | **4,605.6**（217.13 s） |
| Needle 245K @50% | **exact ✓**（350.46 s，699.3 tok/s） | **exact ✓**（631.89 s，387.8 tok/s） | **exact ✓**（45.79 s，5,351.8 tok/s） | **exact ✓**（51.08 s，4,798.2 tok/s） |
| Needle 1M @50% | N/A | N/A | **exact ✓**（240.86 s，4,152.2 tok/s） | **exact ✓**（268.51 s，3,724.6 tok/s） |
| Soak requests／errors／probe mismatch | 61 ／ 0 ／ 0 | 44 ／ 0 ／ 0 | 274 ／ 0 ／ 0 | 207 ／ 0 ／ 0 |
| Soak truncated | 18 | 11 | 29 | 17 |
| Soak aggregate tok/s | 61.6 | 44.8 | **251.7** | **192.0** |
| Soak p50／p95 (s) | 20.92 ／ 37.60 | 31.76 ／ 49.39 | 3.30 ／ 9.34 | 4.66 ／ 12.26 |

- Soak `duration_s`：322.0（27b cluster）／310.1（27b single）／308.0（35b cluster）／306.1（35b single）；
  `truncated_empty_content` 是 thinking 吃滿 512 token 的既定契約，非錯誤；`completion_tokens` 分別 19,847／13,892／77,527／58,776。
- 原始證據：`~/docker-stacks/logs/{27b,35b}/extras-035-{cluster,single}-*.log`、`prefill-035-{cluster,single}-{245000,1000000}.log`、
  `needle-035-{cluster,single}.{jsonl,log}`、`soak-035-{cluster,single}.{jsonl,log}`。
- 27b cluster/single 的 245K prefill 與 needle 效能與舊 0.33 同量級（0.33 245K prefill：cluster 697／single 393.5 tok/s）；35b（Qwen4 1M）prefill 4.2–5.1k tok/s，1M needle 兩模式皆 exact。

### 15.7 2026-12-19 follow-up — 35b Sampling defaults 更新（official 2026-12-17）

- 官方 `AEON-7/AEON4-35B-A3B-LIBERATED` commit `f5aca500`／HF revision `2bc98267`（weight/config 未變）將
  35b 建議 `--override-generation-config` 改為
  `{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.5,"repetition_penalty":1.0}`；
  image repo 當下仍寫舊的 `{"repetition_penalty":1.0}`。
- 已更新 `cluster-profiles.d/35b.conf`（commit `0fe8a4f`）與兩節點 `docker-compose-35b-single.yml`
  （sha256 `b3260ee4…`；舊檔備份 `.bak-20261219-sampling`）。
- Validation（2026-12-19 03:46–04:03 CST）：35b TP2 boot 03:46:58→03:51:18（**4m20s**）、
  `cluster-compose-verify 35b` PASS 2/2、`gb10 smoke` `HELLO-TP2-OK`、plain（不帶 sampling 參數）200
  `AEON4 online`、tool call 200；35b single node0 03:51:56→03:55:01（**3m05s**）、node1 03:55:15→03:58:20
  （**3m05s**）、health 200/models aeon/plain/tool 全 PASS；兩節點 argv 與 server log 均顯示新
  `override_generation_config` 六鍵。無 ERROR 行。
- **2026-12-19 12:49–13:31 新 sampling 全套重跑（35b cluster + single node0）**：C1–C8 每格
  `any_errors=0`、`REPS=3` 中位、`PREFILL_RUNS=0`：

| 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | vs 舊取樣 | vs 舊 0.33 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 35B cluster 新 sampling（12-19） | 117.4 | 179.8 | 196.6 | 269.0 | 294.8 | 343.0 | 388.7 | 426.7 | **2216.0** | +1.8 % | −13.4 % |
| 35B single 新 sampling（12-19） | 94.1 | 133.0 | 163.9 | 212.3 | 242.9 | 281.9 | 307.0 | 327.5 | **1762.6** | +10.7 % | +4.0 % |
| 35B cluster 舊取樣（§15.5） | 94.5 | 164.7 | 197.4 | 275.9 | 302.7 | 341.1 | 384.2 | 417.3 | 2177.8 | — | −14.9 % |
| 35B single 舊取樣（§15.5） | 59.1 | 128.9 | 160.8 | 194.3 | 224.3 | 254.5 | 276.7 | 293.0 | 1591.6 | — | −6.0 % |

  - 新 sampling reps：cluster C1 `[67.6,125.6,117.4]`、C8 `[414.6,451.0,426.7]`；single C1 `[82.4,104.4,94.1]`、C8 `[315.8,327.5,328.4]`；acceptance 31.6–55.6%。
  - 新 sampling 長 context／soak：35B cluster 245K prefill **5,529.1 tok/s**（44.31 s）、1M **5,079.6**（196.87 s）；
    needle 245K **exact ✓**（43.89 s）、1M **exact ✓**（241.38 s）；soak C=4×300s **265 req／0 err／0 probe mismatch／32 truncated／252.6 tok/s／p50 3.643 s／p95 9.437 s**。
    35B single 245K **4,855.9 tok/s**（50.46 s）、1M **4,636.2**（215.70 s）；needle 245K **exact ✓**（50.10 s）、1M **exact ✓**（266.94 s）；
    soak **206 req／0 err／0 probe mismatch／22 truncated／190.2 tok/s／p50 4.613 s／p95 12.444 s**。
  - 原始檔：`~/docker-stacks/logs/35b/rerun-sweep-035-sampling-{cluster,single}.log`、`prefill-035-{cluster,single}-sampling-*.log`、
    `needle-035-{cluster,single}-sampling.jsonl`、`soak-035-{cluster,single}-sampling.{log,jsonl}`。
  - 測試完成後已停 35b；原先在線的 `dsv41flash` 已還原（03:58:25→04:03:39 READY 為凌晨驗證，重跑後 13:31:33→13:36:48 READY，health 200）。
- **§15.5／§15.6 的 35b 數字為 2026-12-17 舊 override 基線**（已由上表新 sampling 取代現行值）；27b 數據不受影響。

### 15.5 C1–C8 decode sweep（2026-12-17 17:05–17:44 CST）

協定：`scripts/bench-sweep.sh <lane> 035-<cluster|single>`、`BENCH_IGNORE_EOS=1`、`MAXT=400`、
預設取樣、每格 `REPS=3` 取中位、`PREFILL_RUNS=0`。新 0.35 各臂皆 node0 1 boot；舊 0.33 為 §2.1/§2.3/§2.5
（cluster 兩 boot 均值、27b single 1 boot、35b single 兩 boots 均值）。**35b 已更換為 AEON4 Qwen4-35B-A3B
權重族，非同一模型 A/B。** 每格 `any_errors=0`。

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

- 35B cluster reps：C1 `[57.1, 94.5, 104.2]`、C2 `[125.1, 164.7, 188.3]`、…、C8 `[391.4, 417.3, 429.9]`；
  acceptance 36.0%（C1）→51.9%（C6）→47.4%（C8）。
- 27B cluster reps：C1 `[23.8, 45.7, 54.3]`、C2 `[54.6, 87.5, 57.0]`、…、C8 `[160.1, 171.6, 169.3]`；acceptance 21.8–32.7%。
- 35B single reps：C1 `[55.9, 79.2, 59.1]`、…、C8 `[292.0, 310.0, 293.0]`；acceptance 38.9–49.3%。
- 27B single reps：C1 `[23.5, 26.2, 28.0]`、…、C8 `[112.9, 125.2, 110.8]`；acceptance 22.8–36.5%。
- 原始檔：`~/docker-stacks/logs/35b/bench-sweep-035-{cluster,single}-20261217-*.txt`、
  `~/docker-stacks/logs/27b/bench-sweep-035-{cluster,single}-20261217-*.txt`。
- 判讀：27b 升 0.35 後 Σ 為 cluster +3.0%／single +10.7%（C5–C8 高原形狀保留）；35b 換 Qwen4 模型族後
  Σ 為 cluster −14.9%／single −6.0%，C1 等低併發格 3 reps 變異大（如 35b cluster C1 57.1/94.5/104.2），
  結論以 Σ 與趨勢為主，建議後續以更多 reps／warm 複驗。

### 15.8 2026-12-24 27b Sampling follow-up（upstream `generation_config` 2026-12-17）

- 觸發：HF `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` rev `2800b09d1f7a`
  （2026-12-17）將 `generation_config.json` 的 `repetition_penalty` 由 1.05 → **1.0**
  （values >1 可能破 tool-call XML；4 個 safetensors shard／`config.json`／`tokenizer.json` 不變）。
  官方 TP=2 model card override：
  `{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}`。
- 變更：`cluster-profiles.d/27b.conf` `EXTRA_ARGS`（commit `a60ca1e`）＋兩節點
  `docker-compose-27b-single.yml`（sha256
  `2ad1925a561f1e74324088f015e2c97dffa8adb1575988c362f98fdfaf4eae22`、備份
  `.bak-20261224-sampling`；舊 `eea955b6…`、兩節點 byte-identical）；contract 不變
  （262144×8、GMU 0.85、prefix cache OFF、DFlash2 n=7、無 YaRN）；image 仍 `b6fefb13…` 無更新。
  本地 27b model dir 的 `generation_config.json` 仍為 1.05（未改模型檔；runtime override 生效）。
- 驗證：27b TP2 boot **3m50s**（14:35:02→14:38:52）；`cluster-compose-verify 27b` PASS 2/2；
  `gb10 smoke` `HELLO-TP2-OK`；預設取樣 plain `27B-SAMPLING-OK` 200、tool call
  `get_weather {"city":"Taipei"}` 200；兩個 rank 容器 args 與 vLLM log 顯示 override 六鍵生效
  （log 有效預設 `repetition_penalty 1.0 / presence_penalty 0.0 / temperature 0.6 / top_k 20 /
  top_p 0.95 / min_p 0.0`）。單次 sanity decode C1 41.3／C4 180.3 tok/s（非正式 sweep）。
- Single：node0 14:39:58→14:45:34 READY（**5m36s**）、node1 14:46:04→14:50:59 READY（**4m55s**）；
  兩者 args／log 確認 override、tool call 200（node1 另驗 plain `27B-SINGLE1-OK`）。
- 還原：14:51:15→14:53:50 `dsv41flash` READY、health 200（node0/node1 容器在線）。
- **補作全套重跑（2026-12-24 15:03–16:11 CST）**：
  - Sweep（3 reps 中位、400 tok、預設取樣、每格 `any_errors=0`）：
    | 臂 | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | Δ vs 舊取樣 |
    |---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
    | 27B cluster 新 sampling | **43.5** | **82.0** | **113.2** | **122.0** | **143.9** | **166.4** | **170.2** | **171.0** | **1012.2** | **+11.5%** |
    | 27B single 新 sampling（node0） | **30.0** | **56.4** | **73.0** | **83.8** | **100.0** | **109.5** | **104.9** | **147.5** | **705.1** | **+9.2%** |
    | 27B cluster 舊取樣（12-17） | 45.7 | 57.0 | 88.2 | 117.4 | 130.9 | 141.3 | 157.7 | 169.3 | 907.5 | — |
    | 27B single 舊取樣（12-17） | 26.2 | 48.7 | 66.2 | 84.9 | 90.0 | 99.6 | 117.2 | 112.9 | 645.7 | — |
    （reps：cluster C1 [23.5 43.5 51.2]、C2 [75.6 89.2 82.0]、C3 [113.5 113.2 96.5]、C4 [109.5 137.6 122.0]、C5 [143.9 161.3 122.2]、C6 [166.4 170.4 151.3]、C7 [170.2 165.9 171.6]、C8 [145.5 171.0 185.0]；single C1 [30.0 29.0 34.9]、C2 [56.7 56.4 54.2]、C3 [71.0 73.0 75.2]、C4 [83.8 82.9 88.1]、C5 [106.8 100.0 93.1]、C6 [109.5 116.5 100.2]、C7 [122.0 99.9 104.9]、C8 [147.5 148.7 135.0]；acceptance cluster 28.0–42.0%／single 29.7–40.6%。）
  - 245K prefill（245,084 tok、`BENCH_COLD=1`）：cluster **695.9 tok/s**（352.156s；舊 682.3 +2.0%）／single **389.3**（629.470s；舊 384.0 +1.4%）。
  - Needle 245K @50%（`--needle ZEBRA-QUARTZ-4821`、thinking off）：cluster **exact ✓**（245,062 tok、352.914s、694.4 tok/s）／single **exact ✓**（626.789s、391.0 tok/s）。
  - Soak C=4×300s（thinking on、max_tokens 512）：cluster run1 62 req、errors=1（1 筆 `medium+probe` HTTP 200 finish=length 512 tokens 用盡、content 135 字截斷→probe token 缺失；非 HTTP 錯誤）／61.9 tok/s；重跑 r2 **61 req／0 err／0 probe mismatch／15 truncated／63.1 tok/s**（p50 22.643s／p95 36.846s；舊取樣 61.6 +2.4%）；single **44 req／0 err／0 probe mismatch／12 truncated／45.5 tok/s**（p50 24.801s／p95 51.866s；舊取樣 44.8 +1.6%）。
  - 證據：`~/docker-stacks/logs/27b/bench-sweep-035-sampling27-{cluster,single}-*.txt`、`rerun-sweep-035-sampling-27b-{cluster,single}.log`、`prefill-035-sampling27-{cluster,single}-245000.log`、`needle-035-sampling27-{cluster,single}.{jsonl,log}`、`soak-035-sampling27-cluster{,-r2}.{log,jsonl}`、`soak-035-sampling27-single.{log,jsonl}`。
  - 還原 `dsv41flash`：16:11:49→16:14:24 READY、health 200、node0/node1 容器在線。
- 35b 本次檢查無新變更（sampling 已於 12-19 套用）。
