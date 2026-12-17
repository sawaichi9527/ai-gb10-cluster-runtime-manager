# `_overdue_recipe/` — retired recipe archives (NOT loaded, NOT deployed)

本目錄封存**已退役（退休）配方**的完整快照：封存的 profile conf、它當時部署的
compose yml、它依賴的 runtime patches，以及 `recipe_README.md`（該配方的歷史
量測／benchmark 記錄與退役原因）。

**Docker image 與模型檔不上傳**（repo 體積與授權考量）；每個子目錄在
`recipe_README.md` 記錄還原時該去哪裡取回 image／模型。

## 命名慣例

```text
<profile>_<image name + tag>_<yyyymmdd>/

deepseek_anemll-dspark-vllm-gx10-011_20261009/
deepseek-vision_anemll-dspark-vllm-gx10-011_20261009/
```

image ref（`ghcr.io/anemll/dspark-vllm-gx10:0.1.1`）中的 `/` `:` 以 `-` 取代、
tag 的點去掉（`0.1.1` → `011`）；日期 = 退役（封存）日。

## Inventory

| 目錄 | profile | image | 退役日 | 說明 |
|---|---|---|---|---|
| `deepseek_anemll-dspark-vllm-gx10-011_20261009/` | `deepseek` + `deepseek-tune` | `ghcr.io/anemll/dspark-vllm-gx10:0.1.1` | 2026-10-09 | 舊主線（官方 0731 fp8 + DSpark k=7）；被 eugr-b12x + Dspark-Ablit 配方繼承 |
| `deepseek-vision_anemll-dspark-vllm-gx10-011_20261009/` | `deepseek-vision` + `deepseek-vision-tune` | 同上 | 2026-10-09 | 舊 Vision-Exp lane（`CMD_WRAPPER` + 17 個 MiaAI hotfix）；被 eugr-b12x 原生 vision 配方繼承 |
| `deepseek_eugr-spark-vllm-b12x-nightly-20261006_20261105/` | `deepseek` | `eugr/spark-vllm-b12x:nightly-20261006` | 2026-11-05 | eugr-b12x 配方的**舊 image 世代**（B12X 仍為獨立 `lukealonso/b12x` wheel）；被 `nightly-20261102` 取代 |
| `deepseek-vision_eugr-spark-vllm-b12x-nightly-20261006_20261105/` | `deepseek-vision` | 同上 | 2026-11-05 | 同上（原生 vision 分支） |
| `deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261006_20261105/` | `deepseek-nvfp4` + `deepseek-nvfp4-tune` | 同上 | 2026-11-05 | 同上 ＋ **draft-MXFP4 hotfix 的 2026-10-06 pin**（單 image pin，見該目錄 README） |

每個子目錄包含：

- `*.conf` / `*.conf.base` — byte-identical 封存 profile（SHA256 見下表）
- `docker-compose.<profile>.yml` — **由封存 conf 重新渲染**的 deploy-contract compose
  （conf 才是 source of truth；compose 每次啟動都重渲染，此檔供比對／參考）。
  `--api-key` 已置換為 placeholder `<REDACTED:from-cluster.env>`
  —— 真實 key 在 `~/docker-stacks/config/cluster.env`，永不同時入庫。
  Anemll 世代於 2026-10-09 渲染；`nightly-20261006` 世代於 2026-11-05 渲染。
- `patches/<dir>/` — **僅在該配方依賴 runtime patch 時存在**，內容是對應 repo 根目錄
  相對路徑的快照（`nightly-20261006` 世代的 `deepseek-nvfp4` 帶
  `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py` 的舊 pin；
  Anemll 世代帶 `patches/dspark-vision/` 與 `NOTICE.md`）
- `recipe_README.md` — 配方身分、歷史 benchmark 記錄、退役對決、還原步驟

封存檔案 SHA256（2026-10-09 驗證）：

| 檔案 | sha256 |
|---|---|
| `deepseek-anemll.conf` | `3147b4e99e6b040f2318b865666132f79d4ed72f9f475db0f0c48eaee78f0562` |
| `deepseek-tune.conf` = `.base` | `e0c1f2655c9c3b85686abe6d9b22097721641c4987ee2946578433a5ddfef6c` |
| `deepseek-vision-anemll.conf` | `0df27c387a380e40cb9549c20147956047429db801c76337cc2664f5869eaafe` |
| `deepseek-vision-tune.conf` = `.base` | `5e70ec4e012440b46a9e615a4cc07ac470b54e37baa71134bbb720ff0b3c7470` |

（兩組 tune `.conf` 與 `.base` 相同 = campaign 結束時已還原成 pristine 基線。）

封存檔案 SHA256（2026-11-05 驗證，`nightly-20261006` 世代）：

| 檔案 | sha256 |
|---|---|
| `deepseek.conf` | `d86f03c384d13cb3bd11d0b050a093e050c9a82eb788606a2b10264c9994fa61` |
| `deepseek-vision.conf` | `9324c45241dddad50c0e636b3d6fe9c298ee9f1b8f42d4eef070e95ffc498070` |
| `deepseek-nvfp4.conf` | `fe0bc068d7416c83d2c0ea5c077bcd330b5844c8849aa6e46b904f51b8c7ddf8` |
| `deepseek-nvfp4-tune.conf` = `.base` | `979cbefc704fd992bb39682ab7cde2a341d7d317b77184dfad3c6eeb9464a7df` |
| `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py` | `962cb60d5118098e341c590a2a3b17d9b6fb17f549a42d19c4a843abaab69bc3` |

（`deepseek-nvfp4-tune.conf` 與 `.base` 相同 → 2026-10-08 campaign 結束時已還原為 pristine N0，
與當時記錄的 `sha 979cbefc704fd992` 一致。該 hotfix 是**舊 pin**：live 樹已改釘
`nightly-20261102`，兩者不可混用。）

封存檔案 SHA256（2026-12-17 驗證，`nightly-20261102` 世代整體退役）：

| 檔案 | sha256 |
|---|---|
| `deepseek.conf` | `821a2de993c0e2041e551be5ada74b87cdc175d882fbb4622b63d2cdf3ee5b24` |
| `deepseek-vision.conf` | `1048cd3430dafaaf19c84130df3d670645c4a3c27bd94d74e21f7e356afe55b7` |
| `deepseek-nvfp4.conf` | `6a6908f0ec3d85966fcb6c2e59dfb68c7743d31ae1ba180979123251c5a1dee0` |
| `deepseek-nvfp4-tune.conf` = `.base` | `2b45111a04173c99f56acc1daa19aa4cccb32ea1ecb9cfea993717854b3a95e4` |
| `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py` | `dba043f9be0dff003a797c95416fb477013a104e50de6dc9ca0fb8fbe9c34817` |

封存檔案 SHA256（2026-12-17 驗證，**DeepSeek-V4.1-Flash-1017** 兩條 lane 退役）：

| 檔案 | sha256 |
|---|---|
| `dsv41flash.conf` | `8c9edb87493b9484d2f6b224a50656d79302f66ca2a8cc48410c2e2c8e6e9073` |
| `dsv41flash-256k8.conf` | `003ffb90d936b2b6b2a9f98ac934cbd078cbd58b24e33ee1deb3908b092fc583` |

**不入庫（by design）：**

- Docker image —— 所有世代的 digest pin 都記在各 conf 的 `IMG_SHA256` /
  `IMG_SHA256_NODE1`，還原步驟說明如何取回。**`nightly-20261006` 世代已於 2026-11-05
  依使用者決定從兩節點直接刪除**（不保留 rollback 實體，僅保留設定與 pin；要還原須重新
  `docker pull` 該 dated tag，若 Docker Hub 已 prune 則無法還原）。
  Anemll 世代的 `ghcr.io/anemll/dspark-vllm-gx10:0.1.1` 同樣未入庫。
- 模型權重 — 各配方的模型路徑、pinned revision 與保留狀態見
  `recipe_README.md`；`nightly-20261006` 世代的三個 checkpoint 在 2026-11-05 仍由新 image
  的 lane 共用，但**2026-12-17 隨三條 0731 lane 一併從兩節點刪除**
  （`deepseek-v4-flash-0731-dspark-ablit`、`deepseek-v4-flash-vision-exp-ablit`、
  `deepseek-v4-flash-0731-nvfp4`，各節點約 477 GB；image `eugr/spark-vllm-b12x:nightly-20261102`
  亦已自兩節點刪除）。還原需重新下載權重／重新 pull image。
  同樣在 2026-12-17，**DeepSeek-V4.1-Flash-1017** 的 EAQ v1 2.9bpw checkpoint、Engram 47/48、
  kit clone 與自建 image `tensorfold-dsv41:exl3-tp2-8a98ae503d85` 已自兩節點刪除（僅保留
  DeepSeek-V4.1-Flash-1214 的 checkpoint／Engram／image）。

## Loader 安全性

loader（`cluster-common.sh: list_cluster_profiles`）只掃描
`cluster-profiles.d/*.conf` 頂層；本目錄在 repo 根目錄，**永遠不會被當成
live profile**。原 `cluster-profiles.d/_backup/`（2026-09/10 用途）已於
**2026-10-09 依使用者決定整併至此**：檔案 byte 內容不變，只是改成
配方自帶（conf + compose + patches + recipe_README）的目錄形態。

## 還原（rollback）總綱

各配方完整步驟見其 `recipe_README.md` 的「還原」節；通用形態：

```sh
# 1. conf 放回 live 路徑
cp _overdue_recipe/<dir>/<conf>.conf cluster-profiles.d/<live>.conf
# 2. runtime patches 放回 repo 根目錄（conf 的 SYNC_DIRS 依 ${REPO_DIR}/patches/dspark-vision 解析）
mkdir -p patches
cp -r _overdue_recipe/<dir>/patches/dspark-vision patches/
# 3. 雙節點確認 image + 模型存在（pin 見 conf；模型路徑見 recipe_README.md）
# 4. 啟動
gb10 use <profile>
#    （SYNC_DIRS 會在啟動時自動佈署 patch 目錄；fail-closed wrapper 套不上就不起服）
```

封存的 compose yml **不直接部署** —— `cluster-up` 每次啟動都從 conf 重渲染；
還原後第一次 `gb10 use` 會在節點的 stack dir 產生當下版的 compose。
| `dsv41flash-exl3-vllm_mia-vllm-2.9bpw_20261209/` | `dsv41flash-exl3-vllm` | `ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks:2.9bpw` | 2026-12-09 | 1017 的 vLLM kit 路線（no-spec）；上游 2026-09-19 後無 commit、無新基底，由 Mia TF Zig 取代 |
| `dsv41flash-tensorfold_x00byte-tf-1017_20261209/` | `dsv41flash-tensorfold` | `deepseek41-tensorfold:1017`（自建） | 2026-12-09 | 1017 的 Python TensorFold 0.6.0 路線（drafts off）；由同 upstream 的 Zig 引擎取代 |
| `qwen38flash_mia-vllm-qwen38flashNext_20261209/` | `qwen38flash` | `vllm/vllm-openai:qwen38-flash-next` | 2026-12-09 | Qwen3.8 Flash-Next 125B vLLM TP2+EP（MTP3、zh draft 詞表）；由 TensorFold lane 承接 |
| `deepseek_eugr-spark-vllm-b12x-nightly-20261102_20261217/` | `deepseek` | `eugr/spark-vllm-b12x:nightly-20261102` | 2026-12-17 | 0731 fp8 DSpark mainline（k=7、`CUDAGRAPH_CAPTURE=64`）；由 Mia TF DeepSeek-V4.1-Flash lanes 整體取代，節點資產已刪 |
| `deepseek-vision_eugr-spark-vllm-b12x-nightly-20261102_20261217/` | `deepseek-vision` | 同上 | 2026-12-17 | 0731 Vision-EXP ablit（原生 vision、k=6、capture 56）；同上，節點資產已刪 |
| `deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261102_20261217/` | `deepseek-nvfp4` + `deepseek-nvfp4-tune` | 同上 | 2026-12-17 | 0731 NVFP4（k=5）+ draft-MXFP4 fail-closed hotfix；同上，節點資產已刪 |
| `dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/` | `dsv41flash` + `dsv41flash-256k8`（**DeepSeek-V4.1-Flash-1017**） | `tensorfold-dsv41:exl3-tp2-8a98ae503d85`（自建） | 2026-12-17 | **DeepSeek-V4.1-Flash-1017**（EAQ v1 2.9bpw + ABLIT；Mia TF Zig @ `c7f2b851`；1M×4／256K×8）整體退役，僅留 1214；image／body／Engram／kit／cache 已刪 |
