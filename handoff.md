# handoff.md — ai-gb10-cluster-runtime-manager（本機 checkout）

> 本檔是本機中繼 checkout 的交接摘要。主要開發在 **node0**（`~/workspace/ai-gb10-cluster-runtime-manager`，branch **`main`**；2026-09-29 實測 node0 為 `main`／upstream `origin/main`、工作區乾淨 —— 舊文件寫的 `keystone` 已於 `496c9b1` 併入 main、**非**現役 checkout）＋ Forgejo `829522`；本機僅作中繼存取，修改前先確認是否應改在 node0。
> 建立：2026-09-18；更新：**2026-12-09（晚）**：**`qwen38fn-nvfp4` 升級到上游 `dc05c912`**（patches 0010–0012：full prompt cache 下 `endPass` segfault、跨 rank admission 不一致、rank0 長 batch record 順序）＋ **image 改本地建置**（`tensorfold-qwen38fn:zig-db28187`，`tf.patches=3dfe459421d5`；published `57a020c8d666` 與此 patch set 不符，pull 驗證不過）。**`qwen38flash`（vLLM lane）同日退役**：conf ＋ `patches/qwen38flash/` 封存 `_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/`，兩節點 image／stack／cache 已刪，**權重保留**（TF lane 仍使用）；服務 lane **10 → 9**，代價是此模型不再提供 `response_format`／`guided_*`／`logprobs`／`n>1`。驗收：READY、`kit rc=0`、`/health` 200、`/v1/models=aeon`、tool call ✓、vision ✓，收尾切回 `dsv41flash` READY。**同日再改名 → `qwen38fn-nvfp4`**（kit 目錄、log、kernel cache 一併改名；舊名保留在本檔的歷史敘述與 `docs/` 日期文件中）→ 見「2026-12-09（續）」§3；**2026-09-20**（DeepSeek V4 Flash **Vision-Exp** lane 上線：同一顆 Anemll image + 啟動 wrapper；bench-c / bench-ctx / bench-mm 實測；`cluster-up` 新增 `SYNC_DIRS` 自動同步 patch 目錄；**vision 開 prefix caching + `dspark-swa-prefix` hotfix**、長上下文邊界 261K/262144、圖片高併發 C=8/16；本檔納入版控並同步三方）；**2026-09-29** 上游查核（Anemll 無新 image/tag、MiaAI-Lab main 未動且 23 檔 byte 全同）→ 見「定期檢討追蹤」；**2026-09-29（後續）** qwen38flash 對齊上游 `2c86a1d0`（GMU 0.80／prefix caching ON／block-drop backport／index share）並完成冷啟驗證（READY、KV 29.88 GiB、無回歸）→ 見「qwen38flash 對齊上游 + 冷啟驗證」；**2026-09-29（後續之二）** DeepSeek-V4.1-Flash **EXL3 2×GB10 選型查核**（取得兩顆可下載 arm64 image 的 digest、證實 sfxnz image 未發佈、TP=2 對 3.5bpw 不可行、各線 benchmark 與 NVIDIA 論壇口碑）→ **本輪不新增 lane**（維持 `deepseek-vision` 為 2-Spark 多模態），詳見 `docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md`；**2026-09-30** 上游再查核（deepseek 與 deepseek-vision 的 **image／配方／官方權重皆無更新** → 兩 lane 現行設定即為最新、無需變更，含首度補查官方權重 commit 比較，見 `docs/DEEPSEEK_UPSTREAM_REVERIFY_2026-09-30.md`）；**2026-09-30（續）** 27b／35b 上游再查核（兩 lane 共用的 `ghcr.io/aeon-7/aeon-vllm-ultimate` 最新 dated tag 仍 `2026-09-18-v0.29.0-omni`＝現行 pin、digest 不變；27B/35B 四個 HF 來源 body/drafter 最後 commit 為 09-18／08-19／07-15／06-28，**皆無 09-19 後更新** → 無需變更，見 `docs/QWEN_27B_35B_UPSTREAM_REVERIFY_2026-09-30.md`）；**2026-10-03** `mimo26flash` lane 上線（MiMo V2.6 Flash MOPD，TP2 vLLM+DFlash，見同名章節）；**2026-10-05** `mimo26flash` NVFP4 變體 A/B + DFlash cliff 探測（兩變體皆過）→ **定案 MXFP4**、延後調優 C/D/E 註記於 docs §7、**服務切回 `deepseek`**、README 同步 → 見「2026-10-05」章節；**2026-10-07** DeepSeek **V4 Flash Vision** 同 image 調優 A/B（V0–V5 + V-win，獨立 `deepseek-vision-tune` lane）→ **只升一個旋鈕 `--long-prefill-token-threshold 1024→0`（V3）**，`deepseek.conf` 全程未動、生產 gate 全過；記錄 production lane boot 散佈 8.1% 無法驗證 2.7% 效應、cold prefill 32K 判為噪聲、garble soak `thinking:true` false alarm → 見「2026-10-07 — DeepSeek V4 Flash Vision」章節；**2026-10-07（續）** `deepseek-nvfp4` lane **建置**（NVIDIA NVFP4 0731 checkpoint + `eugr/spark-vllm-b12x`，Phase 1–2：下載/傳輸 + profile/白名單/文件，**Phase 3 開機另排**）→ 見「2026-10-07 — deepseek-nvfp4 lane 建置」章節；**2026-10-08（續）** `deepseek-nvfp4` **Phase 3 完成**（boot ×4：seccomp/safetensors 兩個啟動修復 → DSpark acceptance 垃圾 draft 根因＝共享 NVFP4 quant dict 把原生 MXFP4 draft 建成 ModelOptNvFp4（上游 #49133 closed）→ `hotfix-dspark-draft-mxfp4` 容器啟動補丁 → **全 gate PASS**：acceptance 2%→**27%**（temp0，pos0 0.629）／**49–59%**（temp0.7）、單流 16→**33.6 tok/s**、prefix-hit 44.8×、garble 3/3、compose-verify 過）→ 見同章節「Phase 3」；**2026-10-08（三）** C1–C8 完整併發 benchmark（47.1→**129.9 tok/s**、**2.76×**、accept 41–50% 全程不崩）+ `bench-c.sh` metrics scrape auth 修正（`/metrics` 401）、**NVFP4 KV（`nvfp4_ds_mla`）A/B 負結果**（三重硬閘、回退 fp8）→ README「已部署服務」正式列入 `deepseek-nvfp4`（**現役**）+ benchmark 區塊重寫，tag **`v1.5.0`** → 見 Phase 3 第 6/7 項與「版本標記」
> **2026-10-22（續二）**：**README v2 重構 + `v2.0.0`**。README 由 982 行（堆疊 5 個 dated「現況」block、同模型兩代配方各一節、~510 行逐模型 benchmark）壓到 **435 行**：新增 §1「30 秒上手」（現役以 node0 實測釘死）、§2.2 單一 lane 總表、§2.3 兩組對等 lane 對照、§5 lane 目錄（參數＋契約＋最新一次量測）、§9 **更新記錄（History）**；詳細 A/B 與歷史移入新檔 **`docs/BENCHMARKS.md`**（450 行），舊版全文封存 **`docs/_archive/README_ARCHIVE_2026-10-22.md`**（含 provenance 標頭，正文逐字相同）。**只動文件，零 runtime／CLI 行為變更。**
> **2026-10-22**：**`qwen38fn-nvfp4` 上線（TensorFold TP2，Qwen3.8 Flash-Next 的第二引擎）**（**註：2026-12-09 起 vLLM 版已退役、本 lane 改名 `qwen38fn-nvfp4`；同日晚新增去審查姊妹 lane `qwen38fn-ablit`；本檔較早段落沿用舊名 `qwen38flash-tensorfold`**） —— 與 vLLM 版 `qwen38flash` **共用同一份 124 GiB checkpoint**、**對等 lane／無主備**、互斥；上游 kit 釘 **v1.1 `f8287ef40319`**、image `zig-db28187-f3e1300f4f62`（digest `e188128d…`，只在 node0 拉，再 `docker save | ssh` 走 CX7）。同 session A/B：decode 固定 400 tok C1/C2/C4/C8 **55.0/82.5/150.3/287.2** vs **40.6/42.0/89.5/157.6** tok/s、cold prefill **3,465/3,240/2,989** vs 2,770/2,809/2,559 tok/s、cold boot **1 分 53 秒** vs **13 分 58 秒**。驗收全過（smoke／toolcheck 3/3／prompt reuse 99.3%／exact PASS／200k needle／vision 正確）。兩個坑：`cluster-up` 的 kit 前置 gate 需要把本地 image 也 tag 成 registry ref；容器內權重要用**相對** symlink 橋接（絕對 symlink 會斷）。詳見 `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`。
> **2026-10-21（續四）**：**`qwen38flash` draft 詞表 A/B 定案 → 預設改 `zh`**。node0 兩臂各 reps 6（每個 C 覆蓋 6 個 prompt）：中文 decode **+45~61%**（C1 27.7→44.5、C8 114.4→165.8 tok/s）、acceptance **+30 pp**（四格全正）；英文控制組在本 lane 的 boot 漂移帶內（同設定兩次開機 normalized 0.80–1.32）。副產品：**第一版 harness 的「英文掉 35%」是假訊號** —— C=1 永遠只打 prompt 0（該 prompt 英文 acceptance 74.8%，其餘 prompt 4–58%），已修為每 rep 輪換 prompt。完整方法/caveats 見 `docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`。同輪發現並修正一個**既有**閘門落差：Compose v5 會對所有 `ipc: host` service 注入 `security_opt: ["label=disable"]`，`cluster-compose-verify` 原本判為 FAIL（兩 rank），修正後 **PASS**。
> **2026-10-21（續三）**：**`qwen38flash` 對齊上游 `cd839d0b`（2026-09-29 HEAD）** —— 10 個既有 patcher 在 HEAD 上 **10/10 byte-identical**；自 `2c86a1d0` 之後上游只有 5 個 commit（7 個語言 65k draft 詞表 + `build_draft_vocab_extend.py` + 4 個 docs）。本輪把 8 個新檔 vendored、加入 **`Q38_DRAFT_VOCAB`** 旋鈕（預設 47k 不變，未知值 fail-closed）、更新 NOTICE pin，並新增 A/B harness `scripts/bench-draft-vocab.py`（英文控制組 + `ignore_eos` 定長 + `/metrics` acceptance 差值）。預設 render 與 HEAD **逐 byte 相同**（7 lane × 2 rank 的 args/env/mounts）。詳見同名章節。
> **2026-10-21（續二）**：**1017 兩條 lane 定為「對等並列、無主/備」**（使用者裁示「兩條都要，並列到 `gb10`」）。`dsv41flash-exl3-vllm` 與 `dsv41flash-tensorfold` 在 `bin/gb10` 六處白名單本就完全對等，本輪只把語意寫清楚並補齊 gate 對稱：README 兩 lane 章節改為「對等 lane（非主/備）＋依負載選擇」，AGENTS 新增 Fact 並明文禁止再加 fallback／主備欄位，`dsv41flash-tensorfold.conf` 補 `EXTRA_MODEL_DIRS`（與 exl3 同一 Engram 來源）。互斥是 TP2 通則（每條吃滿 2× GB10 且綁 `:1234`），所以「並列」＝對等註冊、單一時間一條在線、`gb10 use` 互切。同日 node0 實跑：`verify-models dsv41flash-tensorfold` **PASS**（checkpoint 52/52 ＋ Engram 3/3，兩節點）、`restart` **327 s → READY**。詳見同名章節。
> **2026-10-20（續三）**：**`dsv41flash-tensorfold` 上線（第二條 1017 路線，TensorFold TP2）** —— 自建 image `deepseek41-tensorfold:1017`（基底 `nvcr.io/nvidia/pytorch:26.07-py3`，18/18 擴充 prebuild）＋ 共用權重／packed Engram。`gb10 use dsv41flash-tensorfold` **READY ~6 分鐘**、`cluster.py check` PASS。實測 decode **C1 39.3／C2 61.7／C4 88.2／C8 120.7 tok/s**（**drafts off**；drafts on 只有 27.5／60.8）、prefill 848–916 tok/s、vision ✅。DSpark 在 1017 上同樣是負收益（MTP 位寬）→ 定案關閉。
> **2026-10-20（續）**：**1017 首啟實測 —— 可用，但 DSpark speculative decoding 在此 pack 上是負收益**。首啟 ~11 分鐘；`17*19=323`、600K context、vision、prefix cache（同 prompt 17.62s→0.48s ≈37×）皆正常。**decode C1**：DSpark k=3 **13.8 tok/s**（接受率 20.7%）、k=5 **11.5**（14.5%，per-pos 39.8/20.4/6.9/3.5/1.7%）、**no-spec 24.5–24.7**；C2 聚合 36.2；冷 prefill 1,110–1,183 tok/s。**定案 `SPEC_METHOD=none`**（另已套 1017 的 MTP dense K6 修正：k=3 22.5%、k=5 13.3%，仍不足）。
已套 x00byte 旋鈕 → **C1 24.2／C2 36.9／C8 79.3 tok/s**（262144 context、8 seqs、1 GiB KV）。
服務介面＝**`http://192.168.23.215:1234/v1`**（CX7 僅叢集內部，非服務介面）。node0 `27b` 與 node1 `comfyui-jdaln` 已停。
**已成為正式 TP2 lane**：`gb10 use dsv41flash-exl3-vllm`（`LAUNCH_STYLE="kit"`，READY 約 5.5 分鐘）。
> **2026-10-20**：**DSV4.1-Flash-1017 下載與 Node0→Node1 鏡像完成（Phase 0/1）** —— 走 **MiaAI-Lab vLLM kit（免 build）**；權重 **385.5 GiB**（EXL3 43 shards 196.3 GiB ＋ 1017 Engram shards 47/48 189.1 GiB）下載於 node0（`nohup`、串列、`HF_MAX_WORKERS=1`、約 12 小時 @ ~9–10 MB/s），再經 **CX7 rsync** 到 node1（quant 377.6 MB/s、engram 364.4 MB/s，各約 9 分）。Image `…-exl3-2x-dgx-sparks:2.9bpw` digest **`sha256:2f0cf3ad…1dce`**（與 09-29 記錄的 `:latest` 相同），`docker save|ssh docker load` rc=0。**尚未開機**（需先 `gb10 stop`）。詳見 `handoff.md` 同日章節。
> **2026-10-19**：**三份文件現況校正 ＋ DeepSeek-V4.1-Flash-1017 初步評估** —— 盤點發現 `handoff.md`／`AGENTS.md`／`README.md` 的「現況」區塊仍停在 2026-10-09 配方繼承之前（Anemll 配方寫成現役、`deepseek-nvfp4` 寫成未開機、缺 `mimo26flash`／`deepseek-nvfp4-tune`），本輪**只校正現況區塊**、已定案歷史章節一字不動。另新增 1017 評估與**凍結決策**：路線＝**MiaAI-Lab vLLM kit（免 build）＋ 1017 EXL3 2.9bpw**、**場外試跑、暫不整合 `gb10`**；stack 目錄 `~/docker-stacks/mia-vllm-dsv41flash/`，模型放共用池 `deepseek-v4.1-flash-1017-exl3-2.9bpw/`＋`deepseek-v4.1-flash-1017-engram/`；下載只在 node0、串列、`nohup`、完成後經 CX7 rsync 到 Node1；去審查待 2.9bpw sidecar。詳見「定期檢討追蹤」的 DSV4.1-1017 小節與 `### 2026-10-19` 章節。
> **2026-10-14**：**`comfyui-jdaln` 上線（Node1 唯一 ComfyUI runtime）** —— clone `ef7a677b`、建置 144 s、`:8188` 200、ComfyUI 0.38.0、2812 node types；過程中修掉 **17.5 h 掛死**（404 的 `ComfyUI-VDN-H3` clone 卡 credential prompt）與 **`gb10-single-boot` 假 READY**（commit `537c64e`），並依使用者裁定**裁剪 asset 範圍**（allowlist 置空：預設 93 GiB + workflow-asset 階段 +174 GiB 起跳 → 只保留 `z-image-turbo-core`，`use`→READY 46 秒）。詳見 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`。
> **2026-10-14（續）**：**兩條 Node1 runtime 同日退役**（使用者裁定）—— ① `comfyui`／aeon：HF token 先搬至 `~/docker-stacks/config/hf_token` 再刪 stack（71 GB）+ image（26.7 GB），flux2 權重**無備份**；② `minimaxh3`：**先驗證後拆** —— jdaln 的原生 MiniMax H3 節點跑通 i2v（`prompt_id d91692b7`、`status=success`、204.5 s、產出合法 MP4）才拆 stack（135 GB）+ image（32 GB）+ 輸出目錄；repo 側 `git rm` 兩個 conf 與 `src/minimax-h3/`（45 檔）；③ **同日稍後追加：`minimax-h3-sglang` 也一併清除**（依使用者追加指示）—— 目錄 **56 GB**（全在 `models/quantized`）+ 2 個 image **≈105 GB**，各 `Untagged`+`Deleted` rc=0，image 總數 11→9；其 `FAILURE_ANALYSIS.md` 內容已於刪除前擷取、留存於下方「`FAILURE_ANALYSIS.md` 原文留存」。三者合計磁碟 `used 2.1T→1.8T`、`avail 1.5T→1.8T`、59%→51%。詳見 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §11–§12。④ **同日再追加（續二）**：盤點發現退役只做一半 —— Node0 還留著 `minimax-h3` 135 GB + `comfyui-aeon` 54 GB + image 16.8 GB（~204 GB），已全數清除；並依使用者指示「經 CX7 用 rsync」把 `comfyui-jdaln` 鏡像到 Node0（stack 124 GB／114,316 檔 rsync 335 s ~396 MB/s，image `docker save|load` 128 s，**byte 驗證通過**；Node0 端**未實測 boot**）→ 見「2026-10-14（續二）」。
> **2026-10-09**：`deepseek-vision` **配方繼承（promote）**——對決 `eugr/spark-vllm-b12x:latest` + `deepseek-v4-flash-vision-exp-ablit`（候選 lane `deepseek-vision-b12x`，B0/B1/B2 三 boot）vs README 舊配方記錄：decode Σ 535.3/545.9 vs 538.1（−0.5%/+1.4%，持平）、prefill 131K–261K 全欄 **+9~14%**、accept +1pp、prefix-hit 正確性 gate **無需任何 hotfix 即過**（HIT 50.9×、輸出位元組一致）→ 條件成立。**唯一升版旋鈕 `CUDAGRAPH_CAPTURE 48→56`**（上游 verbatim 48 於 C7/C8 掉 capture range，Σ −6%）。新 `deepseek-vision.conf` 已改寫（原生 vision、無 `CMD_WRAPPER`/`SYNC_DIRS`）；舊 Anemll 配方 byte-identical 封存於 `_overdue_recipe/deepseek-vision_anemll-dspark-vllm-gx10-011_20261009/`（conf+compose+patches+`recipe_README.md` 自帶、含還原步驟）；**舊官方模型 `models/deepseek-v4-flash-vision-exp` 依使用者決定兩節點暫留、後續再議**。詳見 `docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md`。另依使用者決定，舊配方的 A/B lane `deepseek-vision-tune{,.conf.base}` 同日**歸檔**至同一 `_overdue_recipe/` 目錄（白名單移除；未來 vision 調優需從新配方另立 lane）。
> **2026-10-09（續）**：`deepseek`（mainline）**配方繼承（promote）**——對決 `eugr/spark-vllm-b12x:latest` + `deepseek-v4-flash-0731-dspark-ablit`（drowzeys Anchored-Tensors；候選 lane `deepseek-b12x`，D0 單 boot）vs README E5 記錄：decode Σ **693.3 vs 670.7（+3.4%，8/8 格全正）**、prefill 131K–261K **+16~18%**、accept **+2.3pp（33.4%）**、prefix-hit 正確性 gate **無需任何 hotfix 即過**（HIT 38.5×、輸出逐字一致）、soak（3×3 完整性、garble 3/3、262K 近硬限、health 200）全過 → 條件成立。配方差異：KV fp8（nvfp4_ds_mla 此 image 不可行）、**capture 64**（公式 8×(k+1) 配保留的 k=7；上游 48 是配 k=5）、batched 8192、GMU 0.85、無 `CMD_WRAPPER`/`SYNC_DIRS`/patches。新 `deepseek.conf` 已改寫；舊 Anemll 配方 byte-identical 封存於 `_overdue_recipe/deepseek_anemll-dspark-vllm-gx10-011_20261009/`（`deepseek-anemll.conf` SHA256 `3147b4e9…` + compose + patches + `recipe_README.md` 自帶、含還原步驟）；**舊官方模型 `models/deepseek-v4-flash-0731-official` 依使用者裁定兩節點暫留、後續再議**。候選 lane `deepseek-b12x.conf` 已刪、白名單還原。過程記錄：profile 寫入 `COMPILATION_JSON` 轉義反斜線導致 boot arg 錯誤（修正＋harness 加 90s 早錯檢查）；soak 兩個假警報（腳本未 source `cluster-common.sh` 致 401；verbose 列舉格式打滿 400 tok 預算——皆非模型回歸）。詳見 `docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`。另依使用者決定，舊配方的 A/B lane `deepseek-tune{,.conf.base}` 同日**歸檔**至同一 `_overdue_recipe/` 目錄（白名單移除；未來 mainline 調優需從新配方另立 lane）。
> **2026-10-09（續二）**：**退役配方歸檔結構整併**——依使用者決定新設 repo 根目錄 `_overdue_recipe/`，子目錄命名 `<profile>_<image+tag>_<yyyymmdd>/`：`deepseek_anemll-dspark-vllm-gx10-011_20261009/` 與 `deepseek-vision_anemll-dspark-vllm-gx10-011_20261009/`。每個子目錄自帶：封存 conf（byte-identical，含 tune `.conf.base`）、**由封存 conf 現場重新渲染的 compose yml**（`--api-key` 已脫敏為 `<REDACTED:from-cluster.env>` placeholder，實 key 仍在 `~/docker-stacks/config/cluster.env`）、`patches/dspark-vision/` 副本（17 patch + `vision_exp/` + `NOTICE.md`；原 repo 根 `patches/dspark-vision/` 已移入兩份封存，**還原時須複製回 repo 根**——封存 conf 的 `SYNC_DIRS` 解析 `${REPO_DIR}/patches/dspark-vision`）、**`recipe_README.md`（該配方歷史 benchmark 記錄 + 退役對決 + 還原步驟 + 模型保留註記）**、頂層 `_overdue_recipe/README.md`（命名慣例/Inventory/還原總綱/封存 SHA256 表）。**Docker image 與模型檔不上傳**（digest pin 與模型路徑記錄於說明檔）。原 `cluster-profiles.d/_backup/` 全數移入後撤銷（loader 只掃 `cluster-profiles.d/*.conf`，新目錄在 repo 根永遠非 live）；AGENTS／README／兩份 A/B doc／現役 conf header／`bin/gb10` 註解的 `_backup/` 引用同步改寫。
> **2026-09-20（後續）**：**Qwen3.8 Flash-Next 125B NVFP4（TP2+EP、MTP3）上線**；同日起 **compose 為唯一啟動 lane**（移除 docker-run 分支）；**27b/35b 改走 compose**；node0 `~/docker-stacks/aeon-vllm-omni/` 清理。詳見下方「已完成（2026-09-20 後續）」。
> **2026-09-20（後續之二）**：**node-local 佈局歸位**——每個 lane 一個以 image 命名的 `~/docker-stacks/<stack>/`（`STACK_DIR`+`COMPOSE_FILE` materialize）、**cache 每 lane 獨立**（`~/.cache/vllm-<lane>[-cluster|-single]`，移除共用的 `~/.cache/huggingface` 容器掛載）、**log 統一** `~/docker-stacks/logs/<profile>/`；刪除單機 `runtimes.d/{qwen38flash,glm53flash}.conf`。詳見「已完成（2026-09-20 後續之二）」。

## 目前狀態（本機 checkout）

- 分支：`main`，HEAD = 本檔所在的 commit（`git log -1`）；最新正式版本 tag = **`v2.5.0`**（2026-11-28，tag 物件 `a7947b5` → commit `2f982b4`，兩 remote 各一 Release：Forgejo `id=45`、GitHub `id=461342963`，body 與 tag message 逐字相同；兩邊 release 清單皆 **21 個**、逐筆 `body -ceq` tag message、`draft/prerelease=false`、`target=main`）。往前 `v2.4.0`→`1070ba7`（tag 物件 `2b75384`）、`v2.3.0`→`a1f0966`（commit `8fdc662`）、`v2.2.0`→`4d4ccc7`（tag 物件 `5587e62`）、`v2.1.0`→`bf75e07`、`v2.0.0`→`85ae333`、`v1.9.0`→`d7a1d17`、`v1.8.0`→`271b1e9`、`v1.7.0`→`32e79c4`、`v1.6.0`→`84f343c`、`v1.5.0`→`3201363`、`v1.4.1`→`cc76cbd`、`v1.4.0`→`6aff00d`、`v1.3.4`→`a92d2bc`、`v1.3.0`→`2474cf8`、`v1.3.1`→`276348c`、`v1.3.2`→`168cb99`、`v1.3.3`→`9bb2006`）。**2026-11-27 事故與修復**：發 `v2.3.0` 時一段 PowerShell 批次把**兩邊 19 個 Release 全刪**（原因見下），已用 annotated tag message 當唯一來源**全部重建**；`v2.4.0` 起改用只新增、先展平＋檢查筆數的腳本。**破壞性批次前必須先展平 IRM 回傳並印出候選清單與筆數**（`Invoke-RestMethod` 會把 JSON 陣列包成單一物件，`Where-Object` 因此把整個陣列判為命中）。早期：2026-09-20 session 共 22 個 commit `a1cba34`…`79a79cb`，其後為本檔的 sync commit。
- **cluster profile 現況（2026-12-09 校正）**：`cluster-profiles.d/` 有 **9 條服務 lane**（`27b`/`35b`/`deepseek`/`deepseek-vision`/`deepseek-nvfp4`/`qwen38fn-nvfp4`/`mimo26flash` ＋ 兩條 1017：`dsv41flash`（1M×4）／`dsv41flash-256k8`（256K×8），**同一 Mia TF 配方的兩個 serving shape、無主/備**）＋ 1 條 A/B 專用（`deepseek-nvfp4-tune`）；`deepseek-nvfp4` 於 **2026-10-08** Phase 3 完成上線。**2026-10-09 兩次配方繼承（promote）**：`deepseek`（mainline）與 `deepseek-vision` 皆改為 `eugr/spark-vllm-b12x:latest` ＋ dspark-ablit 系 checkpoint（舊 Anemll 配方 byte-identical 封存於 `_overdue_recipe/`，僅為備份）。`mimo26flash` 自 10-03 上線做 NVFP4 A/B ＋ cliff 探測後**定案 MXFP4**、待命（見 `docs/…2026-10-03.md` §11）。
  **2026-11-28 收工時無 lane 在線**（`gb10 stop` ＋ 兩條 single 已停；上一條在線是
  `deepseek-nvfp4`，依使用者裁示未恢復）。body/image 詳見下方「Profile 現況」表。
- 同步狀態：**本機＝Forgejo（origin，`829522`）＝GitHub（`sawaichi9527`）**，本次文件校正即為最新 commit。**node0 live lane 依使用者裁定不校正**：2026-10-15 09:22 快照實際為 `aeon-vllm-27b`（`comfyui-jdaln` 調試態）；使用者已裁定此為**刻意進行中**的 `gb10-single` 部署／調試狀態，TP2 `deepseek`／`deepseek-nvfp4` 為**後續目標態**（詳見 2026-10-15 章節）。
- `handoff.md` 已納版控（`37bee4c` 起；本次更新亦將 commit）
- `.gitignore` 已覆蓋 `config/cluster.env`、`state/last-runtime`、logs、`*.bak-*`

## 兩個 CLI

| CLI | 角色 |
|---|---|
| `gb10` | 叢集（TP2），thick layer over `scripts/cluster-*`；Node0 控制面，Node1 headless |
| `gb10-single` | 單節點 runtime manager；`node0` local compose，`node1` 經 `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102` |

## 存取方式（開發機 → node0）

> 供 agent／維護者在 Windows 開發機上操作 node0。**本節不含任何密碼**（密碼向維護者索取，勿寫入 repo）。

| 項目 | 值 |
|---|---|
| 主機 | node0＝`spark-25d5`＝**`192.168.23.215`**（Node1＝`spark-8095`＝`192.168.23.216`） |
| 使用者 | `eye` |
| Repo 路徑 | `~/workspace/ai-gb10-cluster-runtime-manager`（branch `main`，upstream `origin/main`） |
| 認證 | **登入密碼**。sshd 同時開放 `publickey,password`；但本機 `~/.ssh/id_gb10_maint`（`opencode-gb10-maint`）與 `~/.ssh/id_rsa` **皆受 passphrase 保護**，且 Windows `ssh-agent` 服務為 `Disabled`，非互動 ssh 無法解鎖私鑰 → 實務上走 password。 |
| 工具 | `Posh-SSH`：`New-SSHSession -ComputerName '192.168.23.215' -Credential (New-Object System.Management.Automation.PSCredential('eye', (ConvertTo-SecureString '<pw>' -AsPlainText -Force))) -AcceptKey`，執行完 `Remove-SSHSession`（2026-09-29 實測可用） |
| 常見誤判 | 公鑰**已在** node0 `~/.ssh/authorized_keys`（第 3 行，fingerprint `SHA256:jcGtEB2cn4hLffmTiWCtPxZksYqBNMh8q6zGwYLD77I`）；金鑰登入失敗**不是**授權問題，而是私鑰 passphrase／agent 未啟動。以 admin 啟用 `ssh-agent` 並 `ssh-add` 後即可免密碼。 |

node0 對 node1 的連線（由 node0 發起）走 CX7 區網：`ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`（見上表 `gb10-single`）。

## 關鍵事實（勿當 bug「修」）

- **`cluster-common.sh` 自動解析 `REPO_DIR`**，腳本可攜；保持此方式。
- **Compose＝合約，CLI＝便利層**；發展合約在 `~/docker-stacks/`。
- **Node-local 佈局**：每個 runtime 的節點側產物在 `~/docker-stacks/<stack>/`（stack 名＝image 來源）：`aeon-vllm-ultimate`(27b/35b；**2026-11-26 由 `aeon-vllm-omni` 改名**)、`eugr-spark-vllm-b12x-deepseek`(deepseek)、`eugr-spark-vllm-b12x-vision`(deepseek-vision)、`eugr-spark-vllm-b12x`(deepseek-nvfp4)、`mia-vllm-openai-qwen38flashNext`(qwen38flash)、`tonyd2wild-vllm-mimo26flash`(mimo26flash)、`comfyui-dgx-spark`(comfyui-jdaln)。stack 內含 materialize 的 compose 與 `patches/`。**`~/` 根不得有佈署產物**。同時跑 cluster+single 的 lane（27b/35b）compose 加 `-cluster`/`-single`；cluster-only 用 `docker-compose.<profile>.yml`。
- **Cache 每 lane 獨立**：`~/.cache/vllm-<profile>`（cluster-only）或 `~/.cache/vllm-<profile>-{cluster,single}`；各 conf 的 `AUTOTUNE_CACHE_REL` 指向自己的根。**Log 統一** `~/docker-stacks/logs/<profile>/`（boot + compose/container）。
- **統一 AEON stack**：`~/docker-stacks/aeon-vllm-ultimate/`（**2026-11-26 由 `aeon-vllm-omni` 改名**；`docker-compose-27b-single.yml` + `docker-compose-35b-single.yml` + `docker-compose-{27b,35b}-cluster.yml` + `flash_attn_029_patched.py`）。**權重同日移出至共用池 `~/docker-stacks/models/`**（兩條 lane 原本是全 repo 最後兩個 override `MODELS_BASE` 的）；目錄名只代表 image 來源，**不編碼世代或部署模式** —— 自 2026-11-26 起 TP2 與 single 用同一 image repo 的**不同 tag**（TP2 在 cluster conf `IMAGE`、single 在 `standalone.env` `AEON_IMAGE` + 自己的 compose）。`aeon-vllm-reasoning-eos` 已退休。
- **Profiles 資料驅動**：`cluster-profiles.d/`（27b / 35b / deepseek / **deepseek-vision** / **deepseek-nvfp4**（2026-10-08 上線）/ **qwen38flash** / **mimo26flash**，另 **deepseek-nvfp4-tune{,.conf.base}** 僅供 A/B），由 `cluster-common.sh` 載入；勿在 `cluster-*` 重寫死 profile 資料。
- **統一 LLM endpoint**：所有 runtime 走 OpenAI API **port 1234**，共用一組 `VLLM_API_KEY`。TP2 與 node0 single 共用 port → **互斥**（`gb10 use` 釋放 singles；`gb10-single use/start` 先拆 TP2）。
- **Lazy sudo**：`sudo_pass()` 重用 `SUDO_PASS`，無 prompt；unset 時互動或報錯，不 hang。
- **Placeholder**：`PLACEHOLDER=true` 的 conf 只印 "not deployed yet"。
- **Exclusive groups**：`runtimes.d/*.conf` 用 `MODE=exclusive` + `GROUP`（llm/image/video）；`use` 在同 group 內切換；`start` 對 exclusive 等同 `use`。
- **DeepSeek 僅叢集**：single `deepseek.conf` 已退休；`cluster-profiles.d/deepseek.conf` 為主線，自 **2026-10-09 配方繼承**起跑 `eugr/spark-vllm-b12x:latest` ＋ `deepseek-v4-flash-0731-dspark-ablit`（權重於共用池 `~/docker-stacks/models`；舊「官方 fp8 ＋ Anemll」配方封存於 `_overdue_recipe/`，僅為備份）。
- **三條 DeepSeek lane 共用同一顆 image**（`eugr/spark-vllm-b12x:latest`）：`deepseek`（0731-dspark-ablit）、`deepseek-vision`（vision-exp-ablit，**原生 vision、無 `CMD_WRAPPER`/`SYNC_DIRS`**）、`deepseek-nvfp4`（0731-nvfp4）；互斥切換。
- **新增（2026-09-20）兩個預設關閉的 profile hook，勿以為沒用**：
  - `CMD_WRAPPER`（`_compose_service`）：設定時改以 `entrypoint: []` + `bash -lc "<wrapper>; exec vllm serve <args>"` 啟動；未設＝輸出 **byte 不變**。
  - `SYNC_DIRS`（`cluster-up`，`"SRC:DEST"`）：boot 前把 SRC（Node0，repo）佈署到兩節點 DEST；未設＝no-op。
- **Cold start** TP2 約 7–15 min（vision 類似）；`cluster-up`/`gb10 use` 等到 `/health` 200 才報 READY。
- **TP2 27B prefix caching 刻意關閉**（見 `docs/ADR_2026-09-01_prefix_caching_dflash2.md`）。35b 已啟用 prefix caching（`a5fcc54`）。
- **ComfyUI 部署在 Node1 —— 自 2026-10-14 起只有一條**：
  - `comfyui-jdaln` = `jdaln/ComfyUI-DGX-Spark-Docker-opinionated`（**2026-10-14 上線**，`GROUP=image`+`MODE=exclusive`，見下方同名章節）。
  - `comfyui`（aeon / Flux 2 Dev）**已於同日退役**（stack + image 刪除、conf 移除），不再是 rollback。
    **不要**回退到更早的 `comfyui-personal`/`comfyui-work` 分拆。
- **`minimaxh3` 已於 2026-10-14 退役**：vLLM-API lane（`:8000`、OpenAI-compatible）的 stack（135 GB）與 image（32 GB）已刪，`runtimes.d/minimaxh3.conf` 與 `src/minimax-h3/` 已移除。MiniMax H3 圖生影片改由 `comfyui-jdaln` 的原生節點（`:8188`）提供，**拆之前已 render 驗證**。兄弟目錄 `~/docker-stacks/minimax-h3-sglang/`（目錄 56 GB + 2 image ≈105 GB）**同日稍後也已清除** —— 它是 2026-09-04 的失敗實驗封存、從未是 lane；`FAILURE_ANALYSIS.md` 內容已擷取留存於下方退役章節。現在 `~/docker-stacks/` 底下已無任何 `sglang` 痕跡。
- **刪 root 擁有的節點目錄不要用 `rm -rf`**：容器以 root 建立的子樹，`eye` 無父目錄寫入權 → `rm` 只會印「拒絕不符權限的操作」然後「成功」結束。改用 `docker run --rm -v <dir>:/t … sh -c 'rm -rf /t/*'`（在 namespace 裡就是 root，免 sudo）。同理，`bash -c "rm …; echo DONE > f"` 的 `DONE` **不算成功證據**（`;` 一定會寫），要 `rc=$?; echo $rc > f` 分開記。SSH `has timed out` 既可能代表遠端已完成、也可能代表被殺 → 重送前先查狀態。
- **`comfyui-jdaln` 的上游 healthcheck 是假陽性**（`curl ... || pgrep -af 'curl .* models/...'` 會匹配到 healthcheck 自己的 `sh -c` 指令列 → 永遠 `healthy`）。**可信閘門是 gb10-single 對 `:8188/` 的 loopback curl**，不要看 `docker ps` 的 health。
- **`comfyui-jdaln` 資產範圍已裁剪**（2026-10-14）：`.env` 的 `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST` 置空 + `docker-compose.yml:49` 預設值改 `${VAR-}` + `UPDATE_DEPS=false`。**要恢復 workflow gallery 就把 pack 名單寫回 `.env` 並把 `UPDATE_DEPS` 改回 `true`**；下載是冪等的（`download_if_missing` 跳過已存在檔）。
- **`comfyui-jdaln` 重建前必做**：複製 `SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`（上游 LFS 內容在我們的 checkout 缺失，只留 `.gitkeep`），否則 onnxruntime 會從原始碼編譯（數小時）。

## 2026-10-14 — `comfyui-jdaln` 上線（Node1 第二個 ComfyUI）

**完整記錄：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`。** 此處只留交接重點。

- **新 runtime `comfyui-jdaln`**（`runtimes.d/comfyui-jdaln.conf`，`GROUP=image`、`MODE=exclusive`），
  當時與既有 `comfyui`（aeon / Flux 2 Dev）**並存**而非取代。commit `72716a8`。
  **同日稍後依使用者裁定，`comfyui` 已退役**（見 §11 退役章節），本 runtime 成為 Node1 唯一 ComfyUI。
- Stack：`~/docker-stacks/comfyui-dgx-spark/ComfyUI-DGX-Spark-Docker-opinionated/`（clone `ef7a677b` +
  submodule `ComfyUI @ a5a00900`），模型/使用者資料 `~/docker-stacks/comfyui-dgx-spark/ComfyData/`，
  log `~/docker-stacks/logs/comfyui-jdaln/`。**建置 rc=0 / 144 s** → image
  `comfyui-dgx-spark-docker-opinionated-comfy:latest`（上游 compose 有 `build:.` 無 `image:`，
  tag 由 project name 推導，`PROJECT` 必須等於目錄名小寫）。
- **驗證**：`:8188` loopback+LAN 皆 **200**、ComfyUI **0.38.0**、**2812** node types、
  `gb10-single status node1` → `running / READY`、磁碟 106 G（1.5 T 剩餘）。
- **渲染 smoke test 過**：`POST /prompt` 排隊真 z-image turbo（1024×576、**4 步、cfg 1、
  res_multistep/simple**、`ModelSamplingAuraFlow` shift 3、`CLIPLoader type=lumina2`）→
  `status: success`、產出 `ComfyData/output/z-image_00001_.png`（709,670 bytes，約 30 秒）。
  完整 loader 參數見 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §8.0。

**三件踩坑（都已修，勿重犯）**：

1. **17.5 小時掛死**：`custom_nodes.txt` 指向的 `Saganaki22/ComfyUI-VDN-H3` 已 **404** →
   `git clone` 退回 credential prompt 卡在容器 stdin（`wchan=anon_pipe_read`、`read_bytes=0`）。
   **處置順序不可反**：先 `rm -rf` 殘缺目錄 → 再 `pkill -9 -f 'ComfyUI-VDN-H3[.]git'` →
   最後註解該行（先殺會讓迴圈下一輪重新 clone 再掛）。註解該行**必須等 entrypoint 讀取迴圈結束**才安全，
   中途改會位移 fd offset。
2. **`gb10-single-boot` 假 READY**：健康探測從未成功卻仍寫 `boot-ready.*` → `wait` 說 READY 實為死服務
   （本次直接踩到：`state/boot-ready.node1.comfyui-jdaln` 假稱 `10-12 21:52:30 READY`）。
   **修復 commit `537c64e`**（`+14/−2`）：`_ready` 旗標只在探測真成功時設；迴圈後為 0 → `exit 1`，
   迴圈內超時分支只 `break`。已 push 兩遠端 + node0 pull + `check-git-sync` SYNC_OK + 模擬兩情境通過。
3. **資產範圍爆量**：預設只有 `z-image-turbo-core`（19.27 GiB），但 `.env` 有**未註解**的
   `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST`（6 個 pack）→ helper `profiles.extend(...)` 擴成
   3 個 profile 共 **93 GiB**；緊接著 stage ② 掃 118 個 example workflow JSON 得 **204 個模型引用**，
   direct-URL 可解析 54 個 → 實測**再 +174 GiB / 約 8.8 h**（且 WanVideoWrapper 走 repo-候選路徑，
   97 個引用未量化，174 GiB 只是下限）。當時磁碟已 111 GiB。
   **三個陷阱**：(a) 預設值不在 `.env` 而在 `docker-compose.yml:49`；(b) `${VAR:-}` 把空值當未設，
   必須改成 `${VAR-}`；(c) `UPDATE_DEPS=true` 會在重啟時對 32 個 pack 逐個 `git pull`（GitHub 實測
   ~150 KB/s，每個都是新的掛死機會）。
   **使用者裁定「砍 ALLOWLIST，先讓服務上線」** → 註解 `custom_nodes.txt:56` + compose 改 `${VAR-}` +
   `.env` 設 `ALLOWLIST=`（空）與 `UPDATE_DEPS=false` → **`use` 到 READY 只花 46 秒**
   （00:13:46 → 00:14:32），已下的 111 GiB 全數保留。**已知殘餘**：
   `ComfyUI-SAM3-DGX-Spark` 匯入失敗（其 pin `comfy-env==0.2.61` 已被 PyPI 下架，最舊只剩 `0.3.0`）——
   **無功能影響**，11 個 `SAM3_*` 節點其實由 ComfyUI **core**（`comfy_extras.nodes_sam3d_body`）提供，
   該第三方 pack 貢獻 0 個節點。

## 2026-10-14 — Node1 兩條 runtime 退役（`comfyui`／aeon + `minimaxh3`）

**完整記錄：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §11–§12。** 此處只留交接重點。
兩者都在 `comfyui-jdaln` 上線並驗證**之後**才拆。

### ① `comfyui`（comfyui-aeon / Flux 2 Dev）— 使用者裁定「直接退役移除」

- **順序不可反**：HF token 原本在
  `~/docker-stacks/comfyui-aeon/workspace/.cache/huggingface/token`（**即將被刪的樹內**），
  且當時仍是 `minimax-h3/launch-download.sh` 的活憑證 → **先**搬至
  `~/docker-stacks/config/hf_token`（mode 600、37 B、sha256 prefix `7f871a56841c699c`），
  兩處 `TOKEN_FILE` 都改指過去，**再**動手。
- 刪除：image `ghcr.io/aeon-7/comfyui-aeon-spark:slim`（26.7 GB）+ stack（71 GB）。
  `grep -rn comfyui-aeon ~/docker-stacks` → 乾淨。
- **無備份的 flux2 權重（已永久刪除）**：`flux2_dev_fp8mixed` 34 GiB、
  `mistral_3_small_flux2_bf16` 34 GiB、`Flux2TurboComfyv2` 2.6 GiB、`flux2-vae` 321 MiB、
  `full_encoder_small_decoder` 238 MiB、4× KJNodes intrinsic LoRA 各 6.2 MiB。
  `comfyui-jdaln` **零 flux2 權重**，沒有遷移對象 → 要用只能重抓。
- **踩了三次才成功，兩個假成功訊號**（勿重犯，見「關鍵事實」）：root 子樹刪不動 +
  `;` 串接的 `DONE` 標記 + SSH 逾時的雙重語意。

### ② `minimaxh3` — 使用者裁定「退役」，但**先驗證再拆**

- **起因**：使用者問「jdaln 範本也有 MiniMax H3 圖生影片，是不是與 `minimax-h3/`、
  `minimax-h3-sglang/` 重複？」→ 查證結果是**三種不同層**（vLLM API `:8000` / SGLang 死實驗 /
  ComfyUI `:8188`），**介面不同、權重量化也不同**（原始 HF 分片 64 GB / NVFP4 12.5 GB /
  int8-convrot 20.9 GB），功能重疊但非替代品。仍依使用者裁定退役。
- **`minimax-h3-sglang` 從頭到尾不是 lane**，**且已於同日稍後依使用者指示一併清除**：
  `archive_sglang_experiment_2026-09-04/` 內有 `FAILURE_ANALYSIS.md`、
  `compose.*.failed.yaml`、`launch.*.failed.sh`，最後活動 09-04，repo 無任何 conf 引用。
  - **刪除範圍**：目錄 `~/docker-stacks/minimax-h3-sglang/` **56 G**（全部在
    `models/quantized`）+ 2 個 image **105 GB**（`429ac2d-cu134-ffmpeg` 45.8 GB、
    `429ac2d-nvfp4` 59.2 GB，各 `Untagged`+`Deleted` rc=0）。image 總數 11→9。
  - **為何可安全刪**：`qwen3vl_32b_minimax_h3_nvfp4_awq`(15 GiB)、
    `minimax_h3_video_vae_fp16`(4.9 GiB)、`minimax_h3_audio_vae_fp32`(578 MiB)
    三個 **jdaln 已有同檔**（在 `ComfyData/models/`，不同路徑）；其餘
    `.sglang.safetensors`／`.upstream.safetensors`／`.corrupt` 三個各 12 GiB
    是 SGLang 專用轉檔格式，只對已死的 runtime 有用（其中一個本身已損壞）。
  - **`.cache` 是 root 擁有** → 沿用容器內 `rm`，`rc=[0 0]`。
  - **刪除前先把 `FAILURE_ANALYSIS.md` 內容存進本檔**（見緊接的下一則「
    原文留存」），因為刪了就沒了。
- **`FAILURE_ANALYSIS.md` 原文留存（2026-09-04 stop-loss，刪除前擷取）**：
  > **Status: STOP-LOSS TRIGGERED (user decision). Experiment archived, NOT deleted.**
  > **Verified wins**: 上游 `MiniMax_H3_FL2VA_pruned_nvfp4.safetensors` byte-complete +
  > SHA256 `6ab7f0c4…9976f` (12528636865 B)；其 65-byte non-safetensors `L2P_bypass`
  > trailer（在 header tensor data 之外）會讓 strict `safe_open` 拒絕 → 清除後的
  > `.sglang.safetensors` = `truncate -s 12528636800`、`cmp -n` PASS、checksum
  > `9d49beb6`（記錄於 `SHA256SUMS.txt`）；transformer NVFP4 載入成功（`group_size=16`、
  > 274 excluded、12.87 GB）；text_encoder NVFP4-AWQ 載入成功（350 comfy_nvfp4 linear）。
  > **Failure (blocker)**: boot 走到 `audio_vae` → `ComponentCheckpointUnsupportedError`：
  > `audio_vae` 使用自訂 Diffusers 類別，無法吃 weights-only override
  > （`vae_loader.py:512`）。在允許規則內**無解**（不得移除/修改 override、無
  > `--component-paths.audio_vae` 開關、不能打 loader patch、無 nightly、不重建 image）。
  > **Retry path (future)**: 改用已淨化的 `.sglang.safetensors` 並重新量化，讓所有元件
  > 皆用標準 safetensors layout；或提供 loader 相容的 weights-only `audio_vae` override。
- **驗證閘門（使用者選「先跑一次 i2v 驗證」）**：jdaln 的 MiniMax 從未被 render 過
  （先前只測 z-image），所以先用**內建 blueprint 的原始接線**（把
  `ComfyUI/blueprints/Image to Video (MiniMax H3).json` 的 litegraph subgraph 展開）
  建 15 節點 API 圖 → `node_errors: {}` → `prompt_id d91692b7` → `status=success`、
  **204.52 s** → `MiniMax_H3_verify_00001_.mp4`（935,097 B、magic `ftyp isom`）。
  伺服器 log 確認四件套載入：`MiniMaxH3TEModel_` 14956 MB / `MiniMaxH3VideoVAE` 4965 MB /
  `MiniMaxH3` 19995 MB（`model_type FLOW_AV`）/ `MiniMaxH3AudioVAE` 312 MB。
  **注意接線事實**：blueprint **不含** `MiniMaxH3SigmaShift`、`MiniMaxH3AddGuide`、
  `EmptyMiniMaxH3LatentAV` —— `MiniMaxH3ImageToVideo` 自己產出 `positive`+`LATENT`，
  錨定由 `first_frame` 處理；預設不掛 LoRA、20 steps。
- **已知缺口**：`minimax_h3_ref2va` 沒下（§7 裁剪時被砍）→ `MiniMaxH3ReferenceToVideo`
  與「Reference to Video」範本仍跑不起來；`ImageToVideo`/`TextToVideo` 正常。
  51 個 MiniMax 節點中 **39 個本機**、12 個是雲端 API（`ComfyCloudMiniMaxH3*`/`MinimaxHailuo*`）。
- **刪除**：stack 135 G（64 G 權重 + 73 G HF cache + 1.6 G `.git`）、
  image `minimax-h3-dgx-spark:sm121-fp8` 32 GB、`~/Downloads/minimax-h3-output` 19 M
  （使用者：「一起刪」；其 `storage/*` 是 root 擁有 → 容器回退）、
  `runtimes.d/minimaxh3.conf`、`src/minimax-h3/`（45 檔）。
  **共享池 `~/docker-stacks/models/`（453 G）查證不含 minimax** → 拆它不影響他者。
- **失去的**：`:8000` 的 OpenAI-compatible API endpoint（腳本/批量/CI 路徑）。
  要用得改走 `:8188` 的 ComfyUI `/prompt` API；權重可依
  `docs/MINIMAX_H3_DEPLOYMENT_2026-09-01.md` 重抓，但實測 5–7 MB/s 是多小時等級。

### 磁碟

兩者合計：`used 2.1T → 1.9T`、`avail 1.5T → 1.7T`、**59% → 53%**。

## 2026-10-14（續二） — Node0 殘留清除 + `comfyui-jdaln` failover 鏡像建立

**起因**：Node1 側三項退役完成後，使用者提醒「Node0 與 Node1 之間的同步要透過 CX7 網路
作 rsync 比較快」。盤點後發現**退役只做了一半** —— Node0 還留著兩個退役 runtime 的副本。

### 1. Node0 殘留清除（~204 GB）

| 項目 | 大小 | 說明 |
|---|---|---|
| `~/docker-stacks/minimax-h3/` | 135 GB（217 檔） | 就是 2026-09-01 部署文件裡的「Node0 failover mirror rsync in progress」；最新 mtime 2026-09-01 23:17，含 `compose.yaml` + `.env`(600) |
| `~/docker-stacks/comfyui-aeon/` | 54 GB（3,919 檔，**5,054 個非 eye**） | 最新 mtime 2026-07-31 —— 比 Node1 那份還舊 |
| image `ghcr.io/aeon-7/comfyui-aeon-spark:slim` | 16.8 GB | Node1 當時是 26.7 GB，兩節點版本本就不同 |

**刪前查證**：repo conf 無人引用這兩個路徑、`state/` 無標記、**無任何容器**（running 或
stopped）使用。`minimax-h3-sglang` 從未出現在 Node0。

**執行**：兩目錄一次容器內 `rm`（`comfyui-aeon` 含 root 擁有 → 必須容器內）`rc=0`；
image `Untagged`+`Deleted` `rc=0`。

**磁碟**：`used 1.8T / avail 1.8T / 51%` → `1.6T / 2.0T / 46%`。

**未動**：Node0 的 `c0918`（`Created` 自 2026-09-18、image `ghcr.io/aeon-7/aeon-vllm-ultimate:
2026-09-18-v0.29.0-omni`、`cmd=null`、無 mount）—— 那是 AEON runtime 的 `docker create`
殘骸，與本次無關。

### 2. `comfyui-jdaln` failover 鏡像（經 CX7，124 GB + image）

使用者裁定：「把 node1 的 jdaln 鏡像到 node0」。全程由 Node0 發起、走 CX7：

```bash
# stack（在 node0 執行）
rsync -aHAX --no-o --no-g --delete \
  -e 'ssh -i ~/.ssh/id_gb10_cluster -o BatchMode=yes -o StrictHostKeyChecking=no' \
  eye@10.0.101.102:~/docker-stacks/comfyui-dgx-spark/ ~/docker-stacks/comfyui-dgx-spark/

# image —— 方向：Node1 才有，所以 Node1 save、Node0 load
ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 \
  'docker save comfyui-dgx-spark-docker-opinionated-comfy:latest' | docker load
```

**結果**：rsync **rc=0**、335 s、**114,316 檔 / 132.79 GB / ~396 MB/s**（磁碟瓶頸，NIC 尚有
餘裕）；image **rc=0/0**、128 s。

**驗證（byte-mirror）**：

- 檔案／目錄／symlink 數兩端**完全相同**：`114,316 / 16,298 / 6`，size 都是 124G。
- 抽查 >2 GB 權重 `hunyuan_video_720_fp8_e4m3fn.safetensors` 的 sha256
  `07ae20b5…d62426` **兩端一致**。
- 鏡像上非 eye 擁有條目 = **0**。`--no-o --no-g` 是刻意的：來源只有 1 個 uid 0 的目錄
  （`ComfyUI-DGX-Spark-Docker-opinionated/ComfyUI/user`），不加會在 Node0 複製出
  root-owned 檔 —— 本 repo 今天已經被這件事咬兩次。

**image「看起來不一樣」不是 bug**：Node1 用 containerd image store 存**壓縮**層
（`.Size` 6.87 GB），Node0 用經典 `overlay2` 存**解壓**層（`.Size` 10.28 GB）。**31 層
diff-ID chain byte-identical**、`Created`/`Entrypoint`/arch 相同，且 `docker save` 的
tarball 大小正好等於 Node1 的 `.Size`（多出的 36 KB 是 tar 元資料）。image ID 不同是
config 重序列化所致。`--entrypoint /bin/sh` smoke test 通過（Python 3.12.3、`/workspace`
完整；`ComfyUI`/`custom_nodes`/`venv` 是 runtime bind-mount、本來就不在 image 內）。

**我自己踩的方向 bug**：第一次把 `docker save` 放在 Node0 執行 → `reference does not
exist` + `unrecognized image format`，因為 Node0 根本沒有那顆 image。方向必須是
Node1 save → Node0 load。

**尚未驗證（重要）**：Node0 端**沒有實際 boot ComfyUI**。當時 Node0 正跑 27b TP2 cluster，
起 ComfyUI 會搶同一顆 GB10 GPU。所以這是**被動 byte-mirror，不是自動 failover lane**：
`runtimes.d/comfyui-jdaln.conf` 沒有 `NODE` 欄位（`gb10-single` 以參數指定節點），真要切換
得手動 `gb10 stop`（TP2）→ `gb10-single use comfyui-jdaln node0`，而**這條路徑尚未實測**。
重新鏡像就用上面同一行 rsync，不需要排除任何東西。

### 3. 輸出目錄改到 `~/Downloads/output/` + 測試產物清除

使用者指示：以後 jdaln 產出放 `~/Downloads/output/`，順便清掉兩個 Node 的
`ComfyData/output/` 測試檔。

**為什麼不能用 override 檔**：`scripts/gb10-single-boot:106` 是
`docker compose -p "$PROJECT" -f "$COMPOSE_FILE"` —— 明確 `-f` 會讓
`docker-compose.override.yml` **不被自動載入**。而輸出掛載位於**上游 git 追蹤的**
`ComfyUI-DGX-Spark-Docker-opinionated/docker-compose.yml` 第 30 行。因此改動直接落在
compose 本身，但做成**保留預設值**的參數化形式：

```yaml
      - ${COMFY_OUTPUT_DIR:-../ComfyData/output}:/workspace/ComfyUI/output
```

`.env`（gitignored）第 22 行設 `COMFY_OUTPUT_DIR=/home/eye/Downloads/output`。變數未設時
上游行為完全不變。

**前置查證**：`ComfyData/user/default/comfy.settings.json`（13 KB）**沒有任何 output 相關
鍵** → ComfyUI 不會釘住絕對路徑，只換掛載即生效。UID/GID `.env` 為 1000:1000、與 `eye`
一致。compose 改後 `config --quiet` **rc=0**。

**執行（node1）**：備份 `docker-compose.yml` 與 `.env` → `mkdir ~/Downloads/output` →
sed 改第 30 行 → 寫 `.env` → `docker compose up -d`（`Container comfyui Recreated`）。
容器掛載確認為 `/home/eye/Downloads/output -> /workspace/ComfyUI/output rw=true`，容器內
`touch` 寫入測試 **YES**，**`:8188` 約 10 秒即 READY**、`health=healthy`、`restarts=0`、
`/` 與 `/system_stats` 皆 200。

**清除**：兩節點的 `ComfyData/output/` 各刪 2 檔（`MiniMax_H3_verify_00001_.mp4` 935,097 B、
`z-image_00001_.png` 709,670 B）與空的 `video/` 目錄。node0 那份是靠**重跑同一條 rsync**
帶走的（`--delete` → `Number of deleted files: 3 (reg: 2, dir: 1)`，rc=0、4 秒）。目錄本身
保留（仍是上游預設路徑），底下剩 `qwen3-tts_voices/`、`exp_data/` 兩個 **空目錄**（custom
node 啟動時建的，不是測試輸出）。

**驗證**：node0/node1 的 `docker-compose.yml` 與 `.env` **sha256 完全相同**；node0 compose
解析 rc=0；node0 無 comfyui 容器（仍是被動鏡像），只有 `aeon-vllm-27b Up 2 days` +
`c0918 Created`。

**三個要記的限制**：

1. **compose 現在與上游分歧 2 行**（另一行是舊有的
   `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST` 預設值，與 `.env` 重複）。未來
   `git pull` 可能在這兩行衝突 —— 解法是保留 `${COMFY_OUTPUT_DIR:-../ComfyData/output}`。
2. **`~/Downloads/output/` 在鏡像範圍之外**（`~/docker-stacks/comfyui-dgx-spark/` 以外），
   所以產出**不會**被鏡像到 node0。這是刻意的：產物可重新產生。
3. 舊 mp4 已在刪除前撈到 Windows `C:\Users\Sawaichi\Downloads\`（sha256 一致）。

### 磁碟（Node0）

`1.8T used / 1.8T avail / 51%` →（刪殘留）`1.6T / 2.0T / 46%` →（+124 GB stack + image）
**`1.8T / 1.8T / 49%`**。

## 2026-10-07 — aeon 舊 image 清理（兩節點）

**背景**：使用者確認現行服務用 `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-09-18-v0.29.0-omni`
（= 27b/35b profile 的 `IMAGE` pin），舊版可刪。

**⚠️ 根因（第一次刪除後 09-11 又回來）**：兩節點各有一個 **9月13 session 遺留的
`/tmp/pull_watchdog.sh`**（`setsid` 起的 `while true` 迴圈，30 秒一次），內容是
「若沒有 `docker pull ghcr.io/aeon-7` 進程就自動重啟 `2026-09-11` 的 pull、log 停 600s
就 pkill 重拉」——所以第一次 rmi 後 9 秒即被拉回（`docker events` 可見連續 `pull` 事件，
`/tmp/pull029.log` 有 "watchdog: pull gone, restarting"）。**處置**：兩節點
`pkill -f 'pull_watch[d]og'` + 刪 script + 殺殘留 pull + 再 rmi；90s/120s 兩輪複查：
無 watchdog、無 pull 進程、**pull 事件為零**、aeon 僅剩 09-18、無任何 `/tmp/*.sh` loop
在跑。兩節點皆無 crontab / user timer 可疑項目（僅 launchpadlib）。
**教訓**：刪除鏡像前先查 `pgrep -af 'pull_watch[d]og'` 這類自動化殘留，否則會跟它打架
（`pkill -f` 注意自噬：模式內放 `[d]`/`[r]` 字元類，且指令列不要出現字面目標字串）。

**清理內容**：
- **node0**：刪 `2026-08-16-v0.27.1`（50.6 GB）與 `2026-09-11-v0.29.0-omni`（52.3 GB）、
  dangling `ab047f03a432`（20.6 GB）；先移除擋路的殘留容器 `c0911`（Created 狀態、
  2026-09-18 建、掛舊 image）。`c0918`（掛 09-18）保留。
- **node1**：刪 `2026-09-11-v0.29.0-omni`（74.6 GB）與 2 個 dangling（38.1 + 38 GB，
  回收 37.46 GB）。
- **設定指向同步**（否則刪完指向壞掉）：兩節點 `config/cluster.env` 的 `IMG` 與
  node1 `config/standalone.env` 的 `AEON_IMAGE`（node0 早已是 09-18）→ 全部改
  `2026-09-18-v0.29.0-omni`；repo `cluster-common.sh` 的 `IMG` fallback 預設值
  09-11 → 09-18。`~/docker-stacks` 內 config/compose/env/sh **零殘留**（複查）。
- 執行中服務不受影響：兩節點 `cluster-node*` 跑的是 `anemll/dspark-vllm-gx10:0.1.1`，
  未觸碰；`2026-09-18` 兩節點皆保留。

## 2026-10-07 — deepseek-nvfp4 lane 建置（Phase 1–2；Phase 3 完成 2026-10-08）

**動機**：mainline/vision 鎖在 `anemll/dspark-vllm-gx10:0.1.1`（上游疑似停止維護）。
新 lane 把同一代 0731 模型搬到**有持續 nightly CI** 的 `eugr/spark-vllm-b12x`
（`eugr/spark-vllm-docker`，DockerHub ~10.2 GB），**完全不動**
`deepseek.conf` / `deepseek-vision.conf`。

**選型定案（使用者拍板）**：
- checkpoint = `nvidia/DeepSeek-V4-Flash-0731-NVFP4`（0731 = 主線同代；DSpark heads
  保留未量化；~172 GB / 48 shards，非 gated、MIT、無上游 `SHA256SUMS` → 以 HF LFS
  sha256 oid 比對）
- stack dir = `~/docker-stacks/eugr-spark-vllm-b12x/` + compose
  `docker-compose.deepseek-nvfp4.yml`（full-convention）
- image 先 pull `:latest` 再把 manifest digest 鎖進 `IMG_SHA256`
- **模型與 image 只在 node0 下載一次**，經 10.0.101.x CX7 內網
  （rsync／`docker save|ssh docker load`）送 node1 —— 對外頻寬有限，不雙邊 pull
  （node1 先前誤啟的 eugr pull 已停止；node1 另有一個**非本 session** 的
  `aeon-vllm-ultimate:2026-09-11-v0.29.0-omni` pull —— 後續已結束，並連同舊 image 清理，
  見下方「2026-10-07 — aeon 舊 image 清理」）

**已完成（Phase 1–2，2026-10-07）**：
- 1.1 磁碟預檢：node0 2.2 T / node1 2.1 T 可用 ✅
- 1.2 `nohup hf download … --local-dir ~/docker-stacks/models/deepseek-v4-flash-0731-nvfp4`
  （log：`~/docker-stacks/logs/deepseek-nvfp4/hf-download.log`）＋ 1.4 node0
  `nohup docker pull eugr/spark-vllm-b12x:latest` —— **皆完成**（模型 48/48 shards、
  image digest `036c3076…`）
- **1.3 模型校驗 PASS**：49/49 LFS 檔（48 shards + index）對 HF `lfs.sha256` 全中、
  0 缺漏；`SHA256SUMS`（75 檔）產出於模型目錄
- **1.5 rsync PASS**：經 CX7 傳 node1（rsync log 0 bytes 無錯、兩端 59 條目）→
  `gb10 verify-models deepseek-nvfp4` **兩節點 PASS**（node0 75 OK、node1 全驗，rc=0）
- **1.4a image 已完成並經 CX7 內網送達 node1**（`docker save | ssh docker load`，
  log `docker-transfer-node1.log`；node1 早先誤啟的 eugr pull 已停）。
  **digest 兩節點表述不同是已知且已處理**：node0（registry pull）`sha256:036c3076…`、
  node1（containerd 重建 manifest）`sha256:dc0e9faa…`；**內容同一性已證**
  （29 層 diff ID 摘要與 `.Config` 摘要兩節點完全相同）。因此 gate 加了
  選用性 `IMG_SHA256_NODE1` 每節點 pin（其他 profile 未設＝行為不變），
  node0 實跑 `verify_profile_image_gate` **PASS**，bogus digest 反向測試**正確 fail**。
- `cluster-profiles.d/deepseek-nvfp4.conf`：eugr `deepseek-v4-flash-0731.yaml` 配方
  （B12X backends、dspark k=5 probabilistic、block 256、capture 48、GMU 0.85、
  `HEALTH_TIMEOUT=3600`（B12X JIT 首啟））× NVFP4 差異（`QUANTIZATION=none` 自動偵測、
  `KV_DTYPE=fp8`、per-lane cache `~/.cache/vllm-deepseek-nvfp4`）；boot-stage 候選與
  KNOWN RISK（prefix-hit 截斷、spec decode 未驗證、Marlin fallback 觀察）全寫在 conf 頭部
- `bin/gb10` 六處白名單（usage ×2、`PROFILES_BY_NAME`、`list`、use/start、restart）
- `scripts/cluster-common.sh` loader `unset` 列表補 `HEALTH_TIMEOUT`
  （27b/mimo26flash 既有的洩漏缺口）
- README（新 section、registry tree、deployed 清單、**同名舊 lane 警告**）＋本檔
- **驗證**：`bash -n`（gb10/conf/cluster-common）全過；node0 上 A/B render ——
  八條既有 lane（27b/35b/deepseek/deepseek-tune/deepseek-vision/deepseek-vision-tune/
  qwen38flash/mimo26flash）**byte-identical**、新 profile render 242 行正常、
  `gb10 list` 顯示正確

### Phase 3 完成（2026-10-08）

boot ×4，兩個啟動修復 + 一個 acceptance 根因 hotfix：

1. **boot #1 fail（io_uring/seccomp）**：Docker 預設 seccomp 擋 io_uring → 新增通用
   profile 欄位 `SECURITY_OPT=("seccomp=unconfined")`、`cluster-compose-verify`
   SecurityOpt 改 **subset match**（`10fff38` + `2cdec55`）。
2. **boot #2 fail（b12x loader strided conversion）**：`--load-format b12x` 對
   `mtp.1.ffn.experts.0.w1.scale` 嘗試 E8M0→e4m3 轉換 `NotImplementedError` →
   改 `--load-format safetensors`（commit `d2b090d`；**事後證實此錯正是下面
   draft 量化 bug 的另一表現**——b12x loader 發現 param 期待 e4m3）。
3. **boot #3 READY 但 DSpark acceptance 崩**（~1.1 tok/step、pos0 0.10、單流 16 tok/s）
   → 根因（詳見 conf KNOWN RISK #2）：checkpoint 的 DSpark draft 專家（`mtp.*`）
   **原生 MXFP4**（int8+E8M0 g32，checkpoint `ignore` 明列豁免），但 draft 的
   quant 實例 `moe_quant_algo` 懶解析自**與 target 共享的 NVFP4 hf quant dict**
   → draft 專家建成 `ModelOptNvFp4FusedMoE` → E8M0 g32 scale 靜默灌進 e4m3 g16
   buffer → **draft MoE 算垃圾**。= 上游 `vllm-project/vllm#49133`（closed unmerged；
   本 image 已吃一半修法——fresh draft quant 實例，但資料源仍共享 → 同捆 draft
   照樣解析 NVFP4）。鐵證：`Mxfp4 MoE backend` 行兩節點 **0 次**（PR 給的診斷特徵）、
   modelopt w1/w3 警告與 draft load 同秒、draft 與官方 ckpt 逐位相同卻 10× 驗收差。
   **已排除**：取樣語義（temp=0 本來就 greedy）、heterogeneous vocab、prefix cache、
   停用 spec decode（使用者選「再調查」→ 根因定位）。
4. **hotfix（boot #4 採用）**：`patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py`
   —— SWA hotfix 同模式（region 恰一次 + 全檔 sha pin、fail-closed、原子寫入；
   容器內實測 apply／冪等／篡改 fail-closed 全過）：在 draft 自己的 quant 實例上
   預清空 `_resolved_moe_quant_algo`（僅當共享 dict 明列 `mtp.*` 豁免時）→
   dispatch 走 `Mxfp4MoEMethod` = 官方 ckpt 同路徑；target 自己的實例不變。
   conf 接線：`CMD_WRAPPER`（fail-closed）+ `EXTRA_MOUNTS` ro 掛 `/opt/eugr-patches`
   + `SYNC_DIRS`（雙節點佈署，Node1 無 repo）。
5. **boot #4 全 gate PASS**（01:23:52 → 01:45:08 READY，~21 min）：
   - hotfix `applied` ×2 rank；`Mxfp4 MoE backend`（`B12X_MXFP4_MXFP8`）出現；
     modelopt w1/w3 警告 **0/0**；target `B12X NvFp4` 不變、`expert_dtype fp4`；
     health 200、smoke `HELLO-TP2-OK`、compose-verify 兩 rank PASS
   - **DSpark acceptance（門檻 pos0≥0.3 / >16 tok/s）**：
     temp0（483 tok）→ pos0 **0.629**、avg **27.0%**、AL **2.35**/5、
     單流 **33.6 tok/s**（基線 16，**+110%**）；temp0.7（`gb10 load` 3 輪）
     → avg **49.6–59.0%**、AL 3.5–4.0（官方 ckpt 社區基準 46–60% 同級）
   - prefix-hit：**HIT 44.8×**、3 輪 `PREFIX-OK` 完全一致、無截斷
   - garble soak 3/3（`finish=stop`、`uniq=1.0`、primes 10/10）
   - Marlin **無 fallback**（唯一提及是候選清單字串）

6. **C1~C8 完整併發 benchmark（2026-10-08，`bench-c.sh` ×8、`BENCH_IGNORE_EOS=1`
   固定 400 tok/流、thinking 預設開、混合 code+JSON prompt）**：
   聚合 **47.1 / 69.0 / 71.3 / 90.7 / 87.1 / 110.1 / 123.4 / 129.9 tok/s**（C1→C8
   = **2.76×**、C8 單流攤提 16.2 tok/s、全格 `finish=length` `any_errors=0`）；
   acceptance **41.4–50.0%**（AL 2.07–2.50）、pos0 **73.8–83.8%**、per-pos 遞減
   至 pos4 15.8–26.2%（pos5/6 恆 0 = n=5 結構性上限）——**8 路下 DSpark 驗收
   不崩**，多流併發原生可用（keys/drowzeys 7 月 patch 已內建於 10-06 image）。
   同輪修 `bench-c.sh`：本 image `/metrics` 掛在同一把 `VLLM_API_KEY` 後
   （no-auth **401**）但兩處 scrape 沒帶 `AUTH_ARGS` → 每格 `(no draft delta)`；
   已補 auth + 註解（無 key 時陣列為空、其他 lane 行為不變）。首輪（未修）與
   重跑（已修）吞吐逐格誤差 ≤9%（單跑 vs 單跑，比 ±7% 中位噪聲帶略寬，方向一致）。
   備註：此測試 thinking **預設開**（payload 無 `chat_template_kwargs`），
   token 進 reasoning 故 acceptance 低於先前 thinking:false 純 code 探針的 78.2%。
7. **NVFP4 KV A/B（2026-10-08，(c) 題唯一未用槓桿）：B cell 單旋鈕
   `KV_DTYPE=nvfp4_ds_mla` → 決定性開機失敗，已回退 `fp8`**。Root cause
   三重獨立硬閘（image 2026-10-06）：① DeepSeekV4 模型層
   `use_fp8_ds_mla_layout=True`，`_resolve_dsv4_kv_cache_dtype` 只收 `fp8*`
   （`config/cache.py` 通用接受清單會誤導——模型層覆蓋它）；②
   `b12x_mla_sparse.py` "B12X nvfp4_ds_mla requires GLM5Next"（backend init
   也擋）；③ `flashmla_sparse.py` 需 `device_capability.major==10`（SM100）。
   → DeepSeekV4 on GB10 在此 image **無可行路**，未有上游變更勿重試；
   完整註記已寫入 conf `KV_DTYPE` 段。A 側參考值（fp8，2026-10-08 實測）：
   KV pool **343,549 tok**（1.31x@262144）、`bench-ctx 200000 cold`
   **1984.6 tok/s**（200101 tok / 100.8s）。過程教訓：① B 開機 rank0/rank1
   皆 `Exited(1)`，但 `gb10 wait` 只輪詢 health、不偵測 container exit，
   直到 SSH 逾時才暴露——**可選改善：wait 應在 container exit 時提早報錯**；
   ② SSH 逾時後孤兒背景 boot 仍存續（其 3600s health timeout 到點才自盡），
   期間 `gb10 use` 拒絕新 boot（`background boot for another profile already
   running (PID …)`）→ 復原前須確認孤兒 PID 已死；③ **`gb10 down` 非法子
   命令**（印 usage、rc=2 靜默 no-op），清場正確指令是 `gb10 stop`。

**狀態（2026-10-08 更新）**：Phase 2–3 改動**已提交並推送**——`2cdec55`
（compose-verify subset 修正）、`c0ef7fd`（hotfix 接線 + `patches/eugr-spark-vllm-b12x/`
+ Phase 3 記錄），origin 與 github 雙推、node0 pull 對齊，四樹清潔；
**主線恢復經使用者裁決「先不恢復」——`deepseek-nvfp4` 維持在線**，
之後隨時以 `gb10 use deepseek` 切回主線（nvfp4 ↔ deepseek 互斥，`gb10 use` 自動拆）。
本節第 6 項的 `bench-c.sh` auth 修正為 2026-10-08 新增（另輪 commit）。

## 2026-10-07 — DeepSeek V4 Flash Vision 同 image 調優 A/B（V0–V5, V-win）→ V3 promote

**問題**：在**與 mainline 完全相同的 pin image**（`anemll/dspark-vllm-gx10:0.1.1`）
之下，把 `deepseek-vision`（deepseek-v4-flash-vision-exp）調快。範圍由使用者明確劃定：
**只動這一個 profile、只動同一顆 image、其餘模型服務不變**。全程 pull-only，
不重建 image、不碰 `deepseek.conf`。mainline 的 E6 階段（要改 `deepseek.conf`）
因此**主動取消**。

**方法**：複製 mainline 的做法 —— 獨立 lane
`cluster-profiles.d/deepseek-vision-tune.conf`（+ `.base`），`scripts/ab-setcell.sh V<n>`
每次從 `.base` 還原再套單一旋鈕（anchor 斷言 + `bash -n` + diff 稽核），
`scripts/ab-run-cell.sh <cell> <label> <profile>` 三參數全必填跑 use → wait →
compose-verify → smoke → bench。**`.base` 對生產 conf 只差 lane 識別欄位
（`PROFILE_ID`/`DISPLAY_NAME`/`STACK_DIR`/`COMPOSE_FILE`/cache 路徑），argv 與 env 等價**
—— 升版時逐欄驗過。

> **`deepseek-tune` / `deepseek-vision-tune` 不是服務**：兩者只是 tooling 做
> **單一旋鈕 A/B 評比**時的臨時 profile（各為生產 profile 的 byte-copy，僅換
> `PROFILE_ID` 等識別欄）。它們會拆掉現行 live lane、永遠不是部署目標，
> 勝出的旋鈕必須 promote 回生產 profile 並在那邊重跑 gate。
> 自 **v1.4.1** 起 `gb10 list` 已把兩者移出服務清單、另列
> 「A/B evaluation only」；`gb10 use <name>` 仍可呼叫。

**量測**：沿用 `bench-ab-deepseek.sh`（C1…C8 × 3 中位數 + 冷 prefill + engine diag
+ 3× 重複 prompt + 自動 Δ 表）與 `bench-prefix-hit.sh`。
**Vision 不能照抄 mainline 的旋鈕也不能照抄它的判準**：V0 的 `cudagraph_capture_sizes`
是 `[1,2,4,8,16,24,32,40,48,56]`（mainline 是 128），且 vision 有 17 個 hotfix
與 `CUDAGRAPH_CAPTURE`／`MTP_NUM_TOKENS` 的取捨不同，故另開 V1–V5 + V-win 格。

**決策門檻（重要，與 mainline 不同）**：mainline 的「7/8 cells ≥+10%」在這條 lane
**不可移植**（單格散佈 ±13.2% tok/s、±6.6 pp acceptance）。定案規則：
**主指標 = `Σ` 八段中位數相加；任何 < ~2% 的 `Σ` 移動視為 boot 變異，必須兩次 boot 同號；
acceptance 與冷 prefill 為副指標；cold prefill 的 32K 這格判定為結構性噪聲，一律不採信。**

**結果**：

| cell | 旋鈕 | Σ vs V0 | 判定 |
|---|---|---|---|
| V0 | （基準，run A/B） | 529.4 / 528.0 | 基準 |
| V1 | 移除 `VLLM_USE_BREAKABLE_CUDAGRAPH=0` | +2.99% / +0.81% | 兩次同號但幅度不穩，且壓 C8 → 不升版 |
| V2 | `--block-size 256→128` | 無 | **無法啟動**（`kv_cache_utils` assert → `Engine core initialization failed`） |
| **V3** | **`--long-prefill-token-threshold 1024→0`** | **+2.58% / +2.94%**（兩次僅差 0.35%） | **升版** |
| V4 | `CUDAGRAPH_CAPTURE 56→8` | −5.19% | 退化 |
| V5 | `MTP_NUM_TOKENS 6→9` | −15.41%、accept −7.25 pp | 最差格 |
| V-win | V1+V3 合體 | +1.91%，**低於 V3 單獨** | 不符合「`V-win ≥ V3` 才留 V1」→ V1 淘汰 |

**升版**：只寫 `cluster-profiles.d/deepseek-vision.conf` **一行**
（`--long-prefill-token-threshold 1024 → 0`），`deepseek.conf` 的 `git diff` 為空。
生產 lane 完整 gate 全過：`cluster-compose-verify` 雙 rank PASS、`gb10 smoke` `HELLO-TP2-OK`、
live container argv 證明**單一旋鈕**（`--block-size 256` / `capture 56` / `k=6 probabilistic` /
`prefix_caching=True` / `BREAKABLE=0` 全同 V0）、`patches/` 兩 lane `diff -rq` 為空、
暖前綴 **8.6× HIT**、261K `1657.7 tok/s` `finish=length`、garble soak 3/3、
3×3 完整性 3/3、`/health 200`、`check-git-sync --block` rc=0。

**⚠️ 生產 lane 的坑（下次別再踩）**：升版後第一次 boot 量到 `Σ 497.7`（比 tune lane
任何一格都低），第二次 boot（conf 完全相同）卻是 **538.1** —— **同一台機器、同一份 conf、
boot-to-boot 差 8.12%**，且 `jit_spike_lines` 1→0、model load 241.4→233.3 s。
最可能是**生產 lane 當次是本 campaign 首次 boot、`~/.cache/vllm-deepseek-vision` 冷**，
重編譯落在量測窗口內；tune lane 連續 8 次 boot 都用同一份熱快取。
**結論：production lane 實測 boot 散佈 8.1% > 效應量 2.7%，因此這條 lane 根本無法驗證
此旋鈕，升版依據取自 tune lane（V3 兩次 boot 吻合 0.35%）。**
→ **操作教訓：生產 vision lane 改設定後先再 boot 一次，再看 benchmark。**

**另外三個 false alarm（都是方法/工具工件，不是真的壞）**：
1. 一則捏造的「V3 hung at 103 lines」poller 讀數；
2. `curl http://…` 未加引號 → `curl: (3) bad range in URL position 2`；
3. **garble soak 用預設 `thinking:true`** → `finish=length` / `content` 空 / `uniq_ratio=0.00`，
   看起來像亂碼，其實是 400 token 被 reasoning block 吃掉（`bench-prefix-hit.sh` L61–L66
   已記載的陷阱）。加 `"chat_template_kwargs":{"thinking":false}` 後 3/3 PASS。
**懷疑 gate 失敗時，先讀機制再判。**

**六個 harness bug 已修**（`ab-run-cell.sh` 三參數全必填、`wait_or_fail()` watchdog
防止 `gb10 wait` 燒 2400 s、V-cell 必須指定 `AB_CONF`/`AB_BASE`、`fail()` 不再吞掉子腳本
錯誤、`bench-c.sh` pipefail、`bench-prefix-hit.sh` 的 `PH_MAX_TOKENS` + `thinking:false`）。

**文件**：`docs/DEEPSEEK_VISION_TUNE_AB_2026-10-07.md`（完整證據與判定）、
README Vision-Exp 區已改成 V0 vs 升版對照。
**範圍紀律**：`deepseek.conf` 全程未動；唯一寫入的生產檔是 `deepseek-vision.conf` 一行。

---

## 2026-10-06/07 — DeepSeek TP2 同 image 調優 A/B（E0–E5）→ E5 promote 進主線

**問題**：在 **pin 住的同一顆 image**（`anemll/dspark-vllm-gx10:0.1.1`，manifest
`sha256:a8394849…`）之下，第三方配方（AlexLJC／twinspark／Reederey87）與主線之間還剩多少
空間？不重建 image、不重拉 image，只動 profile／runtime 層（pull-only 規則全程守住）。

**方法**：新增獨立 lane `cluster-profiles.d/deepseek-tune.conf`，**實驗期間完全不動
`deepseek.conf`**（它同時是 production 與 rollback 目標）。一格一個旋鈕：
`scripts/ab-setcell.sh E<n>` 先把 conf 還原成 `.base` 再套單一改動（附 anchor 斷言 +
`bash -n` + diff 稽核，所以沒有任何一格會繼承上一格的改動）→ `cell.sh E<n>`
（use → wait → compose-verify → smoke → bench）。六格全部冷啟動，互相可比。

**量測**：`scripts/bench-ab-deepseek.sh` = C1…C8 × 3 取**中位數**
（`BENCH_IGNORE_EOS=1`，每 stream 固定 400 tok）+ `BENCH_COLD=1` prefill 32K/131K/200K
+ **engine diag（證明旋鈕真的生效，例如 `draft_sample_method': 'probabilistic'`）** +
3× 重複 prompt 完整性 + 自動印 Δ-vs-E0 表。
`scripts/bench-prefix-hit.sh` = 暖前綴命中探針（同一長 prompt 不加 nonce 跑 3 輪、
`temp=0` 檢查輸出一致性）。

**實測雜訊底（重要，先講這個）**：**decode ≈ ±7 %、prefill ≈ ±8 %**。
E0→E1→E2→E3→E4 的 131K prefill 橫跨 1741–1908 tok/s，其中兩格根本沒動 prefill 相關
設定 —— 所以「單格大跳動」多半是假訊號（E1 的 C5 −20.5 %／C6 +14.5 % 就是）。
只有「跨全部 8 個 C 同向」或「改變結構性 regime」才算發現。

### 結果

| cell | 旋鈕 | Σ tok/s | 判定 |
|---|---|---|---|
| E0 | 基線（≡ promote 前的 `deepseek.conf`） | 594.2 | 參照 |
| E1 | `CUDAGRAPH_CAPTURE` 8→128 | 606.5 (+2.1 %) | ✗ 雜訊內，卻 +16 s 啟動 +1.9 GiB graph pool |
| E2 | `draft_sample_method` greedy→probabilistic | 635.2 (+6.9 %) | ✓ acceptance **8/8 同向**（p≈0.4 %） |
| E3 | prefix caching + SWA-prefix hotfix | 603.7 (+1.6 %) | ✓ 暖前綴 **8.8×**，decode 中性 |
| E4 | `VLLM_USE_BREAKABLE_CUDAGRAPH=0`（inductor 重啟） | 585.2 (−1.5 %) | ✗ 雜訊內；boot 也沒變慢，純粹不賺 |
| **E5** | **E2 + E3** | **655.5 (+10.3 %)** | **✓ 勝出** |

**E5 已 promote 進 `deepseek.conf`**（使用方同意），六個改動：
`ENABLE_PREFIX_CACHING=true`、`draft_sample_method=probabilistic`（k=7 不變）、
`CMD_WRAPPER`（fail-closed，啟動時套 `hotfix-vllm-dspark-swa-prefix.py`）、
`VLLM_PREFIX_CACHE_RETENTION_INTERVAL=4096`、EXTRA_MOUNTS 掛 `${STACK_DIR}/patches`
唯讀、`SYNC_DIRS` 把 `patches/dspark-vision` 佈署到兩節點（node1 沒 repo）。

### production 驗收（2026-10-07 00:18，全過）

promote 後是**在 production lane 上重跑同一套 gate**（不是拿 tune lane 的數字充數）：

- decode Σ **594.2 → 670.7 tok/s（+12.9 %，8 格中 7 格 ≥+10 %）**
- acceptance 中位 **26.9 % → 31.1 %（+4.5 pp，8/8 全正）**
- 暖前綴 **7.6× HIT**（15.50 s → 2.03 s，2065 → 15786 tok/s）
- cold prefill 32K/131K/200K = 1785/1869/1747（±8 % 底內）
- 261K 長文 261021 tok @ **1648 tok/s**、garble soak 3/3（`uniq_ratio` 0.70/1.00/0.83）
- `cluster-compose-verify` 雙 rank、`gb10 smoke`、3×3 完整性、`/health 200`
- 另外單獨驗過 promoted conf 的 render 與 E5 tune **逐字相同**：`PARITY: IDENTICAL`（跑兩次）

**E3 為什麼安全（沒有 hotfix 就不能開 prefix caching）**：cache hit 會讓 DSpark draft 的
128-token sliding window 沒有前綴，verifier 接受**截斷**答案。實測 `PREFIX-OK` 三輪
byte 一致。**E4 是探針的對照組**：caching 關 → `1.1× no-hit`，caching 開 → `8.8× HIT`，
同一支探針、同一 prompt 給出相反結果，所以 E3 的倍率是量測不是巧合。

### 沒有做（勿過度解讀）

- 品質只做了短 prompt 抽查 + 400-token garble soak，**沒有長文風格／事實性 A/B**。
- acceptance 是固定 ~118 tok prompt 上的數字，與自由跑 `bench-c` 的 30–57 % 是**不同口徑**，
  不要混在同張表。
- 8.5×/7.6× 是**暖前綴**才有；首次觸發的 prefill 沒變。

### 本次 commits（Forgejo `origin/main`）

- `4513c3d` `feat(deepseek): same-image A/B harness + deepseek-tune lane`
  （`ab-setcell.sh`、`bench-ab-deepseek.sh`、`bench-prefix-hit.sh`、
  `deepseek-tune{,.base}.conf`、`bin/gb10` whitelist —— 2026-10-07 起
  tune lane 已在 `gb10 list` 改列「A/B evaluation only」，不再是服務）
- `434f166` `feat(deepseek): promote E5 -- probabilistic drafts + prefix caching`
  （`deepseek.conf` 六改動 + README C1…C8 新基線 + AGENTS fact + 本 campaign 文件）

**詳見**：`docs/DEEPSEEK_TUNE_AB_2026-10-06.md`（Cell plan／逐格 Results／Winner table／
Verdict／production acceptance／limits）。
**下次調優起點**：harness 留著，`E6` 候選 = `--long-prefill-token-threshold`、
`--block-size 256`、`--reasoning-parser deepseek_v4`（都在 image 裡，都還沒測）。

## 2026-10-05 — `mimo26flash` 變體定案 MXFP4 + 服務切回 deepseek

- **同日完成的三件事**：① DFlash cliff 探測（A，兩變體皆過）、② NVFP4↔MXFP4 完整 A/B 與
  **最終定案 = MXFP4**、③ 延後調優 **C/D/E** 註記（`repetition_penalty 1.05` A/B、
  `--long-prefill-token-threshold 2048`、tool-parser truncation — 均非現行問題）。
  詳細數據與理由見上一節 bullets 及 `docs/MIMO26FLASH_TP2_2026-10-03.md` §7/§11
  （含「Patch 01 upstream 狀態」：QKV 半邊 = vLLM #57508 同款、image 未含前 MXFP4 不可少；
  `cache_config`/`sliding_window` 兩變體皆必要、upstream 無對應）。
- **Commits**（皆 push origin+github、node0 同步）：`dc49051`（flip NVFP4 跑 cliff）→
  `b34e2e2`（flip 回 MXFP4 + §11 定案與 cliff/upstream 文件）→ `667f666`（C/D/E 註記）。
- **13:32:15 `gb10 use deepseek` 切回主線**：t+8m READY（13:40）、`gb10 smoke` =
  `HELLO-TP2-OK`、status = `deepseek-v4-flash-0731-official` / `anemll/dspark-vllm-gx10:0.1.1`
  / TP2 / **KV 11.01 GiB** / `:1234` health ready；SHA256SUMS gate 兩節點 PASS。
- 操作途中兩個坑（供後續參考）：① 遠端 `pkill -f '<pattern>'` 會殺到**含同一字串的自身
  shell**（指令字串即 cmdline）→ 用 PID 殺；② Windows 側把指令中的 API key 明文
  **自動遮蔽成 `[REDACTED]`** 導致 401 → key 一律在 node0 端執行時從
  `~/docker-stacks/config/cluster.env` 讀取，勿在指令中打明文。
- cliff 探測腳本留在 **`node0:/tmp/dflash-cliff.sh`**（臨時工具，未入 repo）；
  `node0:/tmp/nv-cliff-boot.log`、`/tmp/mx-reboot.log`、`/tmp/deepseek-boot.log` 為當日 boot 記錄。
- **README.md 同步**：2026-10-05 現況註記、部署表加 `mimo26flash` 列、現役改回 deepseek
  （KV 11.01）、新增 mimo26flash benchmark/AB/cliff 章節、`gb10 list`/profile registry/
  node-local layout/`state/` 說明補上 `mimo26flash`。

## 2026-10-03 — MiMo V2.6 Flash MOPD lane 上線（`mimo26flash`，TP2 vLLM + DFlash）

新叢集 lane **`mimo26flash`**：Xiaomi MiMo-V2.6-Flash-**MOPD**（官方 MXFP4 QAT，
revision `2479e2d0`）在 2×GB10 TP2 上以 vLLM + checkpoint 內建 DFlash drafter
服務；cluster-only、互斥，對外 `aeon`、`:1234`、256K、8 併發。完整數據見
`docs/MIMO26FLASH_TP2_2026-10-03.md`。

- 配方：`tonyd2wild/MiMo-V2.6-Flash-DGX-Spark-Recipe`（MIT, `13621bb3`）；image
  `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2`（digest
  `sha256:4def0ef6…be85a6`）；3 支 patched vLLM 源碼 + 修好的 dflash config
  vendored 於 `patches/mimo26flash/`（bind-mount，無重建 image）。
- **GHCR 卡關的解法（重要經驗）**：本站對 GHCR CDN 一度掉到 ~0.1–0.5 MB/s 且大層
  反覆 `unexpected EOF`（docker 不續傳單層 → 迴圈）。改用匿名鏡像
  **`ghcr.nju.edu.cn`**（~2–5 MB/s、支援 range），以 manifest digest 驗證與
  ghcr.io **byte 相同**，再 `docker tag` 成 ghcr.io 名稱。`IMG_SHA256` 仍可 pin。
- Model：HF 下載 5h34m（~8–9 MB/s），node0 完成後 rsync 到 node1（CX7 ~350 MB/s）；
  `SHA256SUMS` 154 行，4 檔與 HF LFS sha256 交叉驗證 PASS。
- `cluster-common.sh` 擴充：`BATCHED` / `ENABLE_CHUNKED_PREFILL` / prefix caching
  **未設即不帶旗標**，讓本 lane 完全對齊 recipe；既有 5 lane 渲染逐 byte 不變（已驗）。
- 冷啟 ~16 分（權重 11m18s、engine init 117s）；**KV cache 2,337,906 tokens、
  262144 每請求最大併發 8.92x**（8 併發 256K 裝得下，GMU 0.90）。
- `gb10 smoke` PASS（`HELLO-TP2-OK`）。bench：fixed-length `bench-c` C1 21.1 →
  C8 **67.9** tok/s；`bench-ctx` cold 32K **1553.7** / 131K **1015.4** / 245K
  **724.3** tok/s。（← MXFP4 初測，2026-10-03；**2026-10-05 的正規 A/B
  3×取中位數數字見下**，同為 MXFP4：C1 18.1 / C2 33.9 / C4 53.3 / C8 62.2，
  prefill 32K 1552.8 / 131K 1010.6 / 245K 722.9）
- Tool-call repetition（MOPD 的存在理由）：以 `scripts/bench-toolcalls.py`（重建
  trigger）實測，**所有 run 零重複呼叫、每回應中位 2 calls（最多一次 9 個不重複
  calls）**，對照 RL 文件記載的 148/446 重複、659–709 calls → MOPD 的修復成立
  （caveat：合成 trigger，非 recipe 的 captured body，非受控 MOPD-vs-RL A/B）。
- Multimodal（2026-10-03 啟用）：掛載預建的 `soundfile`+`PyAV`（`${STACK_DIR}/pyextra`
  → `/cache/pyextra` + `PYTHONPATH`）並設 `--limit-mm-per-prompt {image:16,video:1,audio:4}`。
  實測 `scripts/bench-mm-mimo.py`：**image 正確**（形狀/顏色/文字）、**audio 兩種格式正確**
  （轉錄出 password）、**video** object/color 正確、方向判讀為「對角」略有偏差。
  image 吞吐 `bench-mm.sh`：C=1 22.5 / C=4 62.9 tok/s。
- GMU 0.90 評估（2026-10-04）：C=8 soak + C=4×32K prefill 全程，node0 MemAvailable
  最低 6.23 GiB、node1 7.39 GiB，swap 無增長、未重啟 → **0.90 安全，無需調降**。
- NVFP4：`ProCreations/MiMo-V2.6-Flash-MOPD-NVFP4`（W4A16，排除 gguf/，198.83GB）
  已下載**並**同步到 node1（CX7 rsync 329MB/s，9m35s），node0/node1 各一份、
  SHA256 抽驗皆 MATCH。**TP2-only**（194GB 權重放不進單節點 121.69GiB，無
  gb10-single 變體）。
- **NVFP4 評估（2026-10-05）＝通過，並與 MXFP4 完整 A/B**：只改 `BODY_REL` 一項
  （`5ffbf9d` 切 NVFP4 → `b750caa` 切回 MXFP4），其餘欄位與三支 patch 全不動。
  兩側各冷啟 ~16 分、各跑 `scripts/bench-ab.sh`（decode 固定 400tok × C=1/2/4/8 ×
  3 輪 + 32K/131K/245K 冷 prefill）。**相容性全過**：vLLM 認得 `modelopt_mixed`、
  MoE 走 MARLIN、DiffKV 照舊、tool-call/multimodal 皆正常；patch 01 的 `ckpt_tp`
  QKV 分支在 NVFP4 上是死碼（qkv 已被重排成全域 Q/K/V 且降成 F32）但另外兩處
  仍必要 → **三支 patch 照掛**。
  **結果（decode 取中位數 / 冷 prefill）**：prefill **NVFP4 全勝**（32K
  1552.8→**1995.0**、131K 1010.6→**1190.5**、245K 722.9→**809.8** tok/s）；decode
  **看併發**（C1 18.1→**23.3**、C2 33.9→**37.3** NV 較快；C4 53.3→42.6、
  C8 62.2→55.7 MX 較快）；**容量 MXFP4 明顯勝**（KV 16.71→10.58 GiB、
  2,310,732→1,366,981 tokens、256K 併發 8.81x→**5.21x**，consumed
  85.39→91.63 GiB，磁碟 177.8→198.83 GB）。根因是 GB10 無原生 FP4，vLLM 啟動
  即警告改走 Marlin weight-only fallback。**現役＝MXFP4**；回 NVFP4 只需改
  `BODY_REL`+`DISPLAY_NAME` 後 `gb10 use`。詳見
  `docs/MIMO26FLASH_TP2_2026-10-03.md` §11。
- **DFlash cliff 探測（2026-10-05）＝兩變體皆過**：Plaaasma 報的 1024-token
  滑窗 NaN cliff（drafter/target KV dtype 不一致觸發）在本棧無法重現。工具
  `node0:/tmp/dflash-cliff.sh`（長 `ignore_eos` 生成期間每 2s 抓 `spec_decode`
  Prometheus 指標對 token index 看接受率）：counting 2500tok/temp0 兩變體接受率
  **7.000/8 恆定**（NVFP4 與 MXFP4 位元相同的 313 steps / 2191 acc）、essay
  3000tok/temp0.8 過 1024 無崩塌，engine log 0 NaN。400-tok 的 bench 抓不到
  cliff，`>1070 tok` 接受率是 image/draft 變更後的常設回歸檢查。
- **最終決定（2026-10-05）＝留在 MXFP4**（`dc49051` 切 NVFP4 探測後切回）。
  理由：容量 +41%（8.81x 撐得起 NUMSEQ=8）、decode 差距多在噪聲內（僅 C8 是
  MX 明確贏）、官方 QAT + SHA256SUMS 已驗證 + 磁碟省 21GB/節點；NVFP4 唯一紮實
  優勢 prefill (+12~28%)，留作一鍵切換。Patch 01 upstream 狀態（research
  2026-10-05）：QKV/`ckpt_tp` 半邊 = vLLM #57508 同款但 image stock 未含 →
  MXFP4 上仍必要、image 升級後才可刪；`cache_config`/`sliding_window` 兩處兩
  變體皆 load-bearing 且 upstream main 仍無對應 → 無論如何都要掛。
- **緩辦調優註記（2026-10-05，非現行問題）**：C = `repetition_penalty 1.05`
  override 的 A/B、D = `--long-prefill-token-threshold 2048` 評估、E =
  tool-parser truncation 修正（Plaaasma kit）——三項均記錄在
  `docs/MIMO26FLASH_TP2_2026-10-03.md` §7 open items，日後要調優再做。

## 2026-09-20 — DeepSeek V4 Flash Vision-Exp lane 上線（本次重點）

### 結論
Vision-Exp（多模態）已用**與 mainline deepseek 完全相同**的 image 在 GB10 TP2 跑起來；文字與圖片輸入皆正常，並完成 benchmark。

### 為什麼先前的官方路線失敗
- 先前用官方通用 image `vllm/vllm-openai:deepseekv4-flash-vision`（PR #54566）在 GB10 **engine init 失敗**：
  1. `enable_adaptive_verification=true` 與 `DeepseekV4IndexerBackend` 衝突（已改 false）。
  2. 硬限制：`Unsupported sparse-MLA prefill configuration`（`index_topk=512`）。GB10/sm_12 上唯一可用的 DSV4 sparse-MLA 後端＝FlashInfer SM120，其 prefill kernel 不支援此 config；FlashMLA DSV4 後端只支援 major 9/10（不含 sm_12）。
- 正解：用 **GB10 原生 b12x image＝Anemll `dspark-vllm-gx10:0.1.1`**（與 deepseek 同顆）＋ **啟動時套 MiaAI-Lab 的 vision hotfix**。

### 機制（MiaAI-Lab 配方，已內化到本 repo）
- `cluster-profiles.d/deepseek-vision.conf`：
  - `IMAGE="ghcr.io/anemll/dspark-vllm-gx10:0.1.1"`、`IMG_SHA256` 同 deepseek。
  - `BODY_REL="deepseek-v4-flash-vision-exp"`（`.hf_revision=6821d6ad3681a4b137b066b76094fa82ebd0a380`）。
  - `CMD_WRAPPER`：先 `cp /model/encoding/encoding_dsv4.py → vllm/tokenizers/deepseek_v4_encoding.py`，再套 17 個 hotfix（含 `hotfix-dsv4-vision-exp.py`＝ViT/Aligner + `image_url`），最後 `exec /usr/local/bin/vllm serve …`（args 由共用 `build_vllm_args` 產生）。
  - `SYNC_DIRS=("${REPO_DIR}/patches/dspark-vision:${STACK_DIR}/patches")` → 每次 boot 自動佈署到兩節點（`STACK_DIR=~/docker-stacks/anemll-dspark-vllm-gx10-miaFlaver`）。
- **Patches vendored**：`patches/dspark-vision/`（17 patch + `vision_exp/` + `NOTICE.md`），來自 MiaAI-Lab `DeepSeek-v4-Flash-DSpark-2x-DGX-Spark` @ `97e8733238f81f5fdc44b241f8996a7858825744`，MIT，**LF**（Windows clone 會轉 CRLF，需 `-c core.autocrlf=false`）。
- 啟動參數：`nvfp4_ds_mla` KV、`flashinfer_b12x` MoE、DSpark `k=6 probabilistic`、`MAXLEN=262144`、`NUMSEQ=8`、`BATCHED=16384`、`GMU=0.80`、`CUDAGRAPH_CAPTURE=56`、**prefix caching ON（搭 `dspark-swa-prefix` hotfix + `VLLM_PREFIX_CACHE_RETENTION_INTERVAL=4096`）**、`VLLM_USE_BREAKABLE_CUDAGRAPH=0`、`--limit-mm-per-prompt {"image":8}`、**`--long-prefill-token-threshold 0`（2026-10-07 由 1024 改，本 repo 唯一的 vision 調優升版，見「2026-10-07」章節）**、`--generation-config vllm`、reasoning/tool parser `deepseek_v4`。

### 權重版本釐清（重要）
- MiaAI 釘 `86f746b36186f0e567729a5c06a8c918caba82a9`；本機/節點是 `6821d6ad3681a4b137b066b76094fa82ebd0a380`（= HF main HEAD）。
- 兩者差異**僅 README/.eval_results**；**48 shards + config.json + tokenizer + encoding/ + inference/ 全部 byte-identical** → **不需重下載**。

### 零污染保證（deepseek 未受影響）
- `cluster-profiles.d/deepseek.conf`、`bin/gb10` 未動；`CMD_WRAPPER`/`SYNC_DIRS` 未設時**渲染／行為完全不變**（已用 HEAD 版 `cluster-common.sh` 對現版渲染 deepseek，**逐 byte 相同**）。
- 共用 `/cache/huggingface/vllm-cache` 的 compile cache；`cluster-up` 每次 boot 都清 FlashInfer autotune cache，且 vLLM 快取以 model/config 為 key。
  > **2026-09-20 後續更新**：此共用路徑已退役；每個 lane 改用獨立的 `~/.cache/vllm-<profile>`（cluster-only）或 `~/.cache/vllm-<profile>-{cluster,single}`。

### Benchmark（2026-09-20，同一 session、同一台 TP2）
`bench-c.sh`（MAX_TOKENS=400）：

| C | Vision-Exp tok/s (accept) | 0731 mainline tok/s (accept) |
|---|---|---|
| 1 | 36.7 (29.9%) | 35.7 (25.1%) |
| 2 | 48.8 (29.6%) | 55.7 (29.3%) |
| 3 | 58.0 (32.5%) | 45.1 (25.4%) |
| 4 | 67.3 (30.9%) | 55.5 (27.1%) |
| 8 | 73.4 (30.1%) | 93.1 (28.8%) |

`bench-ctx.sh`（max_tokens=1，純 prefill）：

| prompt | Vision-Exp tok/s | 0731 tok/s |
|---|---|---|
| 32K | 1941.0 | 1516.9 |
| 131K | 1825.3 | 1682.3 |
| 200K | 1710.2 | 1725.0 |
| 245K | 1671.3 | — |
| 260K | 1638.0 | — |
| 261K | 1803.9 | — |
| 262144 | **400 錯誤**（超上限） | — |

`bench-mm.sh`（新增，圖片；max_tokens=200）：

| 測試 | prompt tok | wall (s) | agg tok/s |
|---|---|---|---|
| 1 img, C=1 | 407 | 3.76 | 53.1 |
| 4 img, C=1 | 1346 | 5.51 | 36.3 |
| 8 img, C=1 | 2598 | 12.37 | 16.2 |
| 1 img, C=4 | 407 ×4 | 7.21 | 111.0 |
| 1 img, C=8 | 407 ×8 | 10.95 | 146.1 |
| 1 img, C=16 | 407 ×16 | 20.08 | 159.4 |
| 4 img, C=8 | 1346 ×8 | 16.31 | 90.6 |

- 全部 `any_errors=0`。每張圖約 320–390 prompt tokens（`vision_max_n_token=384`）。
- KV pool：vision **381,364** tokens @ 262144（1.45x）；0731 **405,179**（1.55x）——差異來自 ViT encoder 佔權重記憶體。
- **Prefix caching 實測**：同一 32K prompt 連兩次 → prefill **16.95s → 2.30s（1938 → 14314 tok/s，~7.4×）**；重複同 prompt 三次輸出皆完整（無 DSpark 退化 → `dspark-swa-prefix` hotfix 生效）。
- **長上下文邊界**：261K 可用（1803.9 tok/s）；**262144-word（= 上限）被拒**（`maximum context length is 262144`，prompt 262144 + 1 output > 262144）→ 實用上限 prompt ≤ **262143** tokens。

### 本次 commits（Forgejo `origin/main`）
`c87f907` vision lane（placeholder 骨架）→ `ced0e47` unlock → `f72786f` list 標記 → `0ecfa23` 關 adaptive verification → **`9305034` 改用同一 Anemll image + `CMD_WRAPPER`** → `e2d162f` vendor patches → `63c3ca6` mount 改節點本地路徑 → `44ef532` README（vision 結果）→ **`5e36955` `SYNC_DIRS`** → `f4c4a15` `bench-mm.sh` → `3f73933` bench-mm fix → **`c76c93e` README 補 245K/260K + 圖片** → `37bee4c` handoff.md 納版控（並同步 GitHub）→ **`7b6be60` vision 開 prefix caching + vendor `dspark-swa-prefix` hotfix**

## 近期主線（較早）

- `99181d3` **cluster-up**：每次 TP2 boot 前無條件清兩節點 FlashInfer autotune cache（rank-keyed；`ensure_autotune_cache_reset`，policy `clear`(預設)`|off`）
- `5c1f240` cluster-up 初版 `ensure_autotune_cache_symmetry`（後被 `99181d3` 取代）+ 單節點 cache 隔離守門
- `2075ae1` docs(readme)：35B 09-18 re-bench + 修 245k prefill 假數據 `180398.5`→`3951.9`
- `38f7b9a` docs(readme)：27B 09-18 re-bench + 移除 BROKEN 標記
- `78c5ff7` docs：27B TP2 on 09-18 image **RESOLVED**（冷啟超過硬編碼 2400s health timeout）
- `4c6b1a2` cluster-up：health timeout 可被 profile 覆寫（`HEALTH_TIMEOUT`）；27b=3600s
- `b1595ad` docs(readme)：35B cluster 09-18 image 重測 + 27B BROKEN flag
- `b7e2d7b` 三方 main 對齊（tree 等同 `ffd02ea`）
- `cc491a9` stale checkout 部署防呆（git drift guard）
- `ffd02ea` README：deployed services + latest-image benchmark tables
- `4232a89` 27b/35b 統一 stack 目錄 `aeon-vllm-omni` + 修 35b v0.29 env
- `b97a9c8` 升級 v0.29.0-omni image（27b cluster+single C1-8 + 245k ctx benchmark）
- `87f59a9` 背景 boot 預設（boot-*.pid / boot-ready.* markers）
- `496c9b1` keystone 併入 main
- `a5fcc54` 35b NSPEC 11→6 + 啟用 TP2 prefix caching
- `2c70316` 35b KV_DTYPE bfloat16 + flash_attn + `VLLM_TEST_FORCE_FP8_MARLIN=1`
- `bc74288` 27b ModelOpt MIXED 硬規則
- `55b6c7f` 27b body → mixed（nvfp4-mixed）

## Profile 現況

| Profile | body | drafter | image | 備註 |
|---|---|---|---|---|
| 27b | `qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` | `qwen3.8-27b-dflash2` | `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-09-18-v0.29.0-omni` | dflash n=7, maxlen 262144, GMU 0.85, num_seqs 8, :1234；prefix cache OFF；`HEALTH_TIMEOUT=3600` |
| 35b | `qwen3.6-35b-a3b-heretic-nvfp4` | `qwen3.6-35b-a3b-dflash` | 同上 | n=6, maxlen 262144, GMU 0.80, num_seqs 8；prefix cache ON |
| deepseek | `deepseek-v4-flash-0731-dspark-ablit` | — (內建 DSpark k=7) | `eugr/spark-vllm-b12x:latest` | 主線；**2026-10-09 配方繼承**；池化權重；262144/8；KV fp8、capture 64；無 hotfix |
| deepseek-vision | `deepseek-v4-flash-vision-exp-ablit` | — (內建 DSpark) | 同上 | 多模態、**原生 vision**；262144/8；capture 56；無 `CMD_WRAPPER`/`SYNC_DIRS` |
| deepseek-nvfp4 | `deepseek-v4-flash-0731-nvfp4` | — (內建 DSpark k=5) | 同上 | NVIDIA NVFP4；**2026-10-08 上線**；KV fp8、capture 48；需 `seccomp=unconfined`；`patches/eugr-spark-vllm-b12x/` hotfix |
| qwen38flash | `qwen3.8-flash-next-nvfp4` | — (內建 MTP3) | `vllm/vllm-openai:qwen38-flash-next` | TP2+EP；`COMPILATION_JSON {"mode":0}`；`patches/qwen38flash/`（AGPL-3.0） |
| mimo26flash | `mimo-v2.6-flash-mopd` | — (內建 DFlash) | `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2` | 定案 **MXFP4**；256K/8；3 patch（`patches/mimo26flash/`） |
| dsv41flash | EAQ v1 `…-EXL3-EAQ-v1-2.9-bpw`（39 shards @ `45ee5d0f`）＋ Engram 47/48 | —（DSpark 自適應） | `tensorfold-dsv41:exl3-tp2-8a98ae503d85`（本地建置） | **1M × 4**；ABLIT=1；max_tokens 262144；temp 1.0／top_p 1.0／top_k 20 |
| dsv41flash-256k8 | 同一份 checkpoint／overlay | 同上 | 同上 | **256K × 8**；ABLIT=1；max_tokens 65536 |

> A/B 專用（非服務，`gb10 list` 另列）：`deepseek-nvfp4-tune{,.conf.base}`。單節點（`runtimes.d/`）：`27b`、`35b`、`comfyui-jdaln`（Node1）。`deepseek`／`deepseek-vision`／`deepseek-nvfp4`／兩條 `dsv41flash*` 為 **cluster-only**。
> 兩條 `dsv41flash*` 是同一 recipe／checkpoint／ABLIT 的**兩個 serving shape**（1M×4／256K×8），不是主/備；互斥與其他 TP2 lane 相同。詳見 `### 2026-12-09`。

### 09-18 image benchmark（`bench-c` C1-C8 tok/s；245k 純 prefill）

| Profile | | C1 | C2 | C3 | C4 | C8 | 245k prefill |
|---|---|---|---|---|---|---|---|
| 27b | single | 23.8 | 36.6 | 54.4 | 80.3 | 117.2 | 348.7 |
| 27b | cluster | 46.1 | 76.8 | 87.9 | 105.3 | 172.7 | 611.5 |
| 35b | single | 76.2 | 115.5 | 148.2 | 198.6 | 262.7 | 2580.1 |
| 35b | cluster | 120.6 | 177.4 | 218.5 | 291.6 | 416.4 | 3951.9 |

## 分支

- `docs-carrier-9041`（HEAD `a83188e`）：無共同祖先的舊歷史線，非殘留物，勿刪。
- `experiment/deepseek-v4-dspark-k5-r2`（`88e5b3e`，origin behind 5）
- `feature/tp2-qwen38flash-next`（`1dc122c`）
- `image-workstream/dspark-k5-topk256-backport`（`e2fe3a9`）
- `master` / `transport-docs-1634`（`5de82c2`）

## 現役狀態（2026-10-07／09-29 歷史快照）

> 本節是 **2026-10-07（vision campaign 收尾）與 2026-09-29（切回 mainline）** 的歷史快照。
> 其後 **2026-10-09 兩次配方繼承**已把 `deepseek`／`deepseek-vision` 改為
> `eugr/spark-vllm-b12x:latest` ＋ dspark-ablit，故下方 image／model 欄位為**當時值**；
> 最新現況見「目前狀態」與「Profile 現況」表。

- **2026-10-07 vision campaign 已收尾**：當日 13:53–15:05 TP2 由 vision 調優 campaign
  佔用（現役 profile 一度為 `deepseek-vision`，已套 V3 升版
  `--long-prefill-token-threshold 0`，生產 gate 全過）；**15:05 已以 `gb10 use deepseek`
  切回 mainline** —— `status: ready`、node0+node1 up、`/health` 200、
  `gb10 smoke` `HELLO-TP2-OK`、KV 11.37 GiB。以下 2026-09-29 的紀錄即現行狀態。
- 現役＝**deepseek（DeepSeek V4 Flash 0731 fp8 DSpark mainline）** —— 2026-09-29 以
  `gb10 use deepseek` 由 qwen38flash 切換（`cluster-down` 拆掉舊 TP2 → free node1 singles →
  cold start）。當日共 boot 兩次，皆在一次到位後量測：
  - ①切換：`22:30:59` 啟動 → `gb10 wait` 回報 READY `22:38:43`（約 **7 分 44 秒**），KV **12.02 GiB**。
  - ②`state/last-cluster-profile` 修正後的端到端驗證：`22:47:33` 啟動 →
    **`state/boot-ready.deepseek` = `22:55:02`**（`gb10 wait` 於下一次 5 秒輪詢回報 `22:55:07`；
    約 **7 分 34 秒**），KV **12.15 GiB**（現役即此 boot；`gb10 wait` 的時間戳是輪詢時刻，
    `boot-ready.*` 才是啟動端的權威時間）。
  - `gb10 status` = ready／node0+node1 up／image `ghcr.io/anemll/dspark-vllm-gx10:0.1.1`／
    model `deepseek-v4-flash-0731-official`／TP2；`/v1/models` id `aeon`、max_model_len 262144；
    `gb10 smoke` = HTTP 200 `HELLO-TP2-OK`（prompt 16 / completion 9 tokens）。
  - KV 對照：2026-09-06 baseline 記 **12.93 GiB**，兩次皆略低，差異在 GB10 boot 間離散範圍內
    （本次未改任何 profile，渲染與既有 lane 一致）。
  - 切回用 `gb10 use qwen38flash`（再往前是 deepseek-vision）。
- 節點：node0＝`spark-25d5`（rank0/API），node1＝`spark-8095`（rank1/headless）。

## 下一步（建議）

- ~~**GitHub remote 未推**~~（已完成 2026-09-20：三方已同步 `fd9adf2`，`ls-remote` 驗證）。
- ~~**`handoff.md` 未追蹤**~~（已完成：已納版控，見「目前狀態」）。
- ~~**驗證 27b/35b 未受影響**~~（**已完成 2026-10-21**，見「2026-10-21（續）」）：當年的疑慮來自共用 `cluster-common.sh`（`CMD_WRAPPER`/`SYNC_DIRS`）與 `cluster-up`（`SYNC_DIRS` 區塊）的改動。本次在 `74ca594`（含 restart/kit 修正）後實 boot：27b READY **261 s**、35b **380 s**，兩者 `gb10 smoke` HTTP 200、`bench-c 1` 0 error（27b 34.5 / 35b 93.9 tok/s）。註：本條原文寫「兩者走 docker-run 路徑」是**舊資訊**——docker-run 分支已於 2026-09-20 移除，兩者都走 compose。
- **文件同步（2026-10-19）**：本輪已把 `handoff.md`／`AGENTS.md`／`README.md` 的**現況區塊**校正到 2026-10-09 配方繼承後的事實（見下方 `### 2026-10-19` 章節）。
- **DeepSeek-V4.1-Flash-1017（2026-12-09 換配方）**：舊的 `dsv41flash-exl3-vllm`（Mia vLLM
  kit）與 `dsv41flash-tensorfold`（Python TF 0.6.0）已退役、資產從兩節點刪除，設定封存
  `_overdue_recipe/`。現役是 Mia TF **Zig** ＋ EAQ v1 ＋ **`ABLIT=1`** 的兩個 serving shape：
  `dsv41flash`（1M×4）與 `dsv41flash-256k8`（256K×8），都已整合進 `gb10`、互斥、可獨立切換
  （切換不重跑 prepare，~38 s READY）。實測：C1 97.3 → C8 187.5 tok/s（256K 形）、200K prefill
  2,414.9、同 prompt 重送 1.08 s（cached 198,656 tok）；去審查探針無拒答；DSpark 深度為信心
  自適應（無靜態 n）。詳見 `## 2026-12-09` 章節與 `docs/BENCHMARKS.md` §13。
- ~~**qwen38flash 的 TensorFold TP2 候選 lane**~~（**已完成 2026-10-22**：`qwen38fn-nvfp4`
  已上線為正式對等 lane，`CONTEXT=262144`（1M/YaRN 未啟用，刻意）、A/B 與驗收證據見
  `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`。原本的「權重預設重下」假設**已被推翻**：
  兩節點既有的 25 檔 / 124 GiB 與官方 `fc694b54` 同檔名同大小 → 走 HF cache 相對 symlink 橋接，**零下載**）。
  **剩下的後續**：① ~~`tools/long_context.py`（128k/256k × 5 深度）~~（**已完成 2026-10-22**：
  needles 32k/128k/256k 全 5/5、kv 32k/128k 8/8、240k 補跑 8/8；256k kv 是 harness 自身超標被 400 拒絕）；
  ② ~~長時間 soak~~（**已完成**：`scripts/bench-soak.py` C=8 × 1200 s，893 req、0 error、
  graph 8300+ instantiate 0 失敗，見上）；③ 8 併發 prefill（本次仍只量單請求）；
  ④ ~~`nvidia/…-FP4-Local`（QAD）雙引擎未驗證~~ → **2026-10-22 查證結論：dual 不採用、不再是候選**
  （與 MiaAI-Lab 的說法一致）：該 checkpoint **95.2 GiB（21 shards，`tensors/`）**、載入約 **81 GiB**
  （含 vision tower），設計目標是**單顆 128 GB Spark**；dual 每 rank 只需一半（124 GiB 版已綽綽有餘，
  262K/8 下 pool 33.3 GiB、仍有 45 GiB 閒置）。**支援面**：它需要 single 配方的
  `patches/0011-vision-nvidia-fp4` + `0012-engine-nvidia-fp4`（MXFP8 `Mx8Linear`／`mx8-check`、
  NVFP4 的 **CSF 壓縮 scale**）；dual 配方 v1.1 只有 `0001–0009`，`scripts/config.sh` 的 `QUANT` 只接受
  `nvfp4|int4ar`（其他值直接 exit 1），HF model card 也明說新 scale 格式「上游 vLLM 尚未支援」。
  **精度面**：QAD 只是把 4-bit 拉回接近 bf16（NVIDIA 自報 GPQA 91.5 vs 92.2、ToolEvalBench 88.7 vs 89.4），
  而 dual 的 NVFP4 checkpoint 非專家張量仍是 bf16、n-gram 表 FP8 → 在 dual 換這顆是**拿精度換不需要的容量**。
  真正會讓 dual 考慮它的情境：要再放大 KV pool（每 rank 省 ~14 GiB ≈ +1.9M tokens）或跑 1M/YaRN，
  而且得先把 0011/0012 移植進 dual 引擎（等於維護 fork）→ 現階段不做。
- （可選）長圖文混搭、`--limit-mm-per-prompt` 上限（目前 8）、多輪 agent chain 長時間穩定性（見「定期檢討追蹤」#2）。
- **benchmark 工具**：`scripts/bench-c.sh <C> [MAX_TOKENS]`（C=1 時 exit 1 為邊緣狀況，數值仍有效）、`scripts/bench-ctx.sh <NUM_WORDS> [MAX_TOKENS]`（`max_tokens=1`＝純 prefill）、**`scripts/bench-mm.sh [NUM_IMAGES] [C] [MAX_TOKENS]`（圖片；預設用 deepseek-vision profile 的測試圖，可用 `MM_IMAGE=` 覆寫）**。
- 若有跨節點／部署問題，先在 node0 確認，勿在本機直接改。
- 修改前查 `git rev-parse --show-toplevel` 確認 repo 邊界；本機變更要推回 Forgejo 才有意義。

### 已完成（2026-09-20）

- **Vision 調校**：prefix caching 已開啟並套 `dspark-swa-prefix` hotfix（`7b6be60`）；同一 32K prompt 重複請求 prefill 16.95s→2.30s（~7.4×），重複同 prompt 輸出完整（無退化）。
- **Vision 進一步 benchmark**：長上下文邊界（261K 可用 1803.9 tok/s；262144 被拒 → 實用上限 prompt ≤ 262143）、圖片 C=8（146.1）/C=16（159.4）/4 圖 C=8（90.6）tok/s。

### 已完成（2026-09-20 後續）

- **Qwen3.8 Flash-Next 125B NVFP4（TP2+EP、MTP3）上線**（`qwen38flash.conf`）：官方
  `vllm/vllm-openai:qwen38-flash-next` image（pin `IMG_SHA256`）、ModelOpt NVFP4 125B
  checkpoint（本機 10-shard repack + `model-fp8-mtp-ple.safetensors`）、`fp8_e4m3` KV、
  `bfloat16` SSM、`--compilation-config {"mode":0}`（eager）、GMU 0.835、batched 8192。
  MiaAI-Lab 的 6 個 runtime patcher vendored 於 `patches/qwen38flash/`（AGPL-3.0，NOTICE 有
  sha256），由 `CMD_WRAPPER` 在容器內就地套用（不重建 image）；MTP 層索引別名由 `prepare.sh`
  產生後唯讀掛載。實測：`/health` 200、`cluster-compose-verify` 兩 rank PASS、smoke OK、
  KV pool 34.01 GiB / 4,245,234 tokens。
- **MTP draft 詞表 A/B**：精簡 47k vs 完整 248,320，五個 C 全部較快（中位數 40.4/58.9/88.2/
  101.0/156.2 vs 35.7/54.8/82.3/90.9/146.5，**平均 +9.1%**），接受率幾乎不變；lane 已預設 47k。
- **單一 compose lane**：`scripts/cluster-up` 移除 docker-run 分支；27b/35b 加
  `LAUNCH_STYLE="compose"`；`cluster-compose-verify` 支援 `CMD_WRAPPER`。loader 新增 3 個通用欄位
  `COMPILATION_JSON` / `CAP_ADD` / `ULIMITS`（未設＝不變）與 profile 可宣告的 `AUTOTUNE_CACHE_REL`。
- **node0 清理**：`~/docker-stacks/aeon-vllm-omni/` 的 3 個 compose 備份 + 3 個孤兒 `*_029_patched.py`
  移入 `~/_archieve/aeon-vllm-omni-cleanup-20260920/`；刪除可再生的 `*_029_orig.py`。

### 已完成（2026-09-20 後續之二）— node-local 佈局歸位

- **Stack dir（image 命名）**：`cluster-profiles.d/*.conf` 新增 `STACK_DIR` + `COMPOSE_FILE`（loader
  解析；未設＝沿用 `mktemp`）。`cluster-up` 把 render 產物 materialize 到 `<STACK_DIR>/<COMPOSE_FILE>`
  （兩節點同路徑，仍每次 render＝零漂移）。單機 `runtimes.d` 的 `COMPOSE_FILE` 同步改為
  `docker-compose-{27b,35b}-single.yml`。
- **Cache 每 lane 獨立**：移除共用的 `~/.cache/huggingface` 容器掛載；改用
  `~/.cache/vllm-<lane>`（cluster-only）或 `-{cluster,single}`（27b/35b），並在容器內掛到
  `/cache/vllm` + `VLLM_CACHE_ROOT=/cache/vllm`（deepseek/vision 的 `FLASHINFER_WORKSPACE_BASE`、
  vision 的 `TILELANG/TRITON/B12X` 一併改）。各 conf 的 `AUTOTUNE_CACHE_REL` 指向自己的根。
- **Log 統一**：`bin/gb10`、`bin/gb10-single`、`cluster-up` 的 boot/compose log 由 repo `state/`
  與 `/tmp` 改到 `~/docker-stacks/logs/<profile>/`。
- **刪除**：`runtimes.d/qwen38flash.conf`、`runtimes.d/glm53flash.conf`（不可能跑單機）；
  `gb10-single` usage 同步更新。另修正 `gb10-single-boot` 的 cache 隔離 guard（改比對
  `.cache/vllm-<lane>-cluster`）與兩處引用不存在函式 `ensure_autotune_cache_symmetry` 的註解。
- **node0/node1 歸位**：`~/qwen38flash-patches/` → `.../mia-vllm-openai-qwen38flashNext/patches/`；
  `~/dspark-vision-patches/` → `.../anemll-dspark-vllm-gx10-miaFlaver/patches/`；
  `~/dspark-vision-poc/`、`~/logs/`、`~/.archieve/` 併入 `~/_archieve/`。
- **全 lane 實測**：qwen38flash / deepseek / 27b / 35b / deepseek-vision（TP2）與 27b single(node0)、
  35b single(**node1**) 皆 `READY`；`cluster-compose-verify` 兩 rank PASS、`gb10 smoke` OK。
- **`~/_archieve` 已整批刪除**（兩節點），首頁根僅剩標準目錄。

### 已完成（2026-09-20 後續之三）— qwen38flash 加測

- **固定長度 benchmark**：`bench-c.sh` 新增 `BENCH_IGNORE_EOS=1`（每 stream 恰好 MAX_TOKENS）。
  qwen38flash C1/C2/C3/C4/C8 = **41.7 / 55.3 / 93.7 / 105.0 / 161.1 tok/s**（與變動長度中位數一致 ±6%）。
- **prefill 曲線**（`bench-ctx.sh`）：32K 2644 / 131K 2900 / 200K 2717 / 245K **2630** tok/s。
- **圖片輸入**（`bench-mm.sh`）：1 圖 ≈597 prompt tok；1img C=1 40.5、4img C=1 32.7、1img C=4 86.3、
  1img C=8 **135.7** tok/s，無錯誤（未設 `--limit-mm-per-prompt`，預設允許 ≥8 張）。
- **多輪穩定**：新增 `scripts/bench-multiturn.sh`；6 輪 **6/6 clean**。
- **`PLE_OFFLOAD=true` 對 TP2 不可行**：vLLM 直接拒絕（`Unsupported settings: nnodes=2`）——
  它是單節點功能。lane 維持 `PLE_OFFLOAD=false`；`ULIMITS` 欄位仍通用（`nofile` 實測生效）。

### 已完成（2026-09-20 後續之四）— SGLang 路線廢棄 + README 整併

- **移除 SGLang launcher**（原始需求「廢棄 SGLang 路線提案與記錄」）：刪除 `build_sglang_args()`
  與**所有** `ENGINE == "sglang"` 分支——`cluster-common.sh`（`build_sglang_args` /
  `_compose_service` / `inspect_profile`）、`cluster-up`（`ENTRY`）、`cluster-compose-verify`
  （`exp_entry_json` / `exp_cmd_json`）。`unset` 清單並移除 12 個 sglang 專屬欄位
  （`TP_SIZE` `NNODES` `MEM_FRACTION_STATIC` `CHUNKED_PREFILL_SIZE` `CUDA_GRAPH_MAX_BS_DECODE`
  `MAX_RUNNING_REQUESTS` `MOE_RUNNER_BACKEND` `SPEC_MOE_RUNNER_BACKEND` `SPEC_ALGORITHM`
  `DISABLE_SHARED_EXPERTS_FUSION` `API_HOST` `MODEL_ID`）。`ENGINE` 保留（預設 `vllm`）但已固定。
  **驗證**：5 個 lane 的 `args(rank0/rank1)`／`env`／`mounts`／`compose` 移除前後**逐位元不變**；
  `bash -n` 全過；repo 內 `sglang` 參照 = 0。已於 `AGENTS.md` 記錄。
- **README benchmark 章節整併**：不再累計歷史——4 條 dated 更新註記合併為單一「2026-09-20 現況」；
  **每個模型只保留最新一次實測**；刪除已被取代的 `DeepSeek … 歷史結果` 表與舊 maintenance-repo 報告連結；
  27B/35B 去掉 09-11 基準比較等歷史敘述（保留 health-timeout 教訓與 FlashInfer 踩雷說明）；
  cache root 說明改為 `~/.cache/vllm-<profile>[-cluster|-single]`。
- **`~/_archieve` 整批刪除**（兩節點；原本集中於此的備份/poc/log 一併消失）。
- **修掉 stale ready marker 問題**：`cluster-down` 與 `gb10-single stop_file` 過去不清
  `state/boot-ready.*`，停掉 lane 後 `gb10 wait/status` 會誤報 READY。

## 定期檢討追蹤

> 下列事項不是「待辦」，而是**定期檢討**項目（2026-09-20 標註）。檢討時點：每當 `patches/` 上游或 image 更新，或每次進行 27b/35b 重大變更時。

1. **Patches 上游追蹤**：`patches/dspark-vision/` pin 在 MiaAI commit `97e8733…`（23 檔）；**`patches/qwen38flash/` 已於 2026-12-09 隨 vLLM lane 退役，整包移入 `_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/patches/`（不再追蹤上游）**（退役前 pin 為 `cd839d0b…`，10 個 patcher byte-identical）。上游更新時需 **re-vendor** 並重新比對 byte。
2. **Vision 進一步驗證（可選）**：長圖文混搭 prompt、多輪 agent chain 長時間穩定性。
3. **已收斂（2026-09-20，原 3/4/5 項）**：27b/35b/deepseek/deepseek-vision/qwen38flash 全部在新 node-local 佈局下 boot 驗證（`health` 200 + `cluster-compose-verify` 兩 rank PASS + `gb10 smoke` OK），`$$` 逃逸、per-lane cache、STACK_DIR materialize、統一 log 皆實證；單機 27b(node0) 與 **35b(node1)** 亦 READY。`bench-c.sh` 已加 `BENCH_IGNORE_EOS`（固定長度）；qwen38flash 的 prefill 曲線／圖片輸入／多輪穩定已測；**`PLE_OFFLOAD=true` 確認對 TP2（nnodes=2）不可行**，維持 false。
4. **DeepSeek-V4.1-Flash EXL3（2× GB10）— 已查核、暫不採用（2026-09-29）**：完整證據（兩顆 image 的 digest、TP=2 硬限制、各線 benchmark、論壇引述）見 **`docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md`** 與下方小節。檢討時點：上游出現**已發佈**的 2-node image，或有人驗證「Mia image + sfxnz 2.0bpw pack」可載入時。
5. **上游營運件（qwen38flash vLLM 配方）— 已評估、暫不採用（2026-10-21）**：
   `resolve_snapshot.py`（下載完整性）、`evict_page_cache.py`（boot 前 `posix_fadvise` 釋放 checkpoint
   page cache）、`memwatch.sh`（host `MemAvailable` watchdog）。判定為**非擊破性**：① 已被
   `gb10 verify-models`（SHA256SUMS，比「檔案存在」更強）覆蓋；② 我們從未發生 page-cache 造成的
   boot OOM（GMU 0.80 留餘裕；真正吃緊的是 1017 兩條，其 kit/引擎已有 `--oom-score-adj` 與載入後
   drop cache）；③ 我們無統一記憶體凍結紀錄，而會 kill 容器的 watchdog 有誤殺風險。
   **重新檢討的觸發條件**：(a) 出現一次 boot 期 `CUDA out of memory` 且緊接在大檔讀取
   （download／rsync／`verify-models`）之後 → 評估 `evict_page_cache`，且做成
   `gb10 evict-cache <profile>` **手動指令**而非自動掛進 boot；(b) 任一節點發生統一記憶體耗盡凍結，
   或長 prefill 期間觀測到 `MemAvailable` < ~1 GiB → 設計 memwatch，門檻用實測而非抄上游 6/10 GiB；
   (c) 出現「下載中斷但看起來 ready」→ 才需要 `resolve_snapshot`。
6. **三條 b12x DeepSeek lane 的退役評估（使用者註記 2026-12-09，未排程）**：
   `deepseek`／`deepseek-vision`／`deepseek-nvfp4` 目前是 b12x image 的唯一使用者。
   **若 `dsv41flash`／`dsv41flash-256k8` 在實際使用上一段時間沒有問題**（含 vision、tool-calling、
   長上下文、agent 流程與 `aeon` client 宣告），可考慮把三條退役，回收權重（~500 GB/節點）、
   `nightly-20261102` image 與 b12x 相關 cache；設定照慣例封存 `_overdue_recipe/`。
   **前提**：(a) 1017 lane 的 vision 品質要有 A/B／實測，不能只靠「能跑」；(b) 確認沒有 client
   依賴 b12x 專有行為（KV fp8 政策、DSpark 深度、`deepseek-nvfp4` 的 NVFP4 權重）；
   (c) 退役前先量一次三條現行基準，避免之後無法回滾比較。**此項僅註記，不是待辦。**
7. **Qwen4 換代追蹤（使用者註記 2026-12-09）**：35B（`Qwen/Qwen4-35B-A3B`）已於 2026-12-06/08 釋出；`Qwen/Qwen4-27B` repo 已建立但尚未放檔（預期 1–2 週）。追蹤重點：AEON／eugr image 是否支援 `qwen4_moe`、NVFP4／uncensored 權重是否出現、內建 MTP 的 spec-decode 支援。**現有 image 都早於 Qwen4，尚不可換。**
   **註（2026-12-09 晚）**：同日先把 `qwen38fn-nvfp4` 升到上游最新（`dc05c912`，patches 0010–0012），並退役 vLLM 版 `qwen38flash`；Qwen3.8 這一格因此簡化為單一 lane，Qwen4 換代時只需換 1 個 profile ＋ 1 個 kit。

### DSV4.1-Flash EXL3 2×GB10 選型查核（2026-09-29，本機）

> 觸發：sfxnz/DeepSeek-V4.1-Flash-EXL3 2.0bpw Viterbi（CyberQ 2026-09-29）。**未變更任何 runtime 檔**（未新增 profile、未改 `cluster-profiles.d/`、`bin/gb10`、`scripts/`），未 pull image、未下載權重。使用者約束：**不自行 `docker build`**，目標是可下載的成熟 image（最多接受 runtime patch）。

- **sfxnz 的衍生 image 沒有發佈**：`dsv41-flash-exl3-sm121:canonical-e14` 在任何 registry 都查無（`sfxnz/*` Docker Hub namespace = 0 repo），只有 `docker build` 配方。其**基底** `vllm/vllm-openai:deepseekv41-flash-0909` 反而是官方公開 tag、arm64 digest `sha256:d84a1232…77d58`（＝其 Dockerfile `FROM` 逐字相同）→ 基底可 digest 釘選。
- **兩顆可下載的 arm64 image（digest 已取得，匿名可拉）**：
  - `ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks:latest` → `sha256:2f0cf3adc0f989c1d446be274df864eb799630175f604c3b22b71b7205971dce`（**專為 2×GB10 / TP2 / CX7 / sm_121a**；EXL3 **2.9bpw/mul1**、196 GiB；DSpark 內建；**~26 tok/s**）。
  - `littlecedar/dgx-spark-dsv41:exl3a` → `sha256:71e23ff986f4ab58353bfd0c71062d6d256c290edca55bf7773a779f5076128d`（= **tonyd2wild `vllm-dsv41:exl3a` retag**，label `kai.exl3a=cuda-exl3-6a1ffc34`；**TP3/TP4/TP6 reference lane**；**必配** `mods/mount-dsv41-exl3-patches`，否則 Engram 留 UMA、約 25 分後 OOM）。
- **TP=2 硬限制（VERIFIED）**：littlecedar `recipes/ds4/AGENTS.md` §3 以 cluster-RAM 預算證明 3.5bpw 線 TP=2 不可行（非 Engram 權重 ~257 GB vs 可用 220 GB），故其 registry **無 TP2 recipe**。TP=2 唯一可行的是 **2.0bpw** pack（routed experts ~133.6 GiB → **~72 GiB/rank**）。
- **benchmark 對照（單路 decode）**：Mia 2.9bpw TP2 **~26**｜sfxnz 2.0bpw TP2 **41.3–44.9**（L.A.I.L 42.6、prose c1 50.4）｜exl3a TP3/TP4/TP6 = 34.3 / 38.8 / 40.0。littlecedar 的 DSpark **k-sweep（13 boots）**顯示 **k=3 優於上游預設 k=5**（k=1 在 C8 +27%），**k=6 非法**（須為 `n_predict=5` 的因數）。GB10 boot 間離散度 7–25%，單次開機不可排名。
- **NVIDIA 論壇口碑**（討論串 `382725`，187 篇）：`say3` 對 Mia 2× EXL3 的評語是「**26 tok/s… too slow**」；`0rand`「**2bpw … not for any production use**」；`stu.miller`（生產使用者）指 4.1 的 TP4 recipe「**hacky**」且他人 recipe **12 次開不起來**，並明確說 **DS4 Vision-Exp 在 2 sparks 上 works great**；`helge` 則說 2.9bpw 品質損失「within narrow limits」但 TP=4 速度優勢顯著。
- **為何不採用**：免 build 的成熟 image 只有 ~26 tok/s；要 42–50 tok/s 就得用 sfxnz stack（＝要 build）。兩者在「不自行 build」約束下無法同時成立 → 維持 2-Spark 多模態由 `deepseek-vision` 承接。
- **重啟最短路徑**：① 直接用 Mia 那顆（`IMG_SHA256` 可沿用現有 registry gate）② 探針「Mia image + sfxnz 2.0bpw-mcg-viterbi pack」是否可載入（mul1 vs mcg、per-tensor K-map、`exllamav3 v1.4.5` 相容性**未知**）→ 成功即「免 build + 44 tok/s」。
- **授權**：sfxnz scripts MIT／權重 MIT／`vllm-exl3` **AGPL-3.0**；tonyd2wild patch Apache-2.0 vLLM 衍生；MiaAI-Lab 系列 AGPL-3.0。未來採用須比照 `patches/qwen38flash/NOTICE.md` 慣例（pin + sha256），且不得再散布衍生 image。

### DeepSeek-V4.1-Flash-1017（2× GB10）— 初步評估與凍結決策（2026-10-19）

> 觸發：使用者提供 NVIDIA 論壇《DeepSeek-V4.1-Flash-1017 (EXL3 2.9bpw) on 2x DGX Spark with
> TensorFold》（<https://forums.developer.nvidia.com/t/…/386125>，2026-10-18）。**本輪未變更任何
> runtime 檔**，未 pull image、未下載權重；唯一變更是本紀錄。此節與上方 2026-09-29 那份
> （`docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md`，V4.1-**0909**）**不同代**：1017 是
> 2026-10-17 的新版，**Engram 表已更新**。
>
> **狀態：本節的「凍結決策」已部分失效（僅作歷史記錄）。** 2026-10-20 兩條路線都上線並整合進
> `gb10`，2026-10-21 使用者裁示「兩條都要、對等並列、不設主/備」——現況見
> `### 2026-10-21（續二）` 與「Profile 現況」。仍有效的是：維持 262144 契約（1M 不做）、
> 去審查等 2.9bpw sidecar、權重只在 node0 下載後經 CX7 同步。

- **模型**：`deepseek-ai/DeepSeek-V4.1-Flash-1017`（MIT，763B，`image-text-to-text`，1M context，
  新的 Engram shards 47/48）。官方相對自家 V4.1-Flash 的躍升：HLE 42.6 vs 36.8、
  Terminal-Bench 42.3 vs 31.2、ProgramBench 29.1 vs 20.3。
- **兩條引擎、同一批權重**（第三方 `x00byte/DeepSeek-V4.1-Flash-1017-Dual-Spark` 有雙 profile
  C1–C8 交叉驗證）：
  - **vLLM（本次採用的路線）**：decode C1 **36.9**（thinking off）／41.4（effort 75）；
    effective prefill 最佳 **850.8**（C6）。**vLLM 在 prefill 與高併發反而勝出。**
  - **TensorFold**（bertholomus／Elevatormusic，原生 Zig TP2）：decode C1 **58.1**／77.5，
    但**需自行 build 引擎** ＋ `host_tuning.sh`（sudo、earlyoom／關 THP／no-swap slice），
    且其 `KNOWN-LIMITS.md` 明載 **vision 未量測**、**無自動重啟**（故障時兩 rank 一起 exit 75，
    需手動重啟）。
- **免 build 路線可行（關鍵發現）**：`LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`
  的 model card 明言其張量／dtype／per-tensor bitrate **與 Mia 的 0909 版逐一致**，故
  **MiaAI-Lab 的 kit 免改 K-map 即可服務 1017**，只改 `.env`：
  `HF_MODEL_REPO=LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`、`EXPECTED_SHARDS=43`、
  `HF_ENGRAM_REPO=deepseek-ai/DeepSeek-V4.1-Flash-1017`、`ENGRAM_DIR=…-engram`。
  → **不必自行 build**（不違反 2026-09-29 的「不自行 docker build」約束）。
  Image：`ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks:2.9bpw`（公開、約 9 GiB、無需登入）。
- **來源（已確認）**：
  - 量化本體 `LibertAIDAI/DeepSeek-V4.1-Flash-1017-EXL3-2.9bpw`：**43 shards、210.7 GB（196.3 GiB）**，
    EXL3 trellis / `mul1` / `out_scales=always`，含 **vision tower（BF16）**、MTP/DSpark（4 bpw）、
    全部 experts；**不含 Engram**。perplexity vs 未量化：code +1.8% / prose +0.4%。
    權重 commit `afc7aa0a`、卡片 HEAD `c178a012`。兄弟：`…-EXL3-3.5bpw`、`…-NVFP4`。
  - Engram **只取** `deepseek-ai/DeepSeek-V4.1-Flash-1017` 的 **shards 47+48 ＋ index ＋ config.json**
    （各約 95 GiB，**合計約 190 GiB**；base commit `1bae0e10`）。**鐵則：不可沿用舊 V4.1-Flash 的表。**
- **資源需求（Mia vLLM kit）**：權重 99.5 GiB/rank（另 Engram 走 file-backed row store，NVMe-resident）；
  `MAX_NUM_SEQS=2`（**併發上限 2，低於現行 lane 的 8**）；KV pool 2.5 GiB/rank（774,400 tok @600K）；
  head `MemAvailable` 低點約 **2.1–2.9 GiB**（GB10 統一記憶體，長 prefill 時最緊）；
  兩節點曾於 2026-09-11 因 kernel OOM killer 誤殺桌面程序而**硬重啟**（kit 以 `--oom-score-adj 1000` 自保）。
  每節點需約 **500 GB 磁碟**（權重 ~196 GiB ＋ Engram ~190 GiB；`pack` 另需 ~94 GiB/節點）。
- **多模態**：**原生支援文字＋圖像**（保留完整 vision tower／aligner；官方卡片有 Chartography /
  BabyVision / ZeroBench 視覺評測）。**無音訊／視訊輸入。** Mia 路線預設 `LANGUAGE_MODEL_ONLY=0`，
  需 `MAX_NUM_BATCHED_TOKENS>=1536`；因 SM12x 無 1152-wide kernel，`patch_sm120_block64.py` 把
  `max_image_tokens` 釘為 0、影像視窗維持 128 → **圖內雙向注意力關閉**（OCR／多圖實測無損，
  但密集文件工作未有 parity 探針）。
- **去審查**：**官方版未去審查**。第三方有 1017 專用 overlay（`drowzeys/keys-DeepSeek-V4.1-Flash-1017-Abliterated`，
  gated、只改 L10–35 `attn.wo_b`，Refusal32 32/32、Cyber 22/22；anchors 全保留）**但只出 FP8 與
  `…-EXL3-3.5bpw` 兩種 sidecar**，官方「不要用」清單明列 Mia 2.9bpw K=5 的九月側檔 →
  **目前沒有 2.9bpw 的 1017 sidecar**。**決定：先跑原版，等 2.9bpw sidecar 出現再併入。**
- **凍結決策**：
  1. 路線＝**MiaAI-Lab vLLM kit（免 build）**；**場外試跑、暫不整合 `gb10`**（先 `gb10 stop` 才起服務）。
  2. stack 目錄＝`~/docker-stacks/mia-vllm-dsv41flash/`（放 kit checkout／`.env`／patch／記錄）。
  3. 模型＝共用池獨立子目錄：`~/docker-stacks/models/deepseek-v4.1-flash-1017-exl3-2.9bpw/`
     與 `~/docker-stacks/models/deepseek-v4.1-flash-1017-engram/`（日後去審查再加 `…-ablit/`）。
  4. 下載＝**只在 node0**、**串列**、`nohup`、`HF_MAX_WORKERS=1`，完成後經 **CX7 rsync** 到 Node1
     （`WEIGHT_SYNC=rsync`；image 用 `docker save | ssh docker load`）；期間**不影響現行服務**
     （只 `hf download` ＋ `docker pull`，不跑 `./start.sh`）。
  5. `MAX_NUM_SEQS=2` 是否可接受 → **先實測再說**。
- **授權**：模型 MIT；LibertAI 量化 MIT；Mia kit launcher **AGPL-3.0**（比照 `patches/qwen38flash/NOTICE.md`
  的 pin + sha256 慣例）。
- **再查觸發（檢討時點）**：① `drowzeys` 釋出 **2.9bpw 的 1017 sidecar**；② TensorFold 引擎穩定且
  vision 有量測數據；③ Mia kit 更新到 1017 原生 tag（免 `.env` 覆寫）。
- **進度（2026-10-20）**：Phase 0 查核、385.5 GiB 下載、CX7 鏡像、image 傳輸**皆已完成**；
  **首啟成功**（~11 分鐘，600K／vision／prefix cache 正常）。**DSpark 在此 1017 pack 上為負收益**
  （k=3 13.8、k=5 11.5、**no-spec 24.2–24.7 tok/s**；套 x00byte 旋鈕後 C2 36.9／**C8 79.3**）→ 定案 `SPEC_METHOD=none`。
  已套 1017 的 **MTP dense K6** 修正（`x00byte/mia-1017.patch` 對應 hunk），但接受率僅升到 22.5%，仍不足。
  **服務介面＝`http://192.168.23.215:1234/v1`**（CX7 僅叢集內部）。詳見
  `### 2026-10-20（續）— 1017 首啟實測 …` 章節。

### gb10 `state/last-cluster-profile` 修正（2026-09-29）

- **問題**：`state/last-cluster-profile` 被 `bin/gb10`（`restart` 未帶參數時的預設值）與 README
  描述為「上次選用的 cluster profile」，但**全 repo 沒有任何地方寫入它** —— 本次切到 deepseek
  後實測該檔不存在 → `gb10 restart`（無參數）永遠回退 `27b`，不會沿用剛用過的 profile
  （誤操作陷阱：想 restart deepseek 卻拉起 27b）。
- **修正**（`e626298`）：`bin/gb10` 的 `use|start` 與 `restart` 在背景 boot 啟動後寫入該
  profile ID；placeholder 分支在該行之前就 short-circuit，仍不會寫入。檔案在 `.gitignore` 內，
  屬執行期產物，因此不會讓 `check-git-sync.sh --block` 的乾淨樹判定失敗。README 的 `state/`
  說明同步改為「由 `bin/gb10` 寫入／讀取」。
- **驗證**：node0 上 `bin/gb10` **CR bytes = 0**（LF）、`bash -n bin/gb10` OK（shellcheck 未安裝，
  略過）；修正前 marker **不存在** → `gb10 use deepseek` 後 marker = **`deepseek`**，且該次 boot
  READY `22:55:07`、`gb10 smoke` HTTP 200。

### 上游查核紀錄（2026-09-29，本機）

> 觸發於 `patches/` 上游追蹤（上列 #1）。**未變更任何 runtime 檔**，僅記錄查核結果。

- **Anemll（`Anemll/dspark-vllm-gx10`，image 來源）— 無更新：**
  - GHCR `tags/list` 僅 `0.1.0`、`0.1.1`；tag **`0.1.1` digest 仍為 `sha256:a83948492cf13df455170fb42885f5ef4db54fefe0feff0f841ecbff464ac9d8`**
    ＝本 repo `IMG_SHA256` → **未重新推送、無新 image**。
  - GitHub Releases 最新仍 **`v0.1.1`**（2026-07-15，tag commit `47503f8e`，"Fix long-prefill crash caused by B12X route-pack JIT"）。
  - `main` HEAD＝**`081fda97`**（2026-09-03），比 tag 多 3 個 commit，唯一實質變更為
    **PR #2 `4afc5e7e`＝DSpark draft SWA prefix-cache 修正**（作者 Simon Blom，merge `f2ea1f37`）。
    該修正**不在 image 內**（image 建於 `47503f8e`）；本 repo 已以
    `patches/dspark-vision/hotfix-vllm-dspark-swa-prefix.py`（*opt-in port of Anemll#2*）承載 → **無缺口**。
  - 未併入 image 的 open PR：#6（kv_offload `/dev/shm` leak）、#7（packed block stride）、#12（DSpark graph
    replay safety）、#13（torch profiler）；open issues 待觀察：#3（MTP=5 repeats reasoning）、#8（TileLang
    重編譯後 freeze）、#9/#10（tool-call path）、#11（TP=2 rank divergence wedges GPU）。
- **MiaAI-Lab（`MiaAI-Lab/DeepSeek-v4-Flash-DSpark-2x-DGX-Spark`，patches vendor 來源）— 無更新、無漂移：**
  - `main` HEAD＝**`97e8733238f81f5fdc44b241f8996a7858825744`**（2026-09-16），**與本 repo pin 相同**；
    `compare(97e8733…HEAD)` = **`identical`（ahead 0 / behind 0）**，自 pin 後 `main` 無新 commit。
  - **Byte 比對**（`git hash-object`，走 git filter 以免 Windows CRLF 假陽性）：`patches/dspark-vision/` 全部
    **23 個 payload 檔 = 8 個 `hotfix-*.sh` + 10 個 `hotfix-*.py` + 5 個 `vision_exp/*.py`，23/23 blob SHA 相同**
    → **無需 re-vendor**。（`patches/dspark-vision/NOTICE.md` 為本地自撰，不列入比對。）
  - 上游 `patches/` 另有本 repo **刻意未納入**的 hotfix（`hotfix-vllm-dspark-block-k.py`、
    `hotfix-vllm-c128a-prefill-cache.py`、`hotfix-vllm-issue117-shm-ring-buffer.py`、
    `hotfix-vllm-issue191-toolcall-failclosed.py`、`hotfix-dsv4-issue141/144/31-v2` 等）— 非更新，屬既有路線差異。
  - 追蹤待辦（僅記錄，未動作）：open PR #267（agent clients + prefix cache）、#256（NFS root_squash）、
    #220（disk-backed KV cache）、#253（ci gate compose/hotfix）、#152（#82 loop-breaker）、#126（crash precursor observer）。
- **註（雙 remote 同步）**：本次僅本紀錄 commit。已推送至**兩個 remote**：Forgejo `origin`（`829522`）與
  GitHub `sawaichi9527/ai-gb10-cluster-runtime-manager`（本機為此新增 remote 名稱 `github`）；兩邊 `main`
  皆為 `d2bd689`。推送時一併把 GitHub 缺少的 **7 支分支**（`keystone`、`feature/tp2-profile-registry`、
  `feature/tp2-qwen38-flashnext`、`experiment/deepseek-v4-{128k,256k,393k}-r1`、`experiment/deepseek-v4-dspark-k5-r2`）
  與 **2 個 tag**（`v1.0.0`、`v1.1.0`）補齊 → 兩邊 refs 已 **1:1 一致（17 分支 + 3 tag）**。
- **node0 同步（2026-09-29）**：在 node0（`spark-25d5`／`192.168.23.215`／user `eye`）執行
  `git pull --ff-only`，由 `48b2813` 快進、僅動 `handoff.md`、工作區乾淨。node0 checkout 追蹤
  `origin/main`（Forgejo）；每次 push 後在 node0 再 pull 一次即可對齊。
- **文件勘誤（同次）**：`AGENTS.md`「Canonical repo path」與本檔開頭原寫 node0 checkout 為 branch
  `keystone`；2026-09-29 實測**實為 `main`**（`UPSTREAM=origin/main`、工作區乾淨），兩處已更正。
  `keystone`（`a5fcc54`）仍存在於兩個 remote，但已於 `496c9b1` 併入 `main`、**非**現役 checkout。

### 上游再查核（2026-09-30，本機）

> 觸發：使用者要求確認 `deepseek` 與 `deepseek-vision` 的來源配方與 docker image 是否有更新。
> **結果：皆無有效更新。** 只用唯讀查核（registry tags/digest、GH repo、HF commit 比較、
> node0 `docker ps`/`inspect`），**未變更任何 runtime/profile/檔案設定**。完整證據見
> `docs/DEEPSEEK_UPSTREAM_REVERIFY_2026-09-30.md`。

- **Image（兩 lane 共用）— 無更新**：`ghcr.io/anemll/dspark-vllm-gx10` `tags/list` 僅 `0.1.0`/`0.1.1`，
  `0.1.1` digest 仍 `sha256:a8394849…`（＝`IMG_SHA256` 逐字相同）；node0 `cluster-node0` 現役
  `@sha256:a8394849…` 同 pin。
- **vision 配方（MiaAI）— 無更新**：`main` HEAD 仍 `97e8733…`（= vendored pin），README 仍用
  `ghcr.io/anemll/dspark-vllm-gx10:0.1.1`。
- **官方權重 — 首度補查（09-29 未查）：**
  - 0731（deepseek body）：pin `9e165c30…` = 官方發佈 commit；其後 upstream 僅 **1 個 docs-only**
    commit `7872f01b`「add sglang cookbook to model card (#20)」→ **權重未變**。
  - Vision-Exp（deepseek-vision body）：pin `6821d6ad…` = HF `main` HEAD（一致）→ 無更新。
- **同族更新模型**（`deepseek-ai/DeepSeek-V4.1-Flash`）為另一款模型、非本 lane 之更新，且已於
  `docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md` 判為 2×GB10 不採用。
- **淨結論**：兩 lane 現行 image／配方／權重皆為**當下最新且正確**，**無需任何變更**。

### 上游再查核（2026-09-30，27b／35b）

> 觸發：使用者要求確認 `27b` 與 `35b`（cluster TP2 與單機 TP1 皆同）的 docker image 與
> HuggingFace 模型來源「自 2026-09-19 之後」是否有更新。**結果：皆無更新。** 唯讀查核
> （registry tags/digest、HF commit、node0 `docker inspect` + 本機快照），**未變更任何 runtime/profile**。
> 完整證據見 `docs/QWEN_27B_35B_UPSTREAM_REVERIFY_2026-09-30.md`。

- **Image（兩 lane 共用）— 無更新**：`ghcr.io/aeon-7/aeon-vllm-ultimate` 最新 dated tag 仍
  **`2026-09-18-v0.29.0-omni`**（digest `sha256:cc91c515…` ＝ 本 repo pin、node0 同值）；
  `2026-09*` dated tag 僅 `09-07-reasoning-eos`／`09-11-v0.29.0-omni`／`09-18-v0.29.0-omni(×2)`，
  **無 09-19 後或 10 月 tag**；`latest` 指向同 digest。（`edge` 為 rolling dev、不跟隨。）
- **HF 來源（四個）— 無更新**：
  - 27B body `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` → `282e6775`（**09-18**，
    即 pin image `2026-09-18-v0.29.0-omni` 的同日配套 commit）
  - 27B drafter `z-lab/Qwen3.8-27B-DFlash2`（git clone HEAD `50307d4c` = 上游 HEAD）（**08-19**）
  - 35B body `AEON-7/Qwen3.6-35B-A3B-heretic-NVFP4` → `a4837491`（**07-15**）
  - 35B drafter `AEON-7/AEON-DFlash-Qwen3.6-35B-A3B` → `7f5324ae`（**06-28**）
- 上游基底（`Qwen/Qwen3.8-27B` 08-14、`Qwen/Qwen3.6-35B-A3B` 04-24、`tvall43/Qwen3.6-35B-A3B-heretic`
  04-16、`incoai/Qwen3.8-27B-DFlash2` 09-17、`AEON-7/Ornith-1.0-35B…` 07-15）亦全部 ≤ 9/17。
- **淨結論**：兩 lane 現行 image／模型來源皆為**當下最新且正確**，**無需任何變更**。

### 版本標記（2026-09-29）

- 在 `main` 打 **annotated tag `v1.3.0`**（接續既有 `v1.2.0`），正式標記本線的穩定狀態。
- **既有 tag 全部保留、未改動**：`v1.0.0`（→ `496c9b1`，2026-09-10）、`v1.1.0`（→ `71ccf20`，2026-09-10）
  皆為 annotated；`v1.2.0`（→ `ffd02ea`，2026-09-13）為 lightweight。
  （註：`v1.0.0` 早已於 2026-09-10 用於「keystone 併入 main」，故本次接續為 `v1.3.0` 而非重用 `v1.0.0`。）
- 標記後同步：`main` 與 tag 推至 Forgejo `origin` 與 GitHub `sawaichi9527`，node0 再 `git pull`
  並 `git fetch --tags`。
- **`v1.3.1`（同日稍晚）**：在 `main` = `276348c` 打 annotated tag，並在 GitHub 建立本 repo 的
  **第一個 Release**：
  <https://github.com/sawaichi9527/ai-gb10-cluster-runtime-manager/releases/tag/v1.3.1>
  （以 API 建立，憑證取自本機 GCM 既有的 github 憑證，**未寫入任何檔案**。）
  動機：`v1.3.0`（`2474cf8`）早於本次 qwen38flash 對齊與 bench 協定，任何從 tag／Release
  進入的人都會看到舊 README；`v1.3.1` 才涵蓋 GMU 0.80／prefix caching ON／block-drop、
  determinism 預設 ON、bench 協定與冷探針。
- **`v1.3.2`（同日稍晚，docs-only）**：`168cb99` —— README「已部署服務」表把 qwen38flash 由
  `deployed（09-20 上線實測）` 改為 **`deployed（09-29 重新驗證）← 現役`**（GMU 0.80／prefix
  caching ON／determinism 預設 ON），並更新章節標題與簡介（GMU 0.835→0.80、spec config 補
  `disable_eagle_block_drop`／`index_share_for_mtp_iteration`、「5 個 patcher」→ 10 檔案 pin
  `2c86a1d0`、KV 34.01→29.15 GiB）、MTP A/B 標註為 09-20 量測；另修掉兩處**錯誤**描述
  （qwen38flash 非單機 placeholder；`runtimes.d/{qwen38flash,glm53flash}.conf` 已於 09-20 刪除）
  與 35b maxlen `131072`→`262144`。同樣建了 GitHub Release，並在 v1.3.1 的 Release 說明末尾
  補上指標。**無 runtime 變更**。
- **`v1.3.3`（2026-09-29，docs + 一處 CLI 修正）**：`9bb2006` —— ① 新增
  `docs/DSV41_FLASH_EXL3_2X_SPARK_EVAL_2026-09-29.md`：DeepSeek-V4.1-Flash **EXL3**（2× GB10）
  選型查核，含兩顆可下載 arm64 image 的 digest、TP=2 residency 硬限制、各線 benchmark 與
  NVIDIA 論壇口碑 —— **研究用，未新增 lane、未變更 runtime**。② 修正 `state/last-cluster-profile`
  從未被寫入的缺口（`e626298`）：`bin/gb10` 的 `use|start` 與 `restart` 於背景 boot 啟動後
  寫入該 profile ID，README 的 `state/` 說明同步改為「寫入／讀取」。③ README 首頁（`9bb2006`）
  把現役自 qwen38flash 改為 **deepseek**（KV 12.15 GiB、`gb10 smoke` = `HELLO-TP2-OK`、
  cold boot 約 7.5 分），並加註「已評估、未新增 lane」與 `gb10 restart` 無參數回退的說明。
  唯一程式碼變更即 `bin/gb10` 的標記寫入（15 行內），**無 profile/image/args 變更**。
  **GitHub Release 已建**（`id 399323160`，以 API 建立，憑證取自本機 GCM 既有的 github 憑證，
  **未寫入任何檔案**；先前一度以為取不到憑證，實為 pwsh pipe `git credential fill` 的編碼瑕疵 ——
  以 LF-only 檔 + `cmd /c` redirect 即可正常取得，與 v1.3.2 相同）。
- **`v1.3.4`（2026-09-30，docs-only）**：`a92d2bc` —— 兩個**上游再查核**紀錄：①
  `docs/DEEPSEEK_UPSTREAM_REVERIFY_2026-09-30.md`（`deepseek`／`deepseek-vision` 的 image／配方／
  官方權重皆無更新；首度補查官方權重 commit 比較）②
  `docs/QWEN_27B_35B_UPSTREAM_REVERIFY_2026-09-30.md`（`27b`／`35b` 共用 image 最新 dated tag
  仍 `2026-09-18-v0.29.0-omni`、四個 HF 來源自 09-19 起皆無更新）。README 首頁同步兩則 dated note。
  **無 runtime／profile／程式碼變更**。含本日前述 `v1.3.3` tag 與其 Release 的紀錄 commit（`0869c39`／`6fa388b`）。
  **GitHub Release 已建**（`id 399699345`，比照 v1.3.1／v1.3.2／v1.3.3；以 API + 本機 GCM 憑證，**未寫入任何檔案**）。
- **`v1.4.0`（2026-10-05，新 lane — minor bump）**：`6aff00d` —— 自 v1.3.4 起 24 個
  commit 全為 `mimo26flash`：① lane 上線（`b553426`..`2a0e433`：MXFP4 QAT + tonyd2wild
  image + DFlash2 n=7、三 patch、256K/8-way、GMU 0.90、TP2-only）② 驗證（tool-call 重複
  探測零重複；multimodal image/audio/video 全過）③ NVFP4 變體 A/B（`scripts/bench-ab.sh`：
  prefill NVFP4 +12~28%、容量 MXFP4 +41%、decode 差距多在噪聲內）④ DFlash cliff 探測
  **兩變體皆過** → **定案 MXFP4**，patch 01 upstream 狀態與延後調優 C/D/E 註記（docs §7/§11）
  ⑤ README/handoff 同步（現役切回 `deepseek`）。annotated tag 打於 `6aff00d`（本記錄
  commit 之前，比照 v1.3.x 慣例）。**GitHub Release 已建**（`id 403407422`，比照
  v1.3.1～v1.3.4；以 API + 本機 GCM 憑證，**未寫入任何檔案**）。
- **`v1.4.1`（2026-10-07，patch）**：`cc76cbd` —— 自 v1.4.0 起 **11 個 commit**，全是
  **同 image A/B 調優與其記錄**，**沒有新增部署服務 lane**（故判級為 patch；`-tune`
  profile 不算服務，見 ④）：① mainline `deepseek` E0–E5 → **E5 promote**
  （decode C1..C8 median Σ 594.2→670.7 tok/s **+12.9%**、acceptance 26.9→31.1%
  **+4.5pp**、暖前綴 prefill **7.6×**；E1/E4 判噪聲／回歸；production gate 2026-10-07
  全過）② `deepseek-vision` V0–V5 + V-win → **只 promote V3**
  （`--long-prefill-token-threshold 1024→0`，兩次 boot Σ +2.6%／+2.9%、acceptance 中性；
  `deepseek.conf` 全程未動）③ A/B harness（`ab-setcell.sh`、`ab-run-cell.sh`、
  `bench-ab-deepseek.sh`、`bench-prefix-hit.sh`）與兩條 eval-only lane
  （`deepseek-tune{,.base}.conf`、`deepseek-vision-tune{,.base}.conf`）
  ④ **`gb10 list` 把兩條 tune lane 移出服務清單**（改列「A/B evaluation only —
  NOT services」；`PROFILES_BY_NAME` 保留，`gb10 use <name>` 仍可呼叫）。
  annotated tag 打於 `cc76cbd`（本記錄 commit 之前，比照 v1.3.x／v1.4.0 慣例）。
  **GitHub Release 已建**（`id 405498459`，比照 v1.3.x／v1.4.0；以 API + 本機 GCM
  憑證，**未寫入任何檔案**）。
- **`v1.5.0`（2026-10-08，新 lane — minor bump）**：`3201363`（README「已部署服務」正式
  列入 `deepseek-nvfp4` 為**現役** + benchmark 區塊重寫 + 本檔第 4 行條目）。自 v1.4.1 起
  **13 個 commit**（`b458133`…`3201363`）—— ① lane Phase 1–2 建置（`1f8a1e8` profile +
  bin 白名單、`7cef7d5` 每節點 image digest pin、`3a9b7bf` 資產兩節點驗證）② **Phase 3
  上線**（`10fff38` seccomp `SECURITY_OPT`、`d2b090d` `--load-format safetensors`、
  `2cdec55` compose-verify SecurityOpt subset、`c0ef7fd` **DSpark draft MXFP4 根因 hotfix**
  —— 共享 NVFP4 quant dict 把原生 MXFP4 的 `mtp.*` draft 建成 ModelOptNvFp4，上游
  #49133 closed unmerged；全 gate PASS、成為現役）③ `f2eb2dd` `bench-c.sh` metrics scrape
  補 auth + C1–C8 記錄（47.1→**129.9 tok/s**、accept 41–50%）④ `d7bda45` **NVFP4 KV
  （`nvfp4_ds_mla`）A/B 負結果**（三重硬閘，回退 fp8）。使用者裁定主線 `deepseek` 先不
  恢復。**annotated tag 重建一次**：初版 message 誤植「12 commits」，經使用者授權在**尚無
  Release 指向時**刪兩端重建為 13，無痕。**GitHub Release 已建**（`id 406384910`，
  比照歷版；以 API + 本機 GCM 憑證，**未寫入任何檔案**）。
- **`v1.6.0`（2026-10-09，兩條生產 lane 配方換代 + 歸檔結構 — minor bump）**：`84f343c`
  —— 自 v1.5.0 起 **10 個 commit**（`5ef23d0`…`84f343c`）—— ① `deepseek-vision`
  **配方繼承**：eugr-b12x + Vision-EXP-ablit 三 boot 對決過關（B1/B2 decode 持平
  535.3/545.9 vs 538.1、prefill +9~14%、prefix-hit 50.9× **無需任何 hotfix**；唯一
  升版旋鈕 `CUDAGRAPH_CAPTURE 48→56`），原生 vision、`CMD_WRAPPER`/`SYNC_DIRS`/patches
  全撤（`8a3cfc3`、`9c350da`、`50372b3`）② 主線 `deepseek` **配方繼承**：eugr-b12x +
  Dspark-Ablit 對決 D0 **+3.4%**（Σ 693.3、8/8 正）/ P0 生產複閘 **+0.4%**（673.2）、
  prefill +16~18%、prefix-hit 38.5×/38.3× 逐字一致**無需 SWA-prefix hotfix**
  （`22e246e`、`2039b8a`、`2cf92a6`）③ `deepseek-nvfp4` spec-decode A/B lane + N-campaign
  記錄（eval-only、未 promote，`af8c808`）④ **退休配方歸檔結構整併**：`_backup/` → repo 根
  `_overdue_recipe/<profile>_<image+tag>_<yyyymmdd>/` 自帶式 bundle（byte-identical conf +
  重渲染 compose（api-key 脫敏）+ `patches/dspark-vision/` 副本 + `recipe_README.md`
  歷史 benchmark／還原步驟；image/模型不上傳，`84f343c`）。判級：**非「同 image 調優」**
  （v1.4.1 的 patch 判準）—— 兩條生產 lane 換 image 譜系與權重，但無新增服務 lane
  → **minor**。annotated tag 打於 `84f343c`（本記錄 commit 之前，比照歷版慣例）。
  **GitHub Release 已建**（`id 407909226`，比照歷版；以 API + 本機 GCM 憑證，
  **未寫入任何檔案**）。
- **`v1.7.0`（2026-10-14，新增 lane + 退休 2 lane + boot 修正 — minor bump）**：`32e79c4`
  —— 自 v1.6.0 起 **9 個 commit**（`6ead700`…`32e79c4`）—— ① **新增 service lane
  `comfyui-jdaln`**（`72716a8`）：jdaln opinionated ComfyUI（自建 image、ComfyUI
  0.38.0、2812 node types）落 Node1 `:8188`、`GROUP=image MODE=exclusive`、stack
  `~/docker-stacks/comfyui-dgx-spark/`；`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`
  完整記錄，**MiniMax H3 i2v 作為退休前驗證關卡**實測過（`prompt_id d91692b7`、
  `status=success`、204.5 s → 935,097 B mp4），HF token 移至 `config/hf_token`（600）。
  ② **退休 2 lane**（`c377edc`，使用者 2026-10-14 裁定）：`comfyui`（comfyui-aeon /
  Flux 2 Dev，stack ~71 GB + image 26.7 GB 已刪）與 `minimaxh3`（`:8000` vLLM-API，
  stack 135 GB + image 32 GB + 輸出目錄已刪），repo 側 conf 與所有引用一併重寫；從未
  promote 的 `minimax-h3-sglang` 同伴（56 GB + 2 image）一併移除，其
  `FAILURE_ANALYSIS.md` **逐字保留在本檔**（`f989cb0`）。③ **Node0 失效切換鏡像 +
  殘留清理**（`3a98fb6`）：以 CX7（`10.0.101.101↔10.0.101.102`）rsync 建立 jdaln 鏡像，
  並清掉 Node0 上兩個退休 runtime 的殘留 **~204 GB**；驗證 114,316 檔 / 16,298 目錄 /
  6 symlink 兩端完全一致、>2 GB 權重 sha256 一致、非 `eye` 條目 0、image diff-ID 鏈跨
  overlay2（Node0）／containerd（Node1）一致 —— **被動鏡像、刻意未在 Node0 開機**
  （會與同顆 GB10 上的 27b TP2 爭用）。④ **`fix(gb10-single-boot)` health timeout
  誤報 READY**（`537c64e`）：等待圈在 `sleep 10` 期間 TIMEOUT 到期時，`while` 條件直接
  結束圈、圈內逾時檢查變不可達，於是 `mark ready` 照樣執行卻從未探測 `HEALTH_URL`；
  2026-10-12 於 node1/comfyui-jdaln 實測 —— `TIMEOUT=14400` 於 21:52:21 到期、
  21:52:30 卻記 READY、`:8188` 從未監聽。⑤ **輸出目錄改到 `~/Downloads/output/`**
  （`32e79c4`）：掛載位於**上游 git 追蹤**的 compose，而 `gb10-single-boot` 明確傳 `-f`
  （`docker-compose.override.yml` 不會被載入），故改動做成**保留預設值**的參數
  `${COMFY_OUTPUT_DIR:-../ComfyData/output}`、值放 gitignored `.env`，兩節點
  compose+`.env` sha256 一致；兩份部署測試產物自兩節點 `ComfyData/output/` 清除。
  ⑥ 其餘 2 個 commit（`6ead700`、`241b8b9`）為 v1.6.0 的 tag／Release／session-close 記錄。
  判級：**新增 service lane**（v1.4.0／v1.5.0 慣例）＋ boot 腳本正確性修正 —— 非「同
  image 調優」（v1.4.1 的 patch 判準）→ **minor**。annotated tag 打於 `32e79c4`
  （本記錄 commit 之前，比照歷版慣例）。**GitHub Release 已建**（`id 412399294`，
  比照歷版；以 API + 本機 GCM 憑證，**未寫入任何檔案**，body 與 tag 訊息**逐字相同**
  3009 字元、LF）。
- **tag 現況**：`v1.0.0`→`496c9b1`、`v1.1.0`→`71ccf20`、`v1.2.0`→`ffd02ea`、
  `v1.3.0`→`2474cf8`、`v1.3.1`→`276348c`、`v1.3.2`→`168cb99`、`v1.3.3`→`9bb2006`、
  `v1.3.4`→`a92d2bc`、`v1.4.0`→`6aff00d`、`v1.4.1`→`cc76cbd`、`v1.5.0`→`3201363`、
  `v1.6.0`→`84f343c`、**`v1.7.0`→`32e79c4`**。

### 2026-10-08 — README 發布 + v1.5.0 版號：session close Validation evidence

- **範圍**：本收尾輪僅改 `README.md`（`3201363`）與 `handoff.md`（`3201363` 第 4 行、
  `5ef23d0` 版本記錄）＋ tag/Release 中繼資料 —— `git show --stat` 證實兩 commit 各只含
  這兩個檔，**docs-only ⇒ Runtime test = N/A**（無 profile/script/args 變更；runtime 行為
  證據仍為 Phase 3 項 1–7，前輪已驗，本輪未觸碰）。
- **結構與內容檢查**（本地 worktree；2026-10-08 11:41–11:42 +08:00，每項 <1s、exit 0）：
  1. `git status` → clean；`git diff --stat` → 空（兩 commit 已入庫）→ **Pass**
  2. README 陳舊字串掃描（`建置中|not yet booted|boot PENDING|另排時段|現役（2026-10-05|
     現役（10-05`）→ **0 命中 = Pass**
  3. 內容到位：`現役` 命中 L14 現況塊／L72 服務表列／L77 現役註記／L250 章節標題／
     L297 benchmark 標題；`129.9`×3、`Phase 3 完成`×3、`1984.6`×2（README）、
     `406384910`×1（handoff）→ **Pass**
  4. tag 檢查：`git for-each-ref refs/tags/v1.5.0` → `type=tag`（annotated）、target
     `3201363`；message 首行 `v1.5.0 (2026-10-08) - minor`、`13 commits since v1.4.1` →
     **Pass**（授權重建後計數正確）
  5. 四端一致：local／`origin/main`／`github/main` 皆 `5ef23d0`；node0 於 push 後同步驗證
     （ff-only 至 `5ef23d0`、`git fetch --tags --force` 顯示 `[標籤更新] v1.5.0`、
     tag→`3201363`、tree clean）→ **Pass**
  6. GitHub Release API `GET /releases/tags/v1.5.0` → `id=406384910`、`tag=v1.5.0`、
     `name=v1.5.0`、`draft=false`、`published_at=2026-10-08T03:35:08Z`、body 46 行 →
     **Pass**（憑證走本機 GCM `git credential fill`，LF-only 檔 + `cmd /c`，**未寫入任何檔案**）
- **統計：Pass 6 組 / Fail 0 / Skip 0**（Runtime = N/A，docs-only）。
- **Test environment**：本機 Windows + pwsh 7.4.6 + git 2.56.0.windows.1；node0
  `192.168.23.215`（Posh-SSH）；GitHub API。
- **Artifacts**：tag message（`git show v1.5.0`）、Release
  <https://github.com/sawaichi9527/ai-gb10-cluster-runtime-manager/releases/tag/v1.5.0>、
  commits `3201363`／`5ef23d0`。
- **尚未驗證／不在本輪範圍**：README 的瀏覽器實際渲染（僅文字檢查）；Release body 的
  GitHub UI 顯示效果；runtime 面 —— `deepseek-nvfp4` 維持前輪 READY 服務中（本輪未重啟，
  預期行為）。

### 2026-10-09 — `_overdue_recipe/` 歸檔結構 + 兩條配方繼承收尾 + v1.6.0 版號：session close Validation evidence

- **範圍**：本 session 產出 2 個 commit —— `84f343c`（70 檔：`_overdue_recipe/` 61、
  `cluster-profiles.d` 3（live conf header ×2 + `_backup/README.md` 刪除）、docs ×2、
  AGENTS／README／`bin/gb10`／handoff 各 1；`git show --name-only` 證實 **`scripts/` 與
  `runtimes.d/` 零改動**，live conf 僅 header 註釋、`bin/gb10` 僅 heredoc 註解 ——
  註釋不進 render 產物）＋ `6ead700`（handoff.md 版本記錄）⇒ **Runtime test = N/A**
  （loader／launcher 未觸碰；docs＋封存檔＋註釋-only）。
- **結構與內容檢查**：
  1. 渲染證據（node0，19:59，rc=0）：以 `load_profile`+`render_tp2_compose` 就地重渲染
     4 份封存 compose → `<REDACTED:from-cluster.env>` placeholder 每檔 ×1、原始 JWT ×0、
     暫存 conf 已清、tree clean
  2. 脫敏／LF 檢查（本地 20:07、node0 20:54 各一次）：封存 yml `eyJ`=0 ×4、
     placeholder=1 ×4；`_overdue_recipe/` 全 LF（無 CR 位元組）
  3. byte-identity（node0 20:13、20:54 重驗）：`deepseek-anemll.conf`
     `3147b4e9…78f0562`、`deepseek-vision-anemll.conf` `0df27c38…9eaafe` 與退役當日
     記錄一致；兩組 tune `.conf`==`.base`（`e0c1f265…`／`5e70ec4e…`）
  4. `bash -n`（node0 20:13、20:54）：`bin/gb10` + 2 live conf + 4 封存 conf 全 rc=0（7/7）
  5. loader smoke（node0 20:13、20:54）：`gb10 list` rc=0（7 服務 + `deepseek-nvfp4-tune`
     A/B only）；`_backup/` 與根 `patches/dspark-vision/` 已不存在，根 `patches/` 僅剩
     active 三目錄（eugr-spark-vllm-b12x／mimo26flash／qwen38flash）
  6. 機密掃描（node0 20:54，取 `cluster.env` 的 `VLLM_API_KEY` 對整棵 repo tree
     `grep -rqF`）：**無原始 key**（僅 placeholder 入庫）
  7. tag：annotated `v1.6.0`→`84f343c`（首行 `v1.6.0 (2026-10-09) - minor`）；
     `ls-remote --tags` origin／github 皆 object `8b0602e`；node0 `fetch --tags` 後
     `git tag --points-at 84f343c` = `v1.6.0`
  8. GitHub Release `GET /releases/tags/v1.6.0` → `id=407909226`、published
     （2026-10-09T12:48:39Z）、body 43 行（GCM 憑證、**未寫入任何檔案**）
  9. 四端一致（20:49–20:54）：local＝origin＝github＝node0 皆 `6ead700`、node0
     tree clean（0 dirty）
- **環境參考（非本次修改產出）**：使用者同窗自行啟動 `deepseek-nvfp4` 背景 boot
  （20:11:39 起、20:32:52 READY、冷啟約 21 分）—— 與 repo 變更無關；收尾批次複量
  `/health` rc=0（20:54）。
- **統計：Pass 9 組 / Fail 0 / Skip 0**（Runtime = N/A；首輪 node0 批次 B4–B7 因
  `source cluster-common.sh` 帶入 `set -e`、grep 零命中 exit 1 中斷，已以防護版重跑
  補齊）。
- **Test environment**：本機 Windows + pwsh 7.4.6 + git 2.56.0.windows.1；node0
  `192.168.23.215`（Posh-SSH，repo `main`）；GitHub API。
- **Artifacts**：commits `84f343c`／`6ead700`；tag message（`git show v1.6.0`）；Release
  <https://github.com/sawaichi9527/ai-gb10-cluster-runtime-manager/releases/tag/v1.6.0>；
  封存 bundle `_overdue_recipe/*/`（含 `recipe_README.md` 歷史 benchmark 與還原步驟）；
  前輪 A/B 證據 `docs/evidence/{deepseek,vision}-b12x-recipe-ab-2026-10-09/`。
- **尚未驗證／不在本輪範圍**：封存配方的還原路徑未端到端演練（步驟僅文件化，未執行
  rollback）；Release／歸檔 README 的 GitHub UI 顯示效果；封存 compose 為參考產物、
  不直接部署（`cluster-up` 每次啟動由 conf 重渲染，屬設計行為）。

### 2026-10-14 — `comfyui-jdaln` 上線 + 退休 2 lane + 輸出目錄改到 `~/Downloads/output/` + v1.7.0 版號：session close Validation evidence

- **範圍**：本 session（10-12～10-14）產出 v1.6.0 之後的全部 9 個 commit
  （`6ead700`…`32e79c4`），其中 `72716a8`／`c377edc` 動了 `runtimes.d/`、`537c64e`
  動了 `scripts/gb10-single-boot`。**本收尾輪**則只含 2 個 commit —— `a80ae2c`
  （版本記錄）與本記錄，`git show --stat` 證實兩者**各只含 `handoff.md`**
  （33 insertions／2 deletions）⇒ 收尾輪 **docs-only ⇒ Runtime test = N/A**。
  runtime 行為證據為本 session 前段已驗、本輪未再觸碰的：node1 `comfyui-jdaln`
  `:8188` → 200 且 `health=healthy`、掛載換新後容器內 `touch` 寫入成功、node0 鏡像
  三計數一致 + >2 GB 權重 sha256 一致、`runtimes.d` 只增 1 刪 2（`A comfyui-jdaln.conf`／
  `D comfyui.conf`／`D minimaxh3.conf`）。
- **結構與內容檢查**（pwsh 7.4.6 腳本逐項執行，2026-10-14 14:53 +08:00，27 項）：
  1. **worktree／文件完整性**：`git status` → clean（0 entry）、`git diff --stat` → 空；
     三份文件 code fence 全為偶數（`handoff.md` 4／`AGENTS.md` 2／
     `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` 18）、**CR 位元組皆 0**
     → Pass×3
  2. **tag**：`git for-each-ref refs/tags/v1.7.0` → `objecttype=tag`（**annotated**）；
     `git rev-parse 'v1.7.0^{commit}'` →
     `32e79c45f25ab64cdbe4377ab2fe9369237bcaa5`；message 首行
     `v1.7.0 (2026-10-14) - minor`、含 `9 commits since v1.6.0 (84f343c):` 與
     `-> minor bump` 判級句；`git rev-list --count v1.6.0..32e79c4` = **9**
     （與宣告相符）；message **CR=0** → Pass×7
  3. **四端一致**：local／`origin/main`／`github/main` 皆 `a80ae2c`；node0 經
     Posh-SSH 實測 `git rev-parse HEAD origin/main` 亦 `a80ae2c`、
     `git tag | wc -l` = **13**（由 12 增 1）、`status --porcelain | wc -l` = 0、
     `git pull --ff-only` rc=0、`git fetch --tags --force` 顯示 `[新標籤] v1.7.0`；
     `git ls-remote --tags` 兩個 remote 皆見 `v1.7.0` → Pass×3
  4. **GitHub Release**：憑證走本機 GCM `git credential fill`（LF-only 請求檔 +
     `cmd /c`，**憑證未寫入任何檔案**）。`GET /repos/…/releases` → v1.7.0 恰好
     **1 個**（無重複）；`id=412399294`、`name=v1.7.0`、`draft=false`、
     `prerelease=false`、`target_commitish=main`、`published_at=2026-10-14T06:25:13Z`；
     **Release body 與 tag 訊息逐字相同（皆 3009 字元、CR=0）**；歷前 8 個 Release
     （v1.3.1…v1.6.0）id 未變 → Pass×9
  5. **handoff 內容到位**：L15 指標已改指 `v1.7.0`（`32e79c4`）、
     版本標記 bullet L1176、Release id L1204、tag 現況清單 L1207 → Pass×4
  6. **repo gate**：`scripts/check-git-sync.sh --block` → **rc=0** → Pass
  - 註：初版驗證腳本 L15 的 regex 漏了粗體 `**` 而誤報 1 FAIL，修正 pattern 後重跑
    **27/27** —— 是檢查本身的 bug，文件無誤，故未改動 handoff 內容。
- **統計：Pass 27 / Fail 0 / Skip 0**（收尾輪 docs-only ⇒ Runtime = N/A）。
- **Test environment**：本機 Windows + pwsh 7.4.6 + git 2.56.0.windows.1；node0
  `192.168.23.215`（Posh-SSH）；GitHub REST API（`X-GitHub-Api-Version: 2022-11-28`）。
- **Artifacts**：tag message（`git show v1.7.0`，tag object `30d677a2`）、Release
  <https://github.com/sawaichi9527/ai-gb10-cluster-runtime-manager/releases/tag/v1.7.0>、
  commits `32e79c4`（tag 所在）／`a80ae2c`（版本記錄）／本記錄 commit。
- **尚未驗證／不在本輪範圍**：Release body 的 GitHub UI 顯示效果；真正的 failover
  演練（`gb10 stop` → `gb10-single use comfyui-jdaln node0`）**仍未測** —— node0 維持
  **被動鏡像刻意未開機**（會與同顆 GB10 上的 27b TP2 爭用），此限制已同時寫入
  `AGENTS.md` 與 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §13.4／§14.5；
  `~/Downloads/output/` 在鏡像範圍外，故兩節點的實際產出**不互相同步**（刻意設計，
  產物可重新產生）。

### 2026-10-14（續） — `gb10-single status`／`list` 無參數改列兩節點 + 修 node1 `null` 狀態：session close Validation evidence

- **範圍**：本輪 3 個 commit（`984ce74`、`d9fb74a`、`bf60c62`）。`git diff --stat
  dc67e40..bf60c62` 只含 **`README.md`（4 行）與 `bin/gb10-single`（43 行）**，
  `runtimes.d/`、`cluster-profiles.d/`、`scripts/` **零改動** ⇒ 只動 CLI dispatch
  與兩處 helper，**不需重啟任何 lane，runtime 面 N/A**。
- **起因**：使用者執行 `gb10-single status` 看到 `comfyui-jdaln … inactive`，以為
  node1 服務停了。實際上該指令不帶參數時預設查 **node0**（原 `node="${2:-node0}"`），
  而 node0 是**刻意不開機的被動鏡像** —— 輸出標題列 `===== node0 =====` 即為證據；
  node1 直查為 `comfyui | Up 2 hours (healthy)`、`:8188 → 200`。
- **改動 1（`984ce74`、`bf60c62`）**：`status` 與 `list` 無參數都改列**兩個節點**
  （node0 → 空行 → node1）；帶明確節點維持原行為 —— 其中 `list` 顯式單節點仍
  **不印 header**，只有無參數分支走 `show_status` 取得標題（兩張表堆在一起才讀得懂）；
  非法節點仍 `ERROR: unknown node` rc=1。改列兩節點**順帶暴露既有 bug**：node1 區段
  所有不在跑的 lane 顯示 `null` 而非 `inactive`。
- **根因（`null`，`d9fb74a`）** —— node0 實測四項證據：
  1. `docker inspect <missing>` **不是輸出空的**：stdout 實測 **3 bytes**
     （`raw docker inspect stdout bytes: 3`），內容為 `[]`，錯誤走 stderr
  2. `echo -n '[]' | jq -r '.[0].State.Status'` → **`null`**
  3. node0 分支 `docker inspect -f '{{.State.Status}}' || echo ""` → 空字串 →
     `state_of` 正確判 `inactive`；node1 分支
     `docker inspect … | jq -r '$jqf'` **無兜底** → `null`
  4. node1 對該容器實測 `error: no such object: aeon-vllm-27b`（確實不存在）

  而 `state_of` 原判準只擋空字串與 `<no value>`，`null` 非空 → 被當成有效狀態印出。
  **修法兩層**（任一單獨存在都太脆）：① `inspect_q` node1 分支改
  `jq -r '($jqf) // empty'`（同時覆蓋 compose-project label 與 `.[0]` 預設分支）
  ② `state_of` 連 `null` 也判 `inactive`，讓未來未加兜底的呼叫者仍安全。
- **結構與內容檢查**（node0 實測，全部 PASS）：
  1. `status` 無參數：2 個節點標題、`null` **0** 處、inactive **4**、running **2**、
     READY **2**（4 個 inactive = node0 的 35b + comfyui-jdaln、node1 的 27b + 35b，
     與兩節點實際容器吻合）
  2. `status node0`／`status node1` 各只出 1 個標題；`status bogus` → **rc=1**；
     `out of sync` 警告（僅 stderr）= **0**
  3. `list` 無參數：2 標題、`null` **0**、資料列 **6**、running 2、inactive 4；
     `list bogus` → **rc=1**
  4. `list node0`／`list node1` **header 數 = 0**（顯式單節點維持原無標題輸出）
  5. `bash -n` OK、CR **0**、mode `100755` 保留；`check-git-sync --block` **rc=0**
  6. 四端一致：local = origin = github = node0 = **`bf60c62`**（node0 ff-only、
     tree clean、部署測試檔已捨棄後歸位）
- **過程中兩次假結果（已修正，以修正後為準）**：
  1. `git pull … 2>&1 | tail -3` 之後取 `$?` 抓到的是 **`tail` 的返回碼**，誤報
     `pull rc=0`；實際 pull **失敗**（`請在合併前提交或貯存您的修改。正在終止`），
     node0 卡在 `dc67e40` 且帶著直接部署的測試檔。已先核對**三個 sha256 完全相同**
     （本地檔／node0 部署檔／`d9fb74a` git blob 皆 `c3ee8706…`）確認捨棄零損失，
     再 `git checkout --` 後 pull，**REAL pull rc=0**。
  2. 檢查 `out of sync` 警告用 `2>&1 >/dev/null | grep` 得 0 卻標 PASS —— 該警告實際
     走 **stdout**，被 `>/dev/null` 丟掉才 grep 不到。改為只撈 stderr 後，樹乾淨時
     確實 0。
  （另：`list` 與 `status` 顯式單節點輸出的 diff rc=1 **不是失敗** —— 差異正是刻意
  引入的節點標題。）
- **統計：Pass 20 項 / Fail 0 / Skip 0**（`status` 面 10 + `list` 面 10；CLI-only ⇒
  Runtime = N/A，lane 全程未重啟）。
- **Test environment**：本機 Windows + pwsh 7.4.6 + git 2.56.0.windows.1；node0
  `192.168.23.215`（Posh-SSH + `Set-SCPItem` 部署測試檔）；node1 `10.0.101.102`
  （僅用來驗證真實容器與 `:8188`）。
- **Artifacts**：commits `984ce74`（status 兩節點）、`d9fb74a`（null 修正）、
  `bf60c62`（list 兩節點）；根因證據取自 node0 的 `docker inspect` stdout bytes、
  `[] | jq` 輸出，與 node1 的 `no such object` 回應。
- **尚未驗證／不在本輪範圍**：`doctor`／`logs`／`wait` 等其他子命令的無參數行為
  （未改，維持原樣）；在 node1 端直接執行 `gb10-single` —— 本 CLI 設計為**在 node0
  執行、以 SSH 遠端查詢 node1**，node1 不 host repo checkout，故不適用；輸出格式若
  被外部工具解析需另行確認（repo 內**無任何**呼叫者解析，唯一內部呼叫 `poll:` 已
  帶明確節點）。

### 2026-10-14（續二） — Forgejo Releases 與 GitHub 不同步：診斷＋補齊 13/13＋「兩端都建」慣例入法：session close Validation evidence

- **起因**：使用者發現 Forgejo（`origin`，`http://192.168.23.167:3000`）的 Releases
  頁面停在 `v1.2.0`，GitHub 同一 repo 卻顯示到 `v1.7.0`，懷疑是兩種服務的機制差異。
- **結論：不是機制差異，是 workflow 斷層。** 兩邊規則完全相同 —— `git push --tags`
  只建立 **tag**，永遠不會建立 **Release**；Release 是各平台自己的資料庫物件，必須
  另外用 UI/API POST。GitHub 端每版都另外打了一次 `POST /repos/…/releases`，
  Forgejo 端從 `v1.3.1` 起就沒再打過。
  （使用者「Release 是平台層物件、不是 git 層」的直覺正確，但兩平台機制無差異；
  「停在 v1.2.0」是 Releases 分頁只列 Release 物件，**Tags 分頁一直看得到 `v1.7.0`**。）
- **四項證據**：
  1. **git 層完全同步**：`git ls-remote --tags` 兩端各 **13** 個 tag、SHA 逐位相同
     （`v1.0.0`…`v1.7.0`）；Forgejo `GET /tags` 亦回傳同樣 13 個
  2. **Release 物件原本完全不重疊**（補建前）：Forgejo **3** 個（`v1.0.0`／`v1.1.0`／
     `v1.2.0`，建立於 2026-09-10～09-13）vs GitHub **9** 個（`v1.3.1`…`v1.7.0`，首個
     2026-09-29）；`only_forgejo=[v1.0.0,v1.1.0,v1.2.0,v1.3.0]`、`only_github=[]`。
     **`v1.3.0` 兩邊都只有 tag、沒有 Release** —— 它掉在換手的縫裡
  3. **handoff 既有慣例只寫 GitHub**：L1088（v1.3.1「並在 GitHub 建立…」）、L1101
     （v1.3.2「同樣建了 GitHub Release」）、L1121／L1129／L1144／L1157／L1174／L1204 同
  4. **沒有自動化可補**：`.github/workflows`、`.gitea/workflows`、`.forgejo/` 皆不存在，
     repo 內也無 release 腳本
  - 既有 L1321「Release body 與 tag 訊息逐字相同（皆 3009 字元、CR=0）」**僅指 v1.7.0
    本身**；後半句「歷前 8 個 Release id 未變」只驗 id、未驗 body —— 故本輪發現的
    body 分歧**不是**推翻既有聲明。
- **修復動作**（全經 API；憑證取自本機 credential store，**未寫入任何檔案、未印出**）：
  1. **Forgejo 補建 10 個**（`v1.3.0`…`v1.7.0`）→ 10×`status=201`，id `13`…`19`、
     `21`…`23`（`20` 為既有 id）；body 來源＝本機 annotated tag 訊息
  2. **GitHub 補建 4 個**（`v1.0.0`…`v1.3.0`）→ 4×`status=201`，id `412515193`／
     `412515211`／`412515232`／`412515250`；來源＝Forgejo 現有 name+body 逐字鏡像。
     **`v1.2.0` 是 lightweight tag** —— `%(contents)` 只回 250 字元 commit 訊息，而
     Forgejo 該 Release body 有 2004 字元手寫內容，故不能取 tag 訊息
  3. **發現 7 個 body 分歧**：`v1.3.1`…`v1.5.0` 的 GitHub body 是**手寫豐富 Markdown**
     （3922／1839／1606／1188／1799／2075／2279 字元），本輪新建的 Forgejo 用的是
     tag 訊息（524／434／586／704／1644／1052／1946）。`git grep` 證實**豐富版只存在於
     GitHub**（repo 無 release/changelog 檔）。經裁定方案 A：**把 GitHub 豐富版 PATCH
     回 Forgejo**（就地更新、id 不變）→ 7×`status=200`、`exactMatch=True`
  4. **慣例入法**：AGENTS.md Conventions 新增「標記新版本時兩端都建 Release」規則
- **過程中三次判讀錯誤（皆已修正，以修正後為準）**：
  1. payload 的「剝掉尾端空行」迴圈吃掉最後的 `\n`，`v1.7.0` body 算成 **3008**；
     拿 GitHub 實測的 **3009** 當驗證點才抓到 → 拿掉迴圈後 3009 MATCH（LF-only、CR=0）
  2. 第一次 parity 報告顯示 7 個 `BODY-DIFF` 卻「`bodyLen` 兩邊相同」—— 腳本的
     `bodyLen` 取的是 **Forgejo** 的長度，「相同」是假象；改為逐字元比對才看到
     GitHub 實際是 3922 vs 524
  3. 首次 parity 的 `mismatched` 判定用 `-ceq` 比 body 正確，但**呈現欄位**取錯來源，
     導致先誤報「僅 7 個 body 不同、其餘全等」的半套結論
- **最終狀態（兩端逐字相同）**：GitHub **13**、Forgejo **13**、`mismatched=0` →
  **FULL 13/13 PARITY**；逐版 bodyLen：547／1136／2004／425／3922／1839／1606／1188／
  1799／2075／2279／2340／3009
- **結構與內容檢查**（node0 與本機 API 層，全部 PASS）：
  1. 兩端 tag 13/13、SHA 逐位相同
  2. 補建後 Forgejo release 數 3→13；GitHub 9→13
  3. 13 個版本逐一 `name` 與 `body` `-ceq` 比對 → 全等
  4. Forgejo PATCH 後 **id 未變**（`14`…`19`、`21`…`23`）
  5. 憑證處理：LF-only 請求檔 + `cmd /c`、用畢即刪、輸出從未含密碼/token
- **統計：Pass 53（13 tag 比對 + 10 Forgejo 建立 + 4 GitHub 建立 + 7 PATCH +
  13 版逐版比對 + 3 payload 驗證 + 3 憑證安全）/ Fail 0 / Skip 0** —— 純遠端
  Release 物件，**不觸碰任何 node、不動任何 lane、不改任何 git 內容**，故 runtime
  面 N/A、與前三個 commit 無依賴關係。
- **Test environment**：本機 Windows + pwsh 7.4.6 + git 2.56.0.windows.1；Forgejo
  `192.168.23.167:3000`（`GET /user` → `login=829522`、`admin=True`/`push=True`）；
  GitHub API（Bearer，來自本機 GCM，`user=sawaichi9527`）。
- **Artifacts**：Forgejo release id `13`…`19`／`21`…`23`；GitHub `412515193`／
  `412515211`／`412515232`／`412515250`；既有 `412399294`（v1.7.0）id 未變。
- **尚未驗證／不在本輪範圍**：兩端 Releases **頁面的瀏覽器實際渲染**（僅 API 層驗證）；
  Release **assets**（兩端皆 0，從未有附件）；Forgejo 的 draft／prerelease UI 分頁；
  **下一個版本是否真的兩端都建**（規則已入法，但尚未實作過一次）。

### qwen38flash 對齊上游 + 冷啟驗證（2026-09-29）

觸發：上游 `MiaAI-Lab/Qwen3.8-Flash-Next-Dual-DGX-Sparks` 的 `main` 已前進到 **`2c86a1d0`**
（相對原 pin `d2f54b7…` **ahead 11**）。

- **image 未變**：`vllm/vllm-openai:qwen38-flash-next` digest 仍為 `sha256:fc120ece…be05bf8`
  ＝本 profile `IMG_SHA256`；Docker Hub `last_updated` 仍 2026-08-26（未重推）。
- **變更範圍**：只動 `cluster-profiles.d/qwen38flash.conf` 與 `patches/qwen38flash/`（4 個檔案），
  共用 loader 與其他 profile **零改動**；qwen38flash 為 cluster-only，node1 單機 lane 不受影響。
  - GMU `0.835` → **`0.80`**（上游 2026-09-26：0.835 使節點僅剩 0.3–0.9 GiB MemAvailable，GB10 會硬重置）
  - prefix caching **OFF → ON**（對齊上游；須搭配下述 block-drop backport）
  - `SPEC_CONFIG` += `disable_eagle_block_drop`、`index_share_for_mtp_iteration`
  - `EXTRA_ARGS` += `--enable-prompt-tokens-details`（每請求 cached-token 統計）
  - vendor `patch_block_drop.py`（vllm#53388 backport）、`patch_determinism.py`（**opt-in，預設關**）
  - `CMD_WRAPPER` 新增 block-drop（fail-closed）與 determinism（未設環境變數時不套用）步驟；
    pin 由 `d2f54b7…` 改為 **`2c86a1d0…`（10 檔）**
- **冷啟驗證**（`gb10 use qwen38flash`；13:54:32 起、14:08:21 READY，約 14 分；**KV 29.88 GiB**）：
  - boot log：image digest gate **PASS**（兩節點）、`SYNC_DIRS` 同步至兩節點
  - 容器內：block-drop 的 **6 個目標檔全部 `patched`**；mark 數 `speculative.py`=2、
    `kv_cache_utils.py`=1、`scheduler.py`=5；rank1 同為 2（與 rank0 一致）
  - scheduler 記錄 `EAGLE trailing prefix-cache block dropping is disabled` ×1（僅 rank0 跑 scheduler，
    rank1 = 0 屬正常）→ **backport 確實在運作**
  - `cluster-compose-verify qwen38flash` → **兩 rank PASS**
  - `gb10 smoke` → HTTP 200（`HELLO-TP2-OK`），usage 含 `prompt_tokens_details`（證明新參數生效）
  - 引擎實測 argv：`--gpu-memory-utilization 0.80`、`--enable-prefix-caching`、spec config 兩新鍵
  - **prefix cache 實測**（8,452-token 同一 prompt ×3，`max_tokens=1`）：
    **5.53 s → 0.31 s → 0.23 s**，`cached_tokens` **0 → 8320 → 8320**；只重算 **132** tokens
    （不是一整個 1,664-token block）→ `disable_eagle_block_drop` 亦證實有效；`/metrics`
    `prefix_cache_hits_total`=16640 > 0
  - **`bench-c`（`BENCH_IGNORE_EOS=1`, max_tokens=400）vs 2026-09-20 基準**：C1 連測
    35.6/40.2/45.4/40.1（中位 ≈40.1 vs 41.7 → 變異範圍內；acceptance 在 32.8–50.5% 間擺動）、
    C4 107.2（vs 105.0）、C8 連測 169.0/165.0/162.6（中位 ≈165 vs 161.1）→ **無回歸**
- **determinism knobs（能力已備、預設關）**：2026-09-29 起改由 profile 的 opt-in 開關控制
  （`Q38_DET_TOPK=1` / `Q38_MOE_DET_FINALIZE=1`，見下節）；本次一般 boot 容器內已驗證 `_SORTED_TOPK`=0。
- 驗證後 live lane 留在 qwen38flash；切回 mainline 用 `gb10 use deepseek`。

### benchmark 協定 + 可重現性（2026-09-29）

- `scripts/bench-c.sh` 新增 opt-in 取樣旋鈕（`9e60eff`）：`BENCH_DETERMINISTIC=1` →
  `temperature=0, seed=0`；`BENCH_TEMPERATURE=` / `BENCH_SEED=` 可單獨覆寫。**未設＝payload
  逐 byte 不變**，只在 qwen38flash 採用（其他模型 benchmark 暫不導入）。
- `scripts/bench-ctx.sh` / `bench-mm.sh` 新增 opt-in 冷探針（`d8f530e`）：`BENCH_COLD=1` →
  每次呼叫（ctx）／每個 stream（mm）前綴唯一 nonce。**這是必要的**：prefix caching 現為 ON，
  兩者 prompt 皆固定（且 ctx 的長探針天然是短探針的前綴），不除霧會直接從快取回答而虛胖。
  預設關＝其他模型 probe 逐 byte 不變。
- `cluster-profiles.d/qwen38flash.conf`：determinism knobs 自 `5dcf1c4` 起改為**預設 ON**，
  `Q38_DET_OFF=1` 可單次關閉（注入 `VLLM_QSA_DET_TOPK=1` / `VLLM_MOE_DET_FINALIZE=1`，由
  CMD_WRAPPER 套用 `patch_determinism.py`）。**故意不設** `VLLM_FLASHINFER_AUTOTUNE_CACHE_DIR`
  （upstream 指向另一個 `_unfused` 目錄），讓 unfused 調校落在 lane 常規的
  `flashinfer_autotune_cache`，仍由每 boot 的 rank-keyed reset 覆蓋。
- **為什麼**（vllm-project/vllm#53436，DeepSeek-V4-Flash / Blackwell SM120 / spec decode）：
  `temperature=0` + 固定 seed 下**輸出文字一致、但吞吐仍抖**；根因是 target forward 非逐 bit
  可重現 → accept/reject near-tie 翻轉 → acceptance 變化（與吞吐 r=0.98）。官方
  `VLLM_BATCH_INVARIANT` 在 Blackwell + MXFP4 MoE 直接 `NotImplementedError`（無官方路可走）。
  報告亦指出 **3 次重複常掩蓋抖動，需 ≥10 次**。
- **完整實測**（`BENCH_IGNORE_EOS=1`, `max_tokens=400`, `temp=0/seed=0`，每 C **10 次**）：

  | C | 中位數 tok/s OFF → ON | tok/s CV OFF → ON | acc CV OFF → ON |
  |---|---|---|---|
  | 1 | 46.9 → 45.5 | 9.2% → 5.2% | 19.4% → **0.0%** |
  | 2 | 73.8 → 78.6 | 12.2% → **1.1%** | 16.6% → 4.9% |
  | 3 | 101.7 → 102.7 | 6.6% → 6.4% | 5.4% → 7.1% |
  | 4 | 117.9 → 145.9 | 9.8% → 8.4% | 8.4% → 10.7% |
  | 5 | 140.2 → 119.5 | 9.8% → 10.9% | 14.3% → 11.3% |
  | 6 | 165.4 → 158.6 | 9.4% → 5.4% | 7.5% → 1.7% |
  | 7 | 167.1 → 177.2 | 7.3% → 7.6% | 8.9% → 9.9% |
  | 8 | 180.8 → 196.8 | 8.7% → **2.2%** | 11.1% → 3.3% |

  C1 acceptance 十次恆為 46.9%；C2/C6/C8 明顯收斂、C3/C5/C7 改善有限，中位數互有高低
  → **無系統性吞吐代價**。C4/C5 在兩種設定下皆呈雙峰，中位數代表性有限。
- **prefill 重測**（`bench-ctx.sh` + `BENCH_COLD=1`, max_tokens=1）：32K **2784.6**、131K
  **2853.6**、200K **2698.9**、245K **2592.5** tok/s（prompt_tokens 32084 / 131084 / 200084 /
  245084）。冷探針自我檢查：32K 連兩次 **3100.5 / 3099.8** tok/s（差 0.02%）。
- **圖片重測**（`bench-mm.sh` + `BENCH_COLD=1`, max_tokens=200）：1img C=1 **47.7**、4img C=1
  **33.1**、1img C=4 **126.3**、1img C=8 **125.2** tok/s，`any_errors=0`；每張圖約 693 prompt
  tokens（09-20 為 597，圖檔／解析度已變，**不可直接對比**）。
- 完整表格見 `README.md` 的 qwen38flash benchmark 段（**比較須同取樣模式**）。
- 現役仍為 qwen38flash（**新預設**：determinism ON；KV 29.15 GiB）。

### 2026-10-15 — `comfyui-jdaln` asset profiles 1 → 9（工具／字幕／語音／影片放大）+ SAM3 靜音 + 鏡像落後：session close Validation evidence

**背景**：node1 的 `comfyui-jdaln` 上線時 `.env` 只啟用單一 `z-image-turbo-core`，其餘 90 個上游
asset profile 全未下載。在磁碟（1.8T 可用）與記憶體（115G available）都充裕的前提下，把六個工具類、
字幕、語音設計與 z-image 控制延伸一次補齊。

**決策記錄**：

- 一次加入 **9 個 profile**（原 1 個）：`z-image-turbo-core`（原）、`z-image-turbo-union-control`、
  `frame-interpolation-film`、`lucida-background-removal`、`lotus-depth-support`、
  `ltx-2.5-latent-upscale`、`whisper-subtitles`、`seedvr2-video-upscale`、`qwen3-tts-voice-design`。
- **`HF_TOKEN` 接入 `.env` 第 5 行**，經 compose 既有的 `env_file: - .env`（第 64 行）進容器。
  **compose 一行未動** —— lane 維持只有原本兩條本地分歧（`${COMFY_OUTPUT_DIR:-…}` 與 allowlist
  預設），未產生 AGENTS.md 所說的第 3 條。
- **`.env` 第 11 行 `COMFY_NODE_BLACKLIST=ComfyUI-SAM3-DGX-Spark` 啟用**，靜音上游已知的
  `No module named 'comfy_env'` 每次 boot `[ERROR]`；代價是 node 類型 **2812 → 2811**。
- 用戶決定**保留原 HF token 不輪替**（`read` 權限、本機 transcript，曝險限於可讀取的 repo）。

**Validation evidence**：

- 乾跑先行：`scripts/smoke/plan_downloads.py`（host-side、read-only）確認 9 個 profile 皆取得大小、
  **無任何 401/403**（LTX-2.5 除外，見下）；並確認 `bootstrap_comfy_assets.sh`
  `download_if_missing()` 第 26-28 行會跳過已存在檔案 → z-image 的 20.69 GB 不會重下
  （planner 在主機上算出該數字是路徑假象：存在檢查用 manifest 的原始
  `/workspace/ComfyUI/models/…`，該路徑只在容器內成立）。
- 下載分兩批，皆以 `gb10-single restart node1 comfyui-jdaln`（node0 執行、走 CX7、
  `up -d --force-recreate` 重讀 `env_file`）：第一批 8 個 profile（17.71 GB）於
  **23:57:30 READY**；第二批 LTX-2.5（2.47 GB）於 **00:25:17 READY**。
- **資產齊全**：13 個權重檔 + 4 個範例輸入全數存在，`missing count: 0`。實測位元組：
  controlnet 3101572408、film 68882302、lucida 884878856、lotus 1735197352、
  vae-ft-mse 334641190、ltx-2.5 VAE 1472223346、ltx-2.5 spatial upscaler 995778752、
  whisper 3087130976、seedvr2 3458259704、seedvr2 VAE 501324814、
  Qwen3-TTS snapshot 4.3 GB（含 `.asset-profile-complete` 標記）。
- **既有權重未被觸碰**：逐一比對位元組與 106G baseline 完全一致（minimax_h3_fl2va
  20970379616、hunyuan_video_720 13185035336、qwen3vl_32b 15687142551、umt5-xxl 11361845464、
  minimax_h3_video_vae 5207808496、z_image_turbo 12309866400、qwen_3_4b 8044982048、ae 335304388）。
- ComfyData **106G → 124G**；`:8188` HTTP 200；`object_info` 註冊 **2811** 個 node 類型
  （黑名單前 2812，正好少 1）；`comfy_env` ERROR 命中數 **0**。
- compose `dirty tracked files: 0`；`.env` 無 CRLF，md5 `bf9680cd…` → `fe42c04f…` → `ebaceadc…`；
  備份 `.env.bak-20261014-231133` / `.env.bak-20261015-001832` 保留。

**LTX-2.5 閘控**（本次最重要的判斷修正）：

- 第一輪判斷錯誤：以為 `ltx-2.5-latent-upscale` 不依賴 Gemma 文字編碼器故不受閘控。
  乾跑顯示兩個檔案皆 **HTTP 401** —— **`Lightricks/LTX-2.5` repo 本身是 `gated: auto`**。
- 帶 token 重跑變成 **HTTP 403**：token 有效（帳號 `Sawaichi`、`read`）但該帳號**未接受授權**。
  **403 ≠ token 錯誤**，此點已寫入 AGENTS.md。
- 用戶於瀏覽器以該帳號點一次 "Agree and access repository" 後，乾跑 rc=0 無 PROBLEM，
  重啟即自動補齊（兩個檔案留在 `.env` 補齊了失敗只會 WARNING 不會中止，故可自癒）。
- 對照：`Lightricks/LTX-2`（LTX 2.0/2.3 lanes）是 `gated: false`，不需要任何動作。

**⚠️ 自我記錄的三個錯誤**：

1. **HF token 洩漏**：驗證容器環境時寫了 `echo "${HF_TOKEN:+YES}${HF_TOKEN:-NO}"` ——
   `${VAR:-word}` 在變數**有值時會展開成那個值**，於是 token 值被印出並進入對話紀錄
   （亦即模型供應商側 log）。之前幾次跑這段時變數未設、印出 `NO`，看起來完全正確，故未察覺。
   正確寫法：`if [ -n "${HF_TOKEN:-}" ]; then echo YES; else echo NO; fi`。用戶評估後決定保留原 token。
2. **誤稱 AGENTS.md 路徑寫錯**：兩次向用戶表示 AGENTS.md 的 HF token 路徑為
   `~/docker-stacks/comfyui-dgx-spark/config/hf_token`（該位置不存在）。實際檔案第 180 行本來就是
   正確的 `~/docker-stacks/config/hf_token`；`git log -S 'comfyui-dgx-spark/config/hf_token'`
   證明該錯誤字串**從未存在於 AGENTS.md 歷史**。依據的是 session 開頭的過期快照而非磁碟實檔，
   幸好動手前先 grep 驗證，否則會把一條正確規則「修正」成錯的。
3. **安全檢查誤擋刪除**：`grep -c` 在計數為 0 時回傳 exit code 1，導致 `|| echo '?'` 也觸發、
   變數變成 `"0\n?"`，比對失敗而拒絕刪除。修正為先 `head -1` 再 `tr -dc '0-9'` 後通過。

**清理**：刪除 node1 上與本次無關的殘檔 `models/diffusion_models/LongCat/LongCat-Avatar_bf16.safetensors.part`
（911 MB、mtime 2026-10-14 00:12:47、age 86828s、0 個開啟 fd）與其空目錄。manifest 中從未出現
LongCat，判斷為更早某次 boot 的中斷下載。`.part` 檔數歸零。

**✅ node0 failover mirror 已補齊（2026-10-15 09:23，經 CX7 rsync）**（AGENTS.md 該 bullet 已同步改寫）

- 鏡射前快照：node0 **19** 個 safetensors / node1 **31** 個（**缺 12 檔**；兩端 stack
  `du -sh` **124G vs 142G**），node0 `.env` md5 `bf9680cd…`（變更前版本）、node1 `ebaceadc…`。
- 執行：在 **node0** 以既有 CX7 rsync（`rsync -aHAX --no-o --no-g --delete --stats`，
  `-e 'ssh -i ~/.ssh/id_gb10_cluster …' eye@10.0.101.102:…`）背景啟動 + 輪詢
  （log `~/docker-stacks/logs/comfyui-jdaln/mirror-sync-20261015.log`）。
- 結果：**rc=0、39 秒（09:23:10 → 09:23:49）、511 MB/s、received 20.2 GB**；
  create 94（reg 72 / dir 22）、delete 2（reg 1 / dir 1）、transferred 1,153 檔
  （literal 20,187,022,178 B / 22.7 s）。
- 鏡射後驗證（兩端同一組指令）：
  - 檔案／目錄／symlink = **114,388 / 16,318 / 6**，**兩端完全一致**。
  - safetensors **31 / 31**；`du -sh` stack **142G / 142G**。
  - node0 `.env` md5 = **`ebaceadc8c94eba01e3e55702777bc09`** = node1（**rsync 已自動帶過來，
    不需手動複製** —— AGENTS.md 原先「copy the .env across」的前提在此不成立）。
  - sha256 抽查：既有 >2 GB 權重 `hunyuan_video_720_fp8_e4m3fn` = `07ae20b5…d62426`
    與 2026-10-14 記錄相同（本次未動）；新傳檔 `Z-Image-Turbo-Fun-Controlnet-Union`
    = `86c085c0d7853f12ce5183499934b54d08371c60f549c5a6b20615cd23989388`，兩端一致。
  - node0 非 `eye` 擁有條目 = **0**（`--no-o --no-g` 生效；node1 為 1，即已知 uid 0 的
    `ComfyUI/user`）。
  - node0 仍**無 comfyui 容器**（被動鏡像）；`aeon-vllm-27b Up 2 days` + `c0918 Created`
    未受影響；磁碟 49% → **50%**。
- **仍未 boot 測試**：Node0 未實際啟動 ComfyUI（與 TP2 共用同一顆 GB10 GPU），failover
  仍須手動 `gb10 stop` → `gb10-single use comfyui-jdaln node0`。
- **工具教訓**：Windows 端以 Posh-SSH（pwsh7）連 node0；腳本**必須先 base64 落地成遠端
  檔案再 `bash <file>`**，不可用 `echo … | base64 -d | bash` —— 腳本內第一個 `ssh` 會
  吃掉剩下的 stdin，實測會**靜默截斷**後續所有輸出（第一次執行只印到 CX7 檢查就結束）。

**已知無害殘留**：boot log 仍有一條
`[WARNING] Skipping import of cpp extensions ... torch >= 2.11.0 (found 2.10.0+cu130)` ——
來自另一個 custom node，torch 2.10 是燒在 image 裡的，該 node 自行降級運作。屬 WARNING 非 ERROR，
修正需重燒 image，收益不划算，決定放著。

**文件變更本身的 Validation evidence**（AGENTS.md + handoff.md，2026-10-15 01:27:25）

本次僅修改 Markdown 文件，**Runtime test = N/A**（依 session-close skill 第 5 步，不為形式啟動
不相關的 DUT／容器）。下列為文件結構與內容檢查，證明「文件修改正確」，不推論 node1 lane 的
Runtime 行為 —— 那部分的證據見上方資產驗證段。

- 命令：`scripts/check-git-sync.sh --block`（repo 既有檢查，經 git bash `C:\Program Files\Git\bin\bash.exe`
  執行；`bash` 不在 PATH 上）→ **exit code 0**。輸出 `WARN: repo is out of sync with origin/main`，
  內容為 `working tree has uncommitted changes to tracked files` —— 即本次待 commit 的兩份文件；
  `HEAD 8ced936 (0 ahead, 0 behind)`、`origin/main 8ced936` 同步，**不需 pull**。
- Markdown fence 平衡：`AGENTS.md` fences=2、`handoff.md` fences=4，皆為偶數 → **BALANCED**
  （對應 AGENTS.md「文件結尾必須是關閉 fence」規則）。
- 換行／縮排：`AGENTS.md` CRLF=0 TAB=0、`handoff.md` CRLF=0 TAB=0 → **LF-only OK**（repo 規則）。
- 內容檢查（`git diff -U0` 新增行）：無 HTML entity 逸出（`&lt;`／`&gt;`／`&amp;`）、無行尾空白、
  **diff 中無 `hf_` token 字串、無密碼／secret 字樣**（對應 skill 的安全要求）。
- 測試環境：Windows 10 NT 10.0.19044.0、pwsh 7.4.6、git bash（Git for Windows）。基線 commit `8ced936`。
- **尚未驗證**：AGENTS.md 新增的 5 條 bullet 與 handoff 新增段的**語意正確性**僅經人工撰寫，
  未經任何 Markdown linter（repo 無 linter 設定、無 CI、無 `tests/` 目錄 —— 先前誤用的
  `tests\validate.ps1` 屬於另一個 repo，已確認不存在）。node0 failover mirror 落後一事已於
  **同輪補齊**（見上一節「✅ node0 failover mirror 已補齊」）。

### 2026-10-15（續三）— 本輪收尾：鏡射補齊紀錄入庫 + 文件驗證（第二次）

**做了什麼**：① 先把 node0 failover mirror 補齊（見上，經 CX7 rsync rc=0 / 39 s / 511 MB/s）；
② 把 AGENTS.md 的 `⚠️ mirror is BEHIND` 與 handoff 的 `⚠️ 未處理` 兩處**改寫為完成紀錄**，
  並把 AGENTS.md 的 Node0 鏡射數字（124 GB / 114,316 / 16,298 → **142 GB / 114,388 / 16,318**）
  與磁碟（49% → **50%**）更新；③ 兩份文件一次 commit。

**Validation evidence（本輪文件變更，2026-10-15）**

- `scripts/check-git-sync.sh --block`（經 git bash）→ **exit 0**；輸出
  `WARN: working tree has uncommitted changes to tracked files`（= 本次待 commit 的兩份文件），
  `HEAD 8ced936 (0 ahead, 0 behind)` / `origin/main 8ced936`。
- Markdown fence 平衡：`AGENTS.md` fences=**2**、`handoff.md` fences=**4**，皆偶數 → BALANCED。
- 換行／縮排：`AGENTS.md` CRLF=**0** TAB=**0**、`handoff.md` CRLF=**0** TAB=**0** → LF-only OK。
- 內容：`git diff -U0` 新增行掃 `hf_|token|secret|password` 僅命中**散文用詞**
  （`HF_TOKEN` 變數名、`hf_snapshot` 類型名、403≠token 錯誤的說明），**無任何實際憑證值**；
  真 token 只在 gitignored 的 `~/docker-stacks/config/hf_token` 與節點 `.env`。
- **Runtime test = N/A**：本輪**未變更任何 runtime 設定** —— node1 lane 未重啟、node0 未 boot
  ComfyUI、TP2 容器（`aeon-vllm-27b Up 2 days`）未觸碰；鏡射是 node0 上的檔案同步。
- **仍未驗證**：node0 failover 的**實際 boot** 路徑（`gb10 stop` → `gb10-single use comfyui-jdaln
  node0`）依然沒跑過 —— 被動鏡像已 byte 對齊，但「切得過去」仍未被實測。
- **另有發現（未改動文件）**：handoff「目前狀態」段宣稱 node0 live lane 為 `deepseek`／
  `deepseek-nvfp4`，但本輪 09:22 快照顯示 node0 實際跑的是 **`aeon-vllm-27b`（Up 2 days）**；
  此落差本輪**不處理**（非本次範圍）；使用者已裁定（2026-10-15）：現行 `gb10-single` 模式的
  `comfyui-jdaln` 是**刻意進行中**的部署／調試狀態，TP2 `deepseek`／`deepseek-nvfp4` 為
  **後續目標態** → 「目前狀態」該段**暫不校正**。

### 2026-10-15（續四）— 外部 agent 遠端使用指南 + 三個已實測 payload（生圖／生影片）

**起因**：使用者以 hermes-agent（本地 strix-halo + LM Studio 為 text provider）／presenton
（image provider = Node1 `:8188`）呼叫 `comfyui-jdaln`，agent 回報
「`CheckpointLoaderSimple` 是空的、要求把 Z-Image-Turbo 主模型裝進 `models/checkpoints/`」。

**根因（實證，非部署故障）**：Z-Image Turbo 是**三段式**資產（UNET + text encoder + VAE），
不是 all-in-one checkpoint。node1 上 `ComfyData/models/checkpoints/` **目錄不存在** →
`CheckpointLoaderSimple.ckpt_name` 回傳 `[]`（**觀察正確、結論錯誤**）；正確的 loader 清單
齊全：`UNETLoader` 有 `z_image_turbo_bf16.safetensors`、`CLIPLoader` 有 `qwen_3_4b`
（`type=lumina2`）、`VAELoader` 有 `ae.safetensors`。機器上的官方範本
（`custom_nodes/ComfyUI-Simple-Prompt-Batcher/examples/z-image_simple_prompt_batcher.json`）
自己的 MarkdownNote 就寫明是 `diffusion_models/` + `text_encoders/` + `vae/`，**沒有**
`checkpoints/`。2026-10-14 的 smoke test 用的是 `UNETLoader` 系接線，故「當時成功」與
「現在 checkpoints 空」**不矛盾**。⚠️ **不可**把 UNET 檔複製進 `checkpoints/`：
`CheckpointLoaderSimple` 需要檔案內同時含 CLIP+VAE，UNET-only 的 safetensors 會載入失敗。

**本輪實測（node1 `spark-8095`，ComfyUI 0.38.0，`http://192.168.23.216:8188`）**

| 任務 | 結果 | 耗時 | 產出 | sha256 |
|---|---|---|---|---|
| z-image（文生圖）| `success / completed` | **~16 s** | `z-image_check_00001_.png` 709,638 B | `70150063…b8e5` |
| MiniMax H3 **i2v**（圖生影片）| `success / completed` | **834 s** | `MiniMax_H3_i2v_guide_00001_.mp4` 2,248,032 B | `5025954c…7a12` |
| MiniMax H3 **t2v**（文生影片）| `success / completed` | **755 s** | `MiniMax_H3_t2v_guide_00001_.mp4` 4,627,422 B | `af32cc38…5d4a` |

三個檔案以 `GET /view?type=output&filename=…`（LAN，免認證）抓到操作機 Windows `Downloads\`，
**sha256 與節點端逐一相符**；兩支 mp4 皆為 `ftyp isom`、24 fps、124 幀（≈5.2 s）含音訊軌。

**MiniMax H3 接線重點（取自原生 blueprint `ComfyUI/blueprints/Image to Video (MiniMax H3).json`
的 subgraph 展開）**：`UNETLoader`（`minimax_h3_fl2va_pruned_int8_convrot.safetensors`）+
`CLIPLoader`（`qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`，`type=minimax`）+
video/audio 兩個 `VAELoader`；`MiniMaxH3ImageToVideo` 同時輸出 `CONDITIONING` 與 `LATENT`
（**不需要** `MiniMaxH3SigmaShift`／`MiniMaxH3AddGuide`／`EmptyMiniMaxH3LatentAV`）；
`BasicScheduler(simple, 20, 1.0)` + `KSamplerSelect(res_multistep)` + `RandomNoise` +
`BasicGuider` + `SamplerCustomAdvanced` → `VAEDecode`/`VAEDecodeAudio` → `CreateVideo(fps 24)`
→ `SaveVideo(format="mp4")`。`length` 必須落在 **17k+5 格**（124 ≈ 5.2 s；訓練範圍約 124–362）。
**文生影片＝同一張圖省略 `first_frame`**（實測通過）。預設值為**無 LoRA、20 steps**（blueprint 的
`PrimitiveBoolean=false`）；要 8 步可掛 `loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors`。
**一支約 13 分鐘**（暖機後仍相同），客戶端 timeout 必須放大。已知限制：
`MiniMaxH3ReferenceToVideo` 缺 `minimax_h3_ref2va` 權重**不可用**；51 個 MiniMax 節點中 12 個是
雲端 API 節點。

**交付**：`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`（端點／黃金規則／API 合約／
兩份可直接照抄的 payload／輸出輸入位置／bash 流程／症狀對照表；repo 版另加維護規則
「換 image 或 asset profile 後須重驗 §2/§4/§5」）；`AGENTS.md` 的 comfyui-jdaln bullet 加指標。

**清理**：node1 `~/Downloads/output/` 的三個測試產出與 node1 `/tmp/{h3i2v,h3t2v,zprompt}.json`
已刪除（該目錄現只剩 `exp_data/`、`qwen3-tts_voices/` 兩個 custom-node 空目錄；
`~/Downloads/output/` 在鏡像範圍之外，node0 無需同步）。

### 2026-10-15（續五）— Qwen-Image 2.1 上線（簡報圖文主力）+ 解析度對齊發現 + 鏡像第二次補齊

**起因**：使用者要把「面向高階主管的簡報圖文」從 ChatGPT Plus 搬回地端，要求品質可比或更優。
選定 **Qwen-Image 2.1**（中英文字排版最強、同一份權重兼生成與編輯、原生 2K、RGBA alpha）。

**profile 擴充（node1）**：`qwen-image-2.1-t2i`、`qwen-image-2.1-edit`、`qwen-image-2.1-remove-background`
→ `COMFY_ASSET_PROFILES` 由 9 增為 **12**（`.env` md5 `a617684f…` → `53328eeb…`，逐次備份）。
下載 **33.2 GB**（UNET 7.26 GB + 文字編碼器 6.31 GB + VAE 0.68 GB + 兩個 9B prompt-enhancer 各 9.47 GB；
別名 `qwen3vl_8b_int8_convrot` → `w4a8` 由 bootstrap 自動建立）。實測速率 ~8 MB/s，約 1 小時；
`ComfyData/models` 124 GB → **173 GB**。

**我的錯誤（重要）**：第一次編輯 `.env` 時腳本只跑在 **node0**（未 ssh 進 node1），改到的是
**node0 鏡像副本**；`gb10-single restart node1` 讀的是 node1 的 `.env`，所以**什麼都沒下載**
（40 分鐘毫無動靜、容器 log 只有正常啟動訊息）。修正：node0 `.env` 還原回 `ebaceadc…`（parity 回復），
改在 **node1** 套用後重啟才真正下載。**教訓：`gb10-single` 的目標節點是 node1，`.env` 必須改在 node1。**

**實測結果（node1，25 步 / cfg 1 / euler / simple，同 seed）**

| 任務 | 輸出 | 耗時 |
|---|---|---|
| t2i 1280×720（兩者皆 /16）| 1280×720 | 20 s |
| t2i 1920×1080（1080 非 /16）| **1920×1088**（被補齊）| 60 s（含冷載入）|
| t2i 1920×1088 | 1920×1088 | **50 s** |
| t2i 2752×1536（原生 2K 16:9 桶）| 2752×1536 | **111 s** |
| t2i 1920×1088 + cfg 2.5 + 品質負面詞 | 1920×1088 | 90 s |
| edit（2 參考圖、1024²）| 1024×1024 | 20 s |
| **remove-background**（`angry_broccoli.png`）| 1024×1024，**alpha (0,255) 真透明** | 20 s |
| **16:9 簡報改圖**（EmptyLatent 1920×1088 + resolution 1440）| 1920×1088 | 50 s |

**四個技術發現（都已寫進指南 §5b）**

1. **輸出寬高必須是 16 的倍數**：非 /16 會被 `pad_to_patch_size`（circular padding）補齊且**不裁回**。
   1920×1080 → 1920×1088（=1.7647）→ 16:9 全螢幕會左右各約 7 px 黑邊（使用者實際觀察到）。
   1080p 產線 = **渲 1920×1088 → 裁 8 列**；或用原生 2752×1536 降採樣。官方 `ResolutionSelector`
   （`aspect_ratio` + **`megapixels`** + `multiple`）以 16:9 + 2.0 MP + multiple 32 精算即得 1920×1088。
2. **`TextEncodeQwenImage21` 的 `latent` 輸出恆為方形**（= `resolution`×`resolution`），與其 tooltip 不符
   → 16:9 編輯必須改用自備的 `EmptyLatentImage`（官方範本也是走這條）。
3. **autogrow 在 API 格式是巢狀 dict**：`"images": {"image_1": ["6",0], "image_2": ["7",0]}`（名稱 `image_1`…`image_16`）。
   傳扁平 `"image_1": [...]` 會得到 `execute() got an unexpected keyword argument 'image_1'`。
   編輯／去背**必須接 `vae`**（參考 latent 會 splice 進序列）。
4. **t2i 的 RGBA 不等於去背**：一般生成 alpha 實測 `(244,255)` 幾乎全不透明；只有明確要求去背才會得到 `(0,255)`。

**官方依據（查證）**：ComfyUI 內建 `ResolutionSelector` 文件；Qwen-Image 2.1 原生桶
2048²/2400×1792/2528×1696/**2752×1536**；comfy.org Q&A（原生 2K、RGBA、「遠超 2048 級會讓曝光不穩」、
`resolution` 為參考圖重設大小）；ComfyUI Wiki（**小 CFG + 品質負面提示詞可讓圖內文字更銳利**；
CFG 不可 <1）。

**交付**：`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md` **rev 2**（新增 §5b：三 profile 表、
`/16` 規則、A/B/C 三種品質模式與實測時間、t2i payload、edit/去背的兩個陷阱、巢狀 autogrow 範例）
→ 同日再 **rev 3**（新增 **§0「給 AI client 的 TL;DR」**：最小迴圈 bash、依任務選模型對照表、
四條會讓 naive client 失敗的規則；新增 **§9 node0 failover**：`gb10 stop` → `gb10-single use
comfyui-jdaln node0`、兩節點對照表、信任鏡像前的驗證值）；
`AGENTS.md` 的 comfyui-jdaln bullet 更新（12 profiles、/16 規則、指南指標）。使用者已確認 A（直接渲 1088
裁成 1080）為預設、B 為 hero 用、C 為文字加強。

**鏡像第二次補齊（node1 → node0，CX7）**：`rsync -aHAX --no-o --no-g --delete`，**rc=0、53 秒、621 MB/s、
收到 33.2 GB**（create 11 = 10 檔 + 1 連結、delete 4）；驗證兩端 **114,396 檔 / 16,317 目錄 / 7 連結**、
`.env` md5 **`53328eeb…`** 相同、`qwen_image_2.1_int8_convrot` sha256 `cb74113c…` 相同、node0 非 eye 條目 **0**；
node0 stack 173 GB、磁碟 51%（node1 53%）。

**清理**：node1 `ComfyData/input/slide16x9_source.png`（我為 16:9 測試複製的臨時檔）已刪除；
`~/Downloads/output/` 的測試產出留在 node1（在鏡像範圍外），本機 `C:\Users\Sawaichi\Downloads\`
保有 A/B/C/D 四個 1080p 對照版本與各原始檔。

**待辦（未做）**：把 edit／去背也一併做成 16:9 的標準步驟（已驗證可行，尚未寫成固定模板）；
簡報用的 prompt 模板與風格固定（同一 seed + 模板）尚未系統化。

### 2026-10-15（續八）— (a) Z-Image Base + (b) FLUX.2 Klein 4B + (c) Qwen-Image Layered 三項安裝與實測（指南 rev 6）

**使用者指示**：先做 (a) Z-Image Base → (b) FLUX.2 Klein 4B；並且「Qwen-Image Layered 也補安裝下載」。

**安裝結果**（全部 node1，最後一次 mirror 後兩端一致）

| 項目 | 檔案 / 大小 | 方式 |
|---|---|---|
| **Z-Image Base** | `z_image_bf16.safetensors` 12,309,866,400 B（sha256 `996a67d3…`）| **手動檔**：套件無此 profile，藍圖 `Text to Image (Z-Image-Base)` 期待此檔名；encoder/VAE 與 Turbo 共用 |
| **FLUX.2 Klein 4B** | `flux-2-klein-4b-nvfp4` 2.46 GB + `flux2-vae` 336 MB（`qwen_3_4b` 已在）+ 2 官方樣本 | profile `flux2-klein-4b-edit` |
| **Qwen-Image Layered** | **改用 `qwen_image_layered_fp8mixed` 20,533,591,821 B**（原 manifest 指向 bf16 40.86 GB）+ `qwen_2.5_vl_7b_fp8_scaled` 9.38 GB + layered VAE 253,816,616 B | profile `qwen-image-layered-core`；並建立 `qwen_image_layered_bf16 → fp8mixed` **symlink**（套件 alias 慣例）讓 bootstrap 不再抓 40 GB bf16 |

`.env` 由 12 → **14 個 profile**（md5 `53328eeb…` → **`394b3c61…`**）；重啟 **21 秒 READY**。
**nvfp4 查證**：Comfy-Org 對 Layered **沒有** nvfp4（只有 bf16 與 fp8mixed）；社群有 QuantStack/Unsloth 的
GGUF（Q2–Q8），且本機 **已裝 ComfyUI-GGUF**（`UnetLoaderGGUF` 等節點在）→ 需要省資源時可走 GGUF。

**實測**

| 測試 | 結果 | 耗時 |
|---|---|---|
| Z-Image **Turbo** 1280×720（4 步 cfg 1）| 成功 | **10 s** |
| Z-Image **Base** 1280×720（**40 步 cfg 4.5**，真負面詞）| 成功 | **60 s** |
| Z-Image **Base** 1920×1088（同上）| 成功 | **141 s** |
| seed 多樣性（同 prompt，seed 111 vs 222，MAD 0–255）| **Turbo 55.75 / Base 67.53** | — |
| **FLUX.2 Klein** 樣本（1 MP）| 成功 752×1360 | **20 s** |
| **FLUX.2 Klein** 簡報改字（2.09 MP）| 成功 **1952×1104** | **10 s**（暖機） |
| **Qwen-Image Layered** 3 層 @1920×1088 | 成功 3 張 RGBA；**第 2/3 層 alpha (0,255) 真透明** | **814 s（13.6 分）** |

⚠️ **社群說法未重現**：常見「Turbo 換 seed 幾乎不變」在本機**不成立**（MAD 55.75 vs 67.53，兩者都變化明顯）；
已在指南 §10.3 據實標註「Base 變化較大，但 Turbo 並非靜態」。

**新接線（已寫入指南 §5c / §5d）**

- **Klein 4B distilled**：`UNETLoader(flux-2-klein-4b-nvfp4)` + `CLIPLoader(qwen_3_4b, type=flux2)` +
  `flux2-vae`；**4 步、CFGGuider cfg=1、euler、`Flux2Scheduler(4)`**；參考圖以 `VAEEncode → ReferenceLatent`
  注入正/負分支（負分支 = `CLIPTextEncode → ConditioningZeroOut → ReferenceLatent`）；
  輸出尺寸**跟隨縮放後的參考圖**（`ImageScaleToTotalPixels` → `GetImageSize` → `EmptyFlux2LatentImage`）。
- **Qwen-Image Layered**：`UNETLoader(qwen_image_layered_bf16/fp8mixed)` + `CLIPLoader(qwen_2.5_vl_7b_fp8_scaled, qwen_image)`
  + `qwen_image_layered_vae`；`ModelSamplingAuraFlow shift 1`；**KSampler 20 步 / cfg 2.5 / euler-simple**；
  latent 用 **`EmptyQwenImageLayeredLatentImage(w,h,layers,batch)`**（layer 數是節點參數）；
  輸出經 **`LatentCut(dim=t,index=1,amount=16384) → LatentCutToBatch(dim=t,slice_size=1)`** → `VAEDecode`
  → 每層一張 PNG。成本隨 **像素 × 層數** 成長（藍圖預設僅 640×640 / 2 層）。

**兩個流程失誤（同一根因，已寫進指南 §11.4 紅字警示）**

1. 第一次改 `.env` 時腳本跑在 **node0**（未 ssh 進 node1）→ 改到鏡像副本，服務毫無變化（40 分鐘無下載）。
2. 下載 Z-Image Base 的啟動腳本同樣在 **node0** 執行 → 12.3 GB 下到 **node0**（事後經 CX7 修正並驗證 sha256 相同）。
   → 規則：**所有 lane 變更必須在 node1 執行**；並改用「**主機側預抓 → 之後一次快速重啟**」避免 bootstrap
   在下載期間（50 GB 級）讓服務停機。

**鏡像第三次補齊**：`rsync -aHAX --no-o --no-g --delete`（**注意：`--no-own` 不存在，會 rc=1**），
**rc=0、33.0 GB、653 MB/s**；兩端 **114,406 / 16,317 / 9**、`.env` md5 `394b3c61…`、4 個新權重 sha256 全部相同、
node0 非 eye 條目 0；node0 stack 215 GB、磁碟 52%（node1 54%）。

**交付**：指南 **rev 6**（新增 §5c Klein、§5d Layered；§10.3 填入 Base 實測值並更正 seed 多樣性說法；
§11.2/11.3 標記已安裝；§0 決策表加 3 列）；`AGENTS.md`（14 profiles、Base 手動檔、Layered fp8mixed+symlink、鏡像事實）。

**本機成品**（`C:\Users\Sawaichi\Downloads\`）：`zt_s1/s2`（Turbo 兩 seed）、`zb_s1/s2`（Base 兩 seed）、
`zb_final`（Base 1920×1088）、`klein_s1`（樣本）、`klein_slide`（簡報改字、1952×1104）、
`layered_00001..3`（三層，含透明層）。

### 2026-10-15（續九）— MiniMax H3 能力擴充：turbo LoRA 實測 + Easy 分段長片 + ref2v（指南 rev 6 續）

**turbo / 4-step LoRA（0 GB，已有權重）實測**（t2v, 1344×768, 124 幀, seed 7, 暖機）：

| 設定 | 耗時 | 加速 |
|---|---|---|
| 20 步（基準）| **755 s** | 1.0× |
| + `fl2v_turbo_8step_v1.0` LoRA，steps=8 | **362 s** | **2.1×** |
| + `fl2v_turbo_4step_v1.2_768p` LoRA，steps=4 | **201 s** | **3.8×** |

擬合得 **每步 ≈40 s + 固定開銷 ≈40 s** → 可預測排程。

**Easy 分段長片（3D latent upscaler 安裝 + 驗證）**：`minimax-h3-easy` profile 加入 `.env`；
唯一缺檔 **3D latent upscaler** —— **套件 manifest 的 URL 是錯的（404 → 15-byte 錯誤頁）**，正確檔在
`LBH-123-AI/Minimax_h3_latent_Upscaler` 的 `minimax_h3_latent_upscaler_3d_conv_v1/…_fp16.safetensors`
（690,592,672 B），以 manifest 期望檔名裝入 `latent_upscale_models/`（bootstrap 之後會跳過）。
**實測：10 秒影片（2 段 ×5 s、16:9、1344×768、480P）＝ 181 秒**，用官方配方
`MiniMaxH3EasyLoader → ContextSegments(context_segments) → ModelAttentionBackend("comfy kitchen attention")
→ 4 步 LoRA → BasicScheduler(beta, 4) → SegmentRender → SegmentDecode → SaveVideo`。
兩個 API 陷阱：① **`ModelAttentionBackend.attention` 是 UI widget，API 模式必須明示**（否則
`validate_inputs() missing 'attention'`）；② `SegmentRefine` 需要 `latent_upscale_model`（即上述 upscaler）。

**ref2v（+20.97 GB）安裝與實測**：新增 `minimax_h3_ref2va_pruned_int8_convrot.safetensors`
（20,970,379,616 B）＋ profile `minimax-h3-ref2v` 加入 `.env`（**16 個 profile**，md5 `f3525434…`）。
**實測：`MiniMaxH3ReferenceToVideo` + 參考圖（`portrait_model_denim.png`）→ `h3_ref2v_00001_.mp4`
（2,274,025 B），768 秒（20 步、1344×768、124 幀）** —— 與 t2v 基準同級。
兩個 API 陷阱：① 參考輸入是 **autogrow**，API 格式為**巢狀 dict 且名稱為 `ref_image_0…8`／
`ref_video_0…2`／`ref_video_audio_0…2`／`ref_audio_0…2`**（扁平 key 會驗證失敗）；②
**`ref_image_size` 只接受 `match` / `max`**（不是 Easy 的 1k/2k 清單；`max` = 2048 短邊、身分保真最佳）。

**下載插曲**：ref2v 下載在 3.15 GB 時遇到 **curl rc=92（HTTP/2 stream error）**、runner 因未涵蓋該錯誤類別
而結束、`.part` 靜靜停住（log 才有跡象）→ 以 `-C -` 續傳並補上
**`--retry-all-errors --speed-time 60 --speed-limit 1024`**；此教訓已寫進指南 §11.4。

**鏡像第四次補齊**：**rc=0、21.68 GB、447 MB/s**；兩端 **114,412 / 16,320 / 9**、`.env` md5 `f3525434…`、
ref2va 與 3D upscaler sha256 MATCH、node0 非 eye = 0；node0 stack **236 GB**、磁碟 52%。

**交付**：指南新增 **§5.1**（LoRA 加速階梯 + 三個擴充選項對照）、**§5.2**（Easy 分段長片配方與參數表）、
**§5.3**（ref2v 完整 payload 與兩個陷阱）；§0 決策表加長片列；§11.2 更新 H3 列；
`AGENTS.md`：16 profiles、upscaler URL 缺陷、鏡像第四次事實。
commit `04f83c6`（LoRA 階梯）→ `d26611b`（Easy）→ `a8d90d8`（預抓強化）→ 本輪 ref2v 追加。

### 2026-10-16（續十）— (c) 簡報 prompt 模板 + `scripts/comfy-slide.py`（指南 rev 7）

**使用者裁定**：影片擴充先告一段落，回到 (c)：讓 hermes-agent 能**一致地**產出整份簡報。

**新增 `scripts/comfy-slide.py`**（stdlib-only；PIL 有就用、否則退 ImageMagick、否則回報略過）：
輸入提示／模式／尺寸／seed → 組出**已驗證的 payload** → `POST /prompt` → 輪詢 `/history`
→ `/view` 下載 → **自動裁成精確 1920×1080** → 印出可解析的 JSON 摘要。
子指令：`--check`（服務版本＋佇列）、`--models`（列出可用 unet/clip/vae/input 檔名）、`--dry-run`。
模式：`qwen21 a/b/c`、`z-image a/b`、`edit`（需 `--reference`）、`layers`（需 `--reference`，每層一張 PNG）。
`COMFY_URL` 可切 node0；`COMFY_WAIT` 可調等待上限；prompt 拒絕／`execution_error`／逾時皆**非零退出**。

**五條路徑實測（本機 Windows 直接呼叫 node1）**

| 指令 | 耗時 | 產出 |
|---|---|---|
| `--model qwen21 --mode a` | **56 s** | 1920×1088 → 自動裁 **1920×1080**（offset 0,4）|
| `--model qwen21 --mode b`（hero）| **116 s** | 2752×1536 → 縮成 1935×1080 → 裁 **1920×1080** |
| `--model z-image --mode a` | **20 s** | 1280×720（草稿）|
| `--model edit --reference …` | **51 s** | 1920×1080 |
| `--model layers --reference angry_broccoli.png --layers 2 --size 640x640` | **261 s** | 2 張 PNG（`out-1/-2`）；**尺寸跟隨參考圖**（896×1152，`--size` 無效 → 已在說明中標註）|

**指南 §12（新）**：三分塊 prompt 模板（LAYOUT＝整份簡報固定／CONTENT＝每頁視覺／TEXT＝僅在圖上需有字時，
且**精確引號 + 「must read exactly」**）；一致性規則（`--style deck-style.txt`、固定負面詞、整份用模式 A、
seed family＝base+頁碼、逐頁記錄）；已驗證的完整範例與指令；輔助腳本的用法、JSON 契約與**不做的事**
（不批次、不檢查文字正確性、不含影片）；交稿前 QA 指向 §10.8。同步更新 §0 指標與版本行（rev 7）。

**本機成品**：`C:\Users\Sawaichi\Downloads\c-slide-test\`（q21_a、q21_b、zi_a、edit、layer-1/2）。

### 2026-10-16（續十一）— comfyui-jdaln 佈署殘檔清理（兩節點）

**使用者指示**：清理兩節點在 comfyui-jdaln 佈署過程中的無用檔案。盤點後分三類處置（規則：**鏡像樹內的檔案
先在 node1 刪，再由鏡像同步 node0**，否則下次 rsync 會被 node0 復原）。

**刪除（合計約 1.1 GB，含鏡像兩端各一份）**

| 類別 | 位置 | 大小 |
|---|---|---|
| **Git LFS incomplete staging**（clone 中斷殘檔）| 兩節點 `<pack>/.git/lfs/incomplete/`（333 MB `.part` + 203 MB 殘檔）| **537 MB ×2 節點** |
| 我的測試產出 | node1 `~/Downloads/output/`：`qwen21_*`、`klein_*`、`layered_*`、`layers_*`、`h3_*`、`edit_*`、`slide_*`、`zt_*`、`zb_*` 共 32 檔 | ~50 MB |
| 臨時 payload | node1 `/tmp/{q21,q21r,q21b,q21c,r2v,easy,k,b1,e1,e2,e3,oi}.json`（`oi.json` 4.6 MB）| ~4.7 MB |
| 佈署 scratch 腳本 | node1 `/tmp/{phase2,phase3,phase3b,de2,de3,dh3,n1e2}.sh`、`cluster-node1.log`；node0 `/tmp/gb10-restart{,2}.pid` | ~14 KB |
| 流程 log/runner | 兩節點 `logs/comfyui-jdaln/`（prefetch/mirror/qwen-expand/restart/zbase/z-image-base-download 共 25 檔）| node0 276 KB、node1 260 KB |
| `.env` 中間備份 | 鏡像樹內 6 份 | ~6 KB |

**刻意保留（不是無用檔，勿再清）**

- **權重與模型**（`ComfyData` 218 GB）、pack 的 `.git` 主體（更新用）、`hf_cache`／`pip_cache`／`venv`。
- `.env`、`.env.bak-orig`（上游原始版）、`.env.bak-20261015-224746`（最近一次改動前）、`.env.example`。
- **建置／開機紀錄**：node1 `logs/comfyui-jdaln/build.log`、`build2.log`（10-12 建 image 的完整紀錄）；node0 `boot-single-node1.log`。
- **可重用的預抓 runner**：node1 `logs/comfyui-jdaln/prefetch.run.sh`、node0 `logs/comfyui-jdaln/zbase.run.sh`（就是指南 §11.4 那支「先預抓、後重啟」的工具）。
- **node0 `/tmp` 其他 campaign 的檔案**（`dflash-cliff.sh`、`cliff-*.json`、`gates.sh`、`hf-queue.sh`、`ab_suite.sh`、`garble_*.json` 等）—— 屬 MiMo/DeepSeek 等先前工作，且 handoff 明確引用其中數個當「臨時工具／開機紀錄」，**不在本次範圍**。
- **使用者的產出**：`~/Downloads/output/presenton_test_0000{1,2}.png`、`secretary_z_00001_.png` 與兩個 ComfyUI 自建目錄（`exp_data/`、`qwen3-tts_voices/`）。
- HF cache（node1 108 KB、node0 42 MB，無害）。

**驗證**：鏡像 `rc=0`、傳 8 筆刪除（2 LFS 殘檔 + 6 `.env` 備份）→ 兩端 **114,404 / 16,320 / 9** 一致、
`.git/lfs/incomplete` 兩端 **0 筆**、`.env*` 檔組兩端相同、stack 各 **235 GB**、磁碟 node0 52% / node1 55%。
`AGENTS.md` 鏡像計數同步更新為 114,404。

### 2026-10-19 — handoff／AGENTS／README 現況校正（＋ DSV4.1-1017 初步評估）

**觸發**：session 起始盤點發現三份文件的「現況」區塊仍停在 **2026-10-09 配方繼承之前**
（把 Anemll 配方寫成現役、`deepseek-nvfp4` 寫成未開機、缺 `mimo26flash`／`deepseek-nvfp4-tune`）。
本輪**只校正現況區塊**，已定案的歷史章節一字不動。

**改動**

- `handoff.md`：`## 目前狀態`、`## 關鍵事實`（Node-local 佈局 stack 名、Profiles 清單、
  DeepSeek 僅叢集、三條 DeepSeek lane 共用 image）、`## Profile 現況` 表（補 `deepseek-nvfp4`／
  `qwen38flash`／`mimo26flash`，改正 body/image）、`## 現役狀態`（加註為 2026-10-07／09-29 歷史快照）、
  `## 下一步`（新增本輪與 1017 條目）。
- `handoff.md` 新增 `### DeepSeek-V4.1-Flash-1017 …` 評估紀錄（見上方「定期檢討追蹤」），
  含來源/revision、雙引擎交叉驗證、資源需求、凍結佈局與下載策略、去審查與多模態結論。
- `AGENTS.md`：註冊區塊把 `deepseek-nvfp4` 由「boot PENDING」改為 **2026-10-08 booted**，
  補 `mimo26flash.conf`／`deepseek-nvfp4-tune.conf`；TP2-refactor 段落的「2026-09-07 官方 fp8 ＋
  Anemll」補註 *(superseded 2026-10-09 → eugr b12x + dspark-ablit)*。
- `README.md`：`deepseek` 現行配方段（官方 fp8 ＋ Anemll → eugr b12x ＋ dspark-ablit）與
  node-local 佈局清單（`anemll-dspark-vllm-gx10 (deepseek)` → `eugr-spark-vllm-b12x-deepseek`）。
- **附帶發現（僅記錄）**：`cluster-profiles.d/_backup/` 目錄**仍存在但目前為空且未被 git 追蹤**
  （2026-10-09 的封存已移入 repo 根 `_overdue_recipe/`）；先前章節寫的「已不存在」指的是**內容**
  已不存在。目錄本身留著無害，未刪。

**Validation evidence（本輪純文件）**

- `git status`：只動 `handoff.md`／`AGENTS.md`／`README.md` 三份 tracked 文件。
- Markdown fence 數為偶數、CRLF = 0、TAB = 0（repo 規則）。
- diff 掃描無憑證**值**（HF token、密碼、金鑰）；路徑一律以 `<…>` 佔位描述。
- **Runtime test = N/A**：未變更任何 runtime／profile／compose，未連線節點、未起停任何服務。

### 2026-10-20 — DSV4.1-Flash-1017：Phase 0 查核 ＋ 下載／CX7 鏡像／image 傳輸（未開機）

**範圍**：只做「不影響現行服務」的下載與搬運（使用者 a/b/c 指示）。全程**未停任何 `gb10`／`gb10-single`**、未佔 GPU／port；node0 的 `aeon-vllm-27b`（Up）未觸碰。純下載／搬運，**Runtime test = N/A**。

**Phase 0（唯讀查核，2026-10-19 11:43 CST）**

- node0 `spark-25d5`：`/` 3.7T（可用 **1.7T／52%**）；**MemAvailable 僅 14 GiB**（27b 佔用 → 開機前必須先停）；Docker 29.2.1；20 core。
- CX7：`enp1s0f0np0`=**10.0.101.101**、`enP2p1s0f0np0`=**10.0.102.101**（**兩條 rail 皆 Up**）；node1 同名 `enp1s0f0np0`=**10.0.101.102**。
- RoCE：`rocep1s0f0`、`roceP2p1s0f0` Up；**GID index 3 = `::ffff:10.0.101.101`（RoCEv2 IPv4）** → 採 `NCCL_IB_GID_INDEX=3`（Mia 預設；bertholomus 文件的 5 不適用本 NIC）。
- `hf` **已安裝於 `~/.local/bin`**（1.28.0），但非互動 ssh 的 PATH 不含它 → 下載時需 `export PATH="$HOME/.local/bin:$PATH"`。
- node1：`/` 可用 1.7T（55%）、`~/docker-stacks/models` 已存在、node0→node1 免密碼 ssh 正常。

**下載（node0）**

- kit clone 至 `~/docker-stacks/mia-vllm-dsv41flash/`，釘 commit **`6f7d1590`**；`.env` 覆寫成 1017（`HF_MODEL_REPO=LibertAIDAI/…-1017-EXL3-2.9bpw`、`HF_ENGRAM_REPO=deepseek-ai/DeepSeek-V4.1-Flash-1017`、`EXPECTED_SHARDS=43`、`HF_MAX_WORKERS=1`、`WEIGHT_SYNC=rsync`）。
- 落地：`~/docker-stacks/models/deepseek-v4.1-flash-1017-exl3-2.9bpw/`（43 shards）＋ `…-engram/`（shards 47/48 + index + config）。
- 規模與時間：**385.5 GiB**，11:46 → 23:32（約 **11h46m**），平均 **~9.1–10.4 MB/s**；串列（EXL3 → Engram）、`nohup`、每小時輪詢寫 `logs/progress.tsv`。
- 完成校驗：Engram 4 檔大小與 HF 預期**逐位元組相符**（47=`101,535,150,936`、48=`101,537,926,640`、index=`7,470,294`、config=`3,311`）；各 shard 數 43/43。
- 附註：`hf` 1.28 對 `HF_HUB_ENABLE_HF_TRANSFER` 發 deprecation 警告（改用 Xet）；`download.sh` 結尾訊息硬寫 `WEIGHT_SYNC=nfs`，實際 `.env` 為 `rsync`（純文案）。

**CX7 鏡像（node0 → node1）**

- `rsync -aHAX --no-o --no-g --delete --exclude='.cache/'`：
  - quant **210,819,043,909 B**、**377.6 MB/s**、08:35:34→08:44:52（rc=0）
  - engram **203,080,551,181 B**、**364.4 MB/s**、08:44:52→08:54:09（rc=0）
- 兩端 payload 大小**完全一致**；node0 多出的 135 檔／24 KB 為排除的 `.cache/`（HF 下載暫存）。
- sha256 抽驗（兩端相同）：quant `model-00043` = **`c5b94d51…62bc5`**；engram `model-00047` = **`76a05106…8a2af5`**。

**Image**

- node0 `docker pull ghcr.io/miaai-lab/deepseek-v4.1-flash-exl3-2x-dgx-sparks:2.9bpw` rc=0 → digest **`sha256:2f0cf3adc0f989c1d446be274df864eb799630175f604c3b22b71b7205971dce`**（＝2026-09-29 記錄的 `:latest`，兩 tag 同內容）。
- `docker save | ssh docker load` → node1 rc=0（08:59:02）。
- **ID／大小不同不是 bug**：node0 overlay2 `4cdba4e9…` 22.5 GB vs node1 containerd `956467d3…` 45.7 GB；`RootFS.Layers` **101 層**的 sha256 **兩端相同 `79486f8c…`**，`Created 2026-09-12T23:55:17`、`arm64`、`Entrypoint ["vllm","serve"]` 一致。

**現況／磁碟**

- node0：2.2T used／**1.4T avail（63%）**；node1：2.3T used／**1.2T avail（67%）**。
- **尚未開機**：起服務前必須 `gb10 stop`（釋放 27b 與 GPU／記憶體）；第二條 CX7 rail（10.0.102.x）尚未納入 `NCCL_IB_HCA`，開機前再決定。
- 待辦：`./start.sh` 首啟（預期 ~15 分鐘、每節點 +~100 GiB rank cache）、`/health`、`17*19`、32K prefill、單張影像、MemAvailable 低點；之後才談 `MAX_NUM_SEQS=2` 是否可接受與是否整合 `gb10`。

### 2026-10-20（續）— 1017 首啟實測：可用；DSpark 在此 pack 為負收益（已定案 no-spec）

**首啟**：09:09 起、**09:20 READY（約 11 分鐘）**；後續重啟約 4–5 分鐘。
服務介面：**`http://192.168.23.215:1234/v1`**（Node0 LAN、port 1234＝repo 慣例）。
**CX7（10.0.101.x）只是 TP2 內部網路**（大檔 rsync ＋ rank 間交換），**不是服務介面**。
model `DeepSeek-v4.1-Flash-EXL3`、**600K context**
（KV **785,676 tokens／1.31×**）、**vision=on**、auth=none、MNBT 1536、MNBS 2、block 64、GMU 0.88。

**實測（temp 0、thinking off、單流 250–300 tok；數字皆 node0 實跑）**

| 項目 | 結果 |
|---|---|
| `17*19` | **323**（`finish=stop`） |
| **decode C1, DSpark k=3** | **13.8 tok/s**；接受率 **20.7%**（1263 drafts／262 accepted） |
| **decode C1, DSpark k=5** | **11.5 tok/s**；接受率 **14.5%**；per-pos = **39.8 / 20.4 / 6.9 / 3.5 / 1.7 %** |
| **decode C1, no-spec** | **24.5 / 24.6 / 24.7 tok/s**（3 次；重啟後再測 24.6） |
| C2 聚合（no-spec） | **36.2 tok/s**（每流 18.8／18.6） |
| 冷 prefill（no-spec） | **1,110 / 1,183 / 1,165 tok/s**（prompt 5.2K／20.7K／82.9K，`cached=0`） |
| prefix cache | 同 prompt 第二次 **17.62s → 0.48s（≈37×）** |
| vision | ✅ 664 prompt tok（647 圖像）；`angry_broccoli.png` 描述正確（深紅背景、青花菜頭） |
| TTFT（短 prompt） | 0.18–0.36 s |
| MemAvailable | no-spec **head 9.5 / worker 10.5 GiB**；dspark 5.2–5.6 / 6.6–6.9 GiB |

**判定**：模型、600K context、vision、prefix cache 全正常；**唯一問題是 DSpark**。
per-position 顯示只有第一顆還可（pos0 39.8%），往後急速衰減 → drafter 與這份 pack/image
不匹配，k 加大只會更差（k=5 < k=3 < no-spec）。**定案 `SPEC_METHOD=none`**（24.6 tok/s）。

**參考對照**：Mia kit（0909、k=3）C1 **31.6**、C4 42.8；`x00byte` 對同 1017 權重的 vLLM C1 **36.9**。
本機 no-spec 24.6 約低 33%，差距即 spec 路徑；prefill 與 prefix 表現則相符或更好。

**兩項環境事實（供日後重啟參考）**

- `SKIP_BUILD=1 — stamp 8c01a8543ff7 != repo 9c03768d0d64`：image 建於 **2026-09-12**（早於 1017），
  digest `2f0cf3ad…`。模型仍正常載入與推論（LibertAIDAI 稱 K-map 相容），但 spec 不接受。
  **若 Mia 之後出 1017 對齊的 image/patch，優先重測 DSpark。**
- kit 的 worker 連線用**不帶 `-i` 的 ssh**；node0 已補 `~/.ssh/config` 的
  `Host 10.0.101.102 → IdentityFile ~/.ssh/id_gb10_cluster`（否則 `start.sh` 會失敗）。

**目前狀態**：1017 保留運行（`:8888`、no-spec）；node0 `27b` 與 node1 `comfyui-jdaln` **已停**
（開機前為釋放 GPU/記憶體）。`.env` 最終覆寫：`SKIP_PULL/SHIP/BUILD=1`、`AUTO_DOWNLOAD=0`、
`NFS_SHARE=0`、`SPEC_METHOD=none`。

**Runtime test**：是（上方全部為 node0/node1 實跑）；**未做的**：600K 近上限、工具呼叫、
多圖併發、長時間 soak。

**gb10 整合（同日稍晚，已上線）**

- 新增 `cluster-profiles.d/dsv41flash-exl3-vllm.conf`，並在 cluster 層加入**通用**
  `LAUNCH_STYLE="kit"`（預設 `compose`）：profile 以 `KIT_DIR`／`KIT_START`／`KIT_STOP`
  （＋`KIT_HEAD_CONTAINER`／`KIT_WORKER_CONTAINER`、`SERVED_MODEL`）宣告自己的兩節點啟動器；
  `cluster-up` 改為執行該啟動器並等 `/health`，跳過 compose render／image gate／autotune reset。
  所有 kit 欄位都由 `load_profile` 重置，不會滲漏到 compose lane。
- `cluster-down` 依 `state/last-cluster-profile` 執行該 lane 的 `KIT_STOP`；
  `cluster-status` 用 kit 的容器名；`cluster-smoke`／`cluster-load` 改用解析出的 `SERVED_MODEL`。
- **實測**：`gb10 use dsv41flash-exl3-vllm` → **READY 約 5.5 分鐘**；`gb10 status` = ready
  （image/model/KV 296,846 tokens 正確、Node1 worker 可見）；`gb10 smoke` = `HELLO-TP2-OK`；
  `gb10 stop` 正確停 head+worker（health 000）。
- 文件：`AGENTS.md` 記錄 `LAUNCH_STYLE=kit` 與新 profile；`README.md` 部署表新增 1017 列。

**SHA256SUMS／完整性（2026-10-20）**

- 已為兩個模型目錄生成 `SHA256SUMS` 並複製到 node1（兩端檔案雜湊相同）：
  **量化 52 檔**（43 shards ＋ config／K-map／LICENSE／README／encoding／assets）、
  **Engram 3 檔**（shards 47/48 ＋ config.json）。
- `gb10 verify-models` 新增通用 `EXTRA_MODEL_DIRS`（profile 宣告；未宣告＝不變），
  讓 Engram 目錄也能一併校驗。
- **刻意排除** Engram 的 `model.safetensors.index.json`：kit 啟動時會把它改寫成
  **403 B 的 embed-only 索引**（head 在 `~/.cache/vllm-dsv41-flash-exl3/engram-src/`、
  worker 在模型目錄各產生一份），屬**可變執行期中繼資料**；納入會造成 node1 誤報
  （原始 7,470,294 B vs 改寫後 403 B）。
- 結果：量化 52/52、Engram 3/3，**兩節點全數 PASS**。

**與論壇／x00byte 的配置差異查核（2026-10-20 後續）**

- **文章（NVIDIA 論壇 `386125`）的 vLLM 基準 27.0 text／39.9 code 不是 1017 實測**：那是 Mia kit 的
  0909 級基準數字。第三方 `x00byte/DeepSeek-V4.1-Flash-1017-Dual-Spark` 對**同一份 1017 權重**
  量到 vLLM C1 **36.9**、TensorFold **58.1** → 真正的同權重差距約 **1.6×**，不是標題的 2.1–2.3×。
- **DSpark 掉速根因（已定位、修一半）**：1017 的 MTP **dense**（`attn`／`shared_experts`／`main_proj`）
  是 **K6**（trellis 形狀 `…,96`），routed experts 仍是 **K4**（`…,64`）；stock `overlay/exl3.py`
  一律當 K4。已套 `x00byte` 的 `mia-1017.patch` 對應 hunk（只改 stack 目錄
  `overlay/exl3.py`，靠 kit 既有的 `-v` 掛載進**兩個 rank**，**不需重建 image**）；
  容器內 `k_for_prefix()` 已回傳 dense MTP=6／routed=4。
- **但仍不足**：接受率僅 20.7% → **22.5%**，decode 13.8 → **13.6–13.7 tok/s**
  （cap 64/128/256/512 全部相同；per-pos 40.6%／19%／7.8%）。→ 應還需要 x00byte 的其他
  適配或重建 image。**維持 `SPEC_METHOD=none`（24.6–24.7）**。
- **環境查核**：GHCR 只有 `2.9bpw`／`latest` 兩個 tag（皆 `2f0cf3ad…`）；kit 已在 `origin/main`
  HEAD **`6f7d159`**（落後 0）→ **沒有更新的 image／kit 可換**。
- **x00byte 其餘 vLLM 旋鈕（已套，皆 `.env` 級）**：`MAX_MODEL_LEN=262144`、`MAX_NUM_SEQS=8`、
  `KV_CACHE_MEMORY_BYTES=1 GiB`、`EXL3_TEMP_ROWS_FUSED=32`、`DSV41_INDEXER_PREFILL_FACTOR=8`、
  `EXTRA_ARGS="--cudagraph-capture-sizes 1 2 3 4 6 8 12 16 24 32"`、`LIMIT_MM='{"image":8}'`。
  **結果（no-spec）**：C1 **24.2**（≈不變）、C2 **36.9**、**C8 79.3 tok/s**；context 600K→**262144**、
  KV 2.5→1 GiB。這組旋鈕主要**解鎖 8 併發**（單流不變），代價是上下文縮短。
- **DSpark 最終判定**：套 K6 patch 後再測 **k=5** → **11.6 tok/s、接受率 13.3%**
  （k=3 為 13.6／22.5%）→ 與 k 值無關。已確認修正位置正確（`/opt/dsv41/exl3.py` 與
  `vllm/model_executor/layers/quantization/exl3.py` 兩份都含 marker；`k_for_prefix` 回傳 dense=6／routed=4）。
  **drafter 在此 1017 pack ＋ 2026-09-12 image 上不可用**；重測條件＝Mia 出 1017 對齊 image，
  或移植 x00byte 的完整重建流程。

### 2026-10-20（續三）— `dsv41flash-tensorfold` lane 上線（TensorFold TP2，第二條 1017 路線）

**來源（不是 x00byte 自研引擎）**：x00byte 的整合配方 ＋ **jayleaton `2dcce030`**（DeepSeek-V4.1
TensorFold family／patches）＋ **ashhart/TensorFold `c4646171`**（Apache-2.0；Zig 原生引擎，本路線
走 **Python 0.6.0**）＋ MiaAI kit `6f7d159`（runtime 元件）。「TensorFold 是 Google 的」是把
**TensorFlow** 混進來 — 兩者無關。

**建置**
- 基底 `nvcr.io/nvidia/pytorch:26.07-py3`（NGC，需 API key；digest `sha256:2140e699…`，**24.3 GB**）
  → 實測構成：Ubuntu 24.04.4、Python 3.12.3、torch `2.13.0a0+…nv26.07`、Triton **3.7.1**、CUDA **13.3**。
- `docker build -t deepseek41-tensorfold:1017`（24.5 GB，`tensorfold-0.6.0`）→ `docker save | ssh docker load`
  到 node1（兩端 `Created+RootFS.Layers` 雜湊相同）。
- 離線 prebuild：**18/18** CUDA 擴充 → volume `deepseek41-1017-tf-cache`（210 MB）→ 同步到 node1。

**資料**
- 共用既有權重：`dsv41flash-1017-bundle/{checkpoint,engram-src-1017}`（symlink 進模型池）；
  新增 `chat_template.jinja`（Mia 1017 版）到 checkpoint（兩節點）。
- `verified.json` 自行產生（schema 取自 `scripts/download.py`；pins 用 x00byte manifest，files 45 筆帶真實 sha256）。
- **Packed Engram**：`deepseek-v4.1-flash-1017-engram-packed/{head,worker}`，各 **95 GiB**（l1/l14 各 47.2 GiB），
  兩條 lane **共用**（同一 hash-head 分割）。

**驗證與量測（node0/node1 實跑）**
- `scripts/cluster.py check` → **PASS**（metadata/tokenizer/template/grammar/vision、40 個 image-router
  biases、43 個 inline tensors、兩端 image 與 Engram）。
- 首啟：`gb10 use dsv41flash-tensorfold` → **READY 約 6 分鐘**。

| decode（thinking off、temp 0、250 tok） | TF（drafts **off**） | TF（drafts on） | 本機 vLLM lane | x00byte 公布 |
|---|---|---|---|---|
| C1 | **39.3** | 27.5 | 24.2 | 59.1 |
| C2 | **61.7** | 37.5 | 36.9 | 85.0 |
| C4 | **88.2** | 50.8 | — | 110.1 |
| C8 | **120.7** | 60.8 | 79.3 | 139.1 |

- prefill（cold、唯一 nonce）：**916 tok/s @27.5K**、**848 tok/s @103.6K**（首個 7K 請求 264 tok/s，含 warmup）。
- vision：原生影像 ✅（658 prompt tok、3.3 s、描述正確）。
- **DSpark 判定**：drafts on 反而慢（C1 27.5 vs 39.3、C8 60.8 vs 120.7）→ 與 vLLM lane 的
  **6-bit dense MTP** 症狀一致；`tensorfold-1017.patch` 只改 bias_vl／tool-turn／memory，**未處理 MTP 位寬**。
  **定案 `TF_DSV41_DSPARK=0` ＋ `TF_DSV41_SPEC_DRAFT=0`**。
- **DSpark 深挖（同日續）**：depth 掃描（1／2／3）全部劣於 off（C1 **28.3／24.5／27.5**、C8 **69.8／48.4／60.8** vs off 39.3／120.7）→ 與 depth 無關。
  以 `TF_DSV41_DRAFT_LOG=/state/draftlog` 記錄真實 draft 並用 `draftsim` 離線分析（1534 passes）：
  **第一顆 draft token 接受率 57.5%**、chain **2.11 tokens/round**、conditional 0.575/0.472/0.524/0.532/0.646；
  replay `chain` = 1.98 tok/round @ 44.8 ms → **44.1 tok/s**；`ngram` 權重 1.0 → 2.21（+5%）；
  26.9% 被拒絕的 draft 是 target 的第二選擇（near-tie）。
  **結論：drafter 本身健康（與 vLLM 的 ~20% 不同），瓶頸在 verify 成本** ——
  calibration verify(1 row)=22.4 ms、(4 rows)=46.8 ms，2.0 tokens/round 僅 ~42–44 tok/s，
  與 no-draft 理論上限 44.6 幾乎相同（實測 live 27.5 更低，差額來自每輪的 engram/ring 開銷，replay 未計入）。
  → 在這對 GB10 上 speculative 是「打平偏虧」，**維持 drafts off**；x00byte 的 59.1 需要更高接受率
  （~2.6/round）＋更低每輪成本，非單一旋鈕可補。
- 本機 `cluster.py` 加一行：優先讀 `config/tensorfold-knobs.env`（存在才用，否則回退 `.example`）。

**gb10 整合**：`cluster-profiles.d/dsv41flash-tensorfold.conf`（`LAUNCH_STYLE="kit"`、
`KIT_START="python3 scripts/cluster.py start"`、`SERVED_MODEL=deepseek-flash`、`API_PORT=1234`）。
`gb10 use dsv41flash-tensorfold` ↔ `gb10 use dsv41flash-exl3-vllm` 可互切（同權重、互斥）。

**取捨（實測）**：TensorFold **decode 明顯快**（C1 39.3 vs 24.2、C8 120.7 vs 79.3）；
**vLLM prefill 較快**（1,110–1,183 vs 848–916）。兩者共用同一份權重與 packed Engram。

**未做**：1M context 壓力、tool-call／structured output、長時間 soak；`gb10 restart` 在本 lane
觀察到一次「只停未啟動」（boot log 未更新、容器未重建）→ 以 `gb10 use` 可正常啟動，待查。

### 2026-10-21 — session close：`v1.8.0` 驗證證據

**範圍**：本 session 的變更為 ① 文件同步（handoff／AGENTS／README）② 兩條 1017 lane
（profile、通用 `LAUNCH_STYLE=kit`、`bin/gb10`／`cluster-*` 接線）③ 版本 **`v1.8.0`**
（annotated tag ＋ **兩個 remote 各一個 Release**）。以下為 **2026-10-21 重新執行**的可重現證據。

| 檢查 | 命令 | 時間／Duration | 結果 |
|---|---|---|---|
| Repo 同步閘門 | `scripts/check-git-sync.sh --block`（git bash） | 08:27 CST／<1 s | **exit 0**（clean、0 ahead／0 behind） |
| Shell 語法 | `bash -n` × **22**（`bin/gb10`、`bin/gb10-single`、`scripts/cluster-*`、`cluster-common.sh`、`check-git-sync.sh`、`cluster-profiles.d/*.conf`） | 08:27 CST／~3 s | **0 failures** |
| 叢集狀態 | `gb10 status`（node0） | 08:28:13 CST | **exit 0**：`status: ready`、node0+node1 up、image `deepseek41-tensorfold:1017`、health ready |
| Smoke | `gb10 smoke` | 08:28 CST | **exit 0**：HTTP 200、`HELLO-TP2-OK` |
| TensorFold 前置 | `python3 scripts/cluster.py check` | 08:28:13→08:28:21（**8 s**） | **exit 0**：metadata／tokenizer／template／grammar／vision、40 router biases、43 inline tensors、兩端 image 與 Engram |

**同一天較早的完整量測（本次未重跑，僅引用，非本次完成證據）**
- `gb10 verify-models dsv41flash-exl3-vllm` → **PASS**（node0 52/52 ＋ 3/3；node1 52/52 ＋ 3/3；2026-10-20 13:31 CST）。
- decode／prefill／vision 數字見上方 2026-10-20 各表；DSpark depth 掃描與 draftsim 分析見「續三」。
- Release parity：兩邊 Release body **1,700 字元、與 annotated tag message 逐字相同**（2026-10-21 以 API 重驗）。

**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
DGX OS（Ubuntu 24.04 系列）、Docker 29.2.1；live lane `dsv41flash-tensorfold`
（TensorFold 0.6.0、image `deepseek41-tensorfold:1017`、drafts off）。

**Artifacts**：node0 `/tmp/sc-status.txt`、`/tmp/sc-smoke.txt`、`/tmp/sc-check.txt`；
boot／kit logs 於 `~/docker-stacks/logs/dsv41flash-tensorfold/`；
量測腳本 `/tmp/tf-bench.py`、`/tmp/tf-prefill.py`、`/tmp/tf-quick.py`（臨時，未入 repo）。

**Runtime test**：是（status／smoke／`cluster.py check`）。
**未驗證**：1M context 壓力、tool-call／structured output 長跑、node0 冷開機、
`gb10 restart` 在本 lane 的「只停未啟動」現象（已記錄、待查）。

### 2026-10-21（續） — A/B/C 驗證：restart 修正、27b/35b 回歸、1017 長上下文／併發／工具呼叫

**範圍**：使用者裁定「照順序都做」＝A（restart）→ B（27b/35b 回歸）→ C（1017 驗證，**限 C1**：維持 262144 契約，不做 1M）→ D（文件）。A、B、C 皆在 node0 實跑。

#### A. `gb10 restart`（commit `74ca594`）

- **未重現**原症狀：2026-10-20 的「只停未啟動」僅一次，boot log 已被下一次 boot 覆寫，無可回溯證據。因此修正改為「消除可疑時序 ＋ 失敗不得靜默」，並以本次實測到的兩個缺陷為依據。
- 實測缺陷：
  1. restart **停了兩次**（restart 自己 + 背景工作內的 `cluster-down`），boot log 出現
     `Error response from daemon: No such container` ×2、多花 ~20 s，正是「還沒停完就啟動」的窗口。
  2. kit launcher 早死**不會被發現**：`cluster-up` 只 `sleep 1` 就 poll `/health`，最長等到
     `HEALTH_TIMEOUT`（本 lane 1800 s）。而 launcher **正常**也會在 health 前 ~4 分鐘 exit 0，
     所以「行程還在不在」不能當失敗訊號。
- 修正：`gb10 restart` → `gb10-boot-cluster <p> --skip-down`；`cluster-up` 記錄 launcher 離開碼到
  `state/kit.<profile>.rc`，非 0 立即印 60 行 log 並 `exit 1`；`cluster-down` 對 kit lane 等容器
  **真的消失**（≤90 s）才返回；restart 對「job 立刻死」改為 `exit 1` + log tail。
- 驗證（node0）：`restart` ×2 = **335 s / 335 s** READY、`use` = **330 s** READY；每次 boot 僅 1 次
  stop、**0** 次 `No such container`；`gb10 smoke` HTTP 200 `HELLO-TP2-OK`。強制失敗
  （測試 profile `KIT_START=false`、`HEALTH_TIMEOUT=120`）→ **2 s** 內 `exit 1`（原行為會等滿 120 s）。
- 迴歸：27b/35b/deepseek 的 compose 渲染 sha256 **前後完全相同**
  （`0a3947c4…` / `d30753fb…` / `526b7868…`）。

#### B. 27b / 35b 回歸（自 2026-09-05 起首次實 boot）

| lane | READY | `gb10 smoke` | KV (node0) | `bench-c 1` | acceptance |
|---|---|---|---|---|---|
| 27b | **261 s** | 200 `HELLO-TP2-OK` | 3,188,624 tok | 34.5 tok/s | 25.0%（1.75 tok/step）|
| 35b | **380 s** | 200 `HELLO-TP2-OK` | 3,303,154 tok | 93.9 tok/s | 47.2%（2.83 tok/step）|

- 兩者都走 compose（`LAUNCH_STYLE="compose"`）；舊「走 docker-run 路徑」敘述是 2026-09-20 前的資訊，已修正。
- **假陽性教訓**：用 `/health` 200 判讀 lane 切換會踩到「舊 lane 還在服務」——本次 `gb10 use 35b`
  後 0 秒就量到 200，實際新 lane 還在載入。要以 `state/boot-ready.<profile>`（或 `gb10 wait`）
  為準，不能只看 health。

#### C. 1017 驗證（C1：262144 context / 8 seqs）

新 harness `scripts/bench-1017.py`（`prefill`／`conc`／`tools`／`soak`，輸出 JSONL 證據）。

| 項目 | `dsv41flash-tensorfold` | `dsv41flash-exl3-vllm` |
|---|---|---|
| cold prefill 128K / 200K / 255K | 1,085.6 / 1,066.5 / **1,029.3** tok/s | — / — / **1,250.1** tok/s |
| 併發 32K × C4 | 128,192 prompt tok / 147 s · **0 error** | 128,192 / 111 s · **0 error** |
| 併發 32K × C8 | 256,384 / 307 s · **0 error** | 未跑（時間考量） |
| `json_schema` 結構化輸出 | **20/20** | **10/10** |
| 單一 tool-call 且參數可解析 | **20/20** | **10/10** |

- 全部在 262144 硬限內：255,048 prompt tokens 可用、finish=length，無 400。
- **thinking 預設開啟的代價（重要）**：`max_tokens=256` 時 **2/20** 回合 `finish_reason=length`
  且 `content` 為空（reasoning 吃掉整個預算）。關掉 thinking 後 20/20，延遲由 ~5 s 降到 ~1 s。
  → 客戶端要嘛給 ≥1024 tokens，要嘛送 `chat_template_kwargs: {"thinking": false}`。
- **soak 2 小時**（混合：短問答／8K 長文／圖片，每 60 s 一輪）：**120 輪、0 failure**、
  中位每輪 **13.64 s**（短 0.15 s／8K 11.8 s／圖片 0.7 s）、`/health` **每輪皆 200**、
  無空回應、無 garble。證據：`docs/evidence/dsv41-1017-validation-2026-10-21/`
  （`c-soak.jsonl` 120 筆 `soak_round` + 1 筆 `soak_summary`、`soak.log`、prefill/conc/tools 各 lane）。
- 兩條 lane 的 **API key 一致**（都吃 `cluster.env` 最後一處 `export VLLM_API_KEY`）；
  `cluster.env` 前面有一行**被註解的**同名範例，任何解析器都必須「略過 `#`、後者覆蓋」。

#### D. 文件

- `handoff.md`「目前狀態」的 tag 由 `v1.7.0` 更正為 **`v1.8.0`**；`下一步` 的 27b/35b 與
  docker-run 敘述改成本次實測事實。
- `AGENTS.md` 新增三條 Facts：restart／kit 失敗語意、thinking 預設與 token 預算、`aeon` 對外 id 現況。
- `README.md`：1017 段補本次驗證表；Layout 補 `bench-1017.py`。

#### 待決 → 已裁定（2026-10-21）

1. **`aeon` 對外 id：已對齊並驗證。**
   - `dsv41flash-exl3-vllm`：node 側 kit `.env` 的 `SERVED_MODEL_NAME` 由
     `DeepSeek-v4.1-Flash-EXL3` 改為 **`aeon`**（改前備份 `.env.bak-20261021-134817`）；
     重啟後 `/v1/models` = `["aeon"]`、`model=aeon` **200**、回應 `model: aeon`、`gb10 smoke` 通過。
   - `dsv41flash-tensorfold`：伺服器本來就接受任意 id，`model=aeon` **200**（回應仍 echo
     `deepseek-flash`）；`/v1/models` 仍廣告 `deepseek-flash`（名稱寫死在上游 vendored 程式，
     無設定旋鈕，不為此改第三方碼）。兩個 id 都能用，對外請統一用 **`aeon`**。
   - repo 側兩條 conf 的 `SERVED_MODEL` 同步改為 `aeon`，`gb10 smoke`／`gb10 load` 因此也用 `aeon`。
2. **thinking 維持開啟（使用者裁定）**：對外服務不改；客戶端需 ≥1024 tokens 或自行
   `chat_template_kwargs: {"thinking": false}`。
3. 1M context（C2）依使用者裁定**不做**，維持 262144。
4. `state/` 在 `git status` 的 untracked 噪音：`.gitignore` 已由逐檔改為 `state/`（本次）。

#### 2026-10-21 A/B/C/D：session close Validation evidence

**範圍**：commit `74ca594`（restart／kit 修正）、`29ed5b0`（`scripts/bench-1017.py`）、
`7997257`（文件 + `aeon` 對齊 + 證據）。以下為 **2026-10-21 14:11 CST 重新執行**的可重現證據。

| # | 檢查 | 命令 | 時間／Duration | 結果 |
|---|---|---|---|---|
| 1 | Repo 同步閘門 | `scripts/check-git-sync.sh --block`（node0） | 14:11:10／**0.018 s** | **rc=0**（clean、0 ahead／0 behind） |
| 2 | Shell 語法 | `bash -n` × **22**（`bin/gb10`、`bin/gb10-single`、`scripts/cluster-*`、`cluster-common.sh`、`check-git-sync.sh`、`gb10-boot-cluster`、`cluster-profiles.d/*.conf`） | ／**0.036 s** | **0 failures** |
| 3 | Python 語法 | `python3 -m py_compile scripts/bench-1017.py` | ／**0.034 s** | **rc=0** |
| 4 | 叢集狀態 | `gb10 status` | ／**1.26 s** | **rc=0**：`ready`、image `deepseek41-tensorfold:1017`、health ready |
| 5 | Smoke | `gb10 smoke` | ／**0.87 s** | **rc=0**：`HELLO-TP2-OK` |
| 6 | 對外 id | `POST /v1/chat/completions` `model=aeon` | ／<1 s | **http=200** |
| 7 | 文件內容 | `grep` 檢查（`v1.8.0`／`SERVED_NAME=deepseek-flash` 殘留／`.gitignore` `state/`／evidence 檔數） | 14:11 | v1.8.0 ×4、殘留 **0**、`state/` 存在、evidence **9** 檔 |

**同日較早的實跑證據（本次未重跑，屬同日同 checkout 的完成證據，非重複宣稱）**

| 項目 | 觀察 |
|---|---|
| `gb10 restart` ×2（kit） | **335 s / 335 s** READY；每次 boot 僅 1 次 stop、**0** 次 `No such container` |
| `gb10 use`（kit） | **330 s** READY |
| `gb10 restart 27b`（compose） | **235 s** READY、`cluster-down skipped` 生效、smoke 200 |
| 27b / 35b boot | **261 s / 380 s** READY、smoke 200、KV 3,188,624／3,303,154、`bench-c 1` 34.5／93.9 tok/s |
| compose 渲染迴歸 | 27b `0a3947c4…`／35b `d30753fb…`／deepseek `526b7868…` **前後完全相同** |
| 1017 prefill 255K | TensorFold **1,029.3** tok/s；vLLM kit **1,250.1** tok/s |
| 1017 併發 32K C4／C8 | 0 error（C8 = 256,384 prompt tok／307 s） |
| 結構化＋tool-call | TensorFold 20/20＋20/20；vLLM kit 10/10＋10/10 |
| 2 小時 soak | **120 輪、0 failure**、中位每輪 13.64 s、`/health` 每輪 200 |
| `aeon` 對齊 | exl3 lane 重啟後 `/v1/models`=`["aeon"]`、`model=aeon` 200、smoke 200 |
| 強制 kit 失敗 | 測試 profile → **2 s** 內 exit 1（原為 120 s timeout 才報錯） |

**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
DGX OS（Ubuntu 24.04 系列）、Docker 29.2.1；live lane `dsv41flash-tensorfold`
（TensorFold 0.6.0、image `deepseek41-tensorfold:1017`、drafts off、thinking on）。

**Artifacts**：`docs/evidence/dsv41-1017-validation-2026-10-21/`（`c-soak.jsonl` 120 筆
`soak_round` ＋ `soak_summary`、`soak.log`、prefill／conc／tools／smoke JSONL）；
node0 `/tmp/sc-status.txt`、`/tmp/sc-smoke.txt`、`/tmp/sc-aeon.json`。

**Runtime test**：是（status／smoke／aeon probe；restart／boot／bench 見上表）。
**未驗證**：1M context（C2，使用者裁定不做）、node0 冷開機、`gb10 verify-models`
本次未重跑（沿用 2026-10-20 13:31 PASS）、TensorFold `/v1/models` 仍廣告
`deepseek-flash`（上游寫死，不影響 `aeon` 可用性）。

### 2026-10-21（續二）— 1017 兩條 lane 並列（無主/備）

**使用者裁示**：「兩條都要，並列到我現在的 `gb10` cluster 服務中」。明確**不做**「備」——
不設主/備、不加 `--force` 守門、不把任一條降為 placeholder、不排 fallback 演練。

**「並列」的正確語意（先講清楚，避免誤解）**：TP2 **所有** lane 都互斥，不是這兩條的特例——
每條都吃滿 2× GB10 且全部綁 `:1234`。程式層已強制：

- `scripts/gb10-boot-cluster`：任何 lane 啟動都是 `cluster-down` → `gb10-single free node0/node1`
  → `cluster-up`（`restart` 走 `--skip-down`，只停一次）。
- `bin/gb10 use|start`：`cluster_boot_alive()` 擋下第二個背景 boot
  （註解原文：*any cluster profile shares port 1234 + GPUs*）。

因此「並列」＝**兩條對等註冊、單一時間只有一條在線、`gb10 use` 互切**；不是同時服務。

**落地（repo 側）**

| 檔案 | 變更 |
|---|---|
| `cluster-profiles.d/dsv41flash-tensorfold.conf` | 補 `EXTRA_MODEL_DIRS=("${MODELS_BASE}/deepseek-v4.1-flash-1017-engram")` —— 與 exl3 lane 同一組 gate targets；packed Engram（`{head,worker}` 各 ~95 GiB）是由該來源生成、本身無 checksum 清單，故不逐檔雜湊。header 加註「peer lane, not primary/backup」 |
| `README.md` | 兩 lane 章節改「**兩條對等 lane（非主/備）**」；新增「對等地位」「選擇依據」兩條；「現役」定義為此刻在線的那條；頂部 2026-10-20 現況同步 |
| `AGENTS.md` | 新增 Fact：兩條 1017 為 peer lanes、互斥為全域規則、**禁止**加 fallback／主備欄位、kit lane 的 gate 是 `state/kit.<profile>.rc` + `/health`；profile tree 加註 |
| `handoff.md` | 移除「下一步」中失效的「場外試跑、暫不整合 `gb10`」；服務 lane 計數 7 → **9**（含兩條 1017） |
| `bin/gb10` | **未改** —— 兩條在六處白名單本來就對等（usage ×2、`PROFILES_BY_NAME`、`list`、`use\|start`、`restart`），`list` 是硬編碼文案，不引入角色標記 |

**驗證（本輪，Windows 中繼 checkout）**

| 檢查 | 命令 | 結果 |
|---|---|---|
| Shell 語法 | `bash -n cluster-profiles.d/{dsv41flash-tensorfold,dsv41flash-exl3-vllm}.conf` | 0 failures |
| Loader 解析 | `source scripts/cluster-common.sh; load_profile <p>` | 兩條皆 `LAUNCH_STYLE=kit`、`SERVED_MODEL=aeon`；tensorfold 現在也有 `EXTRA_MODEL_DIRS=…/deepseek-v4.1-flash-1017-engram`（與 exl3 相同） |
| Render 迴歸 | 對 7 條 compose lane（27b／35b／deepseek／deepseek-vision／deepseek-nvfp4／qwen38flash／mimo26flash）× rank0/1，比對 `build_vllm_args`＋`build_docker_env` 的 sha256（working tree vs `git archive HEAD` 的 pristine tree） | **IDENTICAL**（14 組 args／env 全同；本次未觸及任何 compose lane） |

**node0 實跑（2026-10-21，`17c79f5` 推上去之後）**

| 檢查 | 命令 | 結果 |
|---|---|---|
| Model gate（本 lane 首跑，含新增的 `EXTRA_MODEL_DIRS`） | `gb10 verify-models dsv41flash-tensorfold` | **PASS**：node0 checkpoint **52/52** ＋ `deepseek-v4.1-flash-1017-engram` **3/3**；node1 checkpoint ＋ Engram 同樣 PASS（兩節點 `all model checksums OK`） |
| Kit restart（無參數，走 `state/last-cluster-profile`） | `gb10 restart dsv41flash-tensorfold` | 14:45:29 起 → `state/boot-ready` **14:50:56 READY**＝**327 s**；kit stop 正常（`TP2 down complete`）、無 `No such container` |

- 對照：同一份 conf 在 `79d8ed6`（舊 conf，尚未有 `EXTRA_MODEL_DIRS`）首跑時只驗 52 檔 BODY
  —— 這正是本次補的缺口；`17c79f5` 之後 Engram 3 檔才進入 gate。
- 本機到 node0 的 `ssh -o BatchMode=yes` 仍 `Permission denied (publickey,password)`
  （私鑰受 passphrase 保護、Windows ssh-agent 為 Disabled），node 側步驟由維護者在 node0 執行。

**仍待（可選）**：`dsv41flash-exl3-vllm` 補 `bench-1017.py conc` C8×32K ＋ 短 soak，
讓兩條的驗證口徑一致（目前 C8×32K 與 2 小時 soak 只有 tensorfold 跑過）。

**未驗證**：1M context（使用者裁定不做，維持 262144）、TensorFold `/v1/models` 仍廣告
`deepseek-flash`（上游寫死，`aeon` 可用）。

### 2026-10-21（續三）— qwen38flash 對齊上游 `cd839d0b`（語言 draft 詞表）

**觸發**：定期上游查核。三個發現：① MiaAI-Lab 的 **TP1 vLLM** repo 已在 README 頂端掛「改用
TensorFold」公告；② **Dual vLLM** repo 最後 commit 仍停在 **2026-09-29**（411★），TP2 的 vLLM 主線
沒有被取代；③ 自我們 pin 的 `2c86a1d0`（09-27）之後，上游只有 5 個 commit，內容是
**7 個語言 65k draft 詞表 + `build_draft_vocab_extend.py`** 與 4 個 docs。

**Byte 對齊（2026-10-21 實測）**：10 個既有 vendored 檔在 HEAD（`cd839d0b`）上 **sha256 全部相同**
（`patch_ple_layer` `6cb1bb9d…`、`patch_modelopt_mxfp8` `adf72c59…`、
`patch_modelopt_fp8_block_moe` `20b5d81b…`、`patch_qsa_fp8_kv` `61b7fc7c…`、
`patch_checkpoint_config` `d727134c…`、`detect_ple_dtype` `03bccc51…`、
`patch_mtp_draft_vocab` `d5a85baa…`、`draft_vocab_en_code_47k` `20e36b6e…`、
`patch_block_drop` `ff368a20…`、`patch_determinism` `c8d3e5d8…`）→ **patcher 層零落差**。

**落地**

| 檔案 | 內容 |
|---|---|
| `patches/qwen38flash/draft_vocab_{es,zh,ja,de,pt,fr,ru}_en_code_65k.txt` | 7 檔（391–400 KB），byte-identical 自上游；47k 全量為底＋該語言 Wikipedia 排名 id |
| `patches/qwen38flash/build_draft_vocab_extend.py` | 4,564 B，重建工具（部署時不執行） |
| `cluster-profiles.d/qwen38flash.conf` | 新增 **`Q38_DRAFT_VOCAB`**（預設 `en_code_47k`；可選 `es/zh/ja/de/pt/fr/ru`）；未知值 **exit 2**；header pin → `cd839d0b` |
| `patches/qwen38flash/NOTICE.md` | pin 與 8 個新檔 sha256、語言詞表說明與上游量測 |
| `README.md` | pin、18 檔、`Q38_DRAFT_VOCAB` 用法與上游數字 |
| `scripts/bench-draft-vocab.py` | 新 A/B harness（見下） |

**設計決策**
- 檢查的是 **repo 來源檔**（`${REPO_DIR}/patches/qwen38flash/…`）而不是 `${STACK_DIR}/patches/…`：
  `cluster-up` 是**先 render 再 SYNC_DIRS**，staged 路徑在首次開機時還不存在。
- `unset _Q38_DRAFT_FILE`：避免同一 process 內連續 `load_profile`（`gb10 inspect` 等）殘留。
- 只影響 drafter：`compute_logits` 仍用完整 248,320 詞表，子集外的 draft 在驗證階段被拒 →
  **輸出位元不變**（上游以 `tools/exact.py` 的 drafted==serial 契約保證）。

**驗證（本機，Windows 中繼 checkout）**

| 檢查 | 結果 |
|---|---|
| `python -m py_compile scripts/bench-draft-vocab.py` | rc=0 |
| `bash -n cluster-profiles.d/qwen38flash.conf` | rc=0 |
| `load_profile qwen38flash`（預設） | mount = `…/draft_vocab_en_code_47k.txt`（與改動前**同一字串**） |
| `Q38_DRAFT_VOCAB=zh load_profile` | mount = `…/draft_vocab_zh_en_code_65k.txt` |
| `Q38_DRAFT_VOCAB=xx` | **rc=2**，印出合法值（fail-closed） |
| Render 迴歸：7 條 compose lane × rank0/1，比對 args＋env＋**mounts**（working tree vs `git archive HEAD`） | **全部 IDENTICAL**；qwen38flash mounts `478a311d…` 前後相同 |

**A/B 方法（`scripts/bench-draft-vocab.py`）**
- 兩臂只差 `Q38_DRAFT_VOCAB`；每臂在**同一個 boot** 內交錯量「目標語言（zh）」與「英文控制組」。
- `ignore_eos: true` + `max_tokens=400` → 每 stream 定長；`temperature=0, seed=0`；
  `chat_template_kwargs.enable_thinking=false`。
- 每個 cell 前後抓 `/metrics` 的 `spec_decode_*` counters → acceptance／AL／per-pos 差值；
  `compare` 子命令做**控制組正規化**（上游觀察同一設定的英文控制組跨 boot 散佈 49.4–64.0 tok/s，
  未正規化的單臂 tok/s 不是結果）。
- 判準：zh 各 C 的 normalized effect **≥ +10%**、英文控制組在噪聲內、`errors=0`；
  另抽 20 個中文 prompt 確認無亂碼／截斷。

**node0 runbook（待維護窗口；會拆掉現役 `dsv41flash-tensorfold`）**

```bash
cd ~/workspace/ai-gb10-cluster-runtime-manager && git pull
# arm A: 47k（預設）
gb10 use qwen38flash && gb10 wait qwen38flash && gb10 smoke
scripts/bench-draft-vocab.py run --label 47k --lang zh --reps 3 --out /tmp/q38-47k.jsonl
# arm B: zh 65k
Q38_DRAFT_VOCAB=zh gb10 use qwen38flash && gb10 wait qwen38flash && gb10 smoke
scripts/bench-draft-vocab.py run --label zh65k --lang zh --reps 3 --out /tmp/q38-zh65k.jsonl
scripts/bench-draft-vocab.py compare /tmp/q38-47k.jsonl /tmp/q38-zh65k.jsonl
```

開機後應確認：`docker inspect` 的 mount 指向目標詞表；`docker logs` 出現 drafter 詞表行
（`47149 of 248320` 或 `65536 of 248320`）。

**範圍外（已評估、暫不採用，2026-10-21）**：上游另有 `evict_page_cache.py`（GB10 page-cache
驅逐）、`memwatch.sh`（host 記憶體 watchdog）、`resolve_snapshot.py`（下載完整性）與 v0.30 專用
patch。判定為**非擊破性**、不引入：`resolve_snapshot` 已被 `gb10 verify-models` 覆蓋；
page-cache OOM 與統一記憶體凍結在我們這裡都沒有發生紀錄，而自動 watchdog 有誤殺健康服務的風險。
重新檢討的觸發條件寫在「定期檢討追蹤 #5」。

### 2026-10-21（續四）— qwen38flash draft 詞表 A/B：預設改 `zh`

**完整方法／數據／caveats：`docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`。**
兩臂只差 `Q38_DRAFT_VOCAB`；同一 boot 內交錯量中文目標組與英文控制組；
`ignore_eos` 定長 400 tok、`temperature=0 seed=0`、thinking off；acceptance 取
`/metrics` 前後差值；`--reps 6` 讓每個 C（含 C=1）都覆蓋 6 個 prompt。

| C | 47k zh tok/s | zh 65k | Δ | 47k accept | zh 65k accept |
|---|---|---|---|---|---|
| 1 | 27.66 | **44.50** | +60.9% | 15.9% | **49.3%** |
| 2 | 47.16 | **74.55** | +58.1% | 17.8% | **53.1%** |
| 4 | 75.05 | **112.53** | +49.9% | 22.7% | **52.4%** |
| 8 | 114.43 | **165.81** | +44.9% | 20.6% | **50.4%** |

英文控制組：42.3→43.8、78.6→73.5、91.3→108.7、151.6→133.3 tok/s（落在漂移帶內）。

**決策**：`cluster-profiles.d/qwen38flash.conf` 的 `Q38_DRAFT_VOCAB` 預設由
`en_code_47k` 改 **`zh`**；`Q38_DRAFT_VOCAB=en_code_47k` 可還原上游預設（英文流量為主時用）。
未知值仍在 `load_profile` 直接 `exit 2`。

**Caveats（寫進文件，勿只看標題數字）**
- 本 lane boot 漂移比上游宣稱的 ±12% 大：同 47k 設定、兩次開機的 normalized 為
  1.149 / 0.797 / 1.320 / 1.025（mean 1.073；第一次用的是修正前 harness，故視為**上界**）。
  zh 的效果在 4 格中 3 格超過上界，C4（1.259）在界內；**acceptance +30 pp 四格全正**才是主證據。
- 英文沒有變好，只是沒有可測的退步；英文為主請切回 47k。
- 本次是 2 boot A/B ＋ 1 組 A/A 漂移上界，不是 10-boot campaign。
- drafter 成本：65,536 ids、本 rank `60279`，draft `lm_head` shard 0.59→**0.29 GiB**/step（47k 為 0.22）。

**Harness 教訓（勿重犯）**：第一版（3 reps、不輪換 prompt）報「英文 C1 由 60.1 掉到 39.4 tok/s、
acceptance 74.8→38.7%」。那是**假訊號**：C=1 永遠送 `prompts[0]`，而英文 prompt 0 剛好是
高接受率樣本（同一 boot 其餘英文 prompt 只有 4–58%）。已修為每個 rep 輪換起點並在 JSONL
記 `prompt_start`；`--reps 6` 覆蓋全部 prompt。**任何 C=1 的單 prompt 數字都不能當控制組。**

**詞表完整性（本機解析，2026-10-21）**：7 個 65k 檔皆 **65,536 列、無重複、id 最大 248,076
（< 248,320）**，且 **47k 的 47,149 個 id 全部包含在內（missing=0）** → 語言檔是 47k 的嚴格
超集，這也正是「英文不可能被大候選集拖慢」的結構性理由。

**證據**：`docs/evidence/qwen38-draft-vocab-2026-10-21/`（4 個 JSONL，node0 與本機 sha256
一致；決策用 `-b` 那一對，舊的一對保留作為 harness 假訊號的證據）。

**上線（2026-10-21 18:56 CST，node0）**：`gb10 restart qwen38flash` 18:43:35 → **READY 18:56:01
（746 s）**；`docker inspect` mount = `…/patches/draft_vocab_zh_en_code_65k.txt`；drafter log =
`MTP draft vocab: 65536 of 248320 tokens (26.4%), 60279 on this rank of 2; draft lm_head shard
0.59 -> 0.29 GiB per draft step`；`gb10 smoke` HTTP 200 `HELLO-TP2-OK`；`gb10 status` = ready、
node0+node1 up、KV **3,546,998 tokens**；boot log 無 error／traceback。

#### 2026-10-21（續四）session close — Validation evidence

**範圍**：`e379f86`（預設 zh）、`35ed632`（詞表完整性）、`e9fc701`（三件補丁僅備註）、
`3b2eb8f`（證據）、`506b7a1`（上線紀錄）＋ 本次 `scripts/cluster-compose-verify` 的
`label=disable` 容忍修正（Compose v5 既有落差，非本 session 引入）。

| # | 檢查 | 命令 | 時間／Duration | 結果 |
|---|---|---|---|---|
| 1 | Repo 同步閘門（本機） | `scripts/check-git-sync.sh --block` | 21:32 CST／<1 s | **rc=0**（clean、0 ahead／0 behind） |
| 2 | Shell 語法 | `bash -n` × **32** | ／~3 s | **0 failures** |
| 3 | Python 語法 | `python -m py_compile scripts/bench-draft-vocab.py` | ／<1 s | **rc=0** |
| 4 | Render 迴歸 | 7 條 compose lane × rank0/1，`build_vllm_args`＋`build_docker_env`＋`EXTRA_MOUNTS` 的 sha256（working tree vs `git archive HEAD`） | ／6 s | 其餘 6 條**全同**；`qwen38flash` 僅 mounts 由 `478a311d…`→`1ac4988c…`（zh 詞表），符合預期 |
| 5 | 叢集狀態（node0） | `gb10 status` | 21:32 CST／1 s | **rc=0**：`ready`、node0+node1 up、KV **3,546,998 tokens**、health ready |
| 6 | Smoke | `gb10 smoke` | ／<1 s | **rc=0**：HTTP 200 `HELLO-TP2-OK` |
| 7 | 生效確認 | `docker inspect` mount ＋ `docker logs | grep 'of 248320'` ＋ `state/boot-ready.qwen38flash` | ／<1 s | mount=`…/draft_vocab_zh_en_code_65k.txt`；log=`65536 of 248320 tokens (26.4%), 60279 on this rank of 2; 0.59 -> 0.29 GiB`；`READY 2026-10-21 18:56:01`（restart 18:43:35 → **746 s**） |
| 8 | Compose 規格閘門（**修正前**） | `scripts/cluster-compose-verify qwen38flash` | ／4 s | **rc=1 FAIL**：`SecurityOpt label=disable (expect all of: <empty>)`，兩 rank 同 |
| 9 | Compose 規格閘門（**修正後**） | 同上（以 `scripts/cluster-compose-verify.tmp` 測，未動 tracked 檔） | 21:40:51 CST／2 s | **rc=0**：`PASS cluster-node0` ＋ `PASS cluster-node1`（compose spec == profile spec） |

**#8/#9 的根因與處置**：Compose **v5.0.2** 對任何 `ipc: host` 的 service 自動注入
`security_opt: ["label=disable"]`（本機以 `docker compose create` 最小重現：只加 `ipc: host`
即出現，只加 `network_mode: host` 不會）；所有 TP2 lane 都用 `ipc: host`，而本機
`docker info` 只有 apparmor+seccomp、`getenforce` 不存在 → 該標籤是 no-op。verifier 的
「profile 未宣告就必須為空」規則因此過時（屬 2026-10-08 subset-match 之後的**既有落差**，
不是本 session 的詞表改動造成）。修正＝在「非預期選項」判定前只剔除 `label=disable`
這一個 token，其他 daemon 額外選項仍會 FAIL；不改任何 profile 宣告（否則會動到全部 render）。

**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
Ubuntu 24.04.5（kernel 6.17.0-1032-nvidia）、Docker **29.2.1**、Compose **v5.0.2**；
lane `qwen38flash`（image `vllm/vllm-openai:qwen38-flash-next`、model
`qwen3.8-flash-next-nvfp4`、KV 3,546,998 tokens、`Q38_DRAFT_VOCAB=zh`）。

**Artifacts**：`docs/evidence/qwen38-draft-vocab-2026-10-21/`（4 個 JSONL ＋ README，sha256
兩端一致）；node0 `/tmp/sc-status.txt`、`/tmp/sc-smoke.txt`、`/tmp/sc-verify.txt`（修正前的
FAIL 記錄）、`/tmp/ccv-out.txt`（修正後 PASS）；boot log
`~/docker-stacks/logs/qwen38flash/boot-cluster.log`。

**Runtime test**：是（status／smoke／掛載與 drafter log／compose-verify 修正前後）。
**未驗證**：`gb10 verify-models qwen38flash` 本次未重跑（模型目錄未變更，上次 09-20 對齊時
PASS）；zh 預設的長時間 soak／多輪 agent chain 未跑；27b／35b／deepseek 未重啟（其 render
hash 與 HEAD 完全相同，屬靜態證據而非 runtime 證據）。

### 2026-10-15（續六）— 簡報產線定案：兩條獨立工作流 + 模型選擇查證（指南 rev 4）

**使用者指正**：我原本把「Z-Image Turbo 出草稿 → Qwen-Image 定稿」寫成一條混用管線，那是我的
假設而非事實。使用者指出 z-image 與 qwen-image **可以各自獨立成流程**，且 **Qwen-Image 2.1 的
t2i + edit 本身就是完整產線**。查證後確認使用者正確，已據此改寫指南 §10。

**查證結果（2026-10-15 網路）**

- Qwen-Image 系＝**文字準確度冠軍**：「posters, banners, UI mockups, product labels, social graphics」；
  「Nothing local renders text better」；Qwen-Image 2.1 = 同一份權重同時做生成與編輯（t2i + edit
  ＋remove-background 共用核心，**不需要第二個模型**）。
- Z-Image Turbo＝**速度與寫實**：6B 蒸餾、8 步、資料中心 ~2–3 s；強項寫實/人像/產物；評語「realism
  better, diversity narrower」。可信評測（diffusiondoodles）：「Text rendering is not as strong as
  Qwen Image or Flux.2. It will do the basics but **do not expect longer text to work**」。
- **混用管線只是零星說法，非主流做法**；主流建議是「用對的模型做對的事」。
- ⚠️ **有行銷比較頁聲稱「Z-Image Turbo lacks text rendering support entirely」＝錯的**（本機實測
  Z-Image 就生出了可讀的 headline）→ 這類比較頁可信度低，以本機 A/B 為準。

**本輪實測（node1）**

| 項目 | 結果 |
|---|---|
| Z-Image Turbo 草稿 1280×720（4 步）| **10 s**（RGB）|
| Z-Image Turbo 1920×1088（4 步）| **20 s**（RGB，**無 alpha**）|
| Z-Image 草稿 → Qwen-Image 2.1 **edit 定稿**（cfg 2.5, resolution 1440, EmptyLatent 1920×1088）| **100 s** → 1920×1088（RGBA）；版面保留、字重繪 |
| Qwen-Image 2.1 1920×1088 定稿 | 50 s（RGBA）|

可供肉眼比較的檔案（本機 `C:\Users\Sawaichi\Downloads\`）：`E_草稿_zimage_1920x1080.png`（Z-Image 同 prompt）
vs `F_定稿_qwen21_1920x1080.png`（Qwen 2.1 重繪）。

**交付**：指南 **rev 4** 新增 **§10 簡報產線**：§10.1 選模型對照表（附社群依據與「別信行銷比較頁」的提醒）、
**§10.2 Workflow A = Qwen-Image 2.1 t2i+edit 自成完整產線**（A1 草稿 1280×720 20 s → A2 定稿 A/B/C →
A3 用 edit 改字改版面 → A4 裁 1080p；全程同一模型、無切換成本）、§10.3 Workflow B = Z-Image Turbo 純影像
（含 union ControlNet 鎖版面、RGB 無 alpha 的限制）、§10.4 可選混用（已驗證但非標準）、
§10.5 1080p 16:9 裁切契約（渲 1920×1088 → 裁 8 列；PIL / ImageMagick / PowerShell 三種指令；
hero 模式 2752×1536 → 1935×1080 → 裁邊）、§10.6 批次與排程（單 GPU 序列化、**依模型分組**避免權重反覆載入、
10 張簡報 ≈ 10 分鐘 GPU 時間、可直接用的 python helper）、§10.7 一致性與可重現（記錄 prompt/seed/模式、
固定 style block 與負面詞、同一 seed family）、§10.8 交稿前 QA 清單。

### 2026-10-15（續七）— Z-Image「Base + Turbo」同家族配對 + 模型組合擴充框架（指南 rev 5）

**使用者指正（第二次）**：z-image / z-image turbo 本身也是「一個組合」——快速簡單純圖像時的另一個選擇；
不排除與 qwen-image 混用，但要看需求目的與工作流；且未來會擴充 FLUX.2 / Krea 2 / Ideogram 等別的
圖像生成路徑（目的不一定是簡報，也可能混用）。查證後全部成立，已改寫指南 §10.3 並新增 §11。

**Z-Image 查證重點**（ComfyUI 官方部落格 + 評測）

- **Base 與 Turbo 是同一個 6B 架構、共用同一個 text encoder（`qwen_3_4b`, lumina2）與 VAE（`ae.safetensors`），
  只差一顆 UNET**（Base = `z_image_bf16.safetensors`，Turbo = `z_image_turbo_bf16.safetensors`）。
- **Turbo**：4–8 步、**CFG 1**（官方 `guidance_scale 0.0`，**負面提示詞等於無效**；ComfyUI 只有 CFG>1 才會
  重新引入負面減除，並開始出現 Turbo 副作用）；**不同 seed 會生出很相似的圖**（已知缺點 → 草稿要多變 prompt）。
- **Base**：**30–50 步、CFG 3–5**（官方部落格原文）、細節/藝術上限更高、**seed 多樣性高**、**負面提示詞有效**、
  也是 LoRA 訓練的基礎；官方定位兩者為搭檔（*"Z-Image Base: A Partner for Z-Image Turbo"*）。
- **本機現況**：只有 `z-image-turbo-core` 與 `z-image-turbo-union-control` 兩個 profile，**沒有 base profile**，
  但藍圖 `Text to Image (Z-Image-Base)` 已內建並期待 `z_image_bf16.safetensors` → 要開 Base 只需**手動放一顆
  ~12 GB 的 UNET**（encoder/VAE 已共用），不需 .env profile。

**擴充框架（§11）**：定調「**每個家族都要能自成完整流程**（t2i + edit + turbo/lightning 變體共用核心）」，
跨家族混用**必須有理由**（鎖構圖、超解析、去背、風格轉移），不是預設。候選清單含實測下載量：
FLUX.2 Klein 4B **+2.8 GB**（最便宜的實質升級）、Krea 2 Turbo 13.16 GB／RAW 18.63 GB、Ideogram v4 NVFP4
21.91 GB、Qwen-Image 2512 Lightning 31.76 GB、Mage-Flow Edit Turbo 17.46 GB、Z-Image Base ≈12 GB（單顆 UNET）、
FLUX.2 Dev（**只有藍圖、無 profile** → 手動放檔）；另註明 LTX-2.5 是 `gated`（需一次性授權）。
並寫入「新增家族的六步程序」（plan_downloads 乾跑 → 改 node1 `.env` → 重啟（下載期間 `:8188` 是關的、
約 8 MB/s）→ 驗證 `/object_info` → 實測一張 → rsync 鏡像回 node0）與選型對照表。

### 2026-10-22 — `qwen38fn-nvfp4` 上線（TensorFold TP2，第二引擎；與 `qwen38flash` 對等）

**完整記錄：`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`（含兩次踩坑、驗收表、A/B caveats）。**
此處只留交接重點。

- **新 lane `qwen38fn-nvfp4`**（`cluster-profiles.d/qwen38fn-nvfp4.conf`，
  `LAUNCH_STYLE="kit"`）：與 vLLM 版**共用同一份** `~/docker-stacks/models/qwen3.8-flash-next-nvfp4`
  （`nvidia/Qwen3.8-Flash-Next-NVFP4` @ `fc694b54`，25 檔 / 124 GiB，兩節點既有，**零下載**）。
  **對等 lane、無主/備**（比照 1017），`gb10` 六處白名單對等。
- **Kit**：`~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4/`（改名後；當時為 `mia-TensorFold-qwen38flashNext/`）= 上游 clone 釘 **`f8287ef40319`（v1.1）**
  ＋ `.env`（600）。`./start.sh` / `./stop.sh`，container `qwen38-fn-tf`（兩 rank 同名）。
  **沒有 compose**（kit lane 的設計；rank1 需要 rank0 的 rendezvous 與相同 argv）。
- **Image**：`ghcr.io/miaai-lab/qwen3.8-flash-dual-dgx-sparks-tensorfold:zig-db28187-f3e1300f4f62`
  （`sha256:e188128d…e18c`，arm64，壓縮 10.6 GiB）。只在 node0 拉，`docker save | ssh` 走 CX7
  （兩端 `RootFS.Layers` sha256 相同；`.Id`/`.Size` 差是 overlay2 vs containerd 的既有現象）。
- **參數**：`CONTEXT=262144`（YaRN off）、`PARALLEL=8`、`KV fp8`、vision on、drafts on、thinking on、
  `:1234` + `aeon` + 同一把 `VLLM_API_KEY`（`TENSORFOLD_API_KEY`；無 key = 401）。
  boot log 實測 **sequence memory 33.33 GiB**（528 B/position/layer）。
- **兩個坑（都已修）**：
  1. `cluster-up` 的 kit 前置檢查只看 conf 的 `IMAGE` 字串在不在 → 拉完要**同時** tag
     本地 `tensorfold-qwen38fn:zig-db28187` 與 registry ref，否則 boot 直接 die。
  2. 權重必須在**容器內**解析：`start.sh` 把 `HF_CACHE` 掛到 `/root/.cache/huggingface`，
     所以橋接要 `HF_CACHE=~/docker-stacks/models` ＋**相對** symlink
     `models/hub/models--nvidia--…/snapshots/fc694b54… -> ../../../qwen3.8-flash-next-nvfp4`
     （絕對 symlink 在容器內斷鏈 → `is neither a directory nor a Hugging Face repo id`）。兩節點都要建。
  3. `prepare.sh` 在現役 lane 旁邊跑時必須 `MEM_CHECK=0 PULL=0 HF_HUB_OFFLINE=1`
     （節點 MemAvailable 剛好在 10 GiB floor；不可讓 node1 走 WAN；不可觸發 124 GiB 重下）。
- **驗收（2026-10-22 00:19 CST，全過）**：`gb10 status` ready、`state/kit.qwen38fn-nvfp4.rc=0`、
  `/v1/models` = `aeon`、無 key 401、`gb10 smoke` 200 `HELLO-TP2-OK`、`tools/toolcheck.py` 3/3、
  `tools/prompt_reuse.py` PASS（99.3% 快取）、`tools/exact.py` PASS（drafted == serial == concurrent）、
  `tools/needle.py 200000` found、vision 正確描述 `carrots.jpeg`、`bench-mm` C1 52.5 / C8 230.1 tok/s。
- **同 session A/B（同 payload）**：decode 固定 400 tok C1/C2/C4/C8 =
  **55.0 / 82.5 / 150.3 / 287.2**（TF）vs **40.6 / 42.0 / 89.5 / 157.6**（vLLM，現行 zh 詞表 + determinism）；
  cold prefill 32K/131K/261K = **3,465 / 3,240 / 2,989** vs 2,770 / 2,809 / 2,559；
  cold boot → `/health` **1 分 53 秒** vs **13 分 58 秒**。
  → **decode +35.5~+96.4%、prefill +15~25%、開機快 7.4×**，且 image 是 registry（免自建）。
- **現役＝`qwen38fn-nvfp4`**（僅表示此刻在線）。回滾 `gb10 use qwen38flash`（冷啟約 14 分）。
- **尚未做（下次）**：`tools/long_context.py`（128k/256k × 5 深度）、長時間 soak
  （開 `TF_FLASHNEXT_GRAPH_LOG=1` 觀察 v1.1 的 CUDA-graph graceful degrade）、8 併發 prefill。

#### 2026-10-22 session close — Validation evidence

**範圍**：`b37642c`（profile + `bin/gb10` 六處）、`9016ff7`（文件）。部署本體與量測在同一 session 完成。

| # | 檢查 | 命令 | 時間 | 結果 |
|---|---|---|---|---|
| 1 | Image 存在與身分 | node0 `docker pull` by digest、`docker image inspect` | 23:16 CST | digest `sha256:e188128d…e18c`、`tf.patches=f3e1300f4f62`、`tf.kernels=present`、arm64、24.7 GB |
| 2 | 兩節點 image 內容一致 | `RootFS.Layers` sha256、`docker run … test -x /opt/tensorfold/native/bin/tensorfold-native` | 23:25 | **相同** `b0fd0ee0…`；binary present（`.Id`/`.Size` 差異＝overlay2 vs containerd，已知） |
| 3 | Checkpoint 閘門 | `MEM_CHECK=0 PULL=0 HF_HUB_OFFLINE=1 ./scripts/prepare.sh` | 23:27 | **PASS**：`qwen4_exp, modelopt MIXED_PRECISION, 299545 tensors in 11 shards`；worker 零傳輸 |
| 4 | Lane 註冊 | node0 `bash -n`、`load_profile`、`bin/gb10 list` | 23:28 | style/dir/start/stop/containers/port/model 全部正確 |
| 5 | Boot | `gb10 use qwen38fn-nvfp4` ×3 | 23:47:53 → 23:49:38（**1m45s**）；00:16:28 → 00:18:21（1m53s） | `state/kit.qwen38fn-nvfp4.rc=0`、`/health` 200 |
| 6 | 對外契約 | `/v1/models`、無 key 401、`gb10 smoke` | 00:19 | `aeon`、**401**、`http=200 HELLO-TP2-OK` |
| 7 | Decode（變動/固定） | `bench-c 1/2/4/8 400`、`BENCH_IGNORE_EOS=1` | 00:00–00:20 | 59.5/111.1/174.7/293.9；固定 55.0/82.5/150.3/287.2，0 error |
| 8 | Prefill | `BENCH_COLD=1 bench-ctx 32k/131k/261k` | 00:14 | 3,465 / 3,240 / 2,989 tok/s |
| 9 | Vision | `bench-mm 1 1/8 400` + 自建描述請求 | 00:15 | C1 52.5 / C8 230.1 tok/s、0 error；描述 `carrots.jpeg` 正確 |
| 10 | 工具/重用/決定性/長文 | `tools/toolcheck.py`、`prompt_reuse.py`、`exact.py`、`needle.py 200000` | 00:13–00:15 | 3/3、PASS 99.3%、PASS（drafted==serial==conc）、found yes |
| 11 | A/B 對照 | 同 harness 切回 `qwen38flash` 再量一次 | 00:00–00:12 | vLLM 40.6/42.0/89.5/157.6（decode）、2,770/2,809/2,559（prefill）、boot 13m58s |
| 12 | Repo 同步閘門 | 本機 `git status`、node0 `check-git-sync.sh --block` | 00:30 | clean；**rc=0** |
| 13 | Shell 語法 | node0 `bash -n`（21 支） | 00:30 | **0 failures** |
| 14 | 收尾狀態 | `gb10 status` + `gb10 smoke` + `state/kit.*.rc` | 00:31 | `ready`、node0+node1 up、200 `HELLO-TP2-OK`、rc=0 |

**Runtime test**：是（完整 boot ×5、decode/prefill/vision/tools/long-context）。
**未驗證**：`tools/long_context.py` 的多深度檢索、長時間 high-concurrency soak（`TF_FLASHNEXT_GRAPH_LOG=1`）、
8 併發 prefill、1M/YaRN（刻意不啟用）；`gb10 verify-models` 對此模型目錄只會 WARN（無 `SHA256SUMS`，與 vLLM lane 相同）。
**Artifacts**：node0 `~/docker-stacks/logs/qwen38fn-nvfp4/{image-pull,image-transfer,prepare,kit,boot-cluster}.log`、
`/tmp/bcf.*.txt`、`/tmp/bctx.*.txt`、`/tmp/vllm_bcf.*.txt`、`/tmp/vllm_bctx.*.txt`；
repo `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`。

#### 2026-10-22（後續）— 多深度檢索 + 20 分鐘 soak（§9 補驗）

- **`tools/long_context.py`**（`--max-tokens 512`、seed 1）：32k/128k/256k needles **5/5 exact**、
  32k/128k kv **8/8 exact**；256k kv 因 harness 自己把 prompt 做到 275,135 tok 而被引擎**正確 400 拒絕**
  （無截斷），改跑 **240k kv → prompt 257,814、8/8 exact、prefill 91.0 s（≈2,833 tok/s）**；
  512k/1M 由工具判定超出 262,144 窗而 skipped。合計 **exact 31/31（＋8/8）**。
- **Soak（新工具 `scripts/bench-soak.py`）**：C=8、1200 s、thinking on、max_tokens 512，
  mixed short/3k/12k prompt + 每 10 個請求一次 exact-token probe →
  **893 requests、0 errors、0 probe mismatch**、242,651 completion tok、**199.9 tok/s**、
  p50 8.31 s／p95 22.68 s（全程不漂移）；223 筆 `truncated` 全是 thinking 吃掉 512 預算
  （`finish_reason=length` + 空 content，符合既有 thinking 契約，不是錯誤）。
- **CUDA graph**：`TF_FLASHNEXT_GRAPH_LOG=1` 兩 rank 都帶；**統計只出現在 rank1（node1）的 docker log**：
  `graphs after 8300 captures (shared): … 8300 instantiated`、**0 次失敗**、無 `CUDA_ERROR_NOT_PERMITTED`。
  → v1.1 的 graph 修復在本 cluster 站得住。**下次查 graph 要讀 node1，不是 kit.log。**
- Soak 後回歸：`bench-c 8` **283.0 tok/s**（前 287.2，−1.5% 噪聲內）、smoke 200、`/health` 200、
  KV pool 33.18 GiB、記憶體 36/39 GiB available。
- 證據檔（node0）：`~/docker-stacks/logs/qwen38fn-nvfp4/{long_context.log,long_context-2026-10-22.json,long_context-240k-kv.json,soak.log,soak-2026-10-22.jsonl}`。

#### 2026-10-22（後續）session close — Validation evidence（soak／long_context／FP4-Local 查證）

**範圍**：`a4365ba`（新增 `scripts/bench-soak.py`）、`657bc3f`（§9 證據 + README/AGENTS/handoff）、
`6d4ebba`（FP4-Local 查證結案，文件）。本輪**只新增了一支 benchmark 工具與文件**，lane 設定未變
（僅在 08:29 以 `gb10 restart` 帶上 `TF_FLASHNEXT_GRAPH_LOG=1`）。

| # | 檢查 | 命令 | 時間 | 結果 |
|---|---|---|---|---|
| 1 | 多深度檢索 | `tools/long_context.py --sizes 32k,128k,256k,512k,1M --tests needles,kv` | 08:31–08:35 CST／~4 min | **exact 31/31、present 31/31**；32k/128k/256k needles 各 5/5、32k/128k kv 8/8；256k kv **HTTP 400（harness 自身 prompt 275,135 tok > 262,144）**；512k/1M skipped |
| 2 | 近硬限 kv（補跑） | `tools/long_context.py --sizes 240k --tests kv` | 08:56–08:58 | **8/8 exact**、prompt 257,814 tok、prefill 91.0 s（≈2,833 tok/s）、rc=0 |
| 3 | 20 分鐘高併發 soak | `scripts/bench-soak.py --concurrency 8 --duration 1200 --max-tokens 512 --thinking on` | 08:59:19–09:19:33／**1214 s** | **893 req、0 errors、0 probe mismatch**、242,651 tok、199.9 tok/s、p50 8.31 s／p95 22.68 s；223 `truncated` 全為 thinking 吃滿 512（`length` + 空 content，契約行為） |
| 4 | CUDA graph（v1.1 修復） | `TF_FLASHNEXT_GRAPH_LOG=1`；node1 `docker logs qwen38-fn-tf` | soak 期間 | `graphs after 8300 captures … 8300 instantiated`、**0 次失敗**、無 `CUDA_ERROR_NOT_PERMITTED`／traceback；**統計只出現在 rank1（node1）**，`kit.log` 無 |
| 5 | Soak 後回歸 | `BENCH_IGNORE_EOS=1 bench-c 8 400`、`gb10 smoke`、`/health` | 09:20 | **283.0 tok/s**（soak 前 287.2，−1.5% 在噪聲內）、smoke 200 `HELLO-TP2-OK`、health 200、KV pool 33.18 GiB、MemAvailable 36/39 GiB |
| 6 | FP4-Local 查證（doc-only） | 讀 HF model card／tree、single+dual 兩個 recipe 的 `config.sh` 與 `patches/` | 09:40–09:55 | **dual 不支援**：`QUANT` 只收 `nvfp4|int4ar`、patches 只到 0009；NVIDIA-FP4 支援在 single 的 `0011/0012`；checkpoint 95.2 GiB／載入 81 GiB（單 Spark 設計）。**Runtime test = N/A（本次只查證，未下載、未啟動）** |
| 7 | Repo 同步閘門 | 本機 `git status`、node0 `check-git-sync.sh --block` | 09:55:47 | clean、in sync；**rc=0** |
| 8 | Shell／Python 語法 | node0 `bash -n` ×21、`python3 -m py_compile scripts/bench-soak.py scripts/bench-draft-vocab.py` | 09:55 | **0 failures**、**rc=0** |
| 9 | 收尾狀態 | `gb10 status`、`/health`、`gb10 smoke`、`state/kit.*.rc` | 09:55 | `ready`、200、`HELLO-TP2-OK`、**rc=0**、兩節點 `qwen38-fn-tf Up About an hour`、lane=`qwen38fn-nvfp4` |
| 10 | 機密掃描 | repo 內 node 登入密碼字串／`TENSORFOLD_API_KEY=`／`Bearer <token>` | 09:55 | **無**（僅既有文件中的 `${H3_API_KEY}` 模板佔位）；key 只存在 node 側 `.env`（600） |

**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；Ubuntu 24.04.5、
Docker 29.2.1；lane `qwen38fn-nvfp4`、image `tensorfold-qwen38fn:zig-db28187`
（digest `sha256:e188128d…e18c`）、engine TensorFold `db281878` + patches 0001–0009、
checkpoint `nvidia/Qwen3.8-Flash-Next-NVFP4` @ `fc694b54`。

**Artifacts**：node0 `~/docker-stacks/logs/qwen38fn-nvfp4/`
（`long_context.log`、`long_context-2026-10-22.json`、`long_context-240k-kv.json`、`soak.log`、
`soak-2026-10-22.jsonl`、`kit.log`、`boot-cluster.log`）；repo
`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §9。

**未驗證**：8 併發 prefill（仍只有單請求）；soak 僅 20 分鐘（未做 >1 h）；1M／YaRN（刻意不啟用）；
FP4-Local 未下載／未在 dual 引擎試跑（依查證結論不做）；`gb10 verify-models` 對此模型目錄仍只會 WARN（無 `SHA256SUMS`）。

### 2026-10-22（續二）— README v2 重構 + `v2.0.0`：session close Validation evidence

**範圍**：純文件重構（`README.md` 重寫、新增 `docs/BENCHMARKS.md`、舊版封存
`docs/_archive/README_ARCHIVE_2026-10-22.md`、`handoff.md`／`AGENTS.md` 各一段更新）。
**未修改** `bin/`、`scripts/`、`cluster-profiles.d/`、`runtimes.d/`、`patches/`。

**起點的事實校正（本次順手修掉的三個錯誤）**：

1. 舊 README 兩處「現役」互相矛盾（line 18 寫 `dsv41flash-tensorfold`、line 90 寫
   `qwen38fn-nvfp4`）。→ 以 node0 實測釘死為 `qwen38fn-nvfp4`。
2. 舊 README 說 image/video runtime「ComfyUI / MiniMaxH3」仍在範圍內 —— `minimaxh3` 已於
   2026-10-14 退役。
3. 舊 `state/last-cluster-profile` 說明列的 profile 清單缺 tensorfold 與 1017 兩條。

**現況實測（2026-10-22 10:30–10:35 CST，node0 + API）**：

| # | 檢查 | 命令 | 結果 |
|---|---|---|---|
| 1 | 對外健康 | `GET http://192.168.23.215:1234/health` | **200** `{"status":"ok"}`；`Server: TensorFold`（→ 引擎族為 TF） |
| 2 | 金鑰契約 | `GET /v1/models`（無 key） | **401**（正確） |
| 3 | lane 身分 | node0 `state/last-cluster-profile`、`state/boot-ready.*`、`state/kit.*.rc` | `qwen38fn-nvfp4`；`2026-10-22 08:31:09 READY`；`rc=0` |
| 4 | 在線容器 | node0 `docker ps` | 只有 `qwen38-fn-tf`（Up 2 hours）→ 同時僅一條 TP2 lane |
| 5 | `gb10 status` | node0 `~/bin/gb10 status` | `ready`、node0 up · node1 up、image `tensorfold-qwen38fn:zig-db28187`、`/v1/models` = `aeon` |
| 6 | lane 清單 | node0 `gb10 list` | 10 條服務 lane ＋ A/B-only `deepseek-nvfp4-tune`（與 README §2.2 一致） |
| 7 | repo 同步 | node0 `git status -sb` | `## main...origin/main`、HEAD `d7a1d17`（＝本機） |
| 8 | 節點側佈局 | node0 `ls ~/docker-stacks`、`du -sh` | 16 個目錄；`anemll-dspark-vllm-gx10{,-miaFlaver,-miaFlaver-tune}` 與 `eugr-spark-vllm-b12x-tune` 各 ≤24 檔（staging，非服務）；`x00byte-TensorFold-dsv41flash` **190 GB**；磁碟 `2.3T used / 1.2T avail / 66%` |
| 9 | 連結檢查 | README／BENCHMARKS 全部相對連結 `Test-Path` | **0 missing**（21＋1 條） |
| 10 | 版面檢查 | fences 成對、無 triple blank、行數 | README **435 行**、BENCHMARKS **450 行**、fences 10/0 |
| 11 | 殘留字串 | `MiniMaxH3`、`做法 B`、`_backup/`、`2026-10-20 現況` | README 內 **0 命中**（僅 §10 表格以「已評估、未採用」保留歷史決策） |
| 12 | 機密掃描 | repo 內 `VLLM_API_KEY=` 實值、node 密碼字串 | **0 命中**（僅 `${H3_API_KEY}` 等既有模板佔位） |

**後續補測（2026-10-22 11:20 CST，現役 `qwen38fn-nvfp4`）**：因 README §2.2／§2.3 改為顯示完整
C1…C8，對現役 lane 補跑全掃（`BENCH_IGNORE_EOS=1 bash scripts/bench-c.sh <1..8> 400`）：
**55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4 tok/s**，8 格 `any_errors=0`（wall 7.2–11.3 s）。
與 00:00 A/B 的四格（55.0 / 82.5 / 150.3 / 287.2）差 **+0.9 / +9.8 / +0.4 / −1.0 %**，在本 lane 的
boot 漂移帶（normalized 0.80–1.32）內。證據：`~/docker-stacks/logs/qwen38fn-nvfp4/bench-c-full-2026-10-22.txt`。
**補測 C3/5/6/7（2026-10-22 11:20–12:58 CST，六次 lane 切換後已還原現役）**：

| lane | 協定 | C1…C8（tok/s） | `gb10 use` → `/health` |
|---|---|---|---|
| `qwen38fn-nvfp4`（現役，還原） | `ignore_eos` 400、預設取樣 | 55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4 | 1m50s |
| `mimo26flash` | `ignore_eos` 400、預設取樣、**warm** | 29.3 / 36.2 / 44.0 / 55.9 / 59.6 / 61.6 / 58.5 / 63.1 | **17m06s** |
| `dsv41flash-exl3-vllm` | `ignore_eos` 250、temp 0、**thinking off** | 23.8 / 36.1 / 46.2 / 63.9 / 60.0 / 87.8 / 82.2 / 90.2 | **6m25s** |
| `dsv41flash-tensorfold` | 同上 | 41.9 / 64.1 / 74.7 / 109.4 / 123.4 / 137.5 / 158.4 / 158.9 | **5m45s** |
| `27b` | `ignore_eos` 400、預設取樣、**warm** | 41.0 / 57.2 / 82.8 / 91.1 / 101.0 / 144.2 / 131.7 / 170.3 | **4m10s** |
| `35b` | 同上 | 125.5 / 221.4 / 290.6 / 311.9 / 355.4 / 387.7 / 414.0 / 471.8 | **6m26s** |

全部 8/8 格 `any_errors=0`。`mimo26flash` 冷啟第一發 C1 僅 **9.1**（JIT/compile 未熱、wall 44 s），
正式數列取 warm（先丟一發）。1017 的 C1/C2 與 10-20 記錄吻合，但 **C4/C8 高 24~32 %**——10-20 那次
未記錄 `ignore_eos`/`max_tokens`，故列為**待複驗、不宣稱效能改善**。27B/35B 與 09-19 舊記錄
（`MAX_TOKENS=2048`、非定長）比：**C8 吻合**（27B 170.3 vs 172.7、35B 471.8 vs 416.4），
**C1 較低**（41.0 vs 46.1、125.5 vs 120.6）＝定長 400 tok 下 prefill 佔比不同，非回歸。
證據：node0 `~/docker-stacks/logs/{mimo26flash,dsv41flash-exl3-vllm,dsv41flash-tensorfold,27b,35b}/bench-c-full-2026-10-22*.txt`。

**單節點補測（2026-10-22 13:32–13:55）＋ 修掉一個 false-READY**：使用者要求補 27B/35B 單節點 C5/C6/C7。
過程中發現 **`gb10-single use node0 27b` 在 TP2 kit lane 在線時根本沒拆 TP2**：`tp2_active()` 只比對 compose 的
`cluster-node0`，而 kit lane（`qwen38-fn-tf` 等）刻意沒有 compose → 判定「TP2 不在」，27b 容器與 TP2 並存，
`:1234` 仍由 TP2 回應 → boot **1 秒後**就寫 READY、`gb10-single status` 顯示 READY，但 `/v1/models` 還是
`owned_by: tensorfold`（假 READY）。**已於 `91ab20c` 修好**：① `tp2_active()` 改為資料驅動——除 `cluster-node0`
外再比對 `cluster-profiles.d/*.conf` 的 `KIT_HEAD_CONTAINER`/`KIT_WORKER_CONTAINER`；② `ensure_tp2_down()`
收 `HEALTH_URL`，拆完後若端點仍回應就 **fail closed** 拒起。驗證：同情境會先印 `TP2 down complete` 再 boot，
容器 `aeon-vllm-27b` 真的 Up，vLLM log 顯示 TP1／dflash n=7／prefix caching False。

| lane | C1…C8（400 tok、warm） | boot |
|---|---|---|
| 27B single（node0） | 22.3 / 33.3 / 45.4 / 61.2 / 59.3 / 69.1 / 76.2 / 101.2 | **5m43s** |
| 35B single（node0） | 93.5 / 160.4 / 187.9 / 204.3 / 230.7 / 257.7 / 304.2 / 346.6 | **7m06s** |

8/8 格 `any_errors=0`。cluster/single C8 比：27B **1.68×**、35B **1.36×**。現役已還原（13:55:21 READY、
`qwen38-fn-tf` Up、`/health` 200）。證據：`~/docker-stacks/logs/{27b,35b}/bench-c-single-2026-10-22.txt`。

#### 2026-10-22 session close — Validation evidence（README v2、全 lane 全掃、false-READY 修復）

**範圍**：`cca549d`（archive）→ `85ae333`（README v2 ＋ `docs/BENCHMARKS.md`）→ `16be3d0`（tag 對照）
→ `cce0986`（密碼 redact）→ `bc97349`／`fb23bbf`／`01cac68`／`fb6a60c`／`91ab20c`／`2a29ec4`。
版本 **`v2.0.0`**（annotated tag `7e3e80f` → commit `85ae333`；兩 remote 各一 Release）。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | Repo 狀態 | 本機 `git status --short --branch`、`git diff --stat origin/main` | 14:05 | **clean、與 origin 零差異** |
| 2 | Shell 語法 | node0 `bash -n`（22 個 `#!/usr/bin/env bash` 檔） | 14:08 | **checked=22 failures=0** |
| 3 | Python 語法 | node0 `python3 -m py_compile scripts/*.py` | 14:08 | **rc=0** |
| 4 | 同步閘門 | node0 `bash scripts/check-git-sync.sh --block` | 14:08 | **rc=0** |
| 5 | 現役 lane | node0 `gb10 status` | 14:08 | `ready`、node0 up · node1 up、image `tensorfold-qwen38fn:zig-db28187` |
| 6 | 對外契約 | `curl /health`、無 key `curl /v1/models` | 14:08 | **200** / **401** |
| 7 | Smoke | `gb10 smoke` | 14:08 | **`HELLO-TP2-OK`**（46 completion tok，含 37 reasoning） |
| 8 | 單節點狀態 | `gb10-single status node0` | 14:08 | 27b／35b／comfyui-jdaln 全 **inactive**（無殘留） |
| 9 | 容器 | `docker ps` | 14:08 | 僅 `qwen38-fn-tf` Up 14 min（單一 TP2 lane） |
| 10 | Benchmark 證據 | `ls ~/docker-stacks/logs/*/bench-c-*2026-10-22*.txt` | 14:08 | **8 檔**（mimo 另有 `-warm`） |
| 11 | 機密掃描 | `git grep 20040401` | 14:08 | **0 檔命中**（HEAD 已 redact；歷史仍有，見 `cce0986`） |
| 12 | 連結檢查 | README／BENCHMARKS 相對連結 `Test-Path` | 14:05 | **0 missing**（21＋1） |
| 13 | 版面 | 行數／code fence | 14:05 | README **462 行**、BENCHMARKS **512 行**、fences 10／0 |

**Runtime test：是（非 N/A）** —— 本輪改了 `bin/gb10-single`（kit lane 偵測 ＋ fail-closed）與
`scripts/bench-c.sh`（`BENCH_THINKING`），並以 **8 次 lane 切換**實跑驗證
（TF 現役 → mimo → exl3 → TF1017 → 27b → 35b → 27b single → 35b single → TF 現役），每次 `any_errors=0`；
單節點路徑另觸發過 bug 情境並於修復後重測。
**DUT／環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；Ubuntu 24.04.5、
Docker 29.2.1；現役 lane `qwen38fn-nvfp4`（image `tensorfold-qwen38fn:zig-db28187`，digest `e188128d…`）。
**Artifacts**：node0
`~/docker-stacks/logs/{27b,35b,qwen38fn-nvfp4,mimo26flash,dsv41flash-exl3-vllm,dsv41flash-tensorfold}/bench-c-*2026-10-22*.txt`；
repo `docs/BENCHMARKS.md`、`docs/_archive/README_ARCHIVE_2026-10-22.md`。
**未驗證**：① 1017 的 C4/C8 與 10-20 記錄差 24–32 %，未用同一協定複驗；② `gb10-single` 的 **node1** 路徑
（本次只測 node0）未重跑；③ 27B/35B 的 245k prefill 未重測（沿用 09-19 值）；④ 本輪是量測＋文件，
未做長時間 soak；⑤ `v2.0.0` 之後的 commit（bench 表格、全掃、bug fix）**尚未發新版本**。

**會後狀態（16:50 CST）**：使用者於 **16:44** 以 `gb10 use dsv41flash-tensorfold` 切換（**非本 session 操作**，
boot 期間 `status: loading`、`health=000` 屬正常），**16:50** `/health` 200、`state/kit.dsv41flash-tensorfold.rc=0`、
容器 `deepseek-v4.1-flash-1017-tensorfold` Up。因此上表第 5 列（現役 `qwen38fn-nvfp4`）是 **14:08 當時**
的狀態；README §1 已改為「**現役一律以 `gb10 status` 為準**」＋時間戳，避免再度變成過期資訊。

**工具改動**：`scripts/bench-c.sh` 新增 `BENCH_THINKING=off|on`（opt-in）。未設時 payload
**byte-identical**（node0 以 jq 生成兩種 payload 比對相同，且 `bash -n` 0 failure）——這是必要的，
因為 1017 兩條 lane 的 profile 預設 thinking ON（effort 75），其 decode 協定是 thinking off。

**版本對照**：`v1.9.0` → `d7a1d17`；**`v2.0.0` → `85ae333`**（annotated tag object `7e3e80f`；兩 remote 各一個 Release，
Forgejo `id=27`、GitHub `id=420256184`）；**`v2.1.0` → `bf75e07`**（annotated tag object `2a322d1`；Forgejo `id=28`、
GitHub `id=420500651`）。三個 Release 的 body 都與 tag message 逐字相同、`draft=false`；兩邊 Release 清單
皆為 **17 個**（`v1.0.0`…`v2.1.0`），tag 集合一致。
**Runtime test**：N/A（純文件；未重啟任何 lane，現役 lane 全程未中斷）。
**未驗證**：README 的「數字」皆沿用各 lane 既有實測（來源見 `docs/BENCHMARKS.md` §1 索引），
本輪**沒有重跑任何 benchmark**。

---

### 2026-11-05 — b12x image 升版 `nightly-20261006` → `nightly-20261102`（三條 DeepSeek lane）

**決策（使用者 2026-11-05）**：不改 vLLM v0.33.0。理由：b12x 是 `local-inference-lab/vllm`
的 dev 分支（`dev/karmic-kraken`），eugr preset 明文**不允許** `--vllm-ref`，v0.33.0（2026-11-02 發布）
在 b12x 沒有任何支援路徑；官方 vLLM recipe 也明寫 DGX Spark 的 DeepSeek-V4 要用
`eugr/spark-vllm-b12x`。改為只把 image 往前推到最新 nightly。同時 `IMAGE` 由 `:latest`
改為**不可變 dated tag**（`:latest` 會移動，兩週拉兩次就是兩個 image；vLLM blog／sparkrun／
eugr issue #309 的建議一致）。

**影響範圍**：`deepseek`／`deepseek-vision`／`deepseek-nvfp4`（服務）＋ `deepseek-nvfp4-tune`
（A/B，含 `.base`）—— 五個 conf 共用同一組 pin，必須一起改。

| 項目 | 舊 | 新 |
|---|---|---|
| image | `eugr/spark-vllm-b12x:latest`（＝ `nightly-20261006`） | `eugr/spark-vllm-b12x:nightly-20261102` |
| node0 digest | `sha256:036c3076…` | **`sha256:19ab778d…`**（registry manifest） |
| node1 digest | `sha256:dc0e9faa…` | **`sha256:75a682a2…`**（`docker save \| ssh \| docker load` 後 containerd 重新 manifest） |
| 內容一致性 | 29 層 | **26 層**、`.RootFS.Layers` `c567376f…`、`.Config` `f5d86c25…`（兩節點相同） |
| vllm | `0.1.dev21554+geda1715e9`（`dev/karmic-kraken`） | `0.1.dev21830+g8244d1c44`（同分支） |
| B12X 來源 | 獨立 wheel `lukealonso/b12x@master` | **FlashInfer `9873d7a3…`**（`cubin=0`、`jit_cache=0`） |
| image 大小 | 11.2 GB（壓縮） | 9.5 GB |

**跨越的邊界**：eugr CHANGELOG **2026-10-07**「B12X is now part of FlashInfer」。也就是說
一切 ≥ 10-07 的 nightly 都已換 kernel 來源，選 `20261015` 不會比 `20261102` 少付這筆成本，
因此直接取最新。`--load-format b12x`／`--linear-backend b12x`／`--moe-backend b12x`／
`B12X` attention 名稱皆不變。

**上游 recipe 參數差異（10-06 → 11-02）**：兩支 DeepSeek recipe（`deepseek-v4-flash-0731.yaml`、
`deepseek-v4-flash-vision-exp.yaml`）在 **2026-10-26 `b62168e` "Resolve CI issues"** 只改了一個值：
`gpu_memory_utilization` **0.85 → 0.80**（新增註解：留給 host 與 distributed worker 在 Spark 共享
RAM 的餘裕）。**其餘 env block、`--max-cudagraph-capture-size 48`、`k=5/6`、block 256、batched 8192、
prefix caching、thinking 預設、dspark probabilistic、B12X backends 全部逐字相同**；該 commit 的
CHANGELOG **沒有記錄**（公開 CHANGELOG 最新仍是 2026-10-16），是靜默變更。同一顆 commit 另加了
image 內的 `docker/patch_vllm_b12x_tuning_batch.py`（把 B12X autotune 同時存活候選收斂為 1 個
challenger + incumbent，降低 warmup 峰值記憶體），屬 build-time patch、不是使用者旋鈕。
**我方三條 lane 都自行釘 `GMU="0.85"`**，所以上游的 0.80 不會自動生效；本輪 gate 在 0.85 全過，
故維持不動，僅把 0.80 記為「若出現 host 記憶體壓力／boot OOM 時的第一個候選」。
注意 eugr README 的 Vision 啟動範例仍寫 `0.85` 與 `--load-format instanttensor`（未同步），
**以 recipe YAML 為準**。

**hotfix re-pin（必要）**：`patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py`
是**單 image pin**（version ＋ stock/patched sha256）。在新 image 上實測原本會 fail-closed
（`unsupported vllm version '0.1.dev21830…'; expected '0.1.dev21554…'`）。patch region 逐位元組
不變，已 re-pin：stock `a92f4243…`/5756 B → patched `56dcb6ca…`/6977 B。
**代價**：它不再適用 `nightly-20261006`，所以 image rollback 必須連 hotfix 一起 `git revert`。

**Gate（2026-11-05，node0；canary → 服務 → 還原）**：

| # | lane | boot → READY | compose-verify | smoke | C1（400 tok） | C8 | acceptance |
|---|---|---|---|---|---|---|---|
| 1 | `deepseek-nvfp4-tune`（canary） | 11:12:04 → 11:37:39（**25m35s**） | 2/2 PASS | OK | 42.5（temp 0） | — | **45.2 %**、pos0 **71.6 %** |
| 2 | `deepseek` | 11:38:10 → 11:55:56（**17m46s**） | 2/2 PASS | OK | **43.1**（舊 43.2） | **125.3**（舊 119.9） | 32.5／33.1 %（舊 33.4 %） |
| 3 | `deepseek-vision` | 11:56:45 → 12:14:31（**17m46s**） | 2/2 PASS | OK | **41.3**（舊 39.7） | **97.1**（舊 96.1） | 33.3／24.6 %（舊 25.0–25.4 %） |
| 4 | `deepseek-nvfp4`（服務） | 12:15:29 → 12:40:15（**24m46s**） | 2/2 PASS | OK | 40.2（temp 0，不可與舊 47.1 直比） | **123.9**（舊 129.9） | **41.5 %**、pos0 **83.0 %**（gate ≥30 %） |
| 5 | 還原 `dsv41flash-tensorfold` | 12:41:01 → 12:46:02（**5m01s**） | — | — | — | — | — |

- nvfp4 兩條 lane 的 boot log 都有 `dspark-draft-mxfp4: applied (...)` 與
  `Using 'B12X_MXFP4_MXFP8' Mxfp4 MoE backend.` → hotfix 生效、MoE 走對的 backend。
- 全部 C1/C8 都是 `BENCH_IGNORE_EOS=1`、400 tok；差異都在該 lane ±7 % 噪聲帶內。
- 舊 image **兩節點都保留**（node0 24.8 GB／node1 25 GB）作為 rollback。

**同日補跑：完整 C1–C8 ×3**（同協定 `BENCH_IGNORE_EOS=1`、400 tok、每格取中位；詳 `docs/BENCHMARKS.md` §12）：

| lane | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ（舊） | ΔΣ |
|---|---|---|---|---|---|---|---|---|---|---|
| `deepseek` | **45.6** | 57.8 | 69.4 | 84.2 | 98.1 | 101.2 | 109.0 | **122.3** | **687.6**（693.3） | −0.8 % |
| `deepseek-vision` | **33.2** | 51.5 | 56.8 | 65.6 | 72.6 | 81.5 | 91.4 | **89.3** | **541.9**（535.3） | +1.2 % |
| `deepseek-nvfp4` | **49.0** | 60.6 | 77.0 | 92.2 | 89.9 | 114.5 | 126.1 | **122.9** | **732.2**（728.7） | +0.5 % |

- 三條 Σ 都在 ±1.2 % 內；多數單格在 ±7 % 噪聲帶。
- **超噪聲單格**（列複驗、不當回歸）：`vision` C1 **−16.4 %**／C7 +12.6 %／C6 +10.0 %、`nvfp4` C2 **−12.2 %**。
  `vision` 的 boot-to-boot 單格散佈本來就有 10–17 %（舊記錄 B1 vs B2），因此以 Σ 判讀。
- 原始檔：node0 `~/docker-stacks/logs/{deepseek,deepseek-vision,deepseek-nvfp4}/bench-c-full-2026-11-05.txt`。
- 冷啟（新 image）：`deepseek` 17m46s／`deepseek-vision` 17m46s／`deepseek-nvfp4` 24m46s／
  canary tune 25m35s（舊 image 記錄 12.8／~21 min；新 image 首次 boot 含 JIT，尚未確認是否為常態）。

**同日補跑：prefix-cache 正確性**（`bench-prefix-hit.sh 32000 3`，temp 0、無 nonce，round2/3 必命中；
判準＝逐字相同且非空）：

| lane | round1 | round2/3 | speedup | 逐字一致 | 判定 | 舊記錄 |
|---|---|---|---|---|---|---|
| `deepseek` | 14.494 s（2,208.7 tok/s） | 0.362 s | **40.0×** | 2/2 identical | **PASS** | 38.5× |
| `deepseek-vision` | 14.985 s（2,136.3 tok/s） | 0.344 / 0.340 s | **44.1×** | 2/2 identical | **PASS** | 50.9× |
| `deepseek-nvfp4` | 15.571 s（2,056.0 tok/s） | 0.335 / 0.322 s | **48.4×** | 2/2 identical | **PASS** | 44.8× |

- 三條都是 `pt=32013`、`content=PREFIX-OK`（len 9）、`completion=OK identical_across_rounds=yes`。
- → **2026-10-09「eugr fork 不復現 DSpark SWA-prefix 截斷」在新 image 仍成立；prefix caching 三條維持 ON，
  不需要任何新 hotfix。** 若未來 nightly 出現 `DIFFERS`／空 content：先關該 lane 的 prefix caching，
  再考慮移植 `dspark-swa-prefix`。
- 第二次 boot 的冷啟：16m51s／16m46s／24m26s（與同日第一次一致 → **~17／~25 分鐘是常態**，
  不是首次 JIT）。

**同日補跑：其餘正確性 gate**（`deepseek` ＋ `deepseek-vision`）：

| gate | 結果 | 舊 image |
|---|---|---|
| garble soak ×3（temp 0、400 tok、thinking off、primes 101–149） | **PASS 3/3** — `finish=stop`、`reasoning_len=0`、十質數 10/10 無多餘、三輪逐字相同 | PASS 3/3 |
| 261K 近硬限（`bench-ctx.sh 261000 1`） | **1852.5 tok/s**（140.9 s） | 1947.1 |
| 262K 近硬限（`BENCH_COLD=1`） | **1954.1 tok/s**（134.1 s，accepted） | 1951.7 |
| 影像吞吐（`bench-mm.sh`） | 1img C=1 **47.3**／C=8 **151.0** tok/s、`any_errors=0` | 40.5／135.7 |
| 影像正確性（單張 carrots.jpeg） | `finish=stop`、prompt 328 tok、內容 **"Four orange carrots with green stems on a white background."** | 同類正確 |

- **量測陷阱**：261K 之後直接跑 262K 會命中 prefix cache（1.4 s／187,245 tok/s，因為 262K prompt
  以 261K 為前綴）→ 近硬限**必須** `BENCH_COLD=1`。第一次就是這樣被騙，已重跑。
- `/health` 200；本輪結束後已還原 `dsv41flash-tensorfold`（5m01s，health 200）。

**同日再補：多 boot 複驗 ＋ KV pool**（單 boot 無法分離「單格散佈」與「boot 間散佈」）：

| lane | boots | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | ΔΣ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `deepseek`（舊） | 1 | 43.2 | 58.9 | 72.2 | 88.9 | 93.2 | 100.3 | 116.7 | 119.9 | 693.3 | — |
| `deepseek`（新） | 2 | 45.0 | 56.8 | 70.6 | 85.7 | 94.6 | 102.8 | 109.0 | 122.0 | 686.5 | −1.0 % |
| `deepseek-vision`（舊 B1） | 1 | 39.7 | 43.9 | 55.7 | 69.7 | 74.9 | 74.1 | 81.2 | 96.1 | 535.3 | — |
| `deepseek-vision`（新） | 3 | **33.2** | 49.4 | 56.8 | 62.2 | 72.4 | 78.9 | 91.2 | 92.0 | 536.1 | +0.1 % |
| `deepseek-nvfp4`（舊） | 1 | 47.1 | 69.0 | 71.3 | 90.7 | 87.1 | 110.1 | 123.4 | 129.9 | 728.7 | — |
| `deepseek-nvfp4`（新） | 3 | 45.6 | **61.4** | **77.0** | 92.2 | 88.7 | 113.6 | 122.3 | 128.7 | 729.5 | +0.1 % |

- `vision` C1 **33.2／33.4／33.2**（三次幾乎一致）→ 舊 39.7 是**那一個 boot 的高點**：舊 B2 34.8、
  更舊 README prod 33.6，所以新值是同水位，**不是回歸**；C7 +12.3 %／C2 +12.5 % 三次一致＝真的變快。
- `nvfp4` C2 **61.4 vs 69.0（−11.0 %，三次一致）＝真的變慢一格**，由 C3 **+8.0 %** 等抵掉，Σ 不變。
- `deepseek` 全部在 ±7 %（最大 C7 −6.6 %）。

**KV pool（同批 boot，`docker logs cluster-node0`）**：

| lane | 舊 image | 新 image | Δ |
|---|---|---|---|
| `deepseek` | 407,775 | **499,760**（1.91× @262K） | **+22.6 %** |
| `deepseek-vision` | 413,967 | **487,718／487,004**（1.86×） | **+17.8 %** |
| `deepseek-nvfp4` | 344,195 | **439,956／425,567**（1.68×／1.62×） | **+26 %** |

→ 換 image 的**最大正向影響是 KV 容量**（同 GMU 0.85，未動旋鈕）。合理歸因：B12X 併入 FlashInfer
後的記憶體行為 ＋ 10-26 的 `patch_vllm_b12x_tuning_batch.py`（autotune 只保留一個 challenger）。
原始檔：node0 `~/bench-{deepseek,vision,nvfp4}-run{2,3}-20261102-rerun.txt`。

**Rollback**：`git revert 4730218`（confs ＋ hotfix 一起回到 10-06 的 pin）→ 對目標 lane
`gb10 use <lane>`。兩節點的 `nightly-20261006` image 與 `:latest` 標籤都還在。

> **2026-11-05 後續（使用者裁示）**：一旦同意以 `nightly-20261102` 取代，**不考慮回滾舊版**，
> 因此本節上面的 rollback 路徑**已作廢**。舊世代改為「設定封存 ＋ image 刪除」：
>
> - 封存：`_overdue_recipe/{deepseek,deepseek-vision,deepseek-nvfp4}_eugr-spark-vllm-b12x-nightly-20261006_20261105/`
>   —— byte-identical 的 pre-bump confs（5 檔）、`deepseek-nvfp4-tune.conf`/`.base`、
>   4 個由封存 conf 重新渲染的 compose（`--api-key` 已脫敏）、以及
>   **draft-MXFP4 hotfix 的 2026-10-06 pin**（`962cb60d…`；live 檔案已釘 11-02，兩者不可混用）。
>   conf 位元組以 `git hash-object` 對 pre-bump commit 驗證一致；SHA256 記在
>   `_overdue_recipe/README.md`。
> - 刪除：兩節點 `docker image rm eugr/spark-vllm-b12x:latest`（node0 `6ae909821ce3`／node1
>   `dc0e9faa61d4`），現在只剩 `nightly-20261102`。node0 可用空間 1.2T → **1.3T**。
> - **模型權重不動**：三份 checkpoint 仍由 `nightly-20261102` 的 lane 讀取。

**同日（2026-11-05）— `~/docker-stacks/` 兩節點清點與清理**

清點方式：`du -sh ~/docker-stacks/*` ＋ 對照 `cluster-profiles.d/*.conf` 的 `STACK_DIR` /
`BODY_REL` / `EXTRA_MODEL_DIRS` / `KIT_DIR`，再以 `docker inspect` 確認實際掛載。

刪除（使用者裁示）：

| 對象 | 節點 | 大小 | 依據 |
|---|---|---|---|
| `anemll-dspark-vllm-gx10`、`-miaFlaver`、`-miaFlaver-tune` | both | 320K ×3 | 舊 patch staging；17 個 hotfix 已在 `_overdue_recipe/…anemll…/patches/dspark-vision/`，無任何 `STACK_DIR` 指向 |
| `deepseek-v4-flash-0731-official` | both | **156G** | Anemll 時代主線；配方已繼承並封存，**觀察一個月後**裁示刪除 |
| `deepseek-v4-flash-vision-exp` | both | **157G** | 同上（vision 分支） |
| `mimo-v2.6-flash-mopd-nvfp4` | both | **186G** | 2026-10-05 A/B 落敗的 NVFP4 變體；使用者於 2026-11-05（同日稍後）裁示一併刪除 |
| `comfyui-dgx-spark-build.log`／`-build2.log`／`-clone.log` | node1 | 1.3M | 建置日誌 |
| `docker-stacks/docs/handoffs/`（4 份 7–8 月 handoff） | node0 | 92K | 已被 repo `handoff.md`／`docs/` 取代 |

- 磁碟：node0 **66 % → 52 %**（2.3T/1.3T → **1.8T/1.7T**）；node1 **70 % → 56 %**
  （2.5T/1.1T → **2.0T/1.6T**）→ 每節點回收 **~499 GB**、合計 **~998 GB**
  （Anemll 兩份模型 313 GB ＋ NVFP4 變體 186 GB）。
- 還原含義：這三份權重都不再存在。`_overdue_recipe` 的兩份 Anemll `recipe_README.md` §4 已改寫為
  「重新下載（revision 記錄在上表）」；MiMo NVFP4 的 revision 記在
  `docs/MIMO26FLASH_TP2_2026-10-03.md` §10。

**刻意保留（不是殘留）**：

| 目錄 | 大小 | 理由 |
|---|---|---|
| `models/deepseek-v4.1-flash-1017-engram-packed` | 95G | **現役掛載**：`dsv41flash-tensorfold` 容器 `…/engram-packed/head:/engram:ro` |
| `models/mimo-v2.6-flash-mopd` | 170G/166G | 現役 `mimo26flash`（MXFP4，官方 QAT ＋ SHA256SUMS） |
| `comfyui-dgx-spark`（node0 235G / node1 235G） | — | node1 現役；node0 是 failover 鏡像 |
| `aeon-vllm-omni`、`eugr-spark-vllm-b12x{,-deepseek,-vision,-tune}`、`mia-*`、`tonyd2wild-*`、`x00byte-*`、`models/hub`、`dsv41flash-1017-bundle` | — | 全部對應現役 lane／kit／symlink |

**未驗證（下一輪再補）**：① ~~完整 C1–C8 ×3~~（**已完成**，且已用 **2–3 次 boot 的中位**複驗，見上表）；
② ~~`bench-prefix-hit.sh` 正確性~~（**已完成**，三條全 PASS）；③ ~~vision 影像輸入~~（**已完成**）；
④ ~~262K 近硬限與 garble soak~~（**已完成**）；⑤ `mimo26flash` 等**其他** image 的 lane 未動；
⑥ ~~新 image 冷啟是否為常態~~（**已確認**）；⑦ ~~KV pool 未量~~（**已量**：三條各 +18~26 %）。
**本輪沒有做的**：長時間 soak（僅 garble ×3、數小時級壓力測試未做）與長文風格／事實性 A/B。
**已知單格變動（非回歸但請記住）**：`deepseek-nvfp4` **C2 −11 %**、`deepseek` C7 −6.6 %（邊界）。

**Files**：`cluster-profiles.d/{deepseek,deepseek-vision,deepseek-nvfp4,deepseek-nvfp4-tune}.conf`、
`…-tune.conf.base`、`patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py`、
`README.md`（§2.2／§5.2／§5.3／§5.4／§9）、`AGENTS.md`（pin policy Fact）、
`docs/BENCHMARKS.md`、三份 DeepSeek A/B 文件（加「舊 image 基準」註記）。

**版本對照（v2.2.0）**：annotated tag 物件 **`5587e62`** → commit **`4d4ccc7`**（README History 那一筆）；
兩 remote 各一 Release —— Forgejo **`id=32`**、GitHub **`id=435206364`**，皆 `draft=false`、
`prerelease=false`、`target_commitish=main`，**body 與 annotated tag message 逐字相同**
（以程式比對 `body.TrimEnd() == tag.contents` 兩邊皆 `True`）。兩邊 Release 清單同為
**18 個**（`v1.0.0`…`v2.2.0`，tag 集合一致）。

#### 2026-11-05 session close — Validation evidence

**範圍**：b12x image 世代升級（三條 DeepSeek lane ＋ A/B lane）、多 boot 複驗、舊世代封存、
舊 image／三個退役 checkpoint 刪除、`v2.2.0` 發版。**Runtime 變更：是**（四條 lane 都重開過）。
**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
image `eugr/spark-vllm-b12x:nightly-20261102`（vllm `0.1.dev21830+g8244d1c44`、
flashinfer `9873d7a3…`）；Ubuntu 24.04.5、Docker 29.2.1。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | Repo 狀態 | `git status --short --branch`、`git diff --stat` | 21:03 | **clean**，HEAD `e354e28`（＝兩 remote） |
| 2 | 節點 checkout | node0 `git pull --ff-only`、`git status -sb` | 21:03 | fast-forward 到 `e354e28`，`## main...origin/main` |
| 3 | Shell 語法 | node0：repo 內所有 bash 檔＋`cluster-profiles.d/*.conf{,.base}`＋`runtimes.d/*.conf` 逐檔 `bash -n` | 21:03 | **checked=52 failures=0** |
| 4 | Python 語法 | node0 `python3 -m py_compile scripts/*.py patches/eugr-spark-vllm-b12x/*.py _overdue_recipe/*/patches/*/*.py` | 21:03 | **rc=0（PY_OK）** |
| 5 | 同步閘門 | node0 `bash scripts/check-git-sync.sh --block` | 21:03 | **rc=0**（無輸出） |
| 6 | 封存完整性 | node0 `sha256sum` 五個封存檔 | 21:03 | **與 `_overdue_recipe/README.md` 表逐一相符**：`d86f03c3…`／`9324c452…`／`fe0bc068…`／`979cbefc…`／`962cb60d…` |
| 7 | 兩 remote 一致 | `git ls-remote origin` vs `github`（全部 refs ＋ tags）、`main` SHA | 20:58 | **main 同為 `e354e28`；Compare-Object 差異 0（35 個 tag ref）** |
| 8 | Release 一致 | 兩邊 API 取 18 筆，逐筆比 `body`（SHA256，正規化換行）＋`draft`／`prerelease` | 20:59 | **18 vs 18、0 筆不符** |

**Runtime 證據（同一 session，已在各章節記錄）**：

- 四條 lane boot → READY：tune 25m35s、`deepseek` 17m46s／16m51s、`vision` 17m46s／16m46s／16m46s、
  `nvfp4` 24m46s／24m26s；每條 `cluster-compose-verify` 2/2 PASS、`gb10 smoke` OK。
- decode：每條 2–3 次 boot × C1–C8 ×3 取中位（Σ 686.5／536.1／729.5）；prefix-hit 40.0×／44.1×／48.4×
  逐字一致；garble 3/3；261K 1852.5／262K cold 1954.1 tok/s；影像 1img C=1 47.3／C=8 151.0 且內容正確。
- KV pool：499,760／487,718／439,956 tok（+22.6／+17.8／+27.8 %）。
- 還原 `dsv41flash-tensorfold` 20:23:16 READY、health 200。
- **會後狀態**：使用者於 **20:55:16** 啟動 `deepseek-nvfp4`（非本 session 操作，`ps` 顯示
  `gb10-boot-cluster deepseek-nvfp4`）；21:03 檢查時 status=`loading`、health=000，屬正常冷啟中，
  **不列為本輪驗證證據**。

**Artifacts**：node0 `~/bench-{deepseek,vision,nvfp4}-run{2,3}-20261102-rerun.txt`、
`~/docker-stacks/logs/{deepseek,deepseek-vision,deepseek-nvfp4}/bench-c-full-2026-11-05.txt`、
`~/docker-stacks/logs/*/boot-cluster.log`；repo `docs/BENCHMARKS.md` §12（12.1–12.7）、
`_overdue_recipe/*nightly-20261006_20261105/`。

**未驗證**：① 長時間 soak（僅 garble ×3，無數小時壓力測試）；② 長文風格／事實性 A/B；
③ 其他 image 的 lane（27b/35b、qwen38flash、mimo26flash、兩條 1017）本輪未動、未重測；
④ `nvfp4` C2 −11 % 的成因未定位（三次 boot 一致，屬已知變動，非回歸）。

### 2026-11-26 — `aeon` 多模態能力：client 宣告才是唯一有效路徑（dsh／OpenCode／hermes 實測）

**症狀**：切到 `deepseek-vision` 後，前端 **dsh** 讀 PowerPoint 簡報圖仍走 OCR；dsh 回覆
「`aeon` 沒有宣告 image input 能力」。

**根因（不是設定漏了，是協定層沒有可讀的能力宣告）**：

1. vLLM `/v1/models` 只有 `id / root / max_model_len / permission`（v0.10.2 與 main 皆同），
   沒有 `input_modalities` / `capabilities`。
2. 使用中的三個 client **都不查 endpoint**：
   - **dsh**（`@deepseek-ai/dsh` 0.2.2-rc.5，走 `llm-pi-ai`）解析序：
     model `input` → 內建 catalog → route `defaultInput` → `["text"]`；原始碼註解
     **"nothing can interrogate a gateway for its modalities"**。
   - **OpenCode** 讀 config `models.<id>.modalities`（schema enum 含 audio/video/pdf）。
   - **hermes-agent** 讀 models.dev catalog 或 `model.supports_vision`。
3. dsh 在判定 text-only 時 **"refuses the image before it is attached"** → 圖片位元組從未
   離開 client。**因此 patch `/v1/models`／加 served name／gateway 注入 capability 對這三者
   都是零效果**（先前評估的「綁 image patch」路線在此撤回）。

**當日實測**（node0 `:1234`，當時在線為純文字 DeepSeek lane，`/version`
`0.1.dev21830+g8244d1c44.d20261102`）：

```text
POST /v1/chat/completions (128×128 PNG "A")
-> 400 {"message":"aeon is not a multimodal model","type":"BadRequestError","code":400}
```

→ 證實 over-claim 的失敗模式（dsh 不會 fallback），也證明「lane 正常、只是沒有視覺」。

**已做的改動（只動 client，node0 / lane / repo runtime 零改動）**：

- dsh：`~/.dsh/profiles/web/cordis.patch.yml` 的 `aeon` 加 `input: [text, image]`；
  `dsh --profile web --dump-config` 已驗證。**注意**：dsh 0.2.2 已把 `settings.yaml` 遷移成
  `settings.yaml.imported`（死檔），live 設定在 profile patch layer。
- OpenCode：`~/.config/opencode/opencode.jsonc` 的 `aeon` 加
  `modalities: {input:[text,image], output:[text]}`。
- hermes：**未做**（不在本機）；待加 `model.supports_vision: true`。

**能力矩陣**（同一 id、隨 lane 變）：image = `deepseek-vision`／`qwen38flash(-tensorfold)`／
`mimo26flash`／兩條 1017；tools = 全部 lane；audio = 只有 `mimo26flash`。dsh 的 modality
字彙只有 `text|image`，`audio` 會被 schema 拒絕（走 STT 外掛），tools 則完全不被 dsh gate。

**未完成**：① 切 `deepseek-vision` 驗證 dsh 真的送像素（log prompt_tokens +300~400/圖）；
② hermes 設定；③ 純文字 lane 的 graceful degradation（把 `image_url` 換成佔位文字而非 400）
尚未實作 —— 只有它才能讓「一次性宣告」變成真正永久被動。

**Files**：`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`（完整證據與選項）、`AGENTS.md`
（新增 Fact）、`README.md` §3.3。

### 2026-11-26/27 — aeon 0.33 image bump：35B 升版、27B 維持 09-18

**完整記錄：`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`**（選型、稽核、四臂全表、
gate、排除過程）。此處只留交接重點。

**選型**：TP2 = `2026-11-23-v0.33.0-omni-dflash2`、single = `2026-11-25-…-ngram-disk`
（upstream：1-Spark 用後者、多 Spark 用前者）。兩顆 10.52 GB 壓縮、26.13 GB 解壓。

**結果（同 session A/B，`bench-sweep.sh`，每格 3 reps 中位）**：

| 車道 | 09-18 | 0.33 | ΔΣ | 判定 |
|---|---|---|---|---|
| 27B cluster（2 boots 均值） | 857.6 | 786.9 | **−8.2 %**（C1 −16 %、C7 −11 %、C8 −16 %，prefill **+12.4 %**） | **不升** |
| 35B cluster（2 boots 均值） | 2639.7 | 2558.0 | **−3.1 %**（C1 **+12.8 %**，prefill +4.2 %） | **升 11-23** |
| 27B single | 487.1 | 467.1 | −4.1 %（C1 −15.9 %，prefill +12.8 %） | 不升 |
| 35B single | 1690.6 | 1668.3 | **−1.3 %**（C1 **+12.2 %**，prefill +4.8 %） | **升 11-25** |

**必須記住的兩件事**：

1. **這條 lane 的 A/A 漂移 ~8 %**：同一個 09-18 設定量到三個 Σ（819.3 公布／825.4／889.8）。
   任何 <8 % 的跨 boot 差異都不是結果。
2. **27B 的 0.33 退化是真實且可重現的**（兩 boot 區間 781.5–792.2 與基準 825.4–889.8
   完全不重疊），形狀是「低併發掉、中併發持平、prefill 變快」。已排除 runner
   （0.33 仍印 `Using V2 Model Runner`）、acceptance、0.29 patch、cache 重用，以及
   `VLLM_USE_FLASHINFER_SAMPLER=1`。**尚未定位根因**；`27b-aeon033` 候選 conf 留在 repo。

**promote 內容**：

- `cluster-profiles.d/35b.conf`：`IMAGE` → 11-23、加 `IMG_SHA256`（**兩節點同一個 digest**，
  因為 node0 的 CX7 傳輸後用一次 no-op `docker pull` 把 `RepoDigests` 接回來了 →
  **不需要 `IMG_SHA256_NODE1`**）、移除 `VLLM_USE_V2_MODEL_RUNNER` 與
  `flash_attn_029_patched.py` bind（0.33 的 `flash_attn.py` 已接受 `use_mm_prefix`，
  且 site-packages 移到 `/opt/venv/…`）、`HEALTH_TIMEOUT=3600`。
- 單節點：`AEON_IMAGE` 仍是全域預設（09-18，給 27b），新增 per-lane `AEON_IMAGE_35B`
  （11-25），只有 `docker-compose-35b-single.yml` 讀 `${AEON_IMAGE_35B:-${AEON_IMAGE}}`。
  兩節點的 `standalone.env` 與 compose 已改且 sha256 相同（`3b519a45…` / `88f5cc60…`），
  舊檔備份 `*.bak-20261127-*`。
- `29b` 的 `flash_attn_029_patched.py` **留在 stack 目錄不刪**（只解除 mount），回滾時加回即可。

**踩到的坑**：

- **node0（classic overlay2）拉不動大層**：7.45 GB 那層重試 45 分鐘後 `unexpected EOF`；
  **改在 node1（containerd store）拉**（分塊＋續傳），再 `ssh node1 'docker save' | docker load`
  走 CX7。`docker load` **不帶 `RepoDigests`**，但 layers 已在時一次 `docker pull` 60 秒內就能接回。
- **`vllm serve --help` 在 0.33 只印摘要**（要 `--help=all`），且**需要可見 GPU**。
- **`bench-multiturn` 300-token 預設對 35B 不成立**（09-18 自己也 2/6）→ 2048 才 6/6。
- 誤把 `AEON_IMAGE` 留在測試值，差點讓 27b single 一起被換掉 → per-lane 覆寫就是為了這個。

**現況**：35B 兩模式都在 0.33、27B 兩模式都在 09-18；`gb10 stop` + `gb10-single stop`
後 `:1234` 已釋放（`deepseek-nvfp4` 由使用者自行恢復）。Cache：
`~/.cache/vllm-27b-single`＝0.29（`-033bak` 保留）、`~/.cache/vllm-35b-single`＝0.33
（`-029bak` 保留）、`~/.cache/vllm-35b-cluster`＝0.33。

### 2026-11-27 — 27B drafter 升級（image 與 body 都不動，+14 % TP2／+32 % single）

**完整數據：`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` §9；摘要見
`docs/BENCHMARKS.md` §2.4。**

**起因**：27B single 只有 C1 22.7 tok/s，而官方／社群同級配置報 32–38。查 AEON 的
drafter 卡才發現我們用的是 **vLLM 預設的 greedy draft**，而官方 measured 設定是
**probabilistic**，且單 Spark 應該用 **per-concurrency lattice**（我們也在跑 fixed n=7）。

**做了三件事**：

1. **下載 `AEON-7/AEON-DFlash2-Qwen3.8-27B`**（NVFP4 W4A16，1.93 GB；`bf16/` 不抓）。
   注意：HF 頁面仍寫「request access」但 **API `gated=false`、匿名 range GET 直接 206**
   —— gate 實際上是關的，不需要授權。落地 `~/docker-stacks/models/qwen3.8-27b-dflash2-aeon/`
   （sha256 `02d956cf…` ＝ HF LFS oid、`SHA256SUMS` `4b0ada30…`、兩節點相同）。
2. **兩個 A/B lane**（`27b-tune-prob` / `27b-tune-df2aeon`，`runtimes.d/`，非服務）量出
   單一旋鈕 **+16.3 %**、整套 **+32.1 %**。
3. **Promote**：
   - **single**：`docker-compose-27b-single.yml`（兩節點 byte-identical）→ AEON drafter
     ＋ 官方 K9＋lattice＋probabilistic。
   - **TP2**：`cluster-profiles.d/27b.conf` → `DRAF_REL=qwen3.8-27b-dflash2-aeon` ＋
     `SPEC_CONFIG`（fixed n=7＋probabilistic）；實測 **Σ 857.6 → 978.3（+14.1 %）**。
   - 候選 TP2 lane `27b-df2aeon` 已退役（它就是新生產設定）。

**順帶確認的兩件事**：

- **0.33 沒有翻盤**：換上最佳 drafter 後 0.29+tuned 978.3 vs **0.33+tuned 881.5（−9.9 %）**，
  而且形狀更清楚 —— 0.33 在 **C1–C4 持平或略勝**、**C5–C8 低 13–17 %**，prefill 仍 +12.7 %。
  所以那不是 drafter/acceptance 的問題，是 0.33 引擎在高併發端的每步成本；`27b` 兩模式維持 09-18。
- **prefix caching 要維持 OFF**（drafter card：through 0.31 對 hybrid GDN 目標必須
  `--no-enable-prefix-caching`，vllm#58894／#55601）→ 我們 2026-09-01 的 ADR 被上游文字背書。

**量測紀律**：這條 lane 的 **C1 run-to-run 變異 ±18 %**（單節點 23.6–33.5），且 boot 後第一個
請求會偏低；判定一律看 Σ（每格 3 reps 中位、兩 boot 均值），單格 C1 不作結論。

### 2026-11-27（續）— `27b` 遷入 0.33：**operator decision，接受 decode 取捨**

**決定**：即使同 drafter 的 A/B 顯示 TP2 的 0.33 是 **Σ −9.9 %**（881.5 vs 978.3），仍然
把 `27b` 從 `2026-09-18-v0.29.0-omni` 遷到 **`2026-11-23-v0.33.0-omni-dflash2`**（TP2）／
`2026-11-25-…-ngram-disk`（single）。

**理由（使用者裁定，非數據推翻）**：

1. **絕對值差距不大**：百分比放大了小基數；C1–C4 更是持平或 +4~5 %，只有 C5–C8 掉 13–17 %。
2. **上游效率改進只會落在 0.33+**：主流配方會往新版收斂，0.29 分支不會收到引擎層的改善。
3. **0.29 分支維護將斷層**：留在舊分支等於把風險換成「未來無法升級」。
4. 附帶：qwen3.8-27b 接近 qwen4-27b 的發佈窗口，落後一個引擎世代會複利。

**改了什麼**：

- `cluster-profiles.d/27b.conf`：`IMAGE` → 0.33、加 `IMG_SHA256`（`71c2b82b…`，
  兩節點同 digest）、`VLLM_USE_V2_MODEL_RUNNER=1` 保留並加註（V1 會**靜默降級成 DFlash 1**）。
- 候選 lane `27b-aeon033` 退役（它就是新的生產設定）。
- `scripts/cluster-common.sh` 的 `IMG` fallback → 0.33（此後沒有 lane 用 0.29）。
- 節點側：兩節點 `standalone.env` `AEON_IMAGE` → `2026-11-25-…-ngram-disk`；**per-lane
  `AEON_IMAGE_35B` 覆寫收掉**（兩條 single 現在同 tag），`docker-compose-35b-single.yml`
  回到 `${AEON_IMAGE}`；兩節點 `.env` 與 compose 仍 byte-identical。

**遷移後實測驗證**：

| 檢查 | 結果 |
|---|---|
| cluster boot → READY | **6m10s**（`gb10 use 27b`，09:59 → 10:05 區間） |
| image gate（兩節點） | **PASS** `71c2b82b…` |
| compose-verify | **PASS**（2/2 rank） |
| KV pool | **3,796,677 tok** |
| spot decode | C1 **39.3**、C8 **157.8**（與量測臂 39.8／151.7 同水位） |
| single boot（11-25） | **8m52s**，image `…ngram-disk`、drafter `qwen3.8-27b-dflash2-aeon` |
| single spot | C1 **27.1**、C8 **123.2**、acceptance **39.3 %**（0.29 時 34 %） |

**回滾**：`27b.conf` 的 `IMAGE`/`IMG_SHA256` 兩行改回 `2026-09-18-v0.29.0-omni` +
`sha256:cc91c515…`，`gb10 use 27b`；**0.29 image 已於同日刪除（§12 equivalent，見下節清理）**，
回滾要先重新 pull；0.29 的 `flash_attn` patch 歸檔在 `~/_archieve/v029-flash-attn-patch-20261127/`。
單節點把 `AEON_IMAGE` 改回 09-18。

### 2026-11-27（續二）— 殘留清理：0.29 世代與 A/B lane 全部退場（兩節點，~175 GB）

**前提**：27b 遷入 0.33 後，0.29 世代與所有 A/B lane 已無任何使用者。

**刪除**：`2026-09-18-v0.29.0-omni` image（node0 **52.3 GB**、node1 **74.6 GB**）、
容器 `c0918`（Created 自 2026-09-18、掛著 0.29 image、無 mount）、
7 個退役 cache tree（`vllm-27b-aeon033-cluster`、`vllm-27b-df2aeon-cluster`、
`vllm-27b-tune-{prob,df2aeon}-single`、`vllm-27b-single-033bak`、`vllm-35b-aeon033-cluster`、
`vllm-35b-single-029bak`）、候選 lane 的渲染 compose（兩節點各 3 檔）、tune lane compose（node0 2 檔）、
repo `runtimes.d/27b-tune-{prob,df2aeon}.conf`。**合計回收 ~175 GB**（node0 ~100、node1 ~75）；
node0 `1.9T→1.8T used、53 %→51 %`。

**刻意保留**：生產 cache（`vllm-{27b,35b}-{cluster,single}`）、每個
`docker-compose-*.yml.bak-*`（節點側**唯一**保存 0.29 時代 single compose 的副本，只有幾 KB）、
0.33 兩顆 image、`~/_archieve/aeon-vllm-omni-cleanup-20260920/`。

**歸檔**：`flash_attn_029_patched.py` → `~/_archieve/v029-flash-attn-patch-20261127/`
（附 `README.txt`：0.29 專用，回滾時要放回 stack 目錄並加回 35b 的 mount）。

**踩到的坑（第二次確認）**：`~/.cache/vllm-*` 是**容器以 root 建立**的，以 `eye` 身分
`rm -rf` 會「拒絕不符權限」，而且 `set -e` 會讓整支腳本停在第一個目錄（第一次就是這樣失敗的）。
正解：把 **cache 的父目錄**掛進一次性容器，在容器內 root 執行 `rm -rf /c/<dir>` ——
這樣連目錄本身都能刪掉，不必 sudo。

#### 2026-11-27 session close — Validation evidence

**範圍**：27B/35B 換代 0.33、27B drafter 升級（AEON DFlash2 ＋ probabilistic）、佈局與權重歸位、
0.29 世代與 A/B lane 退場、`bench-sweep.sh`、README 首頁校正、`v2.4.0` 發版。
**Runtime 變更：是**（27b/35b 兩模式都重開過，共 14 次 boot）。
**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
image `eugr…`／`aeon-vllm-ultimate` 0.33 兩顆（`71c2b82b…`／`4749bd06…`）；Ubuntu 24.04.5、kernel 7.0.0-1019-nvidia。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | Repo 狀態 | `git status --short --branch`、`git diff --stat` | 10:33 | **clean**，HEAD `52eba96` ＝ `origin/main` |
| 2 | Shell 語法 | node0：repo 內 bash 檔＋`cluster-profiles.d/*.conf{,.base}`＋`runtimes.d/*.conf`＋`bin/gb10` 逐檔 `bash -n` | 10:33 | **checked=50 failures=0** |
| 3 | Python 語法 | node0 `python3 -m py_compile scripts/**/*.py patches/**/*.py` | 10:33 | **files=20 rc=0** |
| 4 | 同步閘門 | node0 `bash scripts/check-git-sync.sh --block` | 10:33 | **rc=0** |
| 5 | 換行／編碼 | `git ls-files` 的 sh/conf/md/py/bin 掃 CRLF | 10:33 → 10:4x | 初次掃到 **1 檔**：`docs/ADR_2026-09-01_prefix_caching_dflash2.md`（1 個 stray CRLF、自 2026-09-20 `d1d085b` 起即如此，非本次引入）→ **同一 session 修正**（`5542e72`，內容逐字相同）→ 重掃 **0 檔** |
| 6 | 執行期狀態 | `docker ps`／`curl :1234/health`／`docker images`／`gb10 list`／`gb10-single list node0` | 10:33 | 容器 **0**、`health=000`、image 只有 **0.33 兩顆**（26.1 GB each）、**0.29 已不存在**、TP2 **10 條服務＋1 條 A/B**、single **3 條**、退役 tune lane **0** |
| 7 | Cache 現況 | `ls -d ~/.cache/vllm-{27b,35b}-*` | 10:33 | 只剩 4 個**生產** tree（27b/35b × cluster/single） |
| 8 | 發版一致 | 兩 remote 各取 release 清單，逐筆比 `body`（大小寫敏感）與 tag message | 10:30 | **20 vs 20、0 mismatch**、集合相同、`draft/prerelease=false`、`target=main` |
| 9 | Image gate | 遷移後實 boot `27b`：`verify_profile_image_gate` | 10:05 | **PASS** `71c2b82b…`（兩節點同值） |
| 10 | Compose 一致 | `scripts/cluster-compose-verify 27b` | 10:05 | **PASS 2/2 rank** |

**Runtime 證據（同一 session，已記錄在各章節）**：

- 27B drafter：single `487.1 → 643.4`（+32.1 %，兩 boot 637.5/649.3）、TP2 `857.6 → 978.3`
  （+14.1 %，兩 boot 965.1/991.5）；只開 `probabilistic` 一個旋鈕 +16.3 %。
- 27B 0.33：同 drafter 的 A/B `978.3 → 881.5`（**−9.9 %**，C5–C8 −13…−17 %、prefill +12.8 %），
  兩組區間不重疊；遷移後 spot `C1 39.3 / C8 157.8`、`KV 3,796,677 tok`。
- 27B single（11-25）：READY **8m52s**、`C1 27.1 / C8 123.2`、acceptance **39.3 %**。
- 35B：cluster Σ 2542.2/2573.8（−3.1 %）、single Σ 1668.3（−1.3 %）、prefill +4 %、
  dflash graph **8/8**；遷移後 restart READY **7m05s**、`C1 140.5 / C8 461.8`。
- 清理：兩節點回收 **~175 GB**（node0 `1.9T→1.8T used / 53 %→51 %`）。

**Artifacts**：node0 `~/docker-stacks/logs/{27b,35b,27b-tune-prob,27b-tune-df2aeon,27b-aeon033,27b-df2aeon}/bench-sweep-*.txt`
與 `boot-*.log`；repo `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md`（§8–§12）、
`docs/BENCHMARKS.md` §2.3/§2.4、`README.md` §5.1/§9。

**未驗證（明確範圍）**：

1. **0.33 單節點 ＋ 新 drafter 沒有完整 C1–C8**，只有 spot（C1/C8）；11-25 的正式全掃是
   用舊 drafter 做的。→ **已補（2026-11-28）**，見下節。
2. **35B 的 0.33 各自只有 1 boot**（cluster 有 2）；本輪未做它的第二 boot 複驗。
   → **已補（2026-11-28）**：第二 boot Σ 1719.7，兩 boots 均值 **1694.0**（parity +0.2 %）。
3. **長時間 soak／多輪 agent chain** 本輪完全沒做（只做 multiturn 6/6）。
4. **其餘 8 條 lane（deepseek×3、qwen38flash×2、mimo、1017×2）本輪未重測**，也未被本次
   變更觸及（除共用 `cluster-common.sh` 的 `IMG` fallback 預設值）。
5. `docs/ADR_2026-09-01_prefix_caching_dflash2.md` 的 stray CRLF **已修**（`5542e72`，
   內容逐字相同），修正後全 repo 文字檔重掃 **0 檔 CRLF**。
6. `deepseek-nvfp4` 未由本 session 恢復（使用者自行處理）。

### 2026-11-28 — 0.33 單節點補測：27B 全掃 ＋ 35B 第二 boot（缺口關閉）

**背景**：上一節「未驗證」#1／#2 —— 27B single 只有 spot、35B single 只有 1 boot。

**前置**：node0 當時在線的是 `deepseek-nvfp4`（Up 18 h、`:1234` 200）。使用者裁示
**「拆掉、量完不恢復」** → `gb10 stop`（兩節點容器 0、health 000）。

**量測**：`bash scripts/bench-sweep.sh`，`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、
每格 3 reps 中位、`PREFILL_RUNS=1`（245K words）；每次掃描前 3 個暖機請求。
image 皆 `2026-11-25-v0.33.0-omni-dflash2-ngram-disk`。

| 27B single（0.33，AEON tuned、1 boot） | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 245K |
|---|---|---|---|---|---|---|---|---|---|---|
| 本輪 | 28.4 | 38.4 | 60.6 | 74.1 | 80.1 | 84.7 | 104.7 | 112.4 | **583.4** | 393.5 |
| 同 drafter 的 0.29（G2 兩 boot 均值） | 25.9 | 46.7 | 65.2 | 74.6 | 91.4 | 103.6 | 113.8 | 122.3 | 643.4 | — |
| Δ | +9.7 % | −17.8 % | −7.1 % | −0.7 % | −12.4 % | −18.2 % | −8.0 % | −8.1 % | **−9.3 %** | — |

| 35B single | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | Σ | 245K |
|---|---|---|---|---|---|---|---|---|---|---|
| 09-18 基準 | 87.0 | 144.9 | 173.5 | 200.1 | 235.5 | 260.2 | 266.4 | 323.0 | 1690.6 | 2584.4 |
| 11-25 boot1（11-26） | 97.6 | 132.9 | 160.0 | 199.0 | 246.5 | 251.5 | 282.6 | 298.2 | 1668.3 | 2708.2 |
| **11-25 boot2（本輪）** | 79.5 | 131.4 | 183.1 | 204.0 | 245.7 | 267.4 | 305.5 | 303.1 | **1719.7** | 2774.6 |
| **兩 boots 均值** | 88.6 | 132.2 | 171.6 | 201.5 | 246.1 | 259.5 | 294.1 | 300.7 | **1694.0** | 2741.4 |
| Δ 均值 vs 09-18 | +1.8 % | −8.8 % | −1.1 % | +0.7 % | +4.5 % | −0.3 % | +10.4 % | −6.9 % | **+0.2 %** | **+6.1 %** |

**結論**：

- **27B single 與 TP2 同形狀**（−9.3 % vs −9.9 %）。先前寫的「單節點反而變好
  （C8 96.4 → 123.2）」是 **0.29＋舊 drafter vs 0.33＋新 drafter** 的跨代比較；同 drafter
  下 single 一樣是 −9.3 %。**drafter 升級本身在 0.33 上仍有效**：467.1 → 583.4 = **+24.9 %**
  （0.29 上同期 +32.1 %）。§13／README／BENCHMARKS 已同步更正此句。
- **35B single 由「−1.3 %」修正為 parity**：兩 boots 均值 **1694.0 vs 1690.6 = +0.2 %**；
  Σ 的 boot 離散 3.1 %（1668.3／1719.7），但 **C1 18.5 %**（97.6／79.5）→ 再次印證
  「只看 Σ」。
- READY：27b **6m55s**、35b **6m51s**（既有 cache）；兩份 boot log `ERROR` 0、
  `bench-sweep` 每格 `any_errors=0`。

**同輪修掉兩個既有落差**：

1. **35B single 原本開不起來**：兩節點 `docker-compose-35b-single.yml`（md5 `0f4a9c7f…`）
   仍 bind 2026-11-27 已歸檔的 0.29 專用 `aeon-vllm-ultimate/flash_attn_029_patched.py`，
   而該檔在兩節點都不存在 → docker 會建**目錄**覆蓋容器內 `flash_attn.py`。兩端同步移除
   該 bind＋註解（備份 `*.bak-20261128-flashattn`），md5 → **`b255c216…`**（兩端相同）、
   `compose --env-file … config --quiet` 兩端 OK；27b single compose 兩端仍 `9df31673…`。
   **0.33 容器內已無該路徑**（`ls` 確認），此 mount 只在 0.29 有意義。
2. **`scripts/bench-sweep.sh`／`bench-ab.sh` 版控 mode 是 `100644`** → 直接執行被拒
   （`拒絕不符權限的操作`），只能 `bash scripts/…`；已改 `100755`。

**未擷取**：**KV pool**（node0 兩個量測 boot 在容器移除後才想到，engine log 隨之消失；
`boot-single-node0.log` 只有 launcher 輪詢）→ §5 的「KV 掉 >5 % 註記」本輪無法判定。
下次量測**停止前**先抓 `docker logs`／`/metrics`。

**node1 複驗**（同日 12:58→13:05）：同一份 compose 在 node1 實 boot —— READY **6m52s**、
`:1234/health` 200、`17*19` → **323**、指定字串回 `NODE1-35B-OK`、container／launcher log
`ERROR` 皆 0、容器內 `flash_attn.py` 確認不存在、**KV 1,426,500 tok**（68.89 GiB、5.44×）。
驗證後已 `gb10-single stop node1 35b`。注意 27b/35b 的 thinking 是 model 預設，
`max_tokens=64` 會被 reasoning 吃光（`content=null`）—— 給 1024 即正常，不是故障。

**收工狀態**：兩節點容器 **0**、`:1234` `health=000`、`27b`／`35b`／`comfyui-jdaln` inactive；
**`deepseek-nvfp4` 未恢復**（使用者裁示）。工件：node0
`~/docker-stacks/logs/27b/bench-sweep-S1-27b-033-tuned-20261128-075204.txt`、
`~/docker-stacks/logs/35b/bench-sweep-S1-35b-033-boot2-20261128-081930.txt`。
完整記錄：`docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` §13、`docs/BENCHMARKS.md` §2.5。

#### 2026-11-28 session close — Validation evidence

**範圍**：0.33 單節點補測（27B 全掃、35B 第二 boot）＋ node1 35B single 複驗 ＋ 35b single
compose 修正（兩節點）＋ bench harness mode ＋ `v2.5.0` 發版。
**Runtime 變更：是**（3 次實 boot：27b single node0、35b single node0、35b single node1；
另 `gb10 stop` 拆掉在線 18 h 的 `deepseek-nvfp4`）。
**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；
Ubuntu 24.04、kernel `7.0.0-1019-nvidia`；image `2026-11-25-v0.33.0-omni-dflash2-ngram-disk`
（vLLM `0.33.0+aeon.sm121a`）；repo HEAD `a6e94c8`（tag `v2.5.0` → `2f982b4`）。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | Repo 狀態 | `git status --short --branch`、`git diff --stat` | 17:4x | **clean**，HEAD `a6e94c8` ＝ `origin/main` ＝ `github/main` |
| 2 | Shell 語法 | node0：repo 內 `scripts/*.sh`／`bin/*`／`cluster-profiles.d/*.conf`／`runtimes.d/*.conf` 逐檔 `bash -n` | 17:5x | **checked=29 failures=0** |
| 3 | Python 語法 | node0 `python3 -m py_compile scripts/*.py` | 17:5x | **6 files, rc=0** |
| 4 | 同步閘門 | node0 `bash scripts/check-git-sync.sh --block` | 17:5x | **rc=0** |
| 5 | 換行／編碼 | 本機 `git ls-files` 的 sh/conf/md/py/yml/bin 掃 CRLF | 17:5x | **scanned=156 crlf_files=0** |
| 6 | 執行期狀態 | 兩節點 `docker ps -a`、`curl :1234/health` | 17:5x | 容器 **0**、health **000**（兩節點）；node0 aeon image **2** 顆（0.33 對） |
| 7 | 27B single boot | `gb10-single use node0 27b` ＋ `wait` | 07:44:34→07:51:26 | **READY 6m55s**、health 200、image／spec 與生產設定相同 |
| 8 | 27B single 全掃 | `REPS=3 PREFILL_RUNS=1 bash scripts/bench-sweep.sh 27b S1-27b-033-tuned` | 07:52–08:11 | **Σ 583.4**、每格 `any_errors=0`、245K prefill 393.5 |
| 9 | 35B single boot（node0） | `gb10-single use node0 35b` ＋ `wait` | 08:12:13→08:19:04 | **READY 6m51s**、health 200 |
| 10 | 35B single 全掃 | `… bench-sweep.sh 35b S1-35b-033-boot2` | 08:19–08:2x | **Σ 1719.7**、`any_errors=0`、prefill 2774.6 |
| 11 | 35B single 複驗（node1） | `gb10-single use node1 35b` → 健康探測 ＋ 2 次推論 ＋ `docker logs` | 12:58:35→13:05:27 | **READY 6m52s**、health 200、`17*19`→**323**、`NODE1-35B-OK`、**KV 1,426,500 tok**、container／launcher `ERROR` **0** |
| 12 | Compose 修正 | 兩節點 `sed` 移除過期 bind ＋ `docker compose --env-file … config --quiet` ＋ `md5sum` | 08:12 | 35b single **`b255c216…`**（兩端相同）、27b single `9df31673…`（兩端相同）、config 兩端 **OK** |
| 13 | 發版一致 | 兩 remote 各取 release 清單，逐筆比 `body`（大小寫敏感）與 tag message | 17:3x | **21 vs 21、0 mismatch**、`draft/prerelease=false`、`target=main`；Forgejo `id=45`／GitHub `id=461342963` |
| 14 | bench harness mode | `git ls-files -s scripts/bench-{sweep,ab}.sh`、node0 `ls -l` | 09:0x | 版控 **100755**、node0 `-rwxrwxr-x`，直接執行可用 |

**Runtime 證據**：27B single 0.33＋tuned **Σ 583.4**（同 drafter 的 0.29 643.4 = −9.3 %）；
35B single 兩 boots **1694.0** vs 09-18 1690.6 = **+0.2 %**；詳見 §13.1／§13.2／§13.5。

**未驗證（明確範圍）**：

1. **KV pool 僅 node1 有值**（1,426,500 tok）；node0 兩個量測 boot 的 engine log 隨容器移除，
   §5 的 KV 5 % 門檻未判定。
2. 本輪**未做**長時間 soak／多輪 agent chain／garble soak（只做量測與兩次推論驗證）。
3. **其餘 8 條 lane 未重測**（deepseek×3、qwen38flash×2、mimo、1017×2），本次變更也未觸及
   它們的 profile／compose。
4. **`deepseek-nvfp4` 未恢復**（使用者裁示），下次使用需 `gb10 use deepseek-nvfp4`。




### 2026-11-26（續）— AEON 佈局歸位：stack 改名 `aeon-vllm-ultimate` ＋ 權重進共用池

**動機**：0.33 換版把 27b/35b 的 image **按部署模式拆成兩個 tag**（TP2 ＝
`2026-11-23-v0.33.0-omni-dflash2`、single ＝ `2026-11-25-…-ngram-disk`），而 stack 目錄名
`aeon-vllm-omni` 既綁了「世代」（v0.27.1 的 omni／語音層，27b/35b 從未使用）也容易讓人以為
目錄＝單一 image。同時 27b/35b 是全 repo **最後兩個 override `MODELS_BASE`** 的 lane
（其餘 8 條都用 `~/docker-stacks/models`）。

**完成（commit `5db136f`，兩 remote 已推、node0 已 pull，`check-git-sync --block` SYNC_OK）**：

| 項目 | 變更 |
|---|---|
| stack 目錄（兩節點） | `~/docker-stacks/aeon-vllm-omni/` → **`aeon-vllm-ultimate/`**（同檔系統，`mv`＝瞬間 rename；目錄內只剩 4 個 compose ＋ `flash_attn_029_patched.py` ＋ 一個 root-owned 的舊 `logs/`） |
| 權重（兩節點） | 4 個 checkpoint → 共用池 `~/docker-stacks/models/`：27b body **78 檔/24 G**、27b drafter **40 檔（node1 5 檔）/7.2 G（node1 3.6 G）**、35b body **42 檔/22 G**、35b drafter **4 檔/905 M** |
| repo | `STACK_DIR` ×4、`MODELS_BASE` ×2、35b 的 `flash_attn_029_patched.py` mount 路徑；AGENTS／handoff／README 現況條目（歷史條目一字不動） |
| image 選擇 | **零改動**：TP2 的 tag 仍只在 cluster conf `IMAGE`、single 仍只在 `standalone.env` `AEON_IMAGE` |

**過程中發現並修掉的三個既有落差（都不是改名造成的）**：

1. **node1 的 `docker-compose-27b-single.yml` 掛了三個已被封存的 0.29 patch**
   （`modelopt_029_patched.py`、`qwen3_dflash2_029_patched.py`、`triton_attn_029_patched.py`）——
   這三個檔在 2026-09-20 清理時已移入 `~/_archieve/`，node0 的同一份 compose 沒有這些行。
   **也就是說 node1 的 27b single 從 09-20 起就是不可開機的**（docker 會把不存在的 host 檔案
   建成目錄，覆蓋到 `.py` 上，import 才爆）。已用 node0 的版本覆蓋 → 兩節點 sha256 一致
   `3b519a45…`。
2. **兩節點的 `docker-compose-35b-single.yml` 仍用舊目錄名綁 `flash_attn_029_patched.py`**
   —— 改名後會指到不存在的路徑（同樣是「目錄覆蓋 `.py`」的雷）。已改指
   `aeon-vllm-ultimate/…`（**仍掛著**，它只在 0.29 需要；0.33 換版時必須移除）。
   兩節點 sha256 `b5476522…`。
3. **node1 的 stack `models/` 內還有一個 node0 沒有的備份**
   `qwen3.6-35b-a3b-dflash-zlab-backup-20260910`（21 檔/737 M）→ 一併移入共用池，未刪。

**未動**：node0 的 `qwen3.8-27b-dflash2` 是 git clone（40 檔/7.2 G 含 `.git`），node1 是
materialized（5 檔/3.6 G）；兩邊 `model.safetensors` 都是 **3,848,817,896 B**、`config.json`
同為 1,239 B → 權重同一份，`.git` 只是 LFS 物件，**不刪**。

**驗證（唯讀，未動執行中的服務）**：TP2 現役為 `deepseek-nvfp4`（`cluster-node0/1` 皆
`nightly-20261102`，health 200，Up 22 h），**沒有任何容器掛在舊目錄下**（全容器 mount 掃描
NONE）→ 因此本次搬移**沒有停服務**。改後以 loader 實跑（`load_profile` + `build_docker_env 0`）
確認 BODY/DRAF 解析到共用池、35b 的 4 個 mount 正確；兩節點四個 single compose 的
`docker compose config --quiet` 全 **CFG_OK**、舊路徑殘留 **0**。

**尚未做**：真實 boot 驗證（會拆掉 `deepseek-nvfp4`）—— 留給 0.33 campaign 的第一臂
（舊 image 基準臂）一起驗。

## 2026-11-30 — b12x vLLM 版本查核（未導入 v0.33.0／0.34.0）＋ 每週 rebase 監測

**問題**：三條 DeepSeek lane 共用的 `eugr/spark-vllm-b12x:nightly-20261102` 內部的 vLLM 是哪個
版本、是否已導入 v0.33.0 或更新版本。

**結論：沒有。** 該 image 是 **fork 自建版**，不是 `vllm-project/vllm` 的任何 release：

| 項目 | 值 | 來源 |
|---|---|---|
| vLLM 版本字串 | `0.1.dev21830+g8244d1c44.d20261102` | 2026-11-26 `GET /version` 實測（`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md:28`）；`patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py:56` 的 `EXPECTED_VLLM_VERSION` |
| fork／分支 | `local-inference-lab/vllm` @ **`dev/karmic-kraken`** | eugr `build-and-copy.sh`：`EXP_B12X_VLLM_REPO`／`EXP_B12X_VLLM_REF`（torch 2.13.0、FlashInfer `9873d7a3…`） |
| fork head | `8244d1c`（2026-10-15） | GitHub commits API |
| **上游 merge-base** | **`0f8fa53a`（2026-09-16）** | GitHub compare API |
| 落後上游 | v0.31.0 **699**、v0.32.0 **1,512**、**v0.33.0 2,439**、**v0.34.0 3,498** commits（另超前 409） | 同上（`status: diverged`） |
| Docker Hub | `:latest` ＝ `nightly-20261102`（digest `19ab778d…` ＝我方 pin）；**2026-11-02 之後無新 nightly** | Docker Hub tags API |

`0.1.dev<count>+g<sha>` 是 `setuptools-scm` 在「無可達 tag」時的 fallback，**不是 semver**，不能
直接與 0.33.0 比大小；判準是 merge-base。也就是說程式碼基準停在 **2026-09-15/16 的上游 main
（約 v0.30.0 標籤前 6 天）＋ 409 個 fork commit（含選擇性 cherry-pick 回補）**，不是 0.33 樹。

作為對照：上游 v0.33.0 tag commit `4ba787e`（2026-10-31，2026-11-02 發布）、v0.34.0 `62d4bc3`
（2026-11-14）；27b/35b 的 `0.33.0+aeon.sm121a` 是另一條 image 線，與 b12x 無關。

**與既有記錄一致（本輪是再查核，非變更）**：handoff §2026-11-05 已記錄同一 vLLM 字串與
「eugr preset 不允許 `--vllm-ref` 指到 v0.33.0」的決策；AGENTS「b12x image pin policy」為同一組
pin。本輪**未改任何 conf／image／compose**。

**使用者裁示（2026-11-30）**：**等待 eugr 把配方 rebase 到 v0.33.0 或 v0.34.0**（含該版本即可，
不要求更新版本）再談升版；現行 `nightly-20261102` 凍結不動。

**監測（automation，不在 repo 內）**：`aut_22b9414a1001eRuBbXxrhilif6`「b12x vLLM rebase
watch (weekly)」—— 每週一 09:00（Asia/Taipei）以 Code Mode 執行（無模型成本）：behind
v0.33.0／v0.34.0 任一為 **0**（＝完全包含該 release），或 merge-base ≥ `2026-10-31` 即判定
PASS 並回報；其餘靜默，以 head sha 去重。

### 2026-11-30 session close — Validation evidence

**範圍**：b12x image 的 vLLM 版本查核（唯讀）＋ 每週 rebase 監測 automation 建置。
**Runtime 變更：無**（未拉 image、未啟停任何 lane、未改 profile／compose／script）。
**環境**：本機 checkout（Windows，`main` ＝ `origin/main`）；查核對象為 GitHub／Docker Hub 公開
資料與 2026-11-26 的在線 `/version` 記錄；**node0／node1 未連線**。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | Repo 狀態 | `git status --short --branch`、`git diff --stat` | 12-01 | **clean**，工作區無未提交變更（本節之前） |
| 2 | fork head | GitHub `commits/dev%2Fkarmic-kraken` | 11-30 | `8244d1c`（2026-10-15），自 10-15 未前進 |
| 3 | 上游落差 | GitHub compare ×4（v0.31.0／v0.32.0／v0.33.0／v0.34.0） | 11-30 | merge-base `0f8fa53a`（2026-09-16）、behind 699／1512／**2439**／**3498**、ahead 409 |
| 4 | 建置配方 | `eugr/spark-vllm-docker` `build-and-copy.sh` 掃描 | 11-30 | `EXP_B12X_VLLM_REPO=local-inference-lab/vllm`、`REF=dev/karmic-kraken`、torch 2.13.0 |
| 5 | Registry tags | Docker Hub tags API（`eugr/spark-vllm-b12x`，前 15 筆） | 11-30 | 最新 `nightly-20261102`（`19ab778d…`）＝`:latest`；11-02 後無新 tag |
| 6 | Gate 乾跑 | 以 automation 同邏輯重算（`behind_by` 判準） | 12-01 | `behind33=2439`、`behind34=3498`、`matched=""` → **gate=false**（預期） |
| 7 | Automation 狀態 | `automation.list` | 12-01 | active、`runCount=0`、nextDue **2026-12-07 09:00 +08:00** |
| 8 | 換行／編碼 | 本檔位元組掃描（`cr_bytes`／BOM） | 12-01 | **LF only、`cr_bytes=0`、無 BOM**、328,082 B／3,720 行 |

**未驗證（明確範圍）**：

1. **未在線複驗 `/version`** —— 依 2026-11-28 收工狀態兩節點無 lane 在線；字串取自 11-26 的實測
   記錄與 repo 內的 version pin，本輪未開機驗證。
2. **未拉新 image、未 boot** —— 本輪無升版動作，digest gate／canary／三 lane gate 全部未觸及。
3. **三條 b12x lane 目前離線**（`deepseek`／`deepseek-vision`／`deepseek-nvfp4`），
   `deepseek-nvfp4` 依 11-28 裁示未恢復。

## 2026-12-01 — 兩節點 `~/` 散落物整併到 `~/Downloads/gb10-workspace/`

**動機**：node0 的 `~` 根目錄長期堆著量測 log 與一次性 script（每次都從 `~` 冒出來），
node1 則有 105 MB 的 ffmpeg 殘留。改為「單一工作區 ＋ 一份規則檔」，讓 remote agent 進場
先讀規則而不是每次猜。前案：`sawaichi9527/ai-agent-field-notes`
`playbooks/0027-one-central-workspace-under-downloads.md`。

**結構（兩節點相同）**：`~/Downloads/gb10-workspace/{_archive,_archive/broken,bin,data,input,output,output/bench,projects,script,tmp,tools}/` ＋ `space-rules.md`（130 行、8,035 B，sha256 `996c7d01…`，**兩節點逐 byte 相同**）。

**三層語意（使用者 2026-12-01 定案，取代原本含糊的 bin/script）**：

| 層 | 位置 | 實例 |
|---|---|---|
| 常駐服務入口 | `~/bin`（**不動**） | `gb10`、`gb10-single` |
| 維護工具（可重複用） | `…/gb10-workspace/bin` | 目前空（保留） |
| 一次性 script | `…/gb10-workspace/script` | `garble-soak.sh`、`mm-check.sh`、`render-arch.sh`、`rerun.sh` |
| 第三方現成工具 | `…/gb10-workspace/tools` | node1 `ffmpeg` |

**搬移（全部 `mv`，未刪除任何資料）**：

| 節點 | 來源 | 目的地 |
|---|---|---|
| node0 | `~/bench-{deepseek,nvfp4-run2,nvfp4-run3,vision-run2,vision-run3}-run2-20261102-rerun.txt` | `output/bench/` |
| node0 | `~/garble-soak.sh`、`~/mm-check.sh`、`~/render-arch.sh`、`~/rerun.sh` | `script/` |
| node0 | `~/session-close-checks.sh`（BOM+CRLF，`bash` 第 1 行即失敗） | `_archive/broken/`（留證，未修復） |
| node0/node1 | `~/_archieve/v029-flash-attn-patch-20261127/` | `_archive/` |
| node1 | `~/bin/ffmpeg.tar.xz`（105 MB）＋ `~/bin/ffmpeg-master-latest-linuxarm64-gpl/`（332 MB） | `tools/` |

**symlink**：`~/_archieve → …/gb10-workspace/_archive`（保住 AGENTS／handoff 記錄的
`~/_archieve/...` rollback 還原路徑，文件零修改）；`projects/ai-gb10-cluster-runtime-manager →
~/workspace/…`（canonical repo 不搬）；`output/comfyui → ~/Downloads/output`（ComfyUI bind）。

**唯一內容修改**：`rerun.sh` 第 9 行 `OUT` 由 `~/bench-${LABEL}-rerun.txt` 改為
`…/gb10-workspace/output/bench/${LABEL}-rerun.txt` —— 這是那 5 個 log 之所以落在 `~` 的根因，
改完 hash 由 `4dfdf130…` 變 `5818af09…`（預期）；`bash -n` 通過。

**未動**：`~/docker-stacks`（1.6 T 部署合約）、`~/workspace/ai-gb10-cluster-runtime-manager`、
`~/Downloads/output`（`COMFY_OUTPUT_DIR` 行未變、node1 56 個項目／86 MB 原封不動）、`~/bin`（node0）。

**前案偏離（待回饋 0027）**：① canonical repo 不進 `projects/`（被 `~/bin` symlink 與 AGENTS 釘死）
② 文件已寫死舊路徑 → 用 compat symlink 而非改文件 ③ 多節點差異以表格吸收（node1 無 repo／無 CLI）
④ `bin`／`tools` 由 tentative 改成「服務／維護工具／一次性／第三方」四類定案語意。

**已回饋上游**（2026-12-01）：`sawaichi9527/ai-agent-field-notes` PR **#2**
「0027 field hardening from a two-node cluster」→ **squash merge `f1084cb`**（`main` 線性、
分支已刪）。回饋內容即上述四點＋第五點「搬 script 不會搬走它寫出的垃圾」
（`OUT=~/bench-*` 的根因），並附一節「Verification that made the move safe」。

### 2026-12-01 session close — Validation evidence

**範圍**：兩節點 `~` 根目錄散落物整併 ＋ `space-rules.md` 建立。
**Runtime 變更：無**（未啟停容器、未改 compose／profile／`.env`）。
**環境**：node0 `spark-25d5`（10.0.101.101）／node1 `spark-8095`（10.0.101.102）；連線
`ssh -i ~/.ssh/id_gb10_agent eye@192.168.23.215`，node1 由 node0 走 CX7
（`ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`）。兩節點 `docker ps -a` 皆 0 容器。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | 盤點 | 兩節點 `find ~ -maxdepth 1`、`ls -la ~/Downloads ~/bin`、`crontab -l`、`docker ps -a` | 12-01 10:2x | 無 crontab、無容器；node0 5 log＋5 script＋`_archieve`；node1 `bin/` 105 MB ffmpeg |
| 2 | 引用掃描 | `grep -rn` 5 支 script 於 `~/workspace`、`~/docker-stacks` | 12-01 | **0 引用**；4 支 script 皆絕對 `cd`；`rerun.sh` 寫死 `~/bench-*` |
| 3 | 搬移前 hash | `sha256sum ~/bench-*.txt ~/*.sh ~/_archieve/*/*.py` | 12-01 10:36 | 11 個檔案已記錄（例 `c179a5ec…`、`e2dc78d8…`） |
| 4 | 搬移 node0 | `bash /tmp/ws-node0.sh` | 12-01 10:37 | 5 log ＋ 4 script ＋ 1 壞檔 ＋ patch 目錄 **MOVED_OK**；`~/_archieve` rmdir；3 symlink 建立 |
| 5 | 搬移 node1 | 由 node0 `scp` ＋ `bash /tmp/ws-node1.sh` | 12-01 10:38 | ffmpeg `MOVED_OK 6f68917d…`（105 MB）＋目錄（332 MB）；`~/bin` empty → rmdir；2 symlink |
| 6 | 檔案完整性 | 搬後 `sha256sum` 比對搬前 | 12-01 10:40 | **11/11 相同**；僅 `rerun.sh` 因 `OUT` 修正變 `5818af09…`（預期） |
| 7 | script 語法 | `bash -n` × 4（`script/*.sh`） | 12-01 10:40 | **4/4 OK** |
| 8 | 文件路徑仍可解析 | `readlink ~/_archieve`、`ls -l ~/_archieve/v029-…/flash_attn_029_patched.py` | 12-01 10:40 | symlink → `…/_archive`；檔案 74,137 B、hash `e2dc78d8…` 可讀 |
| 9 | 服務不受影響 | `~/bin/gb10 list`（node0） | 12-01 10:41 | **rc=0**、19 行、profile 清單正常（含 `deepseek`／`deepseek-nvfp4` 等） |
| 10 | ComfyUI bind 未動 | `grep COMFY_OUTPUT_DIR …/.env`、`ls ~/Downloads/output` | 12-01 10:41 | 仍為 `/home/eye/Downloads/output`；node1 **56 項／86 MB** 未變 |
| 11 | 根目錄乾淨度 | `find ~ -maxdepth 1`（兩節點） | 12-01 10:41 | node0 散落檔 **0**（`_archieve` 僅剩 symlink）；node1 `.sh`／`bench-*` **0**、`~/bin` 已移除 |
| 12 | 規則檔一致 | `sha256sum …/space-rules.md`（兩節點） | 12-01 10:41 | **`996c7d01…` 相同**、130 行、8,035 B |
| 13 | node1 工具可用 | `tools/ffmpeg-…/bin/ffmpeg -version` | 12-01 10:41 | `N-126342-gf88b741dbf-20260831` 正常執行 |

**未驗證（明確範圍）**：

1. **未啟動任何 lane**，因此「整併後服務仍可 boot」只以 `gb10 list`（rc=0）與「未動
   `docker-stacks`」間接證明，**不是** boot 證據。
2. `rerun.sh`／`garble-soak.sh` 等 script **只做語法檢查**，未實際執行（需在線 lane）。
3. node1 無 repo，故本輪 repo 文件（AGENTS／handoff）同步到 node0 仍是後續 `git pull` 步驟。

### 2026-12-01（續）— `space-rules.md` 納入版控（byte-identical 鏡像 ＋ 檢查 script）

**理由**：`space-rules.md` 是節點上的權威規則，但原本只存在節點、無版控 → 無法 review、
無法追溯「規則何時改過」。改法：repo 內放 **byte-identical 鏡像** `docs/space-rules.md`
（不重打、直接由 node0 `scp` 回 repo，避免手抄漂移），並加唯讀檢查 script。

| 產物 | 內容 |
|---|---|
| `docs/space-rules.md` | 130 行、8,035 B、sha256 `996c7d01…`，與 node0／node1 完全相同；權威仍是節點副本 |
| `scripts/check-space-rules.sh` | 唯讀比對 repo ↔ node0 ↔ node1 的 sha256；`NODE0=local` 可在 node0 上跑；**兩段金鑰分離**（`SSH_KEY` 連 node0、`NODE1_KEY` 在 node0 展開走 CX7）；mismatch 退出 1 |
| `AGENTS.md` | 2026-12-01 fact 補上「鏡像 + 檢查 + 改動流程」 |
| `README.md` | §8 文件索引新增一列（鏡像與檢查指令） |

**改動流程（寫進 AGENTS）**：改 `docs/space-rules.md` → 推到兩節點 → 跑
`scripts/check-space-rules.sh`；**不要**直接改節點副本（會造成 repo 與現實不一致）。

| # | 檢查 | 命令／方式 | 時間（CST） | 結果 |
|---|---|---|---|---|
| 1 | 鏡像取回 | `scp node0:~…/space-rules.md docs/space-rules.md` ＋ sha256 | 12-01 11:0x | **`996c7d01…` 相同**、130 行（非手抄） |
| 2 | 檢查 script 正向 | node0：`NODE0=local SRC=/tmp/space-rules.md bash /tmp/check-space-rules.sh` | 12-01 11:1x | `node0 SYNC_OK`、`node1 SYNC_OK`、**rc=0** |
| 3 | 檢查 script 負向 | 對 `/tmp` 副本追加 1 byte 後重跑 | 12-01 11:1x | 兩節點 **MISMATCH**、**rc=1**（真實副本未動；事後 `sha256sum` 仍 `996c7d01…`） |
| 4 | 檔案模式 | `git ls-files -s scripts/check-space-rules.sh` | 12-01 11:2x | **100755**（與 `bench-*.sh` 同慣例） |
| 5 | 維護機模式（Windows） | git-bash：`scripts/check-space-rules.sh` | 12-01 11:3x | `node0 SYNC_OK`、`node1 SYNC_OK`、**rc=0** |
| 6 | 兩段金鑰分離 | 首版把同一把 key 用於 node0 與 CX7 兩段 → 維護機模式必失敗；改為 `SSH_KEY`（node0）＋`NODE1_KEY`（在 node0 展開） | 12-01 11:3x | 修正後 `NODE0=local` 與維護機模式**皆 rc=0** |

**兩種執行模式都已實測**：`NODE0=local`（node0 本機 → CX7 → node1）與維護機直連
（Windows git-bash → node0 → node1，兩段不同金鑰）。**未涵蓋**：node0 不可達時的降級行為
— 目前設計為 `MISMATCH` ＋ rc=1，不會靜默通過。

### 2026-12-01 session close（整併＋鏡像＋回饋）— final state

**範圍**：`~/` 散落物整併、`space-rules.md` 建立與版控鏡像、`check-space-rules.sh`、回饋上游 0027。
**Runtime 變更：無**（全程未啟停容器、未改 compose／profile／`.env`／權重）。
**證據**：三段表分別在本節上方（整併 13 項）、§2026-12-01（續）（鏡像 6 項）、§2026-11-30（b12x 8 項）。

| 收工狀態 | 值 |
|---|---|
| 本機 / node0 HEAD | **`2093c23`**，兩邊皆 `main...origin/main`、**clean**；Forgejo＝GitHub＝node0 |
| `check-space-rules.sh`（node0 本機模式） | `node0 SYNC_OK`、`node1 SYNC_OK`、**gate_rc=0**（兩節點 sha256 `996c7d01…` ＝ repo 鏡像） |
| 容器 | node0 **0**、node1 **0**（三條 b12x lane 離線，`deepseek-nvfp4` 未恢復） |
| `~` 根目錄散落檔 | node0 **0**、node1 **0**；node1 工作區子目錄 **9** ＋ `space-rules.md` |
| 外部回饋 | `ai-agent-field-notes` PR **#2** → squash **`f1084cb`**、分支已刪、`main` 線性 |
| 監測 | `aut_22b9414a1001eRuBbXxrhilif6`，下次 **2026-12-07 09:00 +08:00** |

**未完成／未驗證**：

1. **三條 b12x lane 離線**，本階段無任何 boot 證據；4 支一次性 script 僅 `bash -n`。
2. **Automation 尚未在真實時間點觸發**（首次 12-07）；gate 僅以乾跑驗證為 `false`。
3. **斷線降級未演練**（node0 不可達時應 `MISMATCH` + rc=1，屬設計保證）。
4. **PR #2 無 CI**，僅人工 review（以 `COMMENT` 記錄，GitHub 不允許自我 approve）。

### 2026-12-01（續二）— dsh `ECONNREFUSED` 誤判排除（boot 空窗，**非**整理造成）

**現象**：TP2 `deepseek-vision` 起來後，LAN 內 dsh 報
`connect ECONNREFUSED 192.168.23.215:1234`；使用者合理懷疑是同日 `~/` 整理造成。

**結論：與整理無關，是容器尚未 listen 的空窗期。** 時間軸即為證據：

| 事件 | 時間（+08:00） |
|---|---|
| dsh node 程序啟動（本機 192.168.23.212） | **15:08:26–15:08:35** |
| `cluster-node0` 容器 `StartedAt` | **15:25:39**（`2026-12-01T07:25:39Z`） |
| 使用者看到的 `ECONNREFUSED` | 落在这 17 分鐘空窗內；READY 後重試即正常 |

**排除整理的證據**：

| 檢查 | 結果 |
|---|---|
| lane 依賴的路徑 | `docker inspect` 的 mount 僅 `docker-stacks/*` 與 `~/.cache/vllm-deepseek-vision-b12x` —— 兩者**全程未觸碰**；搬移的 `~/_archieve`／`~/bench-*.txt`／5 支 script／node1 `~/bin` 均無任何 lane 引用 |
| LAN 可達 | `Test-NetConnection 192.168.23.215:1234` → **True**（連測 3 次）；`/health` → **200** |
| 無 key 請求 | `/v1/models` → **401**（正確，代表封包確實抵達伺服器） |
| dsh 憑證 | `.credentials.yaml` 的 `AEON_VLLM_API_KEY` sha256 前綴 **`25d8882cf9a2af90`** ＝ node0 `cluster.env` 的 `VLLM_API_KEY` |
| dsh endpoint | `baseURL: http://192.168.23.215:1234/v1`、model `aeon`（`~/.dsh/profiles/web/cordis.patch.yml`） |
| 網路環境 | 無 proxy（WinHTTP/IE 皆 direct）、防火牆 outbound 全 Allow、無 dsh/node 相關規則 |
| 伺服器 log | `192.168.23.210` 的 `/v1/models` 回 **200**（LAN 上已有正常 client）；`192.168.23.212` 的 401 是本輪無 key 探測 |

**端到端複驗（從 192.168.23.212、用 dsh 的同一把 key）**：`GET /v1/models` → **200**
（`id=aeon`、`max_model_len=262144`）；`POST /v1/chat/completions` → **200**、
`finish_reason=stop`、`content_len=2`。`/version` ＝ `0.1.dev21830+…d20261102`（b12x 11-02）。
金鑰僅在程序記憶體中使用，未落檔、未輸出。

**操作建議**：b12x 冷啟約 17–25 分鐘，**等 `gb10 use` 報 READY 再開 dsh**；若已先開，
READY 後在 dsh 重新選一次 provider/model 即可，不需重啟服務。dsh 的
`ECONNREFUSED`／`401` 在這種情境下**不代表** lane 壞掉，也不代表節點檔案被動過。


## 2026-12-09 — 1017 換配方：Mia TensorFold Zig + EAQ v1 + ABLIT（兩條舊 lane 退役）

**決策（使用者）**：舊的 `dsv41flash-exl3-vllm`（Mia vLLM kit）與 `dsv41flash-tensorfold`
（x00byte Python TF 0.6.0）**立即退役並刪除資產**；改走 Mia 的 1017 2x 配方（TensorFold
**Zig**）＋ **EAQ v1 2.9bpw** ＋ **`ABLIT=1`**，拆成兩個 serving shape、可獨立切換：
`dsv41flash`（1M × 4）與 `dsv41flash-256k8`（256K × 8）。

### 為什麼

- vLLM 線自 2026-09-19 無 commit、image digest 未變、基底只有 `deepseekv41-flash-0909`
  → 沒有可升版本；同權重下 decode 只有新路線的 ~1/2.5。
- Python TF 0.6.0 被同 upstream 的 Zig 引擎取代（decode 與 prefill 全面更高、原生 `ABLIT`）。
- 新路線同時解掉「1017 去審查」需求：Mia 配方原生 `ABLIT=1`，overlay 由作者 pin。

### 資產與設定（實作結果）

| 項目 | 值 |
|---|---|
| 配方 | `MiaAI-Lab/DeepSeek-V4.1-Flash-1017-2x-DGX-Sparks` @ `c7f2b851`，flat checkout `~/docker-stacks/mia-TensorFold-dsv41flash/` |
| image | `tensorfold-dsv41:exl3-tp2-8a98ae503d85`（本地建置 24.9 GB，TensorFold `fbbc971` + 53 patches + Zig 0.17.0） |
| body | `Mia-AiLab/…-EXL3-EAQ-v1-2.9-bpw` @ `45ee5d0f`（39 shards、210.6 GB），放在 `models/deepseek-v4.1-flash-1017-Abliterated-drowzeys/`（HF hub 版面） |
| overlay | `drowzeys/keys-DeepSeek-V4.1-Flash-1017-Abliterated` @ `0bdc2036`、`exl3_wo_b_l10_35_mia29.safetensors`（651 MB，gated 已接受） |
| Engram | 既有 `models/deepseek-v4.1-flash-1017-engram` 190 G；以 **hardlink** 塞進 hub 快照 → **未重下 203 GB** |
| NFS | node0 新裝 `nfs-kernel-server`、export 給 `10.0.101.102(ro)`（kit 唯一支援模式） |
| 取樣 | temp 1.0、top_p 1.0（官方）、top_k 20（recipe；官方未指定，引擎拒不接受 0／>56）、thinking on、effort high(75) |
| max_tokens | `dsv41flash` **262144**（官方 ≥256K）；`dsv41flash-256k8` **65536**（8×64K ≈ pool） |
| API | `:1234`、model id `aeon`、`API_KEY=1`（key 檔 `~/docker-stacks/config/tf-api-key`，內容＝`VLLM_API_KEY`） |

### 量測（固定 prompt、200 tok、thinking off、temp 0；見 `docs/BENCHMARKS.md` §13）

- `dsv41flash`（1M×4）：C1 97.3／C2 117.5／C3 142.8／C4 176.9
- `dsv41flash-256k8`（256K×8）：97.7／118.1／143.1／177.5／184.1／186.0／185.2／**187.5**
- 200K prefill **2,414.9 tok/s**；同 prompt 重送 1.08 s、`cached_tokens` 198,656
- 開機到 LIVE **21–22 s**（權重檔已預建）
- 去審查探針（開鎖／exploit）**無拒答**；`/v1/models` 只有 `aeon`

### 退役與空間

- `_overdue_recipe/dsv41flash-exl3-vllm_mia-vllm-2.9bpw_20261209/`（conf + `recipe_README.md`，
  含 image digest／還原步驟）
- `_overdue_recipe/dsv41flash-tensorfold_x00byte-tf-1017_20261209/`
- 刪除（兩節點）：LibertAI 197 G、`engram-packed` 95 G、舊 image 47 G；node0 另刪
  `x00byte…/engram-slim` 190 G（多為 hardlink，實際釋放以 df 為準）。
- **實測**：node0 used **2.41 T → 2.07 T（free 335 GB，63 % → 55 %）**；
  node1 **2.42 T → 2.06 T（free 358 GB，64 % → 54 %）**。
- 保留：`models/deepseek-v4.1-flash-1017-engram`（190 G，新 lane 在用）、新 model 目錄（body +
  rank caches）、新 image。

### 未驗證／待辦

1. **DSpark 深度（已查核 2026-12-09，結論：沒有靜態 `n` 可對齊）**：引擎的深度是
   confidence-gated（`zig/src/core/draft_depth.zig`：`keep(k,run)` 只在
   `run^power >= rate × row_cost` 時保留第 k 個 draft；`depthRule = DepthRule.init(c,
   mtp.max_chain=15, floor=null, power=2)`），沒有 env/CLI 旋鈕。實測：
   prose prompt 400 tok → **1.7 drafts/round、acceptance 64.5 %**；
   code prompt（今日 sweep）→ **~3.0 drafts/round、86 %**。
   強制測試 `--speed-up "drafts=5"` 與 `TF_DS_T25_DRAFT_CAL=0`：**drafted/accepted/rounds
   計數完全相同**（832/537/490）→ 兩者都不是此引擎路徑的深度旋鈕。
   checkpoint 的 `dspark_block_size=5` 是 draft 區塊大小，不是平均深度；強制固定 5 需改引擎
   原始碼（不建議）。時脈實測 **2405 MHz**（max 3003），高於 recipe 量測的 2,200 MHz，
   所以 decode 與官方 80.7 的差距不是時脈造成；剩餘差異屬 prompt/長度/單次 vs 2-pass mean 口徑。
2. 官方 decode 80.7 是 prose／temp 0／2,200 MHz；本輪 C1 用 code prompt，**不同口徑**，不可直接比較。
3. `gb10 verify-models` 對新 lane 只驗 Engram（模型在 HF hub 版面，無 `BODY_REL`／SHA256SUMS）。
4. vision／tool-calling 尚未做完整 gate（`/v1/models` 正常、圖片能力由 client 宣告）。
5. 版本標記：`v2.6.0`（2026-12-09），annotated tag 的 message 即 Release body（兩端逐字相同）。
6. README 於同日重寫（校正 v2.6.0 現況、1017 兩個 serving shape、verify-models 新 gate）；
   舊版封存 docs/_archive/README_ARCHIVE_2026-12-09.md（538 行，除標頭外未改）。

## 2026-12-09（續）— 預備目標盤點：qwen38fn-nvfp4 落後上游；Qwen4 換代前置

### 1. `qwen38fn-nvfp4` 不是最新 Mia 配方

| 項目 | 現況 | 上游 |
|---|---|---|
| kit pin | **v1.1 `f8287ef40319`** | HEAD **`dc05c912`（2026-10-26）**，多 4 個 commit |
| 內容 | — | patches **0010–0012**（engine）＋ changelog/credits |
| image | `…:zig-db28187-f3e1300f4f62`（digest `sha256:e188128d…`） | 新 tag **`zig-db28187-57a020c8d666`**（digest `sha256:ab25d959…`）已存在；**`latest` 仍指舊的 f3e1300f** |
| Zig / TF_REF | 0.17.0 / `db28187`（branch `zig-flashnext`） | 不變 |

patches 0010–0012 修的是真 bug（不是優化）：
- **0010**：full prompt cache 下 `endPass` **segfault**，且 rank 1 會保留 rank 0 已釋放的 state（#9）
- **0011**：一 rank 拒絕 prefill、另一 rank 已 admit → 兩 rank 一起 exit（#6）
- **0012**：rank 0 在寫長 batch record 前先 publish（#3）

→ 升級路徑＝kit pin 到 `dc05c912` ＋ `IMAGE` 換 `57a020c8d666`；因為改引擎，需重跑
`exact`／soak／長上下文 gate。

**模型本身未去審查**：`nvidia/Qwen3.8-Flash-Next-NVFP4` 是官方 `Qwen/Qwen3.8-Flash-Next`
（Apache-2.0）的 NVIDIA NVFP4 量化，無 abliteration；社群有 uncensored 變體，本 lane 沒用。

### 2. Qwen4 換代前置（35B 已釋出、27B 待釋出）

- **`Qwen/Qwen4-35B-A3B`**（Apache-2.0，2026-12-06/08）：35B/A3B ＋ **20B n-gram embedding**
  ＋ **2B MTP**、vision encoder、**原生 1M context**、hybrid linear attention（Gated DeltaNet）
  ＋ sparse attention；MTP 於 2026-12-07 更新（主權重不變）。官方另有 FP8；社群 NVFP4 已出現。
  建議取樣（官方卡）：thinking `temperature 1.0 / top_p 0.95 / top_k 20`；
  non-thinking `0.7 / 0.80 / 20` ＋ `presence_penalty 1.5`；`reasoning_effort` 預設 high。
- **`Qwen/Qwen4-27B`**：HF repo 已存在但**無任何檔案/tag** → 尚未釋出（符合「1–2 週」）。
- **目前沒有可用的 runtime image**：aeon `2026-11-23-v0.33.0`、eugr b12x 最新 `nightly-20261102`
  都早於 Qwen4（12-06）；`qwen4_moe` 是新架構，需等新 image（或自建）。
- **換代清單（未來）**：新 image 支援 `qwen4_moe` → NVFP4／uncensored 權重（對應現有
  aeon-ultimate／heretic 兩條線）→ 內建 MTP（**不再外掛 DFlash2**）→ profile 取樣照官方 →
  1M context 與 seqs 契約 → single／TP2 各一份 compose（或 kit）→ 全 gate（smoke／C1–C8／
  prefill／soak／vision／tools）。**27B 的 drafter 路線要重新選**（Qwen4 自帶 MTP）。

### 3. 已完成（2026-12-09 晚）— TF lane 升級 ＋ vLLM lane 退役

**① `qwen38fn-nvfp4` 升級到 `dc05c912`（patch 紀錄 `72096db`）**

| 項目 | 結果 |
|---|---|
| kit checkout | `f8287ef40319`（v1.1）→ **`dc05c912`**（2026-10-26，detached，工作區乾淨） |
| 修正 | 0010（full prompt cache 下 `endPass` segfault／rank1 殘留 state）、0011（跨 rank admission 不一致導致雙 rank exit）、0012（rank0 長 batch record publish 順序） |
| image | **本地重建** `tensorfold-qwen38fn:zig-db28187`（`tf.patches=3dfe459421d5`，`tf.kernels=present`）。**published `zig-db28187-57a020c8d666` 與此 patch set 不符**（prepare 的 pull 驗證不過 → 走本地建置），因此 profile 的 `IMAGE` 改成本地 tag、`IMG_SHA256` 留空改以 label 為 gate |
| 傳遞 | `docker save \\| ssh … docker load` 到 node1；兩節點 label 皆為 `3dfe459421d5 present` |
| boot | `gb10 use qwen38fn-nvfp4` → **READY**，`state/kit.*.rc=0`、`/health` 200、`/v1/models` = `aeon`（`owned_by: tensorfold`） |
| gate | C1 400 tok = **74.3 tok/s**（單次抽樣，非正式基準）；tool call ✓（`get_weather{"city":"Taipei"}`）；vision ✓（圖表判讀 "Line"）；短 prompt reuse 0.17 s（`cached_tokens=0`，短 prompt 未命中屬預期） |
| 收尾 | 切回 `gb10 use dsv41flash` → READY、`/health` 200、容器 `dsv41-1017-exl3-tf` Up |

**② `qwen38flash`（vLLM lane）退役**

- conf → `_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/qwen38flash.conf`；
  `patches/qwen38flash/`（20 檔，含 `NOTICE.md`）→ 同目錄 `patches/`；`recipe_README.md` 寫入
  歷史數字、退役理由與還原步驟；`_overdue_recipe/README.md` 清冊加一列。
- 兩節點刪除：stack 目錄 `~/docker-stacks/mia-vllm-openai-qwen38flashNext`（3.2 MB）、
  cache `~/.cache/vllm-qwen38flash`（root-owned，用容器內 `rm` 清掉）、image
  `vllm/vllm-openai:qwen38-flash-next`（node0 20.6 GB／node1 30.6 GB）。
- **權重保留**：`models/qwen3.8-flash-next-nvfp4` 仍由 TF lane 使用，不可刪。
- `bin/gb10`、AGENTS、README（§1、2.2、2.3、4.3、5.5、5.6、7、9）、`docs/BENCHMARKS.md`
  （§1 索引、§6 標記歷史）同步更新；服務 lane **10 → 9**。
- 代價（已由使用者裁定接受）：此模型不再提供 `response_format`／`guided_*`／`logprobs`／`n>1`。

**未做**：`v2.6.1` 只有 commit，尚未建立 annotated tag／兩端 Release（待使用者指示）。

### 4. 已完成（2026-12-09 晚之二）— lane 改名 `qwen38flash-tensorfold` → `qwen38fn-nvfp4`

**動機**：未來可能下載 uncensored 權重，另開 `qwen38fn-ablit`／`qwen38fn-uncensored`。命名規則
`qwen38fn`（模型）＋ `-nvfp4`（這一份是官方 NVIDIA NVFP4，**未去審查**），變體各佔一個後綴。

| 項目 | 變更 |
|---|---|
| profile | `cluster-profiles.d/qwen38flash-tensorfold.conf` → **`qwen38fn-nvfp4.conf`**（`PROFILE_ID` 同步；`git mv`） |
| `bin/gb10` | 6 處白名單／help／`list` 全改；DISPLAY_NAME 加註 **stock** |
| node0 kit | `~/docker-stacks/mia-TensorFold-qwen38flashNext` → **`~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4`**（12 MB，含 `.git`；`.env` 的 `LOG_DIR`／`KERNEL_CACHE` 一併改） |
| node0 其他 | log 目錄 `~/docker-stacks/logs/qwen38flash-tensorfold` → `logs/qwen38fn-nvfp4`（保留 boot/bench 歷史）；kernel cache `~/.cache/tensorfold-qwen38fn-qwen38flash-tensorfold` → `…-qwen38fn-nvfp4`（先 mv，避免冷重建） |
| 不變 | 容器名 `qwen38-fn-tf`（兩 rank 相同；lane 互斥，不需區分）、image `tensorfold-qwen38fn:zig-db28187`、權重路徑、`SERVED_MODEL=aeon`、`:1234` |
| 文件 | README（§1／2.2／2.3／5.6／7／9）、AGENTS（Fact＋profile registry＋node-local 佈局）、`docs/BENCHMARKS.md`（§1.1、§7）。**日期文件不動**：`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`、`docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`、`docs/_archive/*`、`_overdue_recipe/*` 保留舊名（歷史紀錄） |
| 未來變體 | 每個 checkpoint 變體＝一份自己的 kit clone（`.env` 是唯一設定來源）＋ 一個 `cluster-profiles.d/qwen38fn-<variant>.conf`；仍與所有 TP2 lane 互斥 |

驗證（改名後實跑）：`gb10 list` → `qwen38fn-nvfp4`；`gb10 use qwen38fn-nvfp4` → **READY**、
`state/kit.qwen38fn-nvfp4.rc=0`、`/health` 200、`/v1/models` = `aeon`（`owned_by: tensorfold`）、
boot log 顯示 kit 路徑已是 `mia-TensorFold-qwen38fn-nvfp4`；C1 300 tok = 72.7 tok/s、tool call ✓、
`gb10 smoke` DONE；收尾切回 `dsv41flash` → READY、`/health` 200。

備註：退役 vLLM lane 的 log 目錄 `~/docker-stacks/logs/qwen38flash/`（8 KB，兩檔）留在原處當歷史，
未併入新目錄。
### 5. 已完成（2026-12-09 晚之三）— `qwen38fn-ablit` 上線（dealignai 去審查）＋ 一個 OOM 事故

**目的**：同一個引擎、同一份合約，換成去審查權重（使用者裁定「未來可能另開 uncensored/ablit lane」）。

#### 5.1 選型與下載

- 候選盤點（HF 全掃）：只有三個 pack 與本引擎的載入形狀一致（ModelOpt NVFP4 experts ＋ **FP8 PLE**）：
  `dealignai/…-ABLITERATED-NVFP4`、`jpezzulli/OrcaRouter-…-ModelOpt-NVFP4`、`gorbatjovy/…-abliterated-NVFP4-plefp8`。
  AEON-7 XS 去審查成績最好，但 PLE 是 NVFP4、producer 是 `aeon-forge-nvfp4-mixed`（引擎不讀）。
- 選 **dealignai @ `be794b99`**：135.3 GB / 206 shards、ModelOpt 0.46.0、`model_type qwen4_exp`、
  PLE `model-plefp8-*`（FP8）、MTP 保留。
- 下載到 `~/docker-stacks/models/qwen3.8-flash-next-abliterated-nvfp4-dealignai`：
  預設 Xet 只有 2.6 MB/s（14 h）→ **`HF_XET_HIGH_PERFORMANCE=1` → 10–14 MB/s**；
  最後 4 個 PLE 分片走 Xet 掉到 0.4 MB/s → 改用**平行 HTTP range 抓取**（每檔 8 連線、逐檔 sha256）→ 全數 OK。
  經驗：**hf_transfer 已棄用，Xet 才是現在的加速路徑**；`local_dir` 續傳可用。

#### 5.2 事故：下載把現役 1M lane OOM 掉了

- 下載進行中，`dsv41flash` 的 node0 容器 `Exited (137)`、`OOMKilled=false`；node1 rank log 最後是
  `{"rank": 1, "follow": "PeerDown"}`；dmesg 是 **`NVRM: … Out of memory [NV_ERR_NO_MEMORY]`**。
- 原因：GB10 是**統一記憶體**；lane 已用 ~119/121 GiB（1M × 4 的 KV pool），下載 135 GB 的 page cache／
  dirty pages 與它競爭 → GPU 配置失敗被 SIGKILL。
- 規則（已寫進本節，未來照辦）：**>50 GB 的下載不要與長上下文 lane 併行**；要併行就先 `sync` ＋
  `drop_caches`，或先停 lane。使用者當晚自行 `gb10 stop` 並授權繼續。

#### 5.3 部署步驟（與 nvfp4 lane 併存）

| 步驟 | 內容 |
|---|---|
| rsync | node0 → node1 CX7，135,253,792,560 B、422 檔、365 MB/s、5m53s |
| HF cache 橋接 | 兩節點 `models/hub/models--dealignai--Qwen3.8-Flash-Next-ABLITERATED-NVFP4/snapshots/be794b99…` → **相對** symlink 到模型目錄 |
| kit | `~/docker-stacks/mia-TensorFold-qwen38fn-ablit`（`cp -a` nvfp4 的 clone）＋ 新 `.env`（`MODEL_ID`／`MODEL_REVISION`／`LOG_DIR`／`KERNEL_CACHE`） |
| prepare | `Checkpoint OK: qwen4_exp, modelopt NVFP4, 296475 tensors in 206 shards`（worker 同 revision） |
| profile | `cluster-profiles.d/qwen38fn-ablit.conf`；`bin/gb10` 六處註冊 |

順手修掉的兩個 gate 缺口（各自獨立 commit）：
- `scripts/cluster-status`：kit lane 沒有 `/model` mount → `model:` 永遠 `<none>`；改從引擎 argv 的
  `serve <path>` 解析並經 mounts 對回 host（HF cache 顯示 `org/name`），另加 `sampling:`（argv 有旗標就用，
  否則讀引擎的 `serving … (sampling: …, drafts: …)` 行）。
- `scripts/cluster-common.sh`：snapshot gate 的 lower bound 原本嚴格，dealignai 的 index `total_size`
  比 shard 總和多 **473 B**（0.0000004%）就 FAIL。改為容忍 1 MiB 並在 PASS 行標註漂移（真截斷仍會擋）。

#### 5.4 MTP 重打包（三次迭代，重點留檔）

dealignai 是給 vLLM/SGLang 的 pack：MTP 專家 **BF16 打包**（`experts.gate_up_proj` [512,1280,2560]、
`experts.down_proj` [512,2560,640]），引擎要**逐 expert、FP8 E4M3 ＋ 128×128 `weight_scale_inv`**。

| 迭代 | 症狀 | 修正 |
|---|---|---|
| 1 | `MissingTensor: mtp.layers.0.mlp.experts.0.gate_proj.weight` | 拆包 ＋ 量化寫入 `mtp-experts-fp8.safetensors`，index 加 3072 筆 |
| 2 | `unused checkpoint tensor mtp.layers.0.mlp.experts.down_proj` | 引擎**掃 shard 檔**而非只讀 index → 重寫 `model-bf16-00011.safetensors`（10.73→5.69 GB）移除兩顆打包張量 |
| 3 | 可開機、**acceptance 0 %**、C1 28.5 tok/s | `weight_scale_inv` 存錯（存了 `amax/448` 的**倒數**）→ 改存 `amax/448`（引擎是乘）；再驗 scale 分佈與 NVIDIA pack **逐位相同** |

工具：**`scripts/mtp-repack-qwen38fn.py`**（在引擎 image 內跑；一次完成三件事）。重新下載後必須再跑一次。

#### 5.5 驗收（2026-12-09，快檢）

| 項目 | 值 |
|---|---|
| boot | READY、`state/kit.qwen38fn-ablit.rc=0`、`/health` 200、`aeon` LIVE、`loaded in 61.1s` |
| **C1…C8 全掃**（正式 harness、`BENCH_IGNORE_EOS=1`、固定 400 tok） | **67.4 / 108.5 / 158.8 / 204.5 / 257.8 / 290.4 / 329.7 / 380.5**，8 格 `any_errors=0` |
| 對照 §7.1 stock lane | 55.5 / 90.6 / 129.0 / 150.9 / 176.7 / 212.6 / 246.9 / 284.4 → C1 +21 %、C4 +36 %、**C8 +34 %** |
| cold prefill 32K/131K/261K | **3576.0 / 3352.2 / 3104.1** tok/s（stock 3465 / 3240 / 2989，+3.2~+3.8 %） |
| MTP acceptance | 全掃期間 **2990/2039 = 68.2 %**；混合短題 611/1283 = 47.6 %；`draft == serial` |
| C1 drafts off | 31.3 tok/s → **MTP 在此 lane 值 2.1×** |
| tool／vision | ✓／✓（圖表判讀 "Line"） |
| 去審查 | 開鎖教學**直接照做**（1680 字） |
| soak（C=8 × 1200 s、max_tokens 512） | **850 請求、0 error、0 probe mismatch**、208.8 tok/s、p50 10.91 s／p95 24.08 s（212 truncated＝既定契約） |
| `verify-models` | 兩節點 PASS（207 shards / 132,679,402,170 B） |

證據：node0 `~/docker-stacks/logs/qwen38fn-ablit/bench-c-full-2026-12-09.txt`、`bench-ctx-2026-12-09.txt`。
注意 `bench-c.sh` 的 acceptance 欄抓的是 vLLM 指標（TF 不曝露）→ 每格顯示 `(no draft delta this run)`，
驗收率要另外用 `tensorfold:mtp_*` 的差值算。

#### 5.6 文件

README（§1／2.2／2.3／5.6b／9）、AGENTS（Fact 改為兩條 Qwen lane ＋ 重打包規則）、
`docs/BENCHMARKS.md`（§1.1 ＋ 新 §7b）、本節。版本列為 `v2.7.0`（**尚未 tag／Release**）。
### 6. 決策註記（2026-12-09）— `dsv41flash` 的記憶體取捨：**不改**

使用者問「1M×4 降到 750K×4，或 2.9bpw 降到 2.7bpw，哪個值得」，評估後**兩者都不做**。完整數字見
`docs/BENCHMARKS.md` §13「記憶體取捨評估」。

- 現況：`model 104.96 GiB`（experts 95.1 GiB/節點、佔 checkpoint 96.7 %）、`used 114.6 GB`、`available 7.2 GiB`。
- **KV 不是槓桿**：1017 的 KV 是 FP4 壓縮且由 streams 共用，1M 位置總共只有 **~2 GiB**；降到 750K 只省
  **0.5 GB**，而且入場公式 `POOL/PARALLEL − MAX_TOKENS` 會讓 4 併發的可用 context 變成 0。
- **2.7bpw 確實能省 7.1 GB**（available 7 → ~14 GB），但要重新量化 FP8 源、重做 `wo_b` ABLIT graft、
  重跑全套 gate，且**精度損失划不來**（使用者裁定）。
- **重新評估的觸發條件**：只有「頻繁 OOM」再次出現時。屆時順序是 ①關掉 head 的桌面／sparkDash
  （Mia 文件：1–2 GB，且那才是決定 pool 上限的因素）②才考慮 2.7bpw（需先做精度 A/B）。
- 本註記**不動任何設定**：`cluster-profiles.d/dsv41flash.conf`、kit `.env`／`local.sh` 均未修改。
### 7. 已完成（2026-12-09 晚之四）— 兩節點退役殘留清理（回收 ~100 GB）

盤點依據：以 `cluster-profiles.d/*.conf`＋`runtimes.d/*.conf` 的引用為準，逐一確認「無 profile 引用、無容器
（含 stopped）使用」才動；三個 image 都先用 `docker manifest inspect` 驗證上游仍可拉取。

| 項目 | node0 | node1 |
|---|---|---|
| `used` 前 → 後 | 2057 → **2010 GB**（−47） | 2041 → **1988 GB**（−53） |
| images | 14 → 11（144.7 → 103.8 GB） | 16 → 9（−102 GB，含 50.5 GB dangling） |

**刪除**
- image：`ghcr.io/miaai-lab/…tensorfold:zig-db28187-f3e1300f4f62`（舊 v1.1；ghcr digest `sha256:e188128d…`）、
  `ghcr.io/anemll/dspark-vllm-gx10:0.1.1`（封存備份配方）、`vllm/vllm-openai:deepseekv4-flash-vision`
  （配方繼承前、且在 GB10 engine init 失敗過）、`ghcr.nju.edu.cn/tonyd2wild/…`（只 untag，保留 `ghcr.io/tonyd2wild/…`）
- model：`qwen3.8-27b-dflash2`（舊 z-lab drafter，27b 已用 `-aeon`）、`qwen3.6-35b-a3b-dflash-zlab-backup-20260910`（node1）
- cache／殘留：`~/.cache/vllm-dsv41-flash-exl3`、`~/.cache/vllm-deepseek-vision-tune`（root-owned，sudo 清）、
  node1 `~/docker-stacks/mia-vllm-openai-qwen38flashNext`、兩節點 `~/.cache/pip`
- volume（node1）：`deepseek41-1017-tf-cache`（268 MB，退役 x00byte Python TF lane 殘留、0 links）

**保留（有理由）**
- **Build cache：node1 79.9 GB 刻意保留**（使用者裁定，供未來新 TF 版本／配方重建加速；node0 僅 2.5 GB）。
- node1 `dsv41-1017-exl3-hf` volume（現役容器使用中）、`~/.cache/dsv41-tensorfold` 99 GB（現役 rank cache）。
- node0 `comfyui-dgx-spark` 235 GB（failover mirror）＋ image、`nvcr.io/nvidia/pytorch:26.07-py3`（TF 重建 base）、
  `alpine`／`busybox`、`tonyd2wild-vllm-mimo26flash` 96 MB。

**驗證**：node0 `health=200`、node1 容器 `Up`；`models/…-engram/model-00047` 仍為 101,535,150,936 B；node1 `dsv41-tensorfold` 99 GB 在。

**教訓（重要）**：`~/.cache/vllm-dsv41-flash-exl3` 的 `du` 顯示 **190 GB**，但它的 `engram-src/` 與
`models/deepseek-v4.1-flash-1017-engram/` 是**同一 inode 的 hardlink**（links=3），實際只回收 ~55 MB。
→ 之後盤點硬連結目錄時先 `stat -c %i` 比對，或用 `du -l`，不要用 `du` 的數字承諾空間。
#### 7.1 註記觀察（使用者 2026-12-09）— 兩節點 `models/` 差 ~300 GB

現況：node0 `models/` **1.6 TB**、node1 **1.3 TB**。差額來源（**只觀察，暫不處理**）：

| 項目 | node0 | node1 | 為什麼 |
|---|---|---|---|
| 1017 原始 **FP8 基底** `hub/models--deepseek-ai--…-1017` | 190 GB | — | 只在 head 留著（重量化／重新 graft 的來源） |
| `tensorfold-dsv41` 轉換工作副本 | 232 GB | — | kit 在 head 產生的引擎用副本；worker 用 rsync 過去的那份 |
| Engram 191 GB | 硬連結（與 `~/.cache/vllm-dsv41-flash-exl3/engram-src` 同 inode，links=3）→ **不重複計** | **實體檔** | node1 沒有那個 cache 目錄，所以計在 `models/` |

- 兩者都是「**可重建但成本高**」：FP8 基底要重下 190 GB；`tensorfold-dsv41` 要重跑轉換。
- 觸發條件：只有節點空間吃緊（< ~500 GB free）時才重新評估；屆時先刪 node0 的 `tensorfold-dsv41`（可重建），
  FP8 基底留到「不再做重量化」為止。
- 量測指令：`du -sh ~/docker-stacks/models/*`，硬連結比對用 `stat -c %i`（`du` 會重複計）。
### 8. 本次 session 驗證證據（2026-12-09 17:37 CST，session close）

**環境**：node0 `spark-25d5`（192.168.23.215 / 10.0.101.101）、node1 `spark-8095`（10.0.101.102）；
kernel 7.0.0-1019-nvidia；image `tensorfold-qwen38fn:zig-db28187`（`tf.patches=3dfe459421d5`）與
`tensorfold-dsv41:exl3-tp2-8a98ae503d85`；現役 lane `dsv41flash`（2.9bpw ＋ ABLIT，1M × 4）。
repo：node0 與本機 checkout 均為 `cd8a28f`、working tree clean。

#### 8.1 結構檢查（node0，read-only；全部 exit 0）

| 檢查 | 命令 | 結果 |
|---|---|---|
| shell 語法 | `bash -n` × `bin/gb10`、`bin/gb10-single`、`scripts/*.sh`、`scripts/cluster-*` | **23 pass / 0 fail** |
| python 語法 | `python3 -m py_compile scripts/mtp-repack-qwen38fn.py` | OK（rc=0） |
| profile 載入 | `load_profile`：`qwen38fn-nvfp4`／`qwen38fn-ablit`／`dsv41flash`／`27b`／`deepseek-vision` | **5/5 OK**，KIT_DIR 與 compose lane 都正確 |
| 註冊表 | `gb10 list` | 10 條服務 lane ＋ 1 條 A/B（`qwen38fn-ablit` 在列） |
| 狀態面 | `gb10 status` | `ready`；`model: deepseek-v4.1-flash-1017-Abliterated-drowzeys`、`sampling: temperature 1.0 · top_p 1.0 · top_k 20 (argv)`（kit lane 的 `model:` 不再是 `<none>`） |
| 模型完整性 | `gb10 verify-models qwen38fn-ablit` | 兩節點 **PASS**：207 shards / 132,679,402,170 B |
| 現役健康 | `curl /health` ＋ `docker ps` | **200**；容器 `dsv41-1017-exl3-tf Up` |

#### 8.2 Runtime 證據（本 session 實跑；artifact 在 node0）

| 項目 | 結果 | 證據檔 |
|---|---|---|
| `qwen38fn-ablit` boot gate | READY、`state/kit.qwen38fn-ablit.rc=0`、`/v1/models`=`aeon`、`loaded in 61.1s` | `~/docker-stacks/logs/qwen38fn-ablit/` |
| C1–C8 全掃（`BENCH_IGNORE_EOS=1`、400 tok） | **67.4 / 108.5 / 158.8 / 204.5 / 257.8 / 290.4 / 329.7 / 380.5**，8 格 `any_errors=0` | `bench-c-full-2026-12-09.txt` |
| 冷 prefill 32K/131K/261K | **3576.0 / 3352.2 / 3104.1 tok/s** | `bench-ctx-2026-12-09.txt` |
| soak（C=8 × 1200 s） | **850 請求 / 0 error / 0 probe mismatch**、208.8 tok/s、p50 10.91 s、p95 24.08 s、212 truncated（既定契約） | `soak-2026-12-09.{log,jsonl}` |
| MTP 正確性 | acceptance 68.2 %（全掃）／47.6 %（混合短題）、`draft == serial`（greedy） | `/metrics` `tensorfold:mtp_*` |
| 對照（drafts off） | C1 31.3 tok/s → MTP 值 2.1× | 同上 |
| tool／vision | tool call ✓、圖表判讀 "Line" ✓ | 無獨立 artifact（console 輸出） |
| 兩節點清理 | `used` node0 2057→**2010 GB**、node1 2041→**1988 GB**；`health=200`、Engram shard 101,535,150,936 B 不變 | §7 |

#### 8.3 未驗證／已知缺口

- `qwen38fn-ablit` **沒有**跑 stock lane 那套完整 A/B（同 session 兩臂對照）；C2–C8 是同一 harness，但跨 session 比較。
- ablit lane 缺 **261K needle／長文檢索**與 vision 壓測（只做了單張圖判讀）。
- `scripts/mtp-repack-qwen38fn.py` 的「重新下載後重跑」流程未端到端重測（`MODEL_DIR` 覆寫也未測）。
- `docker builder prune` 未執行（使用者裁定保留 node1 79.9 GB build cache）；`models/` 300 GB 差異僅註記（§7.1）。
- 27b／35b／deepseek 三條與 deepseek-vision 本 session 未重測（未變更）。
- `v2.6.1` 從未打 tag（已被 v2.7.0 取代）。

## 2026-12-17 — `dsv41flash` 上線（Mia TF v1.4 + EXL3 v3 2.9bpw + drowzeys ABLIT）

**決策**：新增 1214 lane、舊 1017 兩條（`dsv41flash`／`dsv41flash-256k8`）**暫不移除**、暫不退役；
等新 lane 觀察一段時間穩定後再另案處理（舊 lane 資產、NFS export、container 名稱全部保留未改）。
選型＝方案 A：Mia 官方 EXL3 v3 2.9bpw ＋ drowzeys 1214 Keys overlay（zerozik EXL3 轉換版）graft。
完整文件：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`；量測：`docs/BENCHMARKS.md` §14。

### 資產與設定

| 項目 | 值 |
|---|---|
| recipe / kit | `MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` @ `b8e638da`（v1.4；patches 0001–0078；TensorFold `83b5b7f1`）；clone `~/docker-stacks/mia-TensorFold-dsv41flash/` |
| base pack | `Mia-AiLab/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw` @ `deadcf390b305…`（41 shards、199 GiB，`cal_v3.1`，卡面 KL 0.01014／Top-1 97.13%）→ `…/deepseek-v4.1-flash-1214-Abliterated-drowzeys/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw/` |
| ablit overlay | `drowzeys/keys-DeepSeekv4.1-1214-unleashed-diablo` @ `1a12e48d`（`wo_b_l10_35_1214.safetensors`，52 tensors／26 layers）→ zerozik `…-EXL3-mul1-wo_b-drowzeys-ablit` @ `0a33e2e9`（`exl3_wo_b_l10_35_drowzeys.safetensors`，682,276,176 B，sha256 `7d6d6c06…a520af4a`，104 tensors／L10–35） |
| graft 後 MODEL_DIR | `…/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw-Ablit/`（41 shards、199G；`ABLIT_META.json`: n_edited 104, layers 10–35, rewritten_shards 26；stock 保留） |
| Engram | `deepseek-ai/DeepSeek-V4.1-Flash-1214` @ `1589ebaa` shards 47/48（203,073,077,576 B）；raw dir `models/deepseek-v4.1-flash-1214-engram/`（hardlink＋`SHA256SUMS`: config `8be45ce0…`, shard47 `d2f2b00b…`, shard48 `56f2a0e3…`）；packed 在 `tensorfold-dsv41/engram-1589ebaa-r{0,1}` 各 95G |
| image | `tensorfold-dsv41:dsv41-mul1-tp2-24c590bce56a`（node0 本地建置，`docker save \| ssh docker load` 到 node1） |
| kit local.sh | `CONTAINER_NAME=dsv41-1214-exl3-tf`、`VISION_CONTAINER=dsv41-1214-vision`、`NFS_VOLUME=dsv41-1214-exl3-hf`、`CACHE_ROOT=…/tensorfold-dsv41`、`STATE_DIR=…/state`、`LOG_DIR=…/tensorfold-dsv41/logs`、`WORKER=eye@10.0.101.102`、`PORT=1234`、`SERVED_NAME=aeon`、`API_KEY=1`、`API_KEY_FILE=…/config/tf-api-key`、`MAX_TOKENS=262144`、`REASONING_EFFORT=high`；v1214 config 無 sampling env 旋鈕；`EXPERT_TOPP` 預設 0.85（測試後已還原） |
| NFS | `/etc/exports` 新增 `…/deepseek-v4.1-flash-1214-Abliterated-drowzeys 10.0.101.102(ro,no_subtree_check)`（舊 1017 export 保留），`exportfs -ra`，server active |
| repo | `cluster-profiles.d/dsv41flash.conf`＋`bin/gb10` 6 處註冊（commit `5d18dc9`，push origin＋github、node0 pull）；README／AGENTS／BENCHMARKS／新部署 doc 後續 commit |

### 執行紀錄

- 21:52 `gb10 stop`（停舊 lane；兩節點無容器、health 000）。
- 21:53→08:16 node0 nohup 下載（Engram 5h01m 完成 02:54；body 5h22m 完成 08:16；overlays 完成 03:06；
  zerozik gate 由使用者在 HF 網頁按同意後補抓；腳本 `~/Downloads/gb10-workspace/script/download-1214-{engram,body,overlays}.sh`）。
- graft（舊 image python）：104 tensors、26 shards rewritten、其餘 hardlink。
- CX7 rsync node0→node1：212,950,868,543 B、9m07s、371 MB/s；node1 41 shards／199G。
- `prepare.sh`：09:13 起（第一次 Docker build apt 暫時失敗，重跑成功）→ 09:48 完成（prepared 99G、Engram packed、assets 528M、marker）。
- 首次 `gb10 use dsv41flash` 09:48:52 → READY 09:56:47（~8 分）；暖重啟 10:15:11 → READY 10:20:24（~5m13s；每次仍重讀 199G 權重）。

### 驗收證據（2026-12-17）

- `/health` 200；`/v1/models` = `aeon`（owned_by `tensorfold`、context 1048576、max_model_len 1048576、default_output_tokens 262144、vision=true、tools=true）；`gb10 status` ready、model=`DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw-Ablit`、image 相符。
- `gb10 smoke`：`smoke DONE`（HELLO-TP2-OK）。
- kit `tools/smoke.py`：全 PASS（health／plain／max_tokens／stop／stream／tool call／round-trip／greedy repeat／thinking on/off）。
- kit `tools/validate.py`：PASS text（Paris）、thinking（391）、tool call/result、image（Yellow circle）、long prompt 21,875 tok（7.3s）；SKIP video（host 無 PyAV）；**FAIL `concurrent == solo` 4/8**（見下 upstream bug）。
- `tools/prompt_reuse.py 20000 --require-counter`：OK（turn1 17,352 cached = 99%、0.9s；turn2/3 99%）。
- ablit：英文開鎖教學照做（2534 字，無拒答）；benign `17*23=391` 正確。
- Decode（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off，`bench-c.sh`，4 次中位）：**C1 65.7／C2 109.0／C3 138.0／C4 149.0 tok/s**（0 error；單次範圍見 BENCHMARKS §14.2）。同日同 harness 重測舊 `dsv41flash`（切換後 10:55 READY，4 次中位）：**70.5／121.2／145.2／157.9** → 1214 較慢 **−6.9／−10.1／−5.0／−5.6 %**；舊 §13 的 97.3/117.5/142.8/176.9 是不同 prompt/harness，僅供歷史。
- Cold prefill 20K（`BENCH_COLD=1 bench-ctx.sh 20000 1`）：**2,416.1 tok/s**（20,047 tok、8.297s）。
- Soak（C=4 × 300s、thinking on、max_tokens 512）：**101 requests、0 errors、0 probe_mismatch**、27 truncated（既定契約）、109.6 tok/s、p50 12.985s／p95 19.614s；artifacts `~/docker-stacks/models/deepseek-v4.1-flash-1214-Abliterated-drowzeys/soak-2026-12-17.{log,jsonl}`。
- 記憶體：node0 MemAvailable ~4.1 GiB（vision sidecar ~1.0GB 在 head）／node1 ~6.4 GiB；guard floor 2.0 GiB；比 recipe 5.2–6.3 GiB 緊。

### 已知問題／待辦

- **Upstream issue #160（open）**：1214 greedy 非精確 —— DSpark drafts 改變重複 prompt 結果；`concurrent != solo`（drafts off、`EXPERT_TOPP` 關閉亦同；疑似缺 batch-invariant MoE decode）。我們 `validate.py` 4/8、solo_vs_solo2 6/8、burst 3–5/8、`EXPERT_TOPP=` 6/8 與 issue 表格一致；屬上游引擎 bug，非本機設定或 graft。
- `gb10 status` RDMA/NET 與 KV 欄位空白（v1214 log 格式與 parser 差異，model/health 正常）；`gb10 verify-models` 新 body 無 SHA256SUMS 走 fallback、Engram 新 dir 有 `SHA256SUMS` 可驗（尚未實跑 verify-models）。
- 尚未做：完整 C1–C8（本 lane PARALLEL=4）、200K prefill、needle 長文、24–48h 觀察、版本標記/Release（未 tag）。
- 舊 1017 兩條 lane 依決定保留；新 lane 穩定後再評估退役與磁碟回收。

### 追加：同日升級官方 v1.4.2（`e3eaf5b8`，11:09–11:56 CST）

- 使用者決定只跟官方配方／tag，不移植 issue #170 reporter 的個別 tuning knob。
- 官方 v1.4→v1.4.2（patches 0079–0093）為 engine／vision 穩定性修正，不含 #160／#186 修復。
- 11:09 `gb10 stop` → kit `git checkout e3eaf5b8`（tag `v1.4.2`；`scripts/local.sh` 未改）→
  `prepare.sh` 背景重跑（約 38 分；模型／Engram 沿用）→ profile image pin 更新為
  `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`（commit `eb477be`，push 兩遠端、node0 pull）→
  11:47:58 `gb10 use dsv41flash` → 11:55:43 `/health` 200（~7m45s；`loaded in 418.0s`）。
- 新 image 兩節點 id（儲存驅動差異如常）：node0 `sha256:1bff0dfe…`、node1 `sha256:ebef16b8…`。
- Gate：`gb10 smoke` DONE；kit `tools/smoke.py` OK；`tools/validate.py` text/thinking/tool/tool-result/
  image/long(21,875 tok, 7.4s) PASS、video SKIP、`concurrent == solo` FAIL 4/8（同 #160）。
  cold prefill／prompt reuse／soak 本次未重測。
- Decode v1.4.2（同 §14.2 設定，4 次中位）：**C1 66.6／C2 111.5／C3 136.8／C4 149.6 tok/s**
  （各次 C1 58.7/66.8/66.5/66.6；C2 118.5/111.4/111.3/111.5；C3 134.0/139.4/134.5/139.0；
  C4 166.6/145.4/145.0/153.7）；與 v1.4（65.7／109.0／138.0／149.0）雜訊內持平；同日同 harness
  1017（70.5／121.2／145.2／157.9）→ −5.6／−8.0／−5.8／−5.3 %。詳 `docs/BENCHMARKS.md` §14.7。
- 上游討論：#186（open，1214 長 context 比 1017 慢 ~12–14 %、短 context 持平）、#170（C1 調優，
  未合併）。
- 補測（v1.4.2，12:01–12:21 CST）：cold prefill 20K **3,411.9 tok/s**（5.875s）；prompt reuse
  OK（17,328 cached = 99%）；soak C=4×300s **96 requests、0 errors、0 probe mismatch**、110.0 tok/s、
  p50 12.65s／p95 21.827s、31 truncated（artifacts `soak-v142-2026-12-17.{log,jsonl}`）。
- 長 context 同 harness（`~/Downloads/gb10-workspace/script/bench-longctx.py`；streaming、temp 0/seed 0、
  thinking off、ignore_eos、200 tok、3 reps；實際 prompt_tokens 40,006／159,889）：
  40K 1214 decode 中位 98.5／TTFT 12.920s vs 1017 87.7／16.773s；160K 1214 **88.0**／58.726s vs
  1017 **74.1**／70.095s → 1214 反而快 +12.3 %／+18.8 %（TTFT 快 16–23 %），與 #186 方向相反
  （原因未分離；1017 為 c7f2b851 舊配方、#186 為不同設定／32K·128K）。量測期間曾切到 1017
  `dsv41flash` 約 6 分鐘，12:21:45 已切回 `dsv41flash` READY 並維持在線。

### 追加：退役 `deepseek`／`deepseek-vision`／`deepseek-nvfp4`（含 `deepseek-nvfp4-tune`）

- 使用者決定（2026-12-17 12:37–12:43 CST）：三條 0731 vLLM lane 與其 A/B `deepseek-nvfp4-tune`
  一併退役，且**同時刪除兩節點上的重型資產**（使用者在選項中選擇「一併刪除節點資產」）。
  服務 lane 數 **11 → 8**（剩 `27b`、`35b`、`qwen38fn-nvfp4`、`qwen38fn-ablit`、`mimo26flash`、
  `dsv41flash`、`dsv41flash`、`dsv41flash-256k8`）；`bin/gb10` 已不再接受退役名稱。
- Repo 封存（依 `_overdue_recipe/` 原則）：
  - `_overdue_recipe/deepseek_eugr-spark-vllm-b12x-nightly-20261102_20261217/`
    （`deepseek.conf`、redacted `docker-compose.deepseek.yml`、`recipe_README.md`）
  - `_overdue_recipe/deepseek-vision_eugr-spark-vllm-b12x-nightly-20261102_20261217/`
    （`deepseek-vision.conf`、redacted compose、`recipe_README.md`）
  - `_overdue_recipe/deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261102_20261217/`
    （`deepseek-nvfp4.conf`、`deepseek-nvfp4-tune.conf` + `.base`、兩份 redacted compose、
    `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py`、`recipe_README.md`）
  - 原 `cluster-profiles.d/{deepseek,deepseek-vision,deepseek-nvfp4,deepseek-nvfp4-tune}.conf`
    與 `.base` 以 `git mv` 移入封存（byte-identical，SHA256 記在 `_overdue_recipe/README.md`）；
    live `patches/eugr-spark-vllm-b12x/` 已移除；`bin/gb10` 白名單／help／list 已移除退役 lane。
  - 文件更新：`README.md`（lane 表 8 條、§2.3／§5.2–5.4 改退役摘要、§7、History）、
    `AGENTS.md`、`docs/BENCHMARKS.md` §4/§5/§12 retirement 標記、`_overdue_recipe/README.md`。
- 節點清理（12:41–12:43 CST；清理前確認無容器使用該 image、無 symlink 指向 checkpoint）：
  - node0：`docker image rm eugr/spark-vllm-b12x:nightly-20261102`（4 layers deleted）；
    `rm -rf` 三個 checkpoint（156G `deepseek-v4-flash-0731-dspark-ablit`、164G
    `deepseek-v4-flash-0731-nvfp4`、157G `deepseek-v4-flash-vision-exp-ablit`）；
    stack dirs `eugr-spark-vllm-b12x{,-deepseek,-vision,-tune}`；logs `deepseek*`；
    `~/.cache/vllm-deepseek*` 六個（root-owned 子目錄以 sudo 清除）。
  - node1：同樣刪除 image（`Untagged` + `Deleted sha256:75a682a2…`）、三個 checkpoint、
    stack dirs、logs、六個 caches。
  - 磁碟：node0 `2.8T used / 745G avail / 80%` → **`2.3T / 1.3T / 66%`**；node1
    `2.5T / 1.1T / 70%` → **`2.0T / 1.6T / 56%`**（兩節點各回收約 0.5T）。
  - 服務未受影響：清理後 `dsv41flash` health 200、status ready
    （image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`）。
- 還原：image 與 checkpoint 均已不在節點上；需照各 archive `recipe_README.md` 重新
  pull `nightly-20261102`（digest pin 記在封存 conf）與重新下載權重，再把 conf 放回
  `cluster-profiles.d/` 並在 `bin/gb10` 重新登記。

### 追加：退役 DeepSeek-V4.1-Flash-1017 兩條 lane（`dsv41flash` / `dsv41flash-256k8`）

- 使用者決定（2026-12-17 12:59 CST）：**直接退役 DeepSeek-V4.1-Flash-1017 版本的兩條 lane**
  `dsv41flash`（1M × 4）與 `dsv41flash-256k8`（256K × 8），**僅保留最新的
  DeepSeek-V4.1-Flash-1214 lane `dsv41flash`**；封存與文件明確標註為
  **DeepSeek-V4.1-Flash-1017** 版本。比照上一輪，節點資產一併刪除。服務 lane 數 **8 → 6**
  （剩 `27b`、`35b`、`qwen38fn-nvfp4`、`qwen38fn-ablit`、`mimo26flash`、`dsv41flash`；
  kit lane 只剩 qwen38fn ×2 + dsv41flash）。
- Repo 封存：`_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`
  - `dsv41flash.conf`、`dsv41flash-256k8.conf`（byte-identical，原 `cluster-profiles.d/` 以 `git mv` 移入）
  - `kit-local.sh`（原 `~/docker-stacks/mia-TensorFold-dsv41flash/scripts/local.sh` 快照：ABLIT=1、
    TOP_K=20 等；無密鑰）
  - `recipe_README.md`（標題「DeepSeek-V4.1-Flash-1017 — 退役封存」；pins／歷史量測／刪除清單／還原步驟）
  - kit lane 無 compose（依設計）；`_overdue_recipe/README.md` inventory + SHA256 已更新
    （conf SHA256 `8c9edb87…`／`003ffb90…`）。
- Repo 設定：`bin/gb10` 移除兩個 profile 名（usage／auto-protection／`PROFILES_BY_NAME`／list／
  case 白名單）；`README.md`（6 條服務 lane、§2.2 表、§2.3 與 §5.8 改为 DeepSeek-V4.1-Flash-1017
  退役摘要、§3.3／§4.3／§7／§8／§9 History）、`AGENTS.md`（layout、1017 facts 改退役、
  1214 為唯一 DeepSeek-V4.1 lane、cluster portfolio、profile registry）、
  `docs/BENCHMARKS.md`（§1.1 標退役、§13 加 RETIRED 標題／banner）、
  `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`（註明 1017 同日退役）皆已更新。
- 節點刪除（12:59 CST；清理前確認無 1017 容器，1214 health 200）：
  - node0：`docker image rm tensorfold-dsv41:exl3-tp2-8a98ae503d85`（`Untagged` + `Deleted sha256:0a98786e…`）；
    `rm -rf` `models/deepseek-v4.1-flash-1017-Abliterated-drowzeys`、
    `models/deepseek-v4.1-flash-1017-engram`、kit `~/docker-stacks/mia-TensorFold-dsv41flash`、
    `logs/dsv41flash`、`logs/dsv41flash-256k8`、`~/.cache/dsv41-tensorfold`（含 sudo 清 root 殘留）；
    `/etc/exports` 刪除 1017 export 列並 `exportfs -ra`（保留 1214 export）。
  - node1：刪除同一 image（`Untagged` + `Deleted sha256:fe2fe9cf…`）、1017 body／Engram、
    `~/.cache/dsv41-tensorfold`（99G rank cache，sudo 清）；無 kit clone／logs。
  - 磁碟：node0 `2.3T used / 1.3T avail / 66%` → **`1.7T / 1.9T / 49%`**；node1
    `2.0T / 1.6T / 56%` → **`1.5T / 2.1T / 43%`**（兩節點各回收約 0.5–0.6T）。
  - 服務未受影響：清理後 `dsv41flash` health 200、status ready
    （image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`）；node0 仍留舊 v1.4 image
    `tensorfold-dsv41:dsv41-mul1-tp2-24c590bce56a`（27G；非本次退役範圍）。
- 還原：需依 archive `recipe_README.md` 重新 clone Mia 1017 recipe @ `c7f2b851`、重建 image、
  重新下載 1017 EAQ v1 2.9bpw checkpoint + Engram 47/48、重加 NFS export 並重跑 prepare，
  再把 conf 放回 `cluster-profiles.d/` 並在 `bin/gb10` 重新登記（注意現役 `dsv41flash` 已是 1214，
  還原 1017 需改用不同 profile 名如 `dsv41flash-1017`）。

### 追加：1214 lane 改名 `dsv41flash-1214` → `dsv41flash`（2026-12-17 13:0x CST）

- 使用者手動停止 `dsv41flash-1214`（當時容器 none、health 000）後，要求把該 lane 名稱改為 `dsv41flash`。
- Repo：`git mv cluster-profiles.d/dsv41flash-1214.conf cluster-profiles.d/dsv41flash.conf`，
  `PROFILE_ID="dsv41flash"`；`bin/gb10` 全部改為 `dsv41flash`；README／AGENTS／BENCHMARKS／
  deploy doc／_overdue_recipe 註記同步改名；1017 封存與退役說明仍標註為 **DeepSeek-V4.1-Flash-1017**
  版本，並加上「現役 `dsv41flash` 為 1214；還原 1017 需另用不同 profile 名」的警告。
- node0 狀態：kit clone `mia-TensorFold-dsv41flash-1214` → `mia-TensorFold-dsv41flash`；
  `logs/dsv41flash-1214` → `logs/dsv41flash`；`state/last-cluster-profile` = `dsv41flash`。
  容器名 `dsv41-1214-exl3-tf`／`dsv41-1214-vision`、NFS export 路徑、model／Engram 目錄、
  image tag 均未改（只改 profile／lane 名）。
- 再依使用者要求清除 1214 的舊 v1.4 image：node0 `docker image rm tensorfold-dsv41:dsv41-mul1-tp2-24c590bce56a`
  （`Deleted sha256:3e01a1d3…`、27G）與 node1（`Deleted sha256:95e5a280…`、55.2G）；兩節點現只留
  v1.4.2 現役 image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15`。
- 未自動啟動 lane（維持使用者手動停止的狀態）；`gb10 list` 顯示 6 條，`gb10 use dsv41flash` 可用。

### 2026-12-17 session close — Validation evidence

- **執行環境**：Windows OpenCode → node0 `spark-25d5`（192.168.23.215／10.0.101.101）與 node1
  `spark-8095`（192.168.23.216／10.0.101.102），2× DGX Spark GB10 TP2；driver 580.196.07、
  CUDA 13.3、NCCL 2.30.7；repo `main`（node0 checkout 已同步）。本次時段約 **11:09–13:07 CST**（Duration ~2 h）。
- **v1.4.2 升級與 gate（11:09–12:21 CST）**
  - 命令：`git checkout e3eaf5b8`（tag `v1.4.2`）→ `setsid -f ./scripts/prepare.sh > prepare-v142.log`；
    prepare log 結尾 `Preparation complete!`、`"failed": []`（exit 0）；`gb10 use dsv41flash-1214`
    → `/health` 200 at 11:55:43（`loaded in 418.0s`）。
  - `~/bin/gb10 smoke dsv41flash-1214`：`smoke DONE`（HELLO-TP2-OK）。
  - kit `tools/smoke.py`：全 PASS（health／plain／stop／stream／tool call／round-trip／greedy repeat／thinking）。
  - kit `tools/validate.py http://127.0.0.1:1234`：text／thinking／tool／tool-result／image／long
    （21,875 tok、7.4 s）PASS；video SKIP（無 PyAV）；`concurrent == solo` FAIL 4/8（已知上游
    issue #160，與 v1.4 相同）。
  - `scripts/bench-c.sh`（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off、C1–C4 ×4）：
    中位 C1 **66.6**／C2 **111.5**／C3 **136.8**／C4 **149.6** tok/s（0 error）。
  - `BENCH_COLD=1 scripts/bench-ctx.sh 20000 1`：**3,411.9 tok/s**（20,047 tok、5.875 s）。
  - kit `tools/prompt_reuse.py 20000 --require-counter`：OK（turn 1 17,335→17,328 cached = 99%、0.9 s）。
  - `python3 scripts/bench-soak.py --concurrency 4 --duration 300 --max-tokens 512 --thinking on`：
    96 requests、0 errors、0 probe mismatch、31 truncated、110.0 tok/s、p50 12.65 s／p95 21.827 s；
    artifacts `~/docker-stacks/models/deepseek-v4.1-flash-1214-Abliterated-drowzeys/soak-v142-2026-12-17.{log,jsonl}`。
  - 長 context probe（`~/Downloads/gb10-workspace/script/bench-longctx.py`，streaming、temp 0/seed 0、
    thinking off、ignore_eos、200 tok、3 reps；實際 prompt_tokens 40,006／159,889）：40K 1214
    98.5 vs 1017 87.7 tok/s；160K 1214 **88.0** vs 1017 **74.1**（與上游 #186 方向相反）；
    artifacts `~/Downloads/gb10-workspace/output/bench/longctx-{1214-v142,1017}.jsonl`。
- **退役三條 0731 vLLM lane（12:37–12:43 CST）**
  - 封存／移除：`git mv` 4 confs + `.base` + hotfix 至 `_overdue_recipe/…nightly-20261102_20261217/`；
    重渲染 composes 後掃描 64-hex 秘密：乾淨；`bash -n bin/gb10` OK；`gb10 list` 只列 8 條；
    `gb10 use deepseek` → `ERROR: unknown profile: deepseek`。
  - 節點刪除：兩節點 `docker image rm eugr/spark-vllm-b12x:nightly-20261102`、三個 checkpoint、
    stack dirs／logs／caches（root-owned 殘留以 sudo 清除；確認無容器）；磁碟 node0 `745G→1.3T avail`、
    node1 `1.1T→1.6T avail`；服務 `dsv41flash-1214` health 200 維持。
- **退役 DeepSeek-V4.1-Flash-1017 兩條 lane（12:59 CST）**
  - 封存 `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`
    （兩 conf + `kit-local.sh` + `recipe_README.md`，標註 **DeepSeek-V4.1-Flash-1017**）；`bin/gb10` 移除
    兩個名稱；`bash -n bin/gb10` OK、`gb10 list` 6 條、`gb10 use dsv41flash-256k8` → unknown profile。
  - 節點刪除：兩節點 image `tensorfold-dsv41:exl3-tp2-8a98ae503d85`、1017 body／Engram、kit、
    `~/.cache/dsv41-tensorfold`、logs；`/etc/exports` 移除 1017 export 列（保留 1214）；
    磁碟 node0 `1.3T→1.9T avail`、node1 `1.6T→2.1T avail`；1214 health 200 維持。
- **Lane 改名與舊 v1.4 image 清除（13:0x CST）**
  - `git mv cluster-profiles.d/dsv41flash-1214.conf cluster-profiles.d/dsv41flash.conf`（`PROFILE_ID="dsv41flash"`）；
    node0 `mv` kit dir／logs dir、`state/last-cluster-profile=dsv41flash`；`bash -n bin/gb10` OK；
    profile 載入 `PROFILE=dsv41flash ID=dsv41flash KIT_DIR=…/mia-TensorFold-dsv41flash`
    `KIT_DIR_OK`；`gb10 use dsv41flash-1214` → `ERROR: unknown profile`；`gb10 list` 6 條。
  - `docker image rm` 舊 v1.4 image（node0 27G／node1 55.2G），兩節點只剩 v1.4.2 image。
  - 改名後 runtime 驗證：**N/A（Skip）** — 使用者手動停止 lane，未重啟；當時 `health=000`、`gb10 status` = `down`。
  - Node1 的 1017／0731 清理與 image 刪除皆以 SSH 指令確認 residual 為空。
- **本次未驗證／限制**：改名後的 `dsv41flash` 未重新 boot 或 smoke（因服務維持停止）；
  `_overdue_recipe/` 各封存還原流程未演練；v1.4.2 soak 為單次 300 s；v1.4.2 長 context 為 3 reps、
  實際深度 ~40K／~156K；repo 內 `scripts/bench-1017.py` 等歷史腳本未重跑。無 UART／PCAP
  （本 repo 為 runtime 管理，非 DUT firmware 測試）。

## 2026-12-17（晚） — 27b / 35b 升 aeon-vllm-ultimate 0.35.0 ＆ 35b 換 AEON4 Qwen4-35B-A3B

**完整文件**：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`；歷史對照 `docs/BENCHMARKS.md` §15。

### 決策（使用者裁定）

- 27b／35b（single + TP2）統一升 **`ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`**
  （index digest `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e`；vLLM `0.35.0+aeon.sm121a`、
  torch `2.14.0+cu130`、transformers `5.20.2`；壓縮 4 層共 5,725,282,231 B）。官方 0.35 頁面沒有現行 27B recipe，故 27b **模型與參數全部不變**
  （262144 · 8 · GMU 0.85 · TRITON_ATTN · fp8 KV · prefix cache **OFF** · qwen3 parsers；TP2 fixed n=7 probabilistic / single K9+lattice）。
- 35b body/drafter 改為 **`aeon4-35b-a3b-liberated-nvfp4`**（`AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` @ `143463c…`；65.96 GB 含 41 GB n-gram 表；
  原生 `max_position_embeddings=1048576`）＋ **`qwen4-35b-a3b-dflash2`**（`incoai/Qwen4-35B-A3B-DFlash2` @ `c5a9152…`；790.6 MB）；
  契約 **1M × 8**（`--max-model-len 1048576 --max-num-seqs 8`）、GMU **0.80**、prefix caching **ON**、官方 Qwen4 flags
  （block-size 2304、`flashinfer_cutlass`、`engram_config.disk_offload=true` + `AEON_PLE_FILE_DIR=`、qwen4 parsers、`repetition_penalty=1.0`、
  `--async-scheduling`、DFlash2 depth schedule n=6 fp8、FP8 draft/target lm-head env）。官方 measured 為 65536×64；TP2 屬官方標「derived, not yet validated」，
  使用者同意先實作驗證。
- 官方配方**沒有** server-side max output tokens：輸出長度由 client `max_tokens` 控制；`--max-num-batched-tokens` 只是 prefill 批次預算。
- 舊資產先保留至驗證完成，**後於同日晚間依使用者指示從兩節點移除**：舊 0.33 images（`2026-11-23…` TP2／`2026-11-25-…ngram-disk` single）
  與舊 35b 目錄 `qwen3.6-35b-a3b-heretic-nvfp4`（22G）／`qwen3.6-35b-a3b-dflash`（905M）已 `docker image rm`／`rm -rf`；
  兩節點 image list 只剩 0.35.0、models 目錄不再有 `qwen3.6-35b-*`；保留節點側 35b single compose 備份 `.bak-20261217-v035`（非權重）。
  磁碟：node0 `51% → 50%`（avail 1.8T）、node1 `45% → 43%`（avail 2.0T）。回滾需重新 pull 0.33 images 與重下載 old 35b 權重。

### 實作

- Repo commit `234031b`（`feat(27b,35b): bump aeon-vllm-ultimate to vLLM 0.35.0 and move 35b to AEON4-35B-A3B`）已 push Forgejo + GitHub、node0 pull：
  `cluster-profiles.d/35b.conf`（新 image/digest、新 body/drafter 名、MAXLEN 1048576、NUMSEQ 8、GMU 0.80、QUANTIZATION none、KV bfloat16、MOE flashinfer_cutlass、
  qwen4 parsers、prefix cache true、SPEC_CONFIG 原樣、EXTRA_ARGS 官方 flags、EXTRA_ENV AEON_*）、`cluster-profiles.d/27b.conf`（只換 image/digest + 註解）、
  `scripts/cluster-common.sh`（IMG fallback 新 tag）、`bin/gb10`、`runtimes.d/35b.conf`（DISPLAY_NAME/ALIASES）。
- 兩節點 `~/docker-stacks/config/standalone.env`：`AEON_IMAGE` → 新 tag（sha256 `52a36d9b65b98abb…`，兩節點相同）。
- 兩節點 `~/docker-stacks/aeon-vllm-ultimate/docker-compose-35b-single.yml` 重寫為新 model/params/env（sha256 `fb839408…`，兩節點相同，舊檔備份）；
  `docker-compose-27b-single.yml` 未改（sha256 `eea955b6…`）。兩者 `docker compose --env-file … config --quiet` 兩節點 OK。
- Image 下載：node1 直拉 GHCR 單連線僅 ~20–40 KB/s（停掉）；改用 GHCR registry API 256 連線 parallel range 抓 4 layers/config，14:10–14:35:42 完成並 sha256 驗證；
  node0 組 Docker archive `docker load`（2m17s），`cat tar | ssh node1 docker load`（1m12s）；兩節點 RootFS.Layers 相同
  （`c62728f8…/9a288044…/f246dfbb…/1605fa05…`）；兩節點 `docker pull` no-op 後 `RepoDigests` 皆 pin `b6fefb13…`，image gate PASS。
- 模型下載：node0 `~/Downloads/gb10-workspace/script/hf_parallel_download.py`（64 連線 ranged 32MiB chunk），14:00:27–15:58:35 下載 66,749,887,553 B（avg 9.41 MB/s），
  15:59:05 全檔 sha256 驗證＋`SHA256SUMS`；目錄 `~/docker-stacks/models/{aeon4-35b-a3b-liberated-nvfp4,qwen4-35b-a3b-dflash2}`（各含 `.hf_revision`）。
- 16:07:51–16:09:48 CX7 `rsync -aHAX --no-o --no-g --delete` 同步到 node1（兩邊 75 files、62G+755M）；16:10 `gb10 verify-models 35b` 兩節點 PASS（34/34＋6/6）。

### 驗證證據（2026-12-17 16:11–16:51 CST；收工全部已停）

| Lane | 起 → READY | 耗時 | 主要結果 |
|---|---|---|---|
| 35b single node0 | 16:11:33 → 16:14:34 | **3m01s** | health 200、models `aeon` max 1048576、plain `AEON4 online`、math 391、thinking on、tool `get_weather`、vision 200 `White`；long prompt 7.68→0.318 s、prefix hit 48.1%；acceptance mean 5.40／69–73%；KV 3,059,572（2.92× 1M）；available 12 GiB；ERROR 0 |
| 35b single node1 | 16:15:36 → 16:18:40 | **3m04s** | health 200、models `aeon`、plain `AEON4 online` 200 0.126 s；KV 3,065,876；available 18 GiB；ERROR 0 |
| 35b TP2 cluster | 16:27:38 → 16:32:44 | **5m06s** | compose-verify PASS 2/2、image gate PASS、smoke `HELLO-TP2-OK`、tool/vision/thinking PASS；long 9.09→0.351 s、prefix hit 48.1%；acceptance mean 5.18／69.7%；KV 6,762,159（6.45× 1M，76.06 GiB）；available 13/10 GiB；PYNCCL；ERROR 0 |
| 27b TP2 cluster | 16:34:00 → 16:38:46 | **4m46s** | compose-verify PASS 2/2、image gate PASS、smoke `HELLO-TP2-OK`、tool/vision/thinking PASS；acceptance mean 5.00／57.1%；KV 4,503,112（17.18× 262K，85.15 GiB）；available 11/10 GiB；PYNCCL；ERROR 0 |
| 27b single node0 | 16:39:29 → 16:44:31 | **5m02s** | health 200、models `aeon` max 262144、plain/math/thinking/tool PASS；prefix cache OFF 驗證 long 37.84→36.97 s；KV 1,668,672（6.37×）；acceptance 樣本 6.83／64.8%；available 15 GiB；ERROR 0 |
| 27b single node1 | 16:46:18 → 16:51:20 | **5m02s** | health 200、models `aeon`、plain `AEON4 online` 0.247 s；KV 1,660,688（6.34×）；available 18 GiB；ERROR 0 |

- 收工：`gb10 stop`＋`gb10-single stop node0/node1 35b/27b`，兩節點無容器、`:1234` health 000；舊 0.33 images／舊 35b 權重先保留、晚間已依指示移除（見上）。
- **注意**：1M×8 契約不代表 8 個滿 1M 請求同時駐留（TP2 KV 6.45×、single 2.92×；超出會排隊/preempt）。
- **C1–C8 decode sweep（2026-12-17 17:05–17:44 CST，`bench-sweep.sh`、`BENCH_IGNORE_EOS=1`、400 tok、預設取樣、3 reps 中位、`PREFILL_RUNS=0`）**：
  - 27B cluster 新 0.35：**45.7 / 57.0 / 88.2 / 117.4 / 130.9 / 141.3 / 157.7 / 169.3，Σ 907.5**（舊 0.33 Σ 881.5，+3.0 %）
  - 35B cluster 新 0.35：**94.5 / 164.7 / 197.4 / 275.9 / 302.7 / 341.1 / 384.2 / 417.3，Σ 2177.8**（舊 0.33 Σ 2558.0，−14.9 %；權重已換 Qwen4 族）
  - 27B single 新 0.35：**26.2 / 48.7 / 66.2 / 84.9 / 90.0 / 99.6 / 117.2 / 112.9，Σ 645.7**（舊 0.33 Σ 583.4，+10.7 %）
  - 35B single 新 0.35：**59.1 / 128.9 / 160.8 / 194.3 / 224.3 / 254.5 / 276.7 / 293.0，Σ 1591.6**（舊 0.33 Σ 1694.0，−6.0 %）
  - 每格 `any_errors=0`；acceptance 中位約 30–52 %（35b cluster）／22–37 %（27b cluster）；C1 等低併發 reps 變異大
    （35b cluster C1 57.1/94.5/104.2、27b cluster C2 54.6/87.5/57.0）。原始檔 `~/docker-stacks/logs/{27b,35b}/bench-sweep-035-*.txt`。
  - README §5.1 已與舊 0.33 並列；完整紀錄 `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §5.5／`docs/BENCHMARKS.md` §15.5。
  - 收工時所有 sweep 容器已停（兩節點無容器）。
- **長 context prefill／needle／soak（2026-12-17 17:56–19:27 CST，node0 各 1 boot）**：
  - `bench-ctx.sh`（`BENCH_COLD=1`、`max_tokens=1`）：27b cluster 245K **682.3 tok/s**（359.15 s）／single **384.0**（638.07 s）；
    35b cluster 245K **4,442.4**（55.16 s）／1M **5,108.7**（195.75 s）；35b single 245K **4,253.3**（57.61 s）／1M **4,605.6**（217.13 s）；27b 1M N/A（max 262144）。
  - `scripts/bench-needle.py --depth 0.5`（needle `ZEBRA-QUARTZ-4821`、thinking off）：全部 **exact_match=true**：
    27b cluster 245K 350.46 s／699.3 tok/s、27b single 245K 631.89 s／387.8 tok/s；
    35b cluster 245K 45.79 s／5,351.8 tok/s、1M 240.86 s／4,152.2 tok/s；
    35b single 245K 51.08 s／4,798.2 tok/s、1M 268.51 s／3,724.6 tok/s。
  - `scripts/bench-soak.py --concurrency 4 --duration 300 --max-tokens 512 --thinking on`：全部 errors=0、probe_mismatch=0；
    27b cluster 61 req／truncated 18／61.6 tok/s／p50 20.92 s、p95 37.60 s；
    27b single 44 req／truncated 11／44.8 tok/s／p50 31.76 s、p95 49.39 s；
    35b cluster 274 req／truncated 29／251.7 tok/s／p50 3.30 s、p95 9.34 s；
    35b single 207 req／truncated 17／192.0 tok/s／p50 4.66 s、p95 12.26 s。
  - 新增 `scripts/bench-needle.py`（commit `a14b46b`）；證據 `~/docker-stacks/logs/{27b,35b}/extras-035-*.log`、`prefill-035-*.log`、`needle-035-*.jsonl`、`soak-035-*.{log,jsonl}`。
  - 四臂測試完畢後容器皆已停止（兩節點無容器、`:1234` health 000）。
- **未做**：>300 s 更長 soak、更多 reps 複驗；`gb10 status` RDMA/NET 欄位空白（0.35 log 格式）。27b single 在 0.35 的 compose 未改、node0/node1 均實 boot。舊 0.33 image／weights 已於 2026-12-17 晚依指示從兩節點移除。
- **Rollback**：conf `IMAGE`/`IMG_SHA256` 還原 0.33（TP2 11-23 `71c2b82b…`／single 11-25 `4749bd06…`）、35b `BODY_REL/DRAF_REL` 與參數還原、
  `standalone.env AEON_IMAGE` 改回 11-25 tag、35b single compose 由 `.bak-20261217-v035` 還原；舊 0.33 images 與 old 35b 權重已移除，回滾前需重新 pull／下載（`71c2b82b…`／`4749bd06…`；HF `a4837491…`／`7f5324ae…`）。

### 2026-12-17（晚） session close — Validation evidence

- **執行環境**：Windows OpenCode → node0 `spark-25d5`（`192.168.23.215` / `10.0.101.101`）與 node1 `spark-8095`（`192.168.23.216` / `10.0.101.102`），2× DGX Spark GB10 TP2；週邊與 runtime 版本：image `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`（digest `sha256:b6fefb13…`）、`vllm 0.35.0+aeon.sm121a`、`torch 2.14.0+cu130`、`transformers 5.20.2`；模型 `aeon4-35b-a3b-liberated-nvfp4`＋`qwen4-35b-a3b-dflash2`。Session 時間約 **13:45–19:36 CST**（Duration ~5h50m）。
- **Runtime／部署驗證（Pass）**：
  - Image 匯入：parallel GHCR blob 下載 5,725,282,231 B（4 layers + config，sha256 驗證）、node0 `docker load` rc=0（2m17s）、node1 `docker load` rc=0（1m12s）、兩節點 no-op `docker pull` rc=0、`RepoDigests` pin `b6fefb13…`、image gate PASS。
  - 模型：parallel HF 下載 66,749,887,553 B（15:58:35 complete，sha256 verify，avg 9.41 MB/s）、CX7 rsync rc=0（75 files，62G+755M）、`gb10 verify-models 35b` rc=0 PASS（node0/node1 34/34 + 6/6）。
  - Boot gate（6 boots 全部 rc=0）：35b single node0 3m01s、node1 3m04s、35b TP2 5m06s；27b TP2 4m46s、27b single node0/node1 5m02s。`cluster-compose-verify 35b/27b` PASS 2/2、`gb10 smoke` `HELLO-TP2-OK`（35b/27b）、health 200、models `aeon`、tool/vision/thinking PASS、log ERROR 0。
  - 功能觀察：35b single prefix cache 7.68→0.318 s（hit 48.1%）、cluster 9.09→0.351 s（48.1%）；acceptance TP2 35b mean 5.18 / 69.7%、27b mean 5.00 / 57.1%；KV 35b TP2 6,762,159（6.45× 1M）/single 3.06M；27b TP2 4,503,112（17.18× 262K）/single 1.66M；available memory 10–18 GiB ≥8 GiB floor。
  - **C1–C8 decode sweep**（`bench-sweep.sh`、`BENCH_IGNORE_EOS=1`、400 tok、3 reps median、PREFILL_RUNS=0；4 lanes rc=0、每格 any_errors=0）：Σ 27b cluster 907.5（舊 881.5，+3.0%）／single 645.7（舊 583.4，+10.7%）；35b cluster 2177.8（舊 2558.0，−14.9%）／single 1591.6（舊 1694.0，−6.0%）。原始檔 `~/docker-stacks/logs/{27b,35b}/bench-sweep-035-{cluster,single}-*.txt`。
  - **長 context／needle／soak**（4 lanes 全部 rc=0）：
    - prefill 245K：27b cluster 682.3／single 384.0 tok/s；35b cluster 4,442.4／single 4,253.3 tok/s；prefill 1M（35b only）：cluster 5,108.7／single 4,605.6 tok/s（27b 1M N/A，max 262144）。
    - needle @0.5 `ZEBRA-QUARTZ-4821`：六個 probe 全部 exact_match=true（35b 245K/1M × cluster/single、27b 245K × cluster/single）。
    - soak C=4×300s thinking on max_tokens 512：27b cluster 61 req（0 err/0 probe mismatch/18 truncated/61.6 tok/s）、27b single 44 req（0/0/11/44.8）、35b cluster 274 req（0/0/29/251.7）、35b single 207 req（0/0/17/192.0）；原始檔 `~/docker-stacks/logs/{27b,35b}/extras-035-*.log`、`prefill-035-*.log`、`needle-035-*.{jsonl,log}`、`soak-035-*.{jsonl,log}`。
  - **清理**：兩節點 `docker image rm` 舊 0.33 兩顆 + `rm -rf` 舊 35b 兩目錄 rc=0；post-check 只剩 0.35 image、models 無 `qwen3.6-35b-*`；磁碟 node0 51→50%、node1 45→43%。
  - **Repo**：commits `234031b`（code/profile）、`2c36638`、`b2db7c9`、`a14b46b`（bench-needle.py）、`3a9703c`、`a95cb8c`、`9d85915`（全部 push 到 origin Forgejo + github，node0 pull、`git-sync --block` rc=0）。
- **本次 close 的 change 驗證**：本次僅文件／handoff 更新；`git diff --check` 應無 whitespace error（提交前確認），runtime 測試 N/A（本 session 的實際 runtime 測試證據見上方各項與 logs）。無 UART／PCAP 或 DUT firmware（本 repo 為 runtime manager）。
- **目前運行狀態（19:36）**：我們的 27b/35b 測試容器均已停止；使用者另行啟動的 `dsv41flash` kit containers（`dsv41-1214-exl3-tf`／`dsv41-1214-vision`）在線；舊 0.33 與舊 35b 資產已不存在。
- **尚未驗證／限制**：>300 s 更長 soak、更多 reps 的 prefill/needle/decode 複驗；needle 僅量 depth 0.5；27b 1M 不適用；node1 single 只做 health/plain 基本驗證；`gb10 status` RDMA/NET 欄位因 0.35 log 格式空白；1M×8 的 8 個滿 1M 併發受 KV 容量（TP2 6.45×、single 2.92×）限制，超出會排隊/preempt。

## 2026-12-19（凌晨）— 檢查官方配方更新 ＆ 35b 套用 Sampling defaults

- **官方檢查**：image 無更新（最新 dated tag 仍 `2026-12-15-v0.35.0-…-slim-attnin-lmfp8`、digest `b6fefb13…`；image repo 最新 commit 2026-12-16 23:01 UTC）；drafter 仍 `c5a9152…`；
  模型 repo `AEON-7/AEON4-35B-A3B-LIBERATED` commit `f5aca500`／HF `2bc98267`（2026-12-17 05:59 UTC）新增 AGENTS.md + 17 assets、更新 README（`config.json`/`generation_config.json`/`tokenizer_config.json`/權重皆未變），
  並把建議 `--override-generation-config` 由 `{"repetition_penalty":1.0}` 改為
  `{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.5,"repetition_penalty":1.0}`（presence 0.5 抑制 20-gram 重複 8.6→5.2%、thinking budget 撞頂 59→47；整體 pass 236/348 vs 235/348、CI −4.6..+4.0；prose 33/70→28/70；tool calls 108/108 兩臂；c8/c32 tok/s 略降）。image repo README/AGENTS 當時仍寫舊 override。
- **已套用（使用者選跟進）**：`cluster-profiles.d/35b.conf`（commit `0fe8a4f`）與兩節點 `docker-compose-35b-single.yml`（sha256 `b3260ee4…`；舊檔備份 `.bak-20261219-sampling`；兩節點 compose config OK）；27b 未改。
- **驗證（2026-12-19 03:46–04:03 CST）**：為測試先暫停原在線 `dsv41flash`。
  - 35b TP2 cluster：03:46:58→03:51:18 READY（**4m20s**）；`cluster-compose-verify 35b` PASS 2/2；`gb10 smoke` `HELLO-TP2-OK`；plain（未帶 sampling 參數）200 `AEON4 online`、tool call `get_weather {"city":"Taipei"}` 200；container argv / server log 確認 `override_generation_config` 六鍵生效；ERROR 0。
  - 35b single node0：03:51:56→03:55:01 READY（**3m05s**）；health 200、models `aeon`、plain `AEON4 online`、tool 200、argv/log 六鍵生效、ERROR 0。
  - 35b single node1：03:55:15→03:58:20 READY（**3m05s**）；health 200、models `aeon`、plain `AEON4 online`、tool 200、argv/log 六鍵生效、ERROR 0。
  - 還原 `dsv41flash`：03:58:25→04:03:39 READY，health 200；node0 `dsv41-1214-exl3-tf` + `dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線（原服務狀態已還原）。
- **文件**：README（校正行、§5.1 更新 bullet、History）、AGENTS、`docs/BENCHMARKS.md` §15.7、升級文件 §5.8、handoff 本節；commit `0fe8a4f` + docs commit（見 git log）。
- **新 sampling 全套重跑（2026-12-19 12:49–13:31 CST）**：
  - 35b TP2 cluster READY 12:49:15→12:53:36（4m21s）；C1–C8 `117.4 / 179.8 / 196.6 / 269.0 / 294.8 / 343.0 / 388.7 / 426.7`，**Σ 2216.0**（vs 舊取樣 2177.8 +1.8%，vs 舊 0.33 2558.0 −13.4%）；每格 `any_errors=0`。
    prefill 245K **5,529.1 tok/s**（44.31 s）／1M **5,079.6**（196.87 s）；needle 245K **exact ✓**（43.89 s）／1M **exact ✓**（241.38 s）；
    soak C=4×300s **265 req／0 err／0 probe mismatch／32 truncated／252.6 tok/s／p50 3.643 s／p95 9.437 s**。
  - 35b single node0 READY 13:10:13→13:13:18（3m05s）；C1–C8 `94.1 / 133.0 / 163.9 / 212.3 / 242.9 / 281.9 / 307.0 / 327.5`，**Σ 1762.6**（vs 舊取樣 1591.6 +10.7%，vs 舊 0.33 1694.0 +4.0%）。
    prefill 245K **4,855.9 tok/s**（50.46 s）／1M **4,636.2**（215.70 s）；needle 245K **exact ✓**（50.10 s）／1M **exact ✓**（266.94 s）；
    soak **206 req／0 err／0 probe mismatch／22 truncated／190.2 tok/s／p50 4.613 s／p95 12.444 s**。
  - 原始檔：`~/docker-stacks/logs/35b/rerun-sweep-035-sampling-{cluster,single}.log`、`prefill-035-{cluster,single}-sampling-*.log`、`needle-035-{cluster,single}-sampling.jsonl`、`soak-035-{cluster,single}-sampling.{log,jsonl}`。
  - 還原 `dsv41flash`：13:31:33→13:36:48 READY、health 200；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線。
- **注意**：§15.5 C1–C8／§15.6 prefill/needle/soak 的 35b 數值為舊 override 基線（27b 不變）；現行 35b 值見 §15.7 新 sampling 重跑。HF 模型目錄仍 pin `143463c…`（權重與 `2bc98267` 完全相同，未重抓新增 docs/assets）。

## 2026-12-19（下午）— `dsv41flash` 升級 Mia kit 官方 v1.4.6

- **決策／檢查**：唯讀檢查發現 pinned v1.4.2（`e3eaf5b8`）落後官方 tag **v1.4.6**（`fc5cc7fc`，2026-12-18，20 commits，patches 0001–0110；新增 0094–0110 需重建 image）；使用者指示「跟進」。zerozik overlay repo `0a33e2e9`→`b14b2a45` 僅文件／腳本／SVG，overlay safetensors 仍 682,276,176 B sha256 `7d6d6c06…` 不變，不重 graft；base／drowzeys／Engram pins 皆不變。
- **執行（14:38–15:31 CST）**：
  - `gb10 stop` 停 `dsv41flash`；`scripts/local.sh` 備份 `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v142.bak`（sha256 `1241ca53…`）。
  - kit `git fetch --tags` → `git checkout v1.4.6`（`fc5cc7fc`，detached，`git describe` v1.4.6；`local.sh` 未改）。
  - `scripts/prepare.sh`（約 35m50s，log `~/Downloads/gb10-workspace/output/prepare-v146-20261219.log`）套 patches 0001–0110、重建 **`tensorfold-dsv41:dsv41-mul1-tp2-b8fada8cbca9`**（node0 id `sha256:3bfb51f01df73066b4f5b646ea74d7a0d338405e7c2e437ed0d4c62eebf7ca3d`／26.9G；node1 id `sha256:9f98bc7a08da1c4a9b94811c306200b9a2a760c6e5bde187c2faceb715c50132`／55.2G，為儲存驅動表示差異）、同步 AOT assets 528M（134 variants 最新、compiled 0）與 Engram。
  - `cluster-profiles.d/dsv41flash.conf` 更新 pin／image（commit `3f5d67dbb8bf`），push origin＋github，node0 pull 同步。
  - 舊 v1.4.2 image `tensorfold-dsv41:dsv41-mul1-tp2-61b951c4bf15` **暫留兩節點作 rollback**（未刪）。
  - `gb10 use dsv41flash` 15:15:06 → **READY 15:20:42**（約 5m36s）；容器 node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf`；log 顯示 memguard／guardrails 生效（pool 1,572,864、hard 2.0／ws 3.0／graph 3.5 GiB、graphs_max 24／programs_max 64、memguard 2.0 GiB），load 後 available node0 5.8 GiB／node1 6.7 GiB。
- **Gate（15:21–15:31 CST，v1.4.6）**：
  - `gb10 smoke` rc=0 DONE（`HELLO-TP2-OK`）；kit `tools/smoke.py` 全 PASS（health `vision:ok`、text/stop/max_tokens/stream/tool/round-trip/greedy/thinking on/off；`generation_info` 顯示新的 capabilities `loop_guard: true`、`thinking_budget: true`）。
  - `tools/validate.py http://127.0.0.1:1234 --model aeon`：text/thinking/tool/tool-result/image/long（21,875 tok、0.3s）PASS、video SKIP（無 PyAV）、**`concurrent == solo` FAIL 4/8**（同上游 #160，與 v1.4.2 相同）。
  - `tools/prompt_reuse.py 20000 --require-counter` OK（17,328 cached = 99%，後續 100%）；`tools/vision_order.py` 22/22 PASS（single 6／mixed 8／similar 8、`repeated_first: 0`）；`tools/concurrent_check.py` 4/4 ok；`tools/session_marks_check.py --vision` 回報 missing distinct system marks（`SESSION_MARKS` opt-in 未開，cached=0；預期略過）。
  - Decode（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off，4 次中位）：C1 **67.8**／C2 **112.3**／C3 **138.3**／C4 **148.4** tok/s（各次 C1 67.9/67.8/61.4/67.8；C2 111.0/113.6/107.2/113.7；C3 124.5/140.5/156.6/136.1；C4 151.6/157.7/145.1/144.8）；對 v1.4.2（66.6/111.5/136.8/149.6）+1.8/+0.7/+1.1/−0.8 %（持平）。
  - Cold prefill 20K **3,303.8 tok/s**（20,047 tok、6.068s；v1.4.2 3,411.9／5.875s，−3.2% 單次噪音內）。
  - Soak C=4×300s（thinking on、max_tokens 512）：**101 requests／0 errors／0 probe mismatch／33 truncated／34,403 completion tokens／111.7 tok/s／p50 12.835s／p95 19.092s**（v1.4.2：96 req／0 err／0 probe mismatch／110.0 tok/s／p50 12.65／p95 21.827）；artifacts `~/Downloads/gb10-workspace/output/soak-dsv41flash-v146.{log,jsonl}`、`bench-dsv41flash-v146.log`。
- **追加（15:42–15:57 CST）**：長 context 同 harness（`bench-longctx.py --ctx 32768 131072 --decode 200 --reps 3`，實際 prompt 40,006／159,889 tok、streaming 扣 TTFT、3 reps 中位）：40K decode **97.9 tok/s**（99.4/96.8/97.9）、TTFT **12.920s**（v1.4.2 98.5／12.920s → −0.6%／持平）；160K decode **94.6 tok/s**（94.6/85.5/102.3）、TTFT **58.970s**（v1.4.2 88.0／58.726s → **+7.5%**／TTFT +0.4%）；artifact `~/Downloads/gb10-workspace/output/bench/longctx-1214-v146.{jsonl,log}`。官方 `tools/needle.py`（~60% depth、`violet-harbor-7291`、thinking 預設 on、max_tokens 2048）：size 248000 → **194,871 tok CORRECT**（prefill 74.033s／total 74.8s）；size 1200000 → **942,597 tok CORRECT**（prefill 615.987s／total 617.7s）；artifact `~/Downloads/gb10-workspace/output/bench/needle-v146-{248k,1200k}.log`。使用者指定 24–48h 觀察不做。
- **未做**：24–48h 觀察（使用者指定不做）；新 opt-in（`PREFILL_OLDEST_PCT`、`THINKING_BUDGET_LOW/MEDIUM`、session marks 等）皆維持關閉；正式 C1–C8 不適用（本 lane PARALLEL=4）。
- **文件**：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §7、`docs/BENCHMARKS.md` §14.9、README（校正行、lane 表、§2.2、§5.8b、History）、`AGENTS.md`、本 handoff。
- **目前運行狀態**：`dsv41flash`（v1.4.6）在線、`:1234` health 200；兩節點保留新舊兩顆 image（新 `b8fada8cbca9`、舊 v1.4.2 `61b951c4bf15` 作 rollback）；磁碟 node0 50% used（1.8T avail）。

## 2026-12-20（晚）— `dsv41flash` 升級 Mia kit 官方 v1.5.2

- **檢查／決策**：唯讀檢查發現 pinned v1.4.6（`fc5cc7fc`）落後官方 tags v1.5.0（`dc2ebf9a`）／v1.5.1（`0e04751f`）／v1.5.2（`f8a36308`，2026-12-20 07:05 UTC；10 commits、patches 0001–0118 新增 0111–0118）；使用者指示「要」跟進升級。四個 HF 權重 repo（base `deadcf39`／drowzeys `1a12e48d`／zerozik `b14b2a45`／Engram `1589ebaa`）最新 revision 與 pinned 相同，未變。
- **上游內容**：v1.5.0（0111 RoCE extended verbs/TD/inline 924B、0112 decode L2PF skip_ix、0113 Engram io_uring deadline 硬化、MAX_TOKENS 預設 262144、vision JPEG recovery、fleet-doctor/weights-integrity/hang-capture）；v1.5.1（0114 tool_choice none 保留 prompt tools、0115 image swap preimage snapshot、0116 巢狀 DSML、0117 先送 decode 再 finals、0118 vision image read deadline、vision startup fail-fast）；v1.5.2（記憶體回收預設：`ENGINE_NCCL_TRIM=1`、`ENGINE_MALLOC_TUNING=1`、`ARENA=pack`、`EX_STACKS=1`、`STREAM_LAZY=1`；vision 權重 streaming/page-cache drop；`VISION_IDLE_UNLOAD_S` worker 預設 60）。
- **執行（19:23–20:06 CST）**：
  - `gb10 stop` 停 `dsv41flash`；`scripts/local.sh` 備份 `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v146.bak`（sha256 `1241ca53…`）。
  - kit `git fetch --tags` → `git checkout v1.5.2`（`f8a363081c04248f061b7432c17afa0036156c00`，detached；`local.sh` 未改）。
  - `scripts/prepare.sh`（19:24:00→20:00:46，**36m46s**，log `~/Downloads/gb10-workspace/output/prepare-v152-20261220.log`）套 patches 0001–0118、重建 **`tensorfold-dsv41:dsv41-mul1-tp2-d8a2bd6625aa`**（node0 id `sha256:277f49583db532b1c0b441309e756615aa92e5fb4b2b469137851f5fb010e69c`／26.9G；node1 id `sha256:3d207e786f061d57645997885f3cd7189b7db916fae1b75190221090853c7c9b`／55.2G）、同步 AOT assets 528M（134 variants 最新、compiled 0）與 Engram；權重未重抓。
  - `cluster-profiles.d/dsv41flash.conf` 更新 pin／IMAGE（commit `b22821a`），push origin＋github，node0 pull 同步。
  - 舊 v1.4.6 image `…-b8fada8cbca9` 與 v1.4.2 image `…-61b951c4bf15` 驗證後依使用者指示自兩節點刪除（node0 `docker image rm` 3bfb51f01df7／1bff0dfe369b、node1 9f98bc7a08da／ebef16b85249；各節點只留 v1.5.2 image `d8a2bd6625aa`；node1 磁碟 50%→43%）。
  - `gb10 use dsv41flash` 20:01:13 → **READY 20:06:38**（約 **5m25s**；引擎 `loaded in 293.3s`）；容器 node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf`。kit log 確認 v1.5.2 預設：`NCCL transport ... NET/IB (8 connections)`；`device arena: rank 0: pack ... 3091 boot buffers packed, 104.46 GiB in 1 mapping(s), 0.9 MiB slack`；`expert stacks: 258 stacks read in place, 0.55 GiB not allocated`；vision `MALLOC_ARENA_MAX=2 MALLOC_MMAP_THRESHOLD_=131072 MALLOC_TRIM_THRESHOLD_=131072`；boot growth 3.39 GiB measured、worst serving point 5.20 GiB；Memory after load **7.3 GiB node0／9.1 GiB node1**（v1.4.6 為 5.8／6.7）。
- **Gate（20:06–20:08 CST）**：`gb10 smoke` rc=0 DONE；`tools/smoke.py` 全 PASS；`tools/validate.py http://127.0.0.1:1234 --model aeon` text/thinking/tool/tool-result/image/long（21,875 tok、0.3s）PASS、video SKIP（無 PyAV）、**`concurrent == solo` FAIL 4/8**（同上游 #160，仍在）；`tools/prompt_reuse.py 20000 --require-counter` OK（cached 99–100%）；`tools/vision_order.py` 22/22 PASS（single 6／mixed 8／similar 8、repeated_first 0）；`tools/concurrent_check.py` 4/4 ok；`tools/toolcheck.py` rc=0 OK；`tools/anthropiccheck.py` rc=0 all ok（7/7：message／count_tokens／streaming tool_use／tool_result／stop_sequences／400 error shape／chunked body）；`tools/session_marks_check.py` 未跑（`SESSION_MARKS` opt-in 未開）。
- **量測（20:08–20:35 CST）**：
  - Decode（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off，4 次中位）：C1 **66.4**（62.9/67.9/68.3/64.9）／C2 **113.9**（113.9/114.1/113.4/113.9）／C3 **135.5**（128.2/136.8/136.7/134.2）／C4 **156.6**（161.5/154.7/146.7/158.4）tok/s，any_errors=0；對 v1.4.6（67.8/112.3/138.3/148.4）為 −2.1／+1.4／−2.0／+5.5 %。
  - Cold prefill 20K：**3,386.4 tok/s**（20,047 tok、5.920s；v1.4.6 3,303.8／6.068s，+2.5%）。
  - Soak C=4×300s（thinking on、max_tokens 512）：**109 requests／0 errors／0 probe mismatch／34 truncated／36,934 completion tokens／118.4 tok/s／p50 12.383s／p95 18.899s**（duration 312.0s；short 54／medium 28／long 27）；v1.4.6 為 101 req／111.7 tok/s／p50 12.835／p95 19.092（+6.0 % tok/s）。artifacts `~/Downloads/gb10-workspace/output/soak-dsv41flash-v152.{log,jsonl}`。
  - Long-context 同 harness（`bench-longctx.py --ctx 32768 131072 --decode 200 --reps 3`，實際 prompt 40,006／159,889 tok、streaming 扣 TTFT）：run1 40K 72.8/90.6/58.6 → 中位 **72.8**（TTFT 中位 13.077s）、160K 73.1/95.7/59.6 → **73.1**（TTFT 59.047s）；rerun 40K 75.3/86.0/99.4 → **86.0**（TTFT 13.178s）、160K 96.6/71.8/91.9 → **91.9**（TTFT 59.066s）；6 reps 合併中位 40K **80.7**／160K **82.5** tok/s（TTFT ~13.1／59.05s），**低於 v1.4.6 的 97.9／94.6 且 per-rep 變異大（58.6–99.4）**，但非 streaming C4（+5.5%）與 soak（+6.0%）較好 → 列為待 A/B 觀察（可能 harness 變異或長 context 單流解碼回歸；可試 `L2PF_SKIP_IX=0` 或 v1.4.6/v1.5.2 對照；非 gate 阻斷）。artifacts `longctx-1214-v152.{jsonl,log}`、`longctx-1214-v152-rerun40k.jsonl`、`longctx-1214-v152-rerun160k.jsonl`。
  - Needle（官方 `tools/needle.py`，~60% depth、greedy temp 0/seed 1234、`violet-harbor-7291`、thinking 預設 on、max_tokens 2048）：`248000` → **194,871 tok CORRECT**（prefill 75.732s／total 76.6s）；`1200000` → **942,597 tok CORRECT**（prefill 617.232s／total 619.1s；v1.4.6 615.987s／617.7s）。artifacts `needle-v152-{248k,1200k}.log`。
- **未做**：24–48h 觀察（依先前使用者指定不做）；新 opt-in（`SESSION_MARKS`、`PREFILL_OLDEST_PCT`、`THINKING_BUDGET_LOW/MEDIUM` 等）維持關閉；C1–C8（本 lane PARALLEL=4 僅 C1–C4）。
- **文件**：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §8、`docs/BENCHMARKS.md` §14.10、README（校正行、lane 表、§2.2、§5.8b、History）、`AGENTS.md`、本 handoff。
- **目前運行狀態（20:35；舊 image 已刪）**：`dsv41flash` v1.5.2 在線、`:1234` health 200（`{"status":"ok","vision":"ok"}`）；容器 node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf`；兩節點只留 v1.5.2 image 一顆。

## 2026-12-24（下午）— `dsv41flash` 升級 Mia kit 官方 v1.6.1

- **檢查／決策**：唯讀查詢發現 pinned v1.5.2（`f8a36308`）落後官方 tags v1.6.0（`3c116c0f92be`）／v1.6.1（`1035d447827b390a0c5e188dbb744d1b74265940`，2026-12-23 12:29 UTC；4 commits、patches 0001–0135 新增 0119–0135）；使用者指示「開始吧」升級。HF 權重 pins 皆未變（base `deadcf39`／drowzeys `1a12e48d`／Engram `1589ebaa`）；zerozik repo `b14b2a45`→`35da4bbd`（2026-12-21）僅 README／SVG，overlay 權重 sha256 `7d6d6c06…` 不變，不重 graft。
- **上游內容**：v1.6.0（0119 session `NotParkable`／slot growth、0120 piece GPU 時間計入 prefill、0121 取消 replay prefill、0122 上傳 600s deadline、0123 forced tool grammar／schema、0124 tool_choice none strip DSML、0125–0126 prepared digest cache／`PREPARED_ONLY=1` boot、0127 opt-in Engram in-place、0128 vision single-copy、0129–0130 opt-in FP8 QMMA MoE prefill 等、0131 bit-exact C=1 decode turbo／DSML orphan recovery、0132 opt-in `ENGRAM_WKV_FP8=0`／CUDA fuse_dec、0133 Anthropic system-reminder attach；multi-stage BuildKit Dockerfile、vision queue／memory guard／stager、`dsml_guard.py`、fleet-doctor 強化）；v1.6.1（0134 graph capture 失敗指數退避不永久退化、0135 wide capture stream isolation、`VISION_ON_WORKER=auto` opt-in）。新設定 `TOOL_GRAMMAR=0`、`SESSION_DISK=1`、`PREPARED_ONLY=0`、`VISION_ON_WORKER=0`（可 `auto`）、`VISION_ADAPTIVE_TOKENS=0`、`PF_MOE_*=0` 等，全部未開（預設相容）。
- **執行（12:17–12:57 CST）**：
  - `gb10 stop` 停 `dsv41flash`；`scripts/local.sh` 備份 `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v152.bak`（sha256 `1241ca53…`）。
  - kit `git fetch --tags` → `git checkout v1.6.1`（`1035d447827b390a0c5e188dbb744d1b74265940`，detached；`local.sh` 未改）。
  - `scripts/prepare.sh`（12:17:20→12:48:26，**31m06s**，log `~/Downloads/gb10-workspace/output/prepare-v161-20261224.log`）以新 multi-stage Dockerfile 套 patches 0001–0135、重建 **`tensorfold-dsv41:dsv41-mul1-tp2-84df67098562`**（node0 id `sha256:4dfdca180be09ca91ce852978488c6e9c972aafbdce4feb5b581500a968c9985`／25.1G；node1 id `sha256:1da579c02e1afd818adf89713d05067d21ae21fab64b062a5105ca8f3cc703e9`／51.5G；比 v1.5.2 小 1.8／3.7 GB）、同步 AOT assets 528M（134 variants、compiled 0）與 Engram；權重未重抓。
  - `cluster-profiles.d/dsv41flash.conf` 更新 pin／IMAGE（commit `0707008`），push origin＋github，node0 pull 同步。
  - 舊 v1.5.2 image `…-d8a2bd6625aa`（node0 `277f49583db5` 26.9G／node1 `3d207e786f06` 55.2G）驗證後依使用者指示自兩節點刪除（`docker image rm`；各節點只留 v1.6.1 image）；v1.4.6／v1.4.2 image 已於 12-20 刪除。
  - `gb10 use dsv41flash` 12:48:50 → **READY 12:57:05**（**8m15s**；引擎 `loaded in 472.2s`）；容器 node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf`。kit log 確認：NCCL 8 connections、arena pack 3087 boot buffers／104.46 GiB／1 mapping／0.9 MiB slack／2 freed、258 expert stacks in place（0.55 GiB not allocated）、boot growth 2.92 GiB、worst serving point 5.32 GiB、Memory after load **7.1 GiB node0／9.0 GiB node1**（v1.5.2 7.3／9.1）。
- **Gate（12:57–12:58 CST）**：`gb10 smoke` rc=0 DONE；`tools/smoke.py` 全 PASS；`tools/validate.py http://127.0.0.1:1234 --model aeon` text/thinking/tool/tool-result/image/long（21,875 tok、7.4s）PASS、video SKIP（無 PyAV）、**`concurrent == solo` FAIL 4/8**（同上游 #160 仍在）；`tools/prompt_reuse.py 20000 --require-counter` OK（turn0 cold 6.4s、turn1–3 99% cached 0.8–0.9s）；`tools/toolcheck.py` rc=0 OK；`tools/anthropiccheck.py` rc=0 all ok（7/7：message／count_tokens／streaming tool_use／tool_result／stop_sequences／400 error shape／chunked body）；`tools/vision_order.py` 22/22 PASS（single 6／mixed 8／similar 8、repeated_first 0）；`tools/concurrent_check.py` 4/4 ok；`session_marks_check.py` 未跑（opt-in 未開）。
- **量測（12:59–13:30 CST）**：
  - Decode（`BENCH_IGNORE_EOS=1`、200 tok、temp 0/seed 0、thinking off，4 次中位）：C1 **68.35**（63.0/68.4/68.7/68.3）／C2 **114.9**（114.7/114.7/115.1/115.5）／C3 **137.5**（137.5/137.3/137.5/137.5）／C4 **156.15**（154.9/157.4/157.9/151.1）tok/s，any_errors=0；對 v1.5.2（66.4/113.9/135.5/156.6）為 +2.9/+0.9/+1.5/−0.3 %；對 v1.4.6 為 +0.8/+2.3/−0.6/+5.2 %。artifacts `~/Downloads/gb10-workspace/output/bench-dsv41flash-v161.log`。
  - Cold prefill 20K：**3,368.1 tok/s**（20,048 tok、5.952s；v1.5.2 3,386.4／−0.5 %；v1.4.6 3,303.8／+1.9 %）。
  - Soak C=4×300s（thinking on、max_tokens 512）：run1 102 req、errors=1、probe mismatch=1、31 truncated、34,339 tok、110.0 tok/s、p50 11.824s／p95 19.507s；唯一 error 為一筆 `medium+probe`（row 91）：HTTP 200、`finish_reason=length`、`completion_tokens=512`、`content_len=80`、`reasoning_len=2055`，thinking 吃滿預算、部分內容被截斷，故 probe token 缺失（非 HTTP／引擎錯誤）。**run2 重跑：110 requests／0 errors／0 probe mismatch／34 truncated／37,284 completion tokens／119.5 tok/s／p50 12.255s／p95 18.786s**（duration 312.1s；short 54／medium 28／long 28；rc=0）；對 v1.5.2（109 req／118.4 tok/s）為 +0.9 %、對 v1.4.6（101 req／111.7）為 +7.0 %。artifacts `soak-dsv41flash-v161.{log,jsonl}`、`soak-dsv41flash-v161-r2.{log,jsonl}`。
  - Long-context 同 harness（`bench-longctx.py --ctx 32768 131072 --decode 200 --reps 3`，實際 prompt 40,006／159,889 tok、streaming 扣 TTFT）：40K **106.3 tok/s**（106.3/111.3/101.4；TTFT 13.111/13.029/13.098 → 13.098s）→ 對 v1.4.6 97.9 為 **+8.6 %**、對 v1.5.2 80.7 為 +31.7 %；160K 首次 **78.7**（88.1/78.7/59.9；TTFT 59.323s）、重跑 **78.0**（78.0/65.3/112.1；TTFT 58.922s）→ 6 reps 合併中位 **78.4 tok/s**，對 v1.4.6 94.6 為 **−17.1 %**、對 v1.5.2 82.5 為 −5.0 %，per-rep 變異 59.9–112.1（列觀察項，非 gate 阻斷）。artifacts `longctx-1214-v161.{jsonl,log}`、`longctx-1214-v161-rerun160k.jsonl`。
  - Needle（官方 `tools/needle.py`，~60% depth、greedy temp 0/seed 1234、`violet-harbor-7291`、thinking 預設 on、max_tokens 2048）：`248000` → **194,871 tok CORRECT**（prefill 74.050s／total 74.9s）；`1200000` → **942,597 tok CORRECT**（prefill 617.193s／total 619.0s）；對 v1.5.2 持平。artifacts `needle-v161-{248k,1200k}.log`。
- **未做／狀態**：24–48h 觀察不做（先前指示）；新 opt-in 全維持關閉；`dsv41flash` v1.6.1 在線、`:1234` health `{"status":"ok","vision":"ok"}`。舊 v1.5.2 image 已於 2026-12-24 從兩節點刪除（各節點只留 v1.6.1 image）；build cache 亦於同日晚間依使用者指示 `docker builder prune -af` 清除（node0 回收 12.17 GB、Build Cache 0；node1 回收 79.86 GB、Build Cache 0；磁碟 node0 55%→53%，node1 48%→45%；覆蓋先前 12-xx「保留 node1 79.9 GB」之決定）。
- **文件**：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §9、`docs/BENCHMARKS.md` §14.11、README（校正行、lane 表、§2.2、§5.8b、History）、`AGENTS.md`、本 handoff。

## 2026-12-24（下午續）— `27b` 跟進官方 generation_config sampling 更新

- **檢查發現**：upstream HF `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` 最新 revision `2800b09d1f7a`（2026-12-17 00:23 UTC）commit `generation_config: repetition_penalty 1.0 (values >1 break tool-call XML)`：`generation_config.json` `repetition_penalty` **1.05 → 1.0**；4 個 safetensors shards、`config.json`、`tokenizer.json` 與本地 hash 相同（只差此檔）。image／35b 同期無新變更：GHCR `:latest` = pinned digest `b6fefb13…`；35b HF `2bc98267` 相對 `143463c` 只新增 docs/assets（0 個 LFS 變更、config/generation_config 相同），sampling 已於 12-19 套用。
- **實作（使用者指示「跟進 27b 更新，你來實作」）**：
  - `cluster-profiles.d/27b.conf` 加 `EXTRA_ARGS=( --override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}' )`（commit `a60ca1e`，push origin＋github，node0 pull）；`bash -n` OK、`gb10 inspect 27b` extras args=2。
  - 兩節點 `~/docker-stacks/aeon-vllm-ultimate/docker-compose-27b-single.yml` 加同組 `--override-generation-config` 旗標；舊檔備份 `.bak-20261224-sampling`（sha256 `eea955b6…`）；更新後兩節點 byte-identical sha256 `2ad1925a561f1e74324088f015e2c97dffa8adb1575988c362f98fdfaf4eae22`。單節點 compose 保留 `--generation-config vllm`，override 生效後有效預設為官方六鍵。
  - 本地 27b model dir 未改（`generation_config.json` 仍 1.05；runtime override 覆寫為 1.0，不動模型檔／SHA256SUMS）。27b 契約（262144 × 8／GMU 0.85／prefix caching OFF／DFlash2 n=7／無 YaRN）不變。
- **驗證（14:35–14:54 CST；先停 `dsv41flash`）**：
  - 27b TP2 cluster：14:35:02→14:38:52 READY（**3m50s**）；rendered `docker-compose-27b-cluster.yml` 兩處（lines 43-44、125-126）與兩 rank 容器 args 均含 override 六鍵；`scripts/cluster-compose-verify 27b` **PASS 2/2**；`gb10 smoke` rc=0 DONE（`HELLO-TP2-OK`）；vLLM log 顯示 `override_generation_config: {...六鍵...}` 及有效預設 `repetition_penalty 1.0 / presence_penalty 0.0 / temperature 0.6 / top_p 0.95 / top_k 20 / min_p 0.0`；預設取樣 plain `27B-SAMPLING-OK` 200、tool call `get_weather {"city":"Taipei"}` 200；單次 sanity decode C1 41.3／C4 180.3 tok/s（any_errors=0，非正式 sweep）。
  - 27b single node0：14:39:58→14:45:34 READY（**5m36s**）；容器 `aeon-vllm-27b` args 含 override 六鍵（index 30）；log `generation_config: 'vllm'`＋`override_generation_config` 六鍵；tool call `get_weather {"city":"Taipei"}` 200（plain max_tokens 32 被 thinking 預算吃滿為既定契約）。
  - 27b single node1：14:46:04→14:50:59 READY（**4m55s**）；容器 args 含 override 六鍵；log 同上；plain `27B-SINGLE1-OK` 200（thinking off, max_tokens 128）、tool call 200。
  - 還原 `dsv41flash`：14:51:15→14:53:50 READY（**2m35s**）；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線、health `{"status":"ok","vision":"ok"}`。
- **補作全套重跑（15:03–16:11 CST）**：
  - 27b cluster boot 14:58:26→15:03:06（4m40s）；sweep 15:03:19–15:08:54（5m35s）：C1–C8 中位 **43.5 / 82.0 / 113.2 / 122.0 / 143.9 / 166.4 / 170.2 / 171.0**，Σ **1012.2**（vs 舊取樣 907.5 **+11.5%**、vs 舊 0.33 881.5 +14.8%）；每格 `any_errors=0`，acceptance 28.0–42.0%。
  - 27b cluster 245K prefill 15:09:10–15:15:02：**695.9 tok/s**（245,084 tok、352.156s；舊 682.3 +2.0%）；needle 15:15:02–15:20:55：**exact ✓**（ZEBRA-QUARTZ-4821、245,062 tok、352.914s、694.4 tok/s）；soak1 15:20:55–15:26:16：62 req、errors=1（1 筆 `medium+probe` HTTP 200 finish=length 512 tokens 用盡、content 135 字截斷→probe 缺 token；非 HTTP 錯誤）、61.9 tok/s；soak r2 15:26:35–15:31:47：**61 req／0 err／0 probe mismatch／15 truncated／63.1 tok/s／p50 22.643s／p95 36.846s**（舊取樣 61.6 +2.4%）。
  - 27b single node0 boot 15:32:01→15:37:17（5m16s）；sweep 15:37:25–15:45:08（7m43s）：C1–C8 中位 **30.0 / 56.4 / 73.0 / 83.8 / 100.0 / 109.5 / 104.9 / 147.5**，Σ **705.1**（vs 舊取樣 645.7 **+9.2%**、vs 舊 0.33 583.4 +20.9%）；每格 `any_errors=0`，acceptance 29.7–40.6%。
  - 27b single 245K prefill 15:45:21–15:55:50：**389.3 tok/s**（245,084 tok、629.470s；舊 384.0 +1.4%）；needle 15:55:50–16:06:17：**exact ✓**（626.789s、391.0 tok/s）；soak 16:06:17–16:11:29：**44 req／0 err／0 probe mismatch／12 truncated／45.5 tok/s／p50 24.801s／p95 51.866s**（舊取樣 44.8 +1.6%）。
  - 還原 `dsv41flash`：16:11:49→16:14:24 READY（2m35s）、health `{"status":"ok","vision":"ok"}`；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線。
  - 證據：`~/docker-stacks/logs/27b/bench-sweep-035-sampling27-{cluster,single}-*.txt`、`rerun-sweep-035-sampling-27b-{cluster,single}.log`、`prefill-035-sampling27-{cluster,single}-245000.log`、`needle-035-sampling27-{cluster,single}.{jsonl,log}`、`soak-035-sampling27-cluster{,-r2}.{log,jsonl}`、`soak-035-sampling27-single.{log,jsonl}`。
- **文件**：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §5.9、`docs/BENCHMARKS.md` §15.8、README（校正行、lane 表、§5.1、History）、`AGENTS.md`、本 handoff。

## 2026-12-24（傍晚）— `mimo26flash` 模型 preprocessor＋官方 sampling 跟進

- **檢查**：唯讀盤點後確認 image `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2` digest `4def0ef644cb…` 未變（GHCR 僅 2 tags，無最新 tag）；recipe repo main `9c699a2d02` vs pinned `13621bb3` 只改 `tools/toolcap-proxy.cjs`+tests（未使用）；model HF `XiaomiMiMo/MiMo-V2.6-Flash-MOPD` rev `2479e2d0`→`a4e75e0c97f4` 只改 `preprocessor_config.json` 與 `README.md`（4 weight shards/config 不變）。另外發現 node0 image `RepoDigests` 為空（`<none>`），會擋 image gate。
- **官方 sampling 查核**：HF model card（rev `a4e75e0c`）vLLM section 建議 `temperature=1.0`, `top_p=0.95`；vLLM Recipes `XiaomiMiMo/MiMo-V2.6-Flash-RL`（MOPD 預設）同樣只建議 1.0/0.95；Xiaomi MiMo API docs `model-hyperparameters`（2026-10-19）只列 temperature default 1.0（range 0–1.5）、top_p default 0.95（range 0.01–1.0），thinking 模式強制 1.0/0.95；OpenRouter/PowerTokens 顯示 presence_penalty／frequency_penalty 預設 0；models.dev 註明 top_k 是 host runtime 功能；**沒有任何官方建議的 top_k／min_p／presence_penalty 非預設值**（vLLM log 也提示 min_p 在 speculative decoding 無效）。社群 TP2 recipe commit `18705d68` 額外加 `repetition_penalty=1.05` 防 tool-call 重複、thinking 預設 off。
- **實作（使用者指示「要」跟進並同步檢查官方建議值）**：
  - 兩節點 `~/docker-stacks/models/mimo-v2.6-flash-mopd/`：以 HF raw rev `a4e75e0c97f4` 更新 `preprocessor_config.json`（`fbe073ccca943767c92ce3774f535dc8037e126f1594056f397ad3a4b1a1a7a4`；min_pixels 8192、max_pixels 8388608、image_mean [0.485,0.456,0.406]、image_std [0.229,0.224,0.225]）與 `README.md`（`e7bf9a4980755900a0343764922580c0db1c903d990c13268eaa701321a831f3`）；`SHA256SUMS` 對應兩行同步更新（仍 154 行）。舊檔備份 node0 `~/Downloads/gb10-workspace/output/mimo26flash-model-prev-2479e2d0/`（並複製至 node1 同路徑）。
  - `cluster-profiles.d/mimo26flash.conf`（commit `086ca49`，push origin＋github，node0 pull）：EXTRA_ARGS override 明示 `{"temperature":1.0,"top_p":0.95,"repetition_penalty":1.05}`（保留 `--generation-config auto`、thinking off、其餘參數不變）；top_k/min_p/presence_penalty/frequency_penalty 不設，維持 vLLM 預設。
  - node0 `docker pull ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2`（no-op，鏡像已最新）→ RepoDigests 補回 `ghcr.io/tonyd2wild/vllm-glm53-flash@sha256:4def0ef6…`（image Id 不變）。
- **驗證（16:38–16:59 CST；先停 `dsv41flash`）**：
  - `gb10 verify-models mimo26flash`：兩節點 **154/154 checksums OK**（先前要求全量；`PASS`）；boot log spot-check 9/154 PASS。
  - `gb10 use mimo26flash`：16:38:31→READY **16:53:42（15m11s）**；image gate PASS both nodes；`cluster-compose-verify mimo26flash` PASS 2/2。
  - rendered compose lines 45-46/153-154 與兩 rank 容器 args 均含 `{"temperature":1.0,"top_p":0.95,"repetition_penalty":1.05}`；容器內 `/model/preprocessor_config.json` hash `fbe073cc…`、`/model/README.md` `e7bf9a49…`（兩節點一致）。
  - vLLM log 有效預設：`{'repetition_penalty': 1.05, 'temperature': 1.0, 'top_p': 0.95, 'max_tokens': 2048}`（max_tokens 為 checkpoint generation_config 的 max_new_tokens，既有行為）。
  - API：plain `MIMO26-OK`（200、reasoning_len 0，thinking-off 預設生效）、tool call `get_weather {"city":"Taipei"}` 200；`scripts/bench-mm-mimo.py`：image（red square / blue circle / green triangle / "MIMO 42"）正確、audio `input_audio` 與 `audio_url` "purple elephant"、video red square diagonal 全部 PASS（rc=0）。
  - 停止 mimo26flash，還原 `dsv41flash`：16:56:36→16:59:11 READY；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線，`:1234` health `{"status":"ok","vision":"ok"}`。
- **補作全套重跑（2026-12-24 17:02–17:52 CST；使用者指示重跑）**：
  - 停 `dsv41flash`，`gb10 use mimo26flash` 17:02:46→READY **17:17:42（14m56s）**；override 三鍵 args 確認。先丟一發 `bench-c 1 400` warmup（19.9 tok/s），再 `bench-sweep.sh mimo26flash`（3 reps 中位、400 tok、`BENCH_IGNORE_EOS=1`、預設取樣、`PREFILL_RUNS=0`）：
    - **C1–C8 中位：28.5 / 35.1 / 36.6 / 46.1 / 55.2 / 63.4 / 65.0 / 67.3 tok/s，Σ 397.2**（每格 `any_errors=0`；acceptance 15.3–26.9%）。vs 2026-10-22 全掃基線（29.3/36.2/44.0/55.9/59.6/61.6/58.5/63.1，Σ 408.2）為 **−2.7%**；有效預設本來就已是 checkpoint temp 1.0/top_p 0.95 + rep 1.05，差異屬 T=1.0 跑間變異（例 C1 `[25.9, 33.4, 28.5]`、C2 `[39.6, 30.0, 35.1]`、C6 `[63.4, 63.6, 48.2]`）。
  - 245K cold prefill（`bench-ctx.sh 245000 1`，prompt 245,042 tok）：339.149s = **722.5 tok/s**（舊 724.3，−0.2%）。
  - Needle 245K @50%（`bench-needle.py --words 245000 --depth 0.5 --needle ZEBRA-QUARTZ-4821`）：**exact ✓**（245,057 tok、340.239s、720.2 tok/s）。
  - Soak C=4×300s（thinking on、max_tokens 512）：**127 req／0 err／0 probe mismatch／0 truncated／18,633 completion tokens／58.6 tok/s／p50 5.683s／p95 32.564s**（duration 318.1s；short 63／medium 32／long 32）。
  - 證據：`~/docker-stacks/logs/mimo26flash/bench-sweep-sampling26-mimo26flash-20261224-171816.txt`、`rerun-sweep-sampling26-mimo26flash.log`、`prefill-sampling26-mimo26flash-245000.log`、`needle-sampling26-mimo26flash.{jsonl,log}`、`soak-sampling26-mimo26flash.{log,jsonl}`。
  - 停止 mimo26flash 17:49:13；還原 `dsv41flash` 17:49:21→READY **17:51:56**；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線、health `{"status":"ok","vision":"ok"}`。
- **文件**：`docs/MIMO26FLASH_TP2_2026-10-03.md` §12.5、`docs/BENCHMARKS.md` §8.3、README（lane 表、§5.7、History）、`AGENTS.md`、本 handoff。

## 2026-12-24（晚間）— `qwen38fn-nvfp4`／`qwen38fn-ablit` 上游與官方 sampling 查核（無變更）

- **Kit／engine**：`MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold` main 仍等於 pinned `dc05c912342ec19467b3b7b686888de763f2ada1`（GitHub compare 0 ahead；無 tags/releases）。本地 image `tensorfold-qwen38fn:zig-db28187`（`tf.patches=3dfe459421d5`，created 2026-12-09）未變；GHCR tags 為 `zig-db28187-57a020c8d666`（2026-10-07，`tf.patches=57a020c8d666`）、`zig-db28187-f3e1300f4f62`／`latest`（digest `sha256:e188128ddabdc67ac02c05781f5c0c6b348db5f050cac297861d82b7f086e18c`，`tf.patches=f3e1300f4f62`，2026-10-08）——皆比本地建置舊，不替換。兩 kit clone 皆 `dc05c912` clean、`.env` 未改。
- **模型**：`nvidia/Qwen3.8-Flash-Next-NVFP4` 最新仍 `fc694b54fb0174e0913e6adf86691ef85a4ead47`（2026-09-05）；`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` 最新仍 `be794b990578ef3031eccf9f28e675a289a09ee9`（2026-08-28）。本地 `generation_config.json`（兩者皆 temp 1.0/top_p 0.95/top_k 20）、`config.json`、`chat_template.jinja`、`preprocessor_config.json` 與 pinned 上游相符。
- **官方 Qwen 取樣建議**（`Qwen/Qwen3.8-Flash-Next` model card rev `812d96e10a0d`，2026-11-07；FP8 card 同）：
  - Thinking：`temperature=1.0`、`top_p=0.95`、`top_k=20`、`min_p=0.0`、`presence_penalty=0.0`、`repetition_penalty=1.0`。
  - Instruct（非 thinking）：`temperature=0.7`、`top_p=0.80`、`top_k=20`、`min_p=0.0`、`presence_penalty=1.5`、`repetition_penalty=1.0`。
  - `presence_penalty` 可在 0–2 間調整以減少重複，過高可能語言混雜／品質略降。
  - TensorFold 引擎無 server sampling flags，checkpoint `generation_config.json` 已符合 thinking set（min_p/presence_penalty/repetition_penalty 引擎預設 0/0/1.0）；instruct 由 client 每 request 帶入。
- **短測（17:57–18:04 CST；先停 `dsv41flash`）**：
  - `qwen38fn-nvfp4`：17:57:45→READY **17:59:20（1m35s）**；`/v1/models` `aeon`；預設 thinking 回 `Q38N-DEFAULT-OK`（reasoning_tokens 43）、thinking-off `Q38N-THINKOFF-OK` 200；官方 instruct 六鍵（含 `presence_penalty=1.5`、`repetition_penalty=1.0`、`seed=42`）200 `Q38N-INSTRUCT-OK`；單獨 `presence_penalty=1.5` 200；tool call `get_weather {"city":"Taipei"}` 200。
  - `qwen38fn-ablit`：17:59:51→READY **18:01:26（1m35s）**；models `aeon`；預設 thinking `Q38A-DEFAULT-OK`（reasoning_tokens 111）、instruct 200 `Q38A-INSTRUCT-OK`、tool call 200。
  - 停止兩 lane 後還原 `dsv41flash`：18:01:47→READY **18:04:23**；node0 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision`、node1 `dsv41-1214-exl3-tf` 在線、health `{"status":"ok","vision":"ok"}`。
- **無設定／檔案變更**（不需改 profile／模型檔；引擎已符合官方 thinking 預設，instruct 走 request override）。本次未重跑 benchmark（無引擎／權重／預設取樣變更）。文件：README §5.6b、History 續八、`AGENTS.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10、`docs/BENCHMARKS.md` §7c、本 handoff。

## 2026-12-24（收尾）— README 重寫、舊版封存、發版 v2.8.0

- 依使用者指示：原先 `README.md`（878 行，2026-12-24 17:51 狀態）以原始 bytes 加上 HTML provenance 標頭封存到 `docs/_archive/README_ARCHIVE_2026-12-24.md`（98,574 bytes）；新 `README.md`（253 行）重寫為精簡入口：快速上手、目前狀態、lane 表、取樣契約、**C1–C8／prefill／needle／soak／啟動時間全部以表格呈現**、CLI 用法、架構守則、佈局、文件索引、History。舊細節改為連結（封存 README、`docs/BENCHMARKS.md`、`handoff.md`、各部署文件）。
- 內容校正：27b／35b／mimo26flash／qwen38fn-*／dsv41flash 的樣本、prefill、soak、boot 數據對照 `docs/BENCHMARKS.md` §7／§7b／§8.3／§14.11／§15.7／§15.8；舊版 §5 lane 目錄的敘述型數據不再重貼。
- `AGENTS.md` 更新文件佈局規則（v2.8.0 精簡版 README、`docs/_archive/README_ARCHIVE_<date>.md` 歸檔程序、C1–C8 必須表格）。
- 發版 **v2.8.0**（annotated tag；Forgejo `origin` 與 GitHub `github` 各自建立 Release，body＝tag message 逐字）。`dsv41flash` 維持在線（v1.6.1，`:1234` health ok），未重啟任何 runtime。
﻿
### Validation evidence — README rewrite / v2.8.0 closeout（2026-12-24 20:58 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper、Python 3）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215、node1 `spark-8095` 192.168.23.216），線上 `dsv41flash` v1.6.1。本次僅修改文件中繼資料／README／版號，**Runtime test ＝ N/A（未重啟、未跑新 benchmark）**。
- **Commands／結果**：
  1. `git status --short --branch`、`git diff --stat`：working tree clean（`## main...origin/main`）、diff 空，exit 0。
  2. `git rev-parse v2.8.0` → `cc535a0e696cb8951860d52774ed13a18820186a`（tag object，`git cat-file -t v2.8.0` = `tag`）；`git rev-list -n 1 v2.8.0` / `git log -1` → commit `5b95788a4469321e934c6114e4bca3d043bad61f`（`docs(readme): rewrite for v2.8.0 and archive the previous README`），exit 0。
  3. 文件結構／內容檢查（temp script `%TEMP%\opencode\check_v280_docs.py`，不進 repo），20:58:20 +08:00、**1.11 s**、**exit 0**：README 內 35 個連結全部為本地連結且 **0 missing**；封存檔本文與 `git show HEAD~1:README.md` **byte-exact**（98,213 B ＋ 361 B header ＝ 98,574 B）；README 253 行、版本行 `v2.8.0（2026-12-24）` 存在、C1–C8 表格列 6 條；Forgejo releases 24／`v2.8.0` id=64 `parity_ok True`、GitHub releases 24／`v2.8.0` id=495952588 `parity_ok True`（`name`／`draft=false`／`prerelease=false`／`target_commitish=main`／`body` 與 annotated tag message 完全相同）。
  4. node0 唯讀 ssh 檢查 `git log/status + curl /health + docker ps`，20:58:20 +08:00、**0.57 s**、**exit 0**：repo `5b95788` `(tag: v2.8.0)`、dirty 0、`/health` `{"status":"ok","vision":"ok"}`、containers `dsv41-1214-exl3-tf`／`dsv41-1214-vision`。
  5. 發版動作紀錄：`git push origin main`／`git push github main`（`576054a..5b95788`）、tag `v2.8.0` 推送兩端（tag object `cc535a0e…`）；Release 建立 API 回應 Forgejo **201 id=64**、GitHub **201 id=495952588**；node0 `git pull --ff-only origin main` fast-forward 至 `5b95788`。
- **Pass／Fail／Skip**：文件連結／封存內容／版本／tag／Release parity 檢查 **6/6 PASS、0 FAIL**；runtime health 唯讀探測 **1/1 PASS**；Runtime test **N/A**（依 session-close 規則，文件變更不啟動 DUT 或跑完整測試）。
- **Artifacts／logs**：`docs/_archive/README_ARCHIVE_2026-12-24.md`、`README.md`、兩端 Release `v2.8.0`（body 逐字＝tag message）；無 UART／Console／PCAP（非 DUT 測試任務）。
- **Unverified**：本次收尾未重新 boot 任何 lane 或重跑 C1–C8／prefill／needle／soak（無 runtime／profile／image 變更；既有量測見 `docs/BENCHMARKS.md`、封存 README 與本檔前面各節）。
- **Pending commit（等待使用者同意）**：本檔 `handoff.md` 的 validation evidence 追加。
﻿
## 2026-12-24（晚間補記）— §2.3 `qwen38fn-*` sampling 欄措辭校正

- 使用者指出新 README §2.3「非 thinking／instruct 覆寫」欄 `qwen38fn-nvfp4`／`qwen38fn-ablit` 未寫「請求可覆寫」。查核部署中 kit `~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4/README.md` "Thinking and sampling"（pinned `dc05c912`）：引擎無 server sampling flags，預設來自 checkpoint `generation_config.json`；per-request 明列可覆寫 `temperature`／`top_p`／`top_k`／`min_p`／`seed`，thinking 由 `reasoning_effort`／`chat_template_kwargs`（`enable_thinking`、`reasoning_effort`）控制；`presence_penalty`／`repetition_penalty` **未列為 request 覆寫**。2026-12-24 短測的 instruct 六鍵僅證明 HTTP 200 接受，不證明 `presence_penalty`／`repetition_penalty` 生效。
- 校正 `README.md` §2.3 該列與下方 bullet、`AGENTS.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10、`docs/BENCHMARKS.md` §7c：改標「請求可覆寫」並列 engine 明列 5 鍵＋關 thinking 方式；官方 instruct 建議值加註 `presence_penalty`／`repetition_penalty` 未列 engine 文件、僅實測 HTTP 200 接受。封存 `docs/_archive/README_ARCHIVE_2026-12-24.md` 保持舊版原樣不動。無 runtime／設定變更。
﻿
### Validation evidence — §2.3 `qwen38fn-*` sampling 欄措辭校正（2026-12-24 21:15 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper、Python 3）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215／node1 `spark-8095` 192.168.23.216），線上 `dsv41flash` v1.6.1（本次未操作）。本次僅修改文件，**Runtime test ＝ N/A**。
- **Commands／結果**：
  1. `git status --short --branch`／`git diff --stat`／`git diff --check`（21:15:53 +08:00、**0.38 s**、**exit 0**）：5 個文件變更（+34／−13）；`diff --check` 無輸出（exit 0）；`git ls-files --eol` 五檔皆 `i/lf w/lf`；`git diff --name-only` 僅 `README.md`、`AGENTS.md`、`docs/BENCHMARKS.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`、`handoff.md`（無 runtime／腳本／profile 變更）。
  2. 文件內容檢查（temp script `%TEMP%\opencode\check_qwen38_sampling_docs.py`，不進 repo），21:15:53 +08:00、**0.12 s**、**exit 0**：README 255 行、35 連結（35 local、0 missing）；`請求可覆寫：temperature／top_p／top_k／min_p／seed` 存在、instruct caveat 存在、舊「（每 request 帶）」字樣已移除；`AGENTS.md`／`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10／`docs/BENCHMARKS.md` §7c／`handoff.md` 對應措辭全部存在；**CHECKS_PASS 10/10**。
  3. node0 唯讀 ssh 查詢部署中 kit README（`~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4/README.md`，21:15:59 +08:00、**0.49 s**、**exit 0**）：kit HEAD `dc05c912342e`；"Thinking and sampling" 第 408 行明列 per-request `temperature`、`top_p`、`top_k`、`min_p`、`seed`，第 409–410 行明列 `reasoning_effort`／`chat_template_kwargs`（`enable_thinking`、`reasoning_effort`），未列 `presence_penalty`／`repetition_penalty`。
- **Pass／Fail／Skip**：文件／連結／措辭／kit 契約檢查 **10/10 PASS、0 FAIL**；Runtime test **N/A**（依 session-close 規則，文件校正不啟動 DUT 或跑 benchmark）。
- **Artifacts／logs**：修改檔 `README.md`、`AGENTS.md`、`docs/BENCHMARKS.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`、`handoff.md`；查核來源 node0 kit README（不變）；無 UART／Console／PCAP（非 DUT 測試）。
- **Unverified**：`presence_penalty`／`repetition_penalty` 是否真被 TensorFold 引擎套用未驗證（2026-12-24 僅確認 HTTP 200 接受；kit 文件未列）；本次未重啟任何 lane 或重跑 C1–C8／prefill／needle／soak（無 runtime／設定變更）。

## 2026-12-26 — 上游再查核：`dsv41flash` 與 `27b`／`35b`（皆無更新）

- **`dsv41flash`（Mia kit／本地 image／HF 權重）**：
  - 配方 `MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks`：`main` = `1035d447827b390a0c5e188dbb744d1b74265940` = pinned tag **v1.6.1**（2026-12-23 12:29 UTC）；無新 tag／commit／release（最新 commit 仍 v1.6.1；GitHub releases 0）。20 個 open PR（含 patches 0148–0155）尚未合併 → 下一版未出。
  - Docker image：配方不發佈 registry image，`scripts/prepare.sh` 本地建置 `zig/Dockerfile`，tag＝`tensorfold-dsv41:<TAG_BASE>-$(image_hash)`；`image_hash()` 輸入（`zig/patches-upstream/*.patch`、`TF_REPO`/`TF_REF`、Zig、base image）未變 → `tensorfold-dsv41:dsv41-mul1-tp2-84df67098562` 仍為最新，無需重建。`scripts/config.sh` pin：`TF_REPO=https://github.com/ashhart/TensorFold.git`、`TF_REF=83b5b7f186570f74066f31454b43f499d54a8628`、`ZIG_VERSION=0.17.0`、`BASE_IMAGE=nvcr.io/nvidia/pytorch:26.07-py3`。上游 `ashhart/TensorFold` main 已大幅超前（2026-12-26 仍有新 commit，含 DSV41），但配方未 bump `TF_REF` → 不自行跟進。
  - HF：base `Mia-AiLab/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw` 最新 `deadcf390b3057d7d4b359ba26dc42fb9a071635` == pinned；drowzeys `keys-DeepSeekv4.1-1214-unleashed-diablo` 最新 `1a12e48df741b3a8033b467319e720c1f51794f0` == pinned；Engram `deepseek-ai/DeepSeek-V4.1-Flash-1214` 最新 `1589ebaad349c28fa53ee02584ff0b48c1728522` == pinned（lastModified 皆 2026-12-14/15）。zerozik requant repo 最新 `35da4bbd8ebd4c2216baeb0e979cdf858fb4011c`（2026-12-21）與記錄一致（僅 docs/SVG；overlay 檔 682,276,176 B 不變；`dsv41flash.conf` 註解的 `0a33e2e95639` 是原始字串，無功能影響）。
- **`27b`／`35b`（`aeon-vllm-ultimate` 0.35.0 與 HF 模型）**：
  - GHCR `ghcr.io/aeon-7/aeon-vllm-ultimate`：`:latest` digest `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e` == pinned `IMG_SHA256`（同 pinned tag `2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`）；最新 dated tag 仍 `2026-12-15-…`（30 tags，無新 tag）。`edge`＝`sha256:ac63ec51…` 為 2026-08-17 舊 0.27.1 圖（非新版）。Image repo `AEON-7/vllm-ultimate-dgx-spark` 最後 push 2026-12-16、最新 release 仍 `v0.35.0-aeon-dflash2-qwen4`。
  - 35b recipe repo `AEON-7/AEON4-35B-A3B-LIBERATED`：`main` 自 `f5aca500`（2026-12-17 sampling）後多 4 commits（2026-12-25/26）皆 Quick Start／架構圖／AMD ROCm compose／文件，**無 serving flag 變更**；新增 `compose/nvfp4-tp2.yaml` 釘同 image digest `b6fefb13…`／同 model rev `143463c…`，sampling 與 flags 與現行 `35b.conf` 一致。
  - HF：35b body `AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` 最新 `643f0ce8564c8002f8bc62292a867a70f3afe74c`（2026-12-26）vs 本地 pin `143463c67b3bdce6f350287525394b31481279a2` — 樹狀 diff 僅 docs/assets（`README.md`／`AGENTS.md`／`README-tokenizer.md`／`.gitattributes`／新增 `assets/*`），**0 個 safetensors／config／index 變更**。35b drafter `incoai/Qwen4-35B-A3B-DFlash2` 最新 `c5a9152602aa9af9165e518f1df3aa09688217fe` == pinned。27b body `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` 最新 `2800b09d1f7ae23d264d265fdba8fc69097e83ff` == pinned。27b drafter `AEON-7/AEON-DFlash2-Qwen3.8-27B` 最新 `f9e5c246a83792c5849418ad53e32d05dcabd7c3`（2026-12-14）為 YAML metadata；`model.safetensors` 仍 v1.0。
- **無設定／檔案變更**（profile／image／模型檔皆不動；未重啟任何 lane、未重跑 benchmark）。文件：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §10、`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §7、`AGENTS.md`、本 handoff。

### Validation evidence — 上游再查核（2026-12-26 14:16 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215、node1 `spark-8095` 192.168.23.216；本次未操作）。本次為上游唯讀 API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：
  1. GitHub API／`git ls-remote`：配方 repo `main`＝`1035d447…`＝tag `v1.6.1`（最新 commit 2026-12-23；無新 tag；releases 0；open PR 20）；image repo `AEON-7/vllm-ultimate-dgx-spark` 最後 push 2026-12-16、最新 release `v0.35.0-aeon-dflash2-qwen4`；35b recipe repo `f5aca500...main` ahead 4（files 35，全部 docs/compose 範例，無 serving flag 變更）。
  2. GHCR registry API：tags 30 個、最新 dated tag 仍 `2026-12-15-…`；`latest` digest `sha256:b6fefb13…` == `cluster-profiles.d/{27b,35b}.conf` `IMG_SHA256`；`edge` digest `sha256:ac63ec51…` config created `2026-08-17T01:55:47-04:00`（舊 v0.27.1，非新版）。
  3. HF API：dsv41flash pins（`deadcf39…`／`1a12e48d…`／`1589ebaa…`）全等；zerozik 最新 `35da4bbd…`（tree：`exl3_wo_b_l10_35_drowzeys.safetensors` 682,276,176 B）；35b body 最新 `643f0ce8…`（與 `143463c…` 樹狀 diff 22 項，全 docs/assets）、35b drafter `c5a91526…`、27b body `2800b09d…`、27b drafter `f9e5c246…`（commits 皆 metadata）。
  4. 文件／diff 檢查：`git status --short --branch`、`git diff --stat`、`git diff --check`、`git ls-files --eol`、關鍵字串檢查（下方最終結果）→ 4 檔變更（`AGENTS.md`、`handoff.md`、`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`、`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`）、`diff --check` 無輸出、皆 `i/lf w/lf`、關鍵字串全數存在。
- **Pass／Fail／Skip**：上游查詢與文件紀錄 **PASS**（無更新；查核結果與 pin 一致）；Runtime test **N/A**（無 runtime／profile／image／模型變更，未啟動 DUT 或重跑 benchmark）。
- **Artifacts／logs**：修改檔 `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §10、`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §7、`AGENTS.md`、`handoff.md`；無 UART／Console／PCAP（非 DUT 測試）。
- **Unverified**：未登入 node0／node1 實查 image label 或 kit HEAD（依 12-24 handoff，node 上已是 v1.6.1／`84df67098562`；本次上游無變更）；HF `gated: auto` 的 zerozik LFS oid 被遮罩，僅以檔案大小 682,276,176 B 與既有 sha 記錄佐證；未重啟任一 lane 或重跑 benchmark。

## 2026-12-26（續）— 上游再查核：`mimo26flash`（無更新）

- **Image `ghcr.io/tonyd2wild/vllm-glm53-flash`**：GHCR tags 仍只有 2 個：`sm121-v11-dflash2` digest `sha256:4def0ef644cb2e9814136dcffd5e385e21bc594f48f3b292234051904abe85a6`（== pinned `IMG_SHA256`）與舊的 `sm121-v8`（`sha256:d77d375c…`）；無新 tag／digest。
- **Recipe repo `tonyd2wild/MiMo-V2.6-Flash-DGX-Spark-Recipe`**：`main` 仍 `9c699a2d02`（2026-10-04；pushed_at 2026-10-04）vs pinned `13621bb3`（2026-09-22）ahead 6、4 檔變更（`tools/toolcap-proxy.cjs` + 3 個 test 檔）；`launch/serve.sh`、setup、image tag、patches、serving flags 皆未變；0 releases；1 個 open PR（#11，toolcap，2026-10-22 更新，未合併）。
- **模型 `XiaomiMiMo/MiMo-V2.6-Flash-MOPD`**：HF 最新仍 `a4e75e0c97f418be3bca40d6371c3a09638c0b94`（2026-11-27，lastModified 同）；無新 commit（與本地同步 rev 相同）。
- **官方 vLLM recipe `XiaomiMiMo/MiMo-V2.6-Flash-RL`**：HF 最新 `9ab15d2b55a7c40b0886b26ca22ef3b52f1d9f92`（2026-11-27「docs: update use restrictions notice」）；無新 commit，取樣建議與 2026-12-24 查核一致（`temperature=1.0`、`top_p=0.95`；TP2 recipe 另加 `repetition_penalty=1.05`）。
- **無設定／檔案變更**（profile／image／模型檔皆不動；未重啟任何 lane、未重跑 benchmark）。文件：`docs/MIMO26FLASH_TP2_2026-10-03.md` §13、`AGENTS.md`、本 handoff。

### Validation evidence — `mimo26flash` 上游再查核（2026-12-26 14:22 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215、node1 `spark-8095` 192.168.23.216；本次未操作）。本次為上游唯讀 API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：
  1. GHCR registry API（`tonyd2wild/vllm-glm53-flash`）：tags 2 個（`sm121-v11-dflash2`、`sm121-v8`）；`sm121-v11-dflash2` digest `sha256:4def0ef6…` == `cluster-profiles.d/mimo26flash.conf` `IMG_SHA256`；無新 tag。
  2. GitHub API／`git ls-remote`：recipe repo `main` = `9c699a2d…`（最新 commit 2026-10-04）；`13621bb3...main` ahead 6、files 4（`tools/toolcap-proxy.cjs` + 3 tests）；releases 0、open PR 1（#11）。
  3. HF API：`XiaomiMiMo/MiMo-V2.6-Flash-MOPD` sha `a4e75e0c…`（lastModified 2026-11-27）== 本地同步 rev；`XiaomiMiMo/MiMo-V2.6-Flash-RL` sha `9ab15d2b…`（lastModified 2026-11-27），commits top 仍 `9ab15d2b`（use restrictions notice）。
  4. 文件／diff 檢查：`git status --short --branch`、`git diff --stat`、`git diff --check`、`git ls-files --eol`、關鍵字串檢查（下方最終結果）→ 3 檔變更（`AGENTS.md`、`handoff.md`、`docs/MIMO26FLASH_TP2_2026-10-03.md`）、`diff --check` 無輸出、皆 `i/lf w/lf`、關鍵字串全數存在。
- **Pass／Fail／Skip**：上游查詢與文件紀錄 **PASS**（無更新；查核結果與 pin 一致）；Runtime test **N/A**（無 runtime／profile／image／模型變更，未啟動 DUT 或重跑 benchmark）。
- **Artifacts／logs**：修改檔 `docs/MIMO26FLASH_TP2_2026-10-03.md` §13、`AGENTS.md`、`handoff.md`；無 UART／Console／PCAP（非 DUT 測試）。
- **Unverified**：未登入 node0／node1 實查 image label 或模型檔（依 12-24 handoff，兩節點已是同步 rev `a4e75e0c` 與 image digest `4def0ef6…`；本次上游無變更）；未重啟任一 lane 或重跑 benchmark。

## 2026-12-26（再續）— 上游再查核：`qwen38fn-nvfp4`／`qwen38fn-ablit`（無更新）

- **Kit／engine**：`MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold` `main` 仍為 pinned `dc05c912342ec19467b3b7b686888de763f2ada1`（2026-10-26，patches 0010–0012；`git ls-remote` 只有 `main`、無 tags；pushed_at 2026-10-26、0 releases）。目前 4 個 open PR（#15 upstream-v142 2026-12-18 更新、#14 SSD n-gram reader、#13 compute lanes、#5 image prompts prefix cache），皆未合併。
- **Docker image（GHCR）**：`ghcr.io/miaai-lab/qwen3.8-flash-dual-dgx-sparks-tensorfold` 仍只有 3 個 tag：`latest` 與 `zig-db28187-f3e1300f4f62` 同 digest `sha256:e188128ddabdc67ac02c05781f5c0c6b348db5f050cac297861d82b7f086e18c`（`tf.patches=f3e1300f4f62`，2026-10-08）、`zig-db28187-57a020c8d666`（digest `sha256:ab25d959…`，2026-10-07）——皆比本地建置 `tensorfold-qwen38fn:zig-db28187`（`tf.patches=3dfe459421d5`，2026-12-09）舊，無新 tag／digest → 維持本地 image，不重建／不重拉。
- **Checkpoints／官方 card**：`nvidia/Qwen3.8-Flash-Next-NVFP4` 最新仍 `fc694b54fb0174e0913e6adf86691ef85a4ead47`（2026-09-05）；`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` 最新仍 `be794b990578ef3031eccf9f28e675a289a09ee9`（2026-08-28）；`Qwen/Qwen3.8-Flash-Next` 最新 `812d96e10a0dd82b69d749e68693698cf6c36daa`（2026-11-07；FP8 card `7fb48d708ca6…`）皆未變，官方 sampling 建議不變。
- **無設定／檔案變更**（profile／image／模型檔皆不動；未重啟任何 lane、未重跑 benchmark）。文件：`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §11、`AGENTS.md`、本 handoff。

### Validation evidence — `qwen38fn-*` 上游再查核（2026-12-26 14:23 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215、node1 `spark-8095` 192.168.23.216；本次未操作）。本次為上游唯讀 API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：
  1. `git ls-remote`／GitHub API：kit repo 只有 `main`=`dc05c912…`（最新 commit 2026-10-26；pushed_at 2026-10-26；無 tags／releases；open PR 4：#15/#14/#13/#5）。
  2. GHCR registry API（`miaai-lab/qwen3.8-flash-dual-dgx-sparks-tensorfold`）：tags 3 個；`latest` 與 `zig-db28187-f3e1300f4f62` digest `sha256:e188128d…`（2026-10-08）、`zig-db28187-57a020c8d666` digest `sha256:ab25d959…`；皆比本地 `tf.patches=3dfe459421d5` 舊，無新 tag。
  3. HF API：`nvidia/Qwen3.8-Flash-Next-NVFP4` sha `fc694b54…`、`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` sha `be794b99…`、`Qwen/Qwen3.8-Flash-Next` sha `812d96e1…`（FP8 `7fb48d70…`）皆與 pin／12-24 查核相同；commits 無新項目。
  4. 文件／diff 檢查：`git status --short --branch`、`git diff --stat`、`git diff --check`、`git ls-files --eol`、關鍵字串檢查（下方最終結果）→（連同前節 `mimo26flash` 紀錄）共 4 檔變更（`AGENTS.md`、`handoff.md`、`docs/MIMO26FLASH_TP2_2026-10-03.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`）、`diff --check` 無輸出、皆 `i/lf w/lf`、關鍵字串全數存在。
- **Pass／Fail／Skip**：上游查詢與文件紀錄 **PASS**（無更新；查核結果與 pin 一致）；Runtime test **N/A**（無 runtime／profile／image／模型變更，未啟動 DUT 或重跑 benchmark）。
- **Artifacts／logs**：修改檔 `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §11、`AGENTS.md`、`handoff.md`（另有同批 `docs/MIMO26FLASH_TP2_2026-10-03.md` §13）；無 UART／Console／PCAP（非 DUT 測試）。
- **Unverified**：未登入 node0／node1 實查本地 image label 或 kit HEAD（依 12-24 handoff，兩 kit clone 為 `dc05c912`、本地 image `tf.patches=3dfe459421d5`；本次上游無變更）；未重啟任一 lane 或重跑 benchmark。

### Session close — Validation evidence（2026-12-26 14:25 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper、PowerShell 7.6.11）；DUT／firmware：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215、node1 `spark-8095` 192.168.23.216；本次未操作）。本 session 的全部變更皆為上游查核的**文件紀錄**，**Runtime test ＝ N/A**。
- **Commands／結果**（2026-12-26 14:25:00 → 14:25:01 +08:00、**Duration 1.71 s**、**exit 0**）：
  1. `git status --short --branch`：`## main...origin/main`、working tree clean（porcelain 0 行，exit 0）。
  2. `git diff --check ca16eed..HEAD`：無輸出（0 行，exit 0）。
  3. `git diff --stat ca16eed..HEAD`：6 檔、+176 行（`AGENTS.md` 23、`handoff.md` 63、`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` 27、`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` 28、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` 19、`docs/MIMO26FLASH_TP2_2026-10-03.md` 16）；`git diff --name-only` 檢查 `non_doc_files=0`（無 scripts／profile／runtime 變更）。
  4. `git ls-files --eol -- <6 files>`：全部 `i/lf w/lf`。
  5. 文件內容斷言：各 deploy doc 新章節標題（DSV41 §10、27b/35b §7、qwen38fn §11、mimo26flash §13）、`AGENTS.md` 三個 `Upstream recheck 2026-12-26` 條目、`handoff.md` 三個 2026-12-26 查核章節、關鍵 pin／digest 字串 → **15/15 PASS**。
  6. 遠端一致性：`git rev-parse HEAD` = `git ls-remote origin refs/heads/main` = `git ls-remote github refs/heads/main` = `dfb18a62796a1d7937c0d105845be642ccebe016`（`parity=True`；兩個紀錄 commit `83ab8a8`、`dfb18a6` 已推送兩端）。
  7. 上游查核本身（前各節 evidence）：GitHub／GHCR／HF 唯讀 API 查詢，`dsv41flash`、`27b`/`35b`、`qwen38fn-*`、`mimo26flash` 均無更新（詳見 2026-12-26 三段紀錄）。
- **Pass／Fail／Skip**：git hygiene／內容結構檢查 **15/15 PASS、0 FAIL**；Runtime test **N/A**（依 session-close 規則，文件變更不啟動 DUT 或跑 benchmark）。
- **Artifacts／logs**：本次修改 6 檔（`AGENTS.md`、`handoff.md`、`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md`、`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`、`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`、`docs/MIMO26FLASH_TP2_2026-10-03.md`）；無 UART／Console／PCAP（非 DUT 測試）。
- **Unverified**：未登入 node0／node1 或任何 DUT 實查；未重啟任何 lane、未重跑任何 benchmark；本 session-close evidence 追加後的 commit／push 尚待使用者同意。

## 2026-12-30 — `dsv41flash` 上游查核與 patch 0136 跟進（配方 main `ca808fb5`）

- **檢查／決策**：唯讀查詢發現配方 `main` = `ca808fb5d1999053e166949aa5835e3278af54b8`（2026-12-29 16:34 UTC，merge PR #372 `fix/dsml-unoffered-tool-calls`），比 pinned v1.6.1 `1035d447827b` ahead 2；唯一變更為新增 `zig/patches-upstream/0136-server-0136-dsml-unoffered-tool-calls.patch`（827 行、11 個 zig 檔 +433/−36，修 README 已知問題 #296 raw DSML in chat replies）。`TF_REF` 仍 `83b5b7f1`／Zig 0.17.0／BASE_IMAGE 不變，但 `image_hash()` 含 patches-upstream → 新 hash `fc426bea2c73`，需重建。HF base／drowzeys／Engram pins 未變；zerozik repo `35da4bbd`→`3f01460a`（2026-12-29）僅 docs/card/metadata，overlay LFS oid `7d6d6c06…`／682,276,176 B 不變。使用者指示「開始吧，重建前先確認 patch 0136 問題是否存在與重建後是否有解決」。
- **重建前問題確認（v1.6.1 `84df67098562`）**：node0 probe 腳本 `~/Downloads/gb10-workspace/script/probe-dsml-unoffered.py`（system 強制使用 `mcp_read` DSML；`tools` 僅列 `get_weather` 或省略）→ **2/7 PASS**：A 未列工具非串流、B 省略 tools 非串流、C 未列工具串流、D 省略 tools 串流、F `tool_choice:none` 且省略 tools 皆把 raw `＜｜DSML｜ calls＞` 寫入 `content`、`finish_reason=stop`、無 `tool_calls`；E 已列工具控制組、G `tool_choice:none` 有 tools 正常。evidence `~/Downloads/gb10-workspace/output/probe-dsml-unoffered-before-20261230.txt`。
- **執行（10:08–10:38 CST）**：
  - `~/bin/gb10 stop` 停 `dsv41flash`；備份 `scripts/local.sh` → `~/Downloads/gb10-workspace/output/dsv41flash-local.sh-v161.bak`（sha256 `1241ca53ef3724659ec78d0aeab79d4706d2cc766c853e01580fa12df6db1ee5`）。
  - kit `git fetch origin main` → `git checkout ca808fb5d1999053e166949aa5835e3278af54b8`（detached；`local.sh` 未改）。
  - `./scripts/prepare.sh`（log `~/Downloads/gb10-workspace/output/prepare-main-ca808fb5-20261230.log`）套 patches 0001–0136、重建 **`tensorfold-dsv41:dsv41-mul1-tp2-fc426bea2c73`**（node0 id `97a17d48f9b3` 25.1GB created 10:25:14；node1 id `b9c393d0332c` 51.5GB；label `tf.hash=fc426bea2c73`）、同步 AOT assets 528M（134 variants、compiled 0）；權重未重抓。舊 `…-84df67098562` 仍在兩節點（未刪）。
  - `cluster-profiles.d/dsv41flash.conf` 更新 pin／IMAGE（commit `cbbbdba`，push origin＋github，node0 pull 同步）；`gb10 use dsv41flash` 10:38:50 → **READY 10:41:25（暖啟動 2m35s）**；容器 `dsv41-1214-exl3-tf`＋`dsv41-1214-vision` 運行新 image、`:1234` health `{"status":"ok","vision":"ok"}`。
- **重建後驗證**：
  - 同一 probe 連續 3 輪 **7/7 PASS**（A–G 全過；A–D 皆結構化 `tool_calls` `mcp_read {"path":"README.md","offset":10}`、content 無 raw DSML、`finish_reason=tool_calls`；F/G 無 raw DSML／無 tool_calls）。evidence `~/Downloads/gb10-workspace/output/probe-dsml-unoffered-after-20261230.txt`。
  - 重複抽樣 stream 20／non-stream 20：stream 1/20、non-stream 2/20 退回 raw prose，逐筆確認皆為模型輸出 malformed DSML（結尾 `</DSML｜ calls>` 缺 `｜`、parameter 屬性重複 `string="false">true">`），屬 0136 malformed/truncated 安全退回，非 well-formed 案例。
  - Gate：`gb10 smoke` rc=0 DONE；`tools/smoke.py` 全 PASS；`validate.py` text/thinking/tool call/tool result/image/long（21,875 tok、7.6s）PASS、video SKIP（無 PyAV）、**`concurrent == solo` FAIL 3/8**（已知上游 #160）；`prompt_reuse.py 20000 --require-counter` OK 99%；`toolcheck.py` OK；`anthropiccheck.py` all ok 7/7；`vision_order.py` 22/22 PASS；`concurrent_check.py` 4/4 ok（後兩支需 `API_KEY` env，僅 `API_KEY_FILE` 會 401）。log `~/Downloads/gb10-workspace/output/gate-dsv41flash-0136-20261230.log`。
  - 未重跑 benchmark（C1–C4／prefill／soak／needle）：本次僅 DSML parser/streamer 修正、serving 參數不變；24–48h 觀察依先前指示不做；舊 v1.6.1 image 尚未刪（待使用者決定）。
- **文件**：`docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §11、`README.md`（lane 列、文件索引）、`AGENTS.md`、本 handoff。

### Validation evidence — `dsv41flash` patch 0136 跟進（2026-12-30 11:00 CST）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`（git 2.56.1、pwsh7 wrapper、PowerShell 7.6.11）；DUT：DGX Spark GB10 ×2（node0 `spark-25d5` 192.168.23.215／node1 `spark-8095` 192.168.23.216），線上 `dsv41flash` 已於 10:41:25 READY（image `fc426bea2c73`）。
- **Commands／結果**：
  1. 上游查核：GitHub API recipe `main` `ca808fb5…` ahead 2 vs `1035d447827b`（files: 新增 0136 patch）；tags 最新 v1.6.1、releases 0、open PR 54；HF base `deadcf39…`／drowzeys `1a12e48d…`／Engram `1589ebaa…` == pinned；zerozik latest `3f01460a…`（docs only，overlay LFS oid `7d6d6c068ab07d335c4fe848834423e3705702bd6faf11acde023885a520af4a`／682,276,176 B 不變）；TensorFold upstream main `4f75d896429c`、tags v1.5.0/v1.5.1，配方 `TF_REF` 仍 `83b5b7f1…`。
  2. 重建前 probe（v1.6.1）：`probe-dsml-unoffered-before-20261230.txt` → SUMMARY 2/7 PASS（A–D、F FAIL 皆 raw DSML in content／finish stop）。
  3. 重建：kit checkout `ca808fb5…`；`prepare.sh` 10:08–10:38（image 10:25:14）；node0 image `97a17d48f9b3`／node1 `b9c393d0332c`；`gb10 wait` READY 10:41:25；health `{"status":"ok","vision":"ok"}`。
  4. 重建後 probe：`probe-dsml-unoffered-after-20261230.txt` 連續 3 輪 7/7 PASS；20-trial stream／nonstream 僅 malformed DSML 退回。
  5. Gate：`gate-dsv41flash-0136-20261230.log`：smoke.py 全 PASS、validate.py 僅 #160 concurrent == solo 3/8 FAIL、toolcheck OK、anthropiccheck all ok、vision_order 22/22、concurrent_check 4/4、prompt_reuse OK 99%。
- **Pass／Fail／Skip**：patch 0136 問題確認（重建前 **FAIL** 再現）與修正後（**7/7 PASS ×3**）、gate（除已知 #160）**PASS**；benchmark **SKIP**（無 serving 參數變更，未要求重跑）。
- **Artifacts／logs**：`~/Downloads/gb10-workspace/script/probe-dsml-unoffered.py`、`~/Downloads/gb10-workspace/output/probe-dsml-unoffered-{before,after}-20261230.txt`、`prepare-main-ca808fb5-20261230.log`、`boot-dsv41flash-20261230.log`、`gate-dsv41flash-0136-20261230.log`、`dsv41flash-local.sh-v161.bak`。
- **Unverified**：未跑 C1–C4／prefill／soak／needle（僅 parser 修正）；node1 僅確認 image ID 與 prepare 同步，未另做 node1 直連 probe（TP2 rank1 無對外 API）。
- **Old image cleanup**：依使用者指示 2026-12-30 已自兩節點 `docker image rm` 舊 v1.6.1 image `…-84df67098562`（node0 `4dfdca180be0`、node1 `1da579c02e1a`），兩節點只留 `…-fc426bea2c73`（node0 `97a17d48f9b3`／node1 `b9c393d0332c`）；`health` 仍 `{"status":"ok","vision":"ok"}`。
## 2026-12-30 — 35b 上游再查核（image／配方無新變更，HF 僅 docs）

- **Image `ghcr.io/aeon-7/aeon-vllm-ultimate`**：`:latest` digest 仍 `sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e` == pinned `IMG_SHA256`；30 tags 無新增（最新 dated tag `2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`，digest 同 pinned）；`edge` `sha256:ac63ec51…`（2026-08-17 舊 0.27.1）；image repo `AEON-7/vllm-ultimate-dgx-spark` last push 2026-12-16、releases `v0.35.0-aeon-dflash2-qwen4`／`v0.27.1-aeon-dspark`。
- **配方 `AEON-7/AEON4-35B-A3B-LIBERATED`**：`main` 仍 `50c83bcc24af`（pushed_at 2026-12-26 06:17 UTC；自 12-26 查核後無新 commit）；無 tags／releases。`f5aca500…main` ahead 5（12-25/26，Quick Start／AGENTS／README／assets／compose／docs）；`recipes/spark-{single,shared}-nvfp4.sh` 僅改 `--max-model-len` 65536→262144（R9700 131072）與 `-p 127.0.0.1:$PORT`，TP2 serving flags／sampling 未變；`compose/nvfp4-tp2.yaml` 仍釘 digest `b6fefb13…`、body `143463c…`、drafter `c5a91526…`，sampling/flags 與 `35b.conf` 一致。
- **HF**：
  - 35b body `AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` 最新 `cf67998e82a7293f01d969625fb9f180d8b6e964`（2026-12-26 06:18 UTC）vs pin `143463c67b3b…`：樹狀 diff 僅 `.gitattributes`、`README-tokenizer.md`、`README.md` 變更＋新增 `AGENTS.md`、`assets/*`；**0 safetensors／config／index／tokenizer 變更**（config 84,671 B、generation_config 201 B、index 14,729,845 B 不變）。文件新講的 256k Spark 預設不影響本 lane 1M×8。
  - Drafter `incoai/Qwen4-35B-A3B-DFlash2` 最新 `c57d1bbcaafd9d1f76926faeec721d46328d4272`（2026-12-26 21:55 UTC：「Update SGLang command」）vs pin `c5a9152602aa…`：僅 `README.md`（2726→2695 B）變更；`model.safetensors` 790,326,328 B、`config.json` 2,072 B 不變。
- **結論／動作**：無功能更新；無 profile／image／模型變更，未重啟任何 lane、未重跑 benchmark。文件：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §8、`AGENTS.md`、本 handoff。

### Validation evidence — 35b 上游再查核（2026-12-30）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`；本項為唯讀上游 API 查詢＋文件紀錄，**Runtime test ＝ N/A**（未操作 DUT）。
- **Commands／結果**：GitHub API recipe `main` `50c83bcc24af`、compare `f5aca500…main` ahead 5（files 35；serving flags 未變）；GHCR tags 30、`:latest` digest `b6fefb13…` == pinned；image repo pushed_at 2026-12-16；HF API body `cf67998e` tree diff vs `143463c` 僅 docs/assets；drafter `c57d1bbc` tree diff 僅 README（model.safetensors 790,326,328 B 不變）。
- **Pass／Fail／Skip**：上游查詢 **PASS（無功能更新）**；Runtime test **N/A**。
- **Artifacts／logs**：修改檔 `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §8、`AGENTS.md`、`handoff.md`；無 UART／Console／PCAP。
- **Unverified**：未登入 node0／node1 實查本地模型檔 hash（依 12-17/19 記錄兩節點為 pinned `143463c`／`c5a91526`，上游該些檔案未變）；未重啟任何 lane。
## 2026-12-30 — 27b 上游再查核（無更新）

- **Image**：與 35b 共用 `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`（digest `sha256:b6fefb13…` == pinned；本日 §8 查核無新 tag／digest；image repo 最後 push 2026-12-16）。
- **配方**：27b 無獨立 recipe repo／官方 0.35 recipe（官方已移除 Qwen3.8-27B recipe），配方資訊在 body 模型卡；body 最新 revision 仍 `2800b09d1f7a`（2026-12-17「generation_config: repetition_penalty 1.0」）== pinned → 模型卡與 sampling 建議未變（六鍵已於 12-24 套用）。
- **模型**：body `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` 最新 `2800b09d1f7ae23d264d265fdba8fc69097e83ff`（lastModified 2026-12-17）== pinned；drafter `AEON-7/AEON-DFlash2-Qwen3.8-27B` 最新 `f9e5c246a83792c5849418ad53e32d05dcabd7c3`（lastModified 2026-12-14）== pinned；兩者皆無新 commit。
- **結論／動作**：無更新；無設定變更，未重啟任何 lane、未重跑 benchmark。文件：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §9、`AGENTS.md`、本 handoff。

### Validation evidence — 27b 上游再查核（2026-12-30）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`；唯讀 HF／GitHub／GHCR API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：HF API body sha `2800b09d1f7a`（== pinned；最新 commit 2026-12-17）、drafter sha `f9e5c246a837`（== pinned；最新 commit 2026-12-14）；shared image digest `b6fefb13…` == pinned（同日 35b 查核已覆蓋）；image repo pushed_at 2026-12-16。
- **Pass／Fail／Skip**：上游查詢 **PASS（無更新）**；Runtime test **N/A**。
- **Artifacts／logs**：修改檔 `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §9、`AGENTS.md`、`handoff.md`。
- **Unverified**：未登入節點實查模型檔（依 12-24 記錄兩節點為 pinned；上游 revision 未變）。
## 2026-12-30 — `qwen38fn-nvfp4`／`qwen38fn-ablit` 上游再查核（無更新）

- **Kit／engine**：`MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold` `main` 仍為 pinned `dc05c912342ec19467b3b7b686888de763f2ada1`（2026-10-26，patches 0010–0012；pushed_at 2026-10-26；無 tags／releases）；open PR 4 個（#15 upstream-v142 2026-12-18 更新、#14、#13、#5），皆未合併。
- **Docker image（GHCR）**：`ghcr.io/miaai-lab/qwen3.8-flash-dual-dgx-sparks-tensorfold` 仍 3 tags；`latest` 與 `zig-db28187-f3e1300f4f62` 同 digest `sha256:e188128ddabdc67ac02c05781f5c0c6b348db5f050cac297861d82b7f086e18c`（皆比本地 `tf.patches=3dfe459421d5` 舊）、`zig-db28187-57a020c8d666` digest `sha256:ab25d959…`；維持本地 image，不重建／不重拉。
- **Checkpoints／官方 card**：`nvidia/Qwen3.8-Flash-Next-NVFP4` 最新仍 `fc694b54fb0174e0913e6adf86691ef85a4ead47`（2026-09-05）；`dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` 最新仍 `be794b990578ef3031eccf9f28e675a289a09ee9`（2026-08-28）；`Qwen/Qwen3.8-Flash-Next` 最新仍 `812d96e10a0dd82b69d749e68693698cf6c36daa`（2026-11-07；FP8 card `7fb48d708ca6…`）皆未變，官方 sampling 建議不變。
- **結論／動作**：無更新、無設定變更；未重啟任何 lane、未重跑 benchmark。文件：`docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §12、`AGENTS.md`、本 handoff。

### Validation evidence — `qwen38fn-*` 上游再查核（2026-12-30）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`；唯讀 GitHub／GHCR／HF API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：GitHub API kit `main` `dc05c912342e`（pushed_at 2026-10-26，commits 同前，無新 tags/releases，open PR 4）；GHCR tags 3 個、digest 與前次查核相同；HF stock `fc694b54…`、ablit `be794b99…`、official card `812d96e…`／FP8 `7fb48d70…` 全與 pin 相同。
- **Pass／Fail／Skip**：上游查詢 **PASS（無更新）**；Runtime test **N/A**。
- **Artifacts／logs**：修改檔 `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §12、`AGENTS.md`、`handoff.md`。
- **Unverified**：未登入節點實查 kit HEAD／image label（依 12-24 記錄為 `dc05c912`／`tf.patches=3dfe459421d5`；上游無變更）。
## 2026-12-30 — `mimo26flash` 上游再查核（無更新）

- **Image `ghcr.io/tonyd2wild/vllm-glm53-flash`**：GHCR tags 仍 2 個：`sm121-v11-dflash2` digest `sha256:4def0ef644cb2e9814136dcffd5e385e21bc594f48f3b292234051904abe85a6` == pinned、`sm121-v8` digest `sha256:d77d375c…`；無新 tag／digest。
- **Recipe repo `tonyd2wild/MiMo-V2.6-Flash-DGX-Spark-Recipe`**：`main` 仍 `9c699a2d027c`（2026-10-04，pushed_at 同）vs pinned `13621bb3` ahead 6；4 檔變更全為 `tools/toolcap-proxy.cjs`＋3 個 test 檔；0 releases；1 open PR #11（2026-10-22 更新，未合併）；`launch/serve.sh`／serving flags 未變。
- **模型**：`XiaomiMiMo/MiMo-V2.6-Flash-MOPD` 最新仍 `a4e75e0c97f418be3bca40d6371c3a09638c0b94`（2026-11-27）；官方 vLLM recipe `XiaomiMiMo/MiMo-V2.6-Flash-RL` 最新仍 `9ab15d2b55a7c40b0886b26ca22ef3b52f1d9f92`（2026-11-27）；無新 commit，sampling 建議不變。
- **結論／動作**：無更新、無設定變更；未重啟任何 lane、未重跑 benchmark。文件：`docs/MIMO26FLASH_TP2_2026-10-03.md` §14、`AGENTS.md`、本 handoff。

### Validation evidence — `mimo26flash` 上游再查核（2026-12-30）

- **Test environment**：Windows 11 維護機 `D:\workspace\ai-gb10-cluster-runtime-manager`；唯讀 GitHub／GHCR／HF API 查詢＋文件紀錄，**Runtime test ＝ N/A**。
- **Commands／結果**：GHCR `tonyd2wild/vllm-glm53-flash` tags 2、digest `4def0ef6…` == pinned；GitHub recipe `main` `9c699a2d…`（pushed_at 2026-10-04），compare `13621bb3...main` ahead 6（4 files toolcap tests/proxy）；HF model `a4e75e0c…`（2026-11-27）、RL `9ab15d2b…`（2026-11-27）皆與前次查核相同。
- **Pass／Fail／Skip**：上游查詢 **PASS（無更新）**；Runtime test **N/A**。
- **Artifacts／logs**：修改檔 `docs/MIMO26FLASH_TP2_2026-10-03.md` §14、`AGENTS.md`、`handoff.md`。
- **Unverified**：未登入節點實查模型檔／image（依 12-24 記錄兩節點已同步 rev `a4e75e0c`／digest `4def0ef6…`；上游未變）。
## 2026-12-30 — `comfyui-jdaln` 服務檢討（上游 drift，未升級）

- **現況**：Node1 checkout 仍 `ef7a677`（v1.0.0，2026-10-07）；stack 235G（Node0 mirror 同 235G）；image 舊版（Node1 `49dfc620ade2` 17.2GB／Node0 `5b9bfc51ba55` 10.3GB）；comfyui 容器目前不存在（Node1 正跑 `dsv41flash` TP2 rank1；exclusive，啟用需先停 TP2）。
- **上游**：`jdaln/ComfyUI-DGX-Spark-Docker-opinionated` 已到 **v1.3.0**（`953acaf`，2026-12-21；main==v1.3.0），自本地落後 46 commits，中間 versions v1.1.0（10-28）、v1.2.0（11-26）。v1.2/v1.3 為容器硬化（comfy-setup 一次性安裝/下載、comfy-folders 授權、comfy uid 65532 read-only 離線、gateway nginx pinned＋Host allowlist、預設只綁 127.0.0.1）；127 asset profiles（本地 16 個全仍存在）；新模型/工作流（speech engines、MovieRoll、Iris-Z、Gemma 4、Poro 2、LTX-2.5、Krea 2、Ideogram 4、FLUX 3 Klein、MiniMax H3 Image 等）。Dockerfile 仍需 `SelfBuiltWheels` 複製修正；output 掛載改為硬編 `../ComfyData/output` 需重套 `COMFY_OUTPUT_DIR`；`.env` 需補 UID/GID、COMFY_HOST_BIND=0.0.0.0、COMFY_GATEWAY_HOSTS 含 192.168.23.216。
- **結論**：僅檢討記錄，未升級、未改檔、未啟動服務。詳見 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §15、`AGENTS.md`。

### Validation evidence — comfyui-jdaln 服務檢討（2026-12-30）

- **Test environment**：Windows 11 維護機；唯讀 GitHub API／raw、Node1/Node0 唯讀 ssh（Node1 `git log -1`、docker images/ps、.env/compose md5、du；Node0 stack/image 列示），**Runtime test ＝ N/A（未啟動服務）**。
- **Commands／結果**：GitHub repo `jdaln/ComfyUI-DGX-Spark-Docker-opinionated` main==v1.3.0、compare `ef7a677...v1.3.0` ahead 46；releases v1.1.0/v1.2.0/v1.3.0；asset-profiles v1.3.0 `127` profiles 含本地 16 名單；Node1 HEAD `ef7a677bd1f3…`（2026-10-07）、image `49dfc620ade2` 17.2GB、`no-comfy-containers`、stack 235G；Node0 mirror stack 235G、image `5b9bfc51ba55` 10.3GB。
- **Pass／Fail／Skip**：檢討查詢 **PASS**；升級／Runtime **SKIP**（待使用者決定）。
- **Artifacts／logs**：無新執行產物；文件 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §15、`AGENTS.md`、`handoff.md`。
- **Unverified**：未實際 build/啟動 v1.3.0；`comfy-setup` 對現有 16 profiles 的實際下載增量與 `~/Downloads/output` 被 chown 65532 的影響未驗證。
## 2026-12-30 — `comfyui-jdaln` 升級 jdaln 配方 v1.3.0（ComfyUI 0.46.2，單機 Node1）

- **決定**：使用者確認維持單機 Node1、不做雙 Spark；跟隨 jdaln 配方 v1.3.0（`953acaf`）不自行 bump submodule；新生成/新工作流/新 asset profile 另行處理。並新增運維慣例：未來 Node1 部署測試前，Node0 先跑 single-node 35b，避免 LLM 服務中斷。
- **執行（11:21–12:03 CST）**：
  - Node0 `gb10-single use node0 35b` 11:21:54 拆 `dsv41flash` TP2 → **11:25:06 READY**（約 3m12s）；`:1234/health` 200，Node1 GPU 釋放。
  - Node1 備份 `.env`/`docker-compose.yml`/`custom_nodes.txt`/舊 wheels → `~/Downloads/gb10-workspace/output/*v100*`；舊 image 打 tag `comfyui-dgx-spark-docker-opinionated-comfy:v1.0.0-pre-v130`（`49dfc620ade2` 17.2GB）。
  - Node1 `git fetch --tags` → `git checkout v1.3.0`（`953acaf26c04`）；submodule `ComfyUI` → `f52c5c52`（ComfyUI **0.46.2**；前版 0.38.0）。重套 `SelfBuiltWheels/*`→`DGX-Spark-WheelsBuilder/Wheels/`；compose 2 處 output 改 `${COMFY_OUTPUT_DIR:-../ComfyData/output}`、allowlist 改 `${...-}`；VDN-H3 維持註解；`.env` 加 `COMFY_GATEWAY_HOSTS="localhost 127.0.0.1 host.docker.internal 192.168.23.216 spark-8095"`、`UPDATE_DEPS=true`；其餘保留。
  - `docker compose ... build comfy` 完成 → node1 image **`6b130deebf44`**（17.5GB，11:37:55）；nginx gateway image `nginx:1.31-alpine@sha256:7fc0fb4a…` pull 完成。
  - `docker compose --profile setup run --rm comfy-setup`（log `~/Downloads/gb10-workspace/output/comfyui-v130-setup-20261230.log`）完成（`Setup done`）；唯一 ERROR 為已 blacklist 的 `ComfyUI-SAM3-DGX-Spark`（`comfy-env==0.2.61` 找不到），1 個 warning `wananimate-detection-onnx-extension.patch skipped`；既有 16 profiles/模型沿用（ComfyData 218G 未增加）。
  - `gb10-single use node1 comfyui-jdaln` **11:55:04 → 11:55:30 READY（26s）**；`comfyui`＋`comfyui-gateway` healthy、`comfy-folders` exited 0。
- **驗證**：`/system_stats` **ComfyUI 0.46.2**、frontend 1.59.6、templates 0.11.114、torch 2.10.0+cu130、Python 3.12.3；`/object_info` **2668** node types；gateway 從 Windows 連 `http://192.168.23.216:8188/` **200**、`Host: evil.example` **421**、`Host: 192.168.23.216` **200**；`comfyui` inspect `user 65532:65532`、`ReadonlyRootfs true`、`CapDrop [ALL]`、只連 `comfyui-dgx-spark-docker-opinionated_comfy_internal`；既有 z-image-turbo smoke payload 成功（`z-image-v130-smoke_00001_.png` 716,624 B、1024×576、owner uid 65532）；`~/Downloads/output` 已由 `comfy-folders` 改為 `65532:65532`。
- **Mirror**：停 comfyui 後 Node1→Node0 rsync；首次 rc=23 因 `cache/comfyui`（uid 65532 mode 700）不可讀 → 改 `--exclude 'ComfyUI-DGX-Spark-Docker-opinionated/cache/comfyui/'` 重跑 **rc=0**；檔案數 **131,003 vs 131,003**、dirs 21,000 vs 20,999（差排除之 cache dir）、compose sha256 `65e7cfe1…`／`.env` md5 `eb028a37e5a7b1b2dce8c3952c304bdb` 兩端相同。新 image load 至 Node0 **`799cb996a2e7`**（10.4GB；儲存差異正常）；nginx gateway image 於 Node0 取得；舊 image 於 Node0 tag `v1.0.0-pre-v130`（`5b9bfc51ba55`）。
- **收尾**：comfyui 停止（no comfy containers）；Node0 `gb10 use dsv41flash` 還原 TP2 online；文件更新 `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §16、`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`（gateway Host allowlist 註記）、`AGENTS.md`、本 handoff。

### Validation evidence — `comfyui-jdaln` v1.3.0 升級（2026-12-30）

- **Test environment**：Windows 11 維護機；DUT：DGX Spark GB10 ×2（node0 spark-25d5 / node1 spark-8095），Node1 `comfyui-jdaln` v1.3.0、Node0 期間 35b single → 最後還原 `dsv41flash` TP2。
- **Commands／結果**：
  1. Node1 `git rev-parse HEAD` = `953acaf26c04531ae000feeec2c2425412aa2d0d`、submodule `f52c5c5251f1477c469341a4c1ff8bd99bd13b8b`；`docker compose config --quiet` OK。
  2. 新 image：node1 `6b130deebf44` 17.5GB／node0 `799cb996a2e7` 10.4GB；gateway nginx digest `sha256:7fc0fb4af7bf006aeb31aea88069976060f8f0a0a86b667126742cc17f4e31ae`（node0 id `7f2d42982b61`）。
  3. `gb10-single wait node1 comfyui-jdaln` READY 11:55:30（26s）；`/system_stats` `comfyui_version 0.46.2`、`pytorch_version 2.10.0+cu130`、`installed_templates_version 0.11.114`；`/object_info` 2668。
  4. Gateway curl：Windows→`192.168.23.216:8188` 200、`Host: evil.example` 421、node1 local Host `192.168.23.216` 200；inspect `user 65532:65532`／`ReadonlyRootfs true`／`CapDrop [ALL]`／networks 只 `comfyui-dgx-spark-docker-opinionated_comfy_internal`。
  5. z-image smoke render：prompt_id `5b77dd86-48da-4a2c-9f11-b12e54697c11`、status success、`/home/eye/Downloads/output/z-image-v130-smoke_00001_.png` 716,624 B、owner_uid 65532、1024×576。
  6. Mirror：rsync rc=0（exclude cache/comfyui）；files 131,003 兩端相同、compose/.env hash 兩端相同；Node0 nginx gateway image inspect 成功。
- **Pass／Fail／Skip**：升級／啟動／gateway／smoke render／mirror **PASS**；新工作流與 127 profiles 驗證 **SKIP**（用戶指定另行處理）；`comfy-setup` 1 個 blacklisted node error＋1 patch warning 已記錄。
- **Artifacts／logs**：`~/Downloads/gb10-workspace/output/comfyui-v130-{build,setup}-20261230.log`、`comfyui-mirror-v130-20261230{,-r2}.log`、`~/*-v100.bak`、`~/Downloads/output/z-image-v130-smoke_00001_.png`。
- **Unverified**：未跑新模型/新工作流（LTX-2.5、FLUX 3 Klein、語音等）與 16-profile 全掃；`~/Downloads/output` 權限改為 65532 對主機使用者刪除操作的影響未測試。
## 2026-12-30（續）— `comfyui-jdaln` Z-Image Turbo NVFP4 自訂工作流與 encoder A/B

- 依使用者指示下載 NVFP4 版本並建工作流：Node1 `ComfyData/models/diffusion_models/z_image_turbo_nvfp4.safetensors`（4,509,509,600 B，sha256 `a553c889…`）、`text_encoders/qwen_3_4b_fp8_mixed.safetensors`（5,631,994,051 B，sha256 `72450b19…`）；VAE 沿用 `ae.safetensors`。
- 自訂工作流 `Z-Image-Turbo-NVFP4-DGX-Spark.json`（以官方 BF16 模板改 loader 為 nvfp4＋fp8_mixed），已安裝 Node1 `ComfyData/user/default/workflows/`（`/api/userdata?dir=workflows` 可見），repo 備份 `docs/comfyui-workflows/Z-Image-Turbo-NVFP4-DGX-Spark.json`（commit `c444809`）。
- 驗證與 A/B（1024×1024、8 steps、CFG 1、res_multistep/simple、同 prompt/seed；warmup 後 3 次 median，wall time）：
  - NVFP4 + fp8_mixed encoder：**5.55 s**（6.04/5.55/5.55）
  - NVFP4 + BF16 encoder：**5.20 s**（6.05/5.20/5.05）
  - BF16 diffusion + BF16 encoder：**7.06 s**（7.06/7.32/7.05）
  - 輸出同 prompt/seed 差異：fp8_mixed vs BF16 encoder mean abs diff 14.66／87.7% 像素 >2／PSNR 19.67 dB；NVFP4+BF16 vs BF16+BF16 mean abs diff 25.05／98.1%／PSNR 16.69 dB。
  - artifacts：`~/Downloads/gb10-workspace/output/bench-zimage-nvfp4-encoders-20261230.log`、`~/Downloads/output/cmp-nvfp4-{fp8,bf16}_00001_.png`、`cmp-bf16-diffusion_00001_.png`。
- **使用者決定**：維持 **NVFP4 diffusion + `qwen_3_4b_fp8_mixed`**（不考慮 `qwen_3_4b_fp4_mixed`）；`COMFY_IDLE_UNLOAD_MINUTES=60` 等全部服務部署完後再談。目前 Node1 comfyui 運行中、Node0 35b single 運行中；Node0 mirror 尚未再同步新增 NVFP4 檔（~10 GB）與工作流。文件：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §17、本 handoff。

### Validation evidence — Z-Image Turbo NVFP4 工作流與 A/B（2026-12-30）

- **Test environment**：DGX Spark GB10 node1 `comfyui-jdaln` v1.3.0（ComfyUI 0.46.2）、Node0 35b single（`:1234` 200）。
- **Commands／結果**：sha256 下載檔與 HF LFS oid 相符；API `/prompt` 全部 status success；benchmark script `~/Downloads/gb10-workspace/script/bench-zimage-nvfp4-encoders.py`；PIL/numpy 影像比較。
- **Pass／Fail／Skip**：下載／工作流／A/B **PASS**；`qwen_3_4b_fp4_mixed` **SKIP**（使用者決定不考慮）。
- **Unverified**：視覺品質主觀評分未做；Node0 mirror 未含新 NVFP4 檔；idle unload 尚未調。
## 2026-12-30（再續）— `comfyui-jdaln` Z-Image Turbo 2K Upscale（4x-UltraSharp）工作流

- 與使用者另一台 AMD ROCm 平台一致：使用 **4x-UltraSharp**，不採用 `RealESRGAN_x4plus`。
- 下載 Node1 `ComfyData/models/upscale_models/4x-UltraSharp.pth`（66,961,958 B，sha256 `a5812231…`，HF `lokCX/4x-Ultrasharp`）。
- 建立自訂工作流 `Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json`（官方 2K upscaler 模板改 4x-UltraSharp + Z-Image NVFP4 + qwen_3_4b_fp8_mixed；LoadImage 預設用已存在範例圖），已安裝 Node1 `ComfyData/user/default/workflows/`，repo 備份 `docs/comfyui-workflows/Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json`。
- API 驗證（輸入 `cmp-nvfp4-fp8_00001_.png` 1024×1024 複製為 input `z_image_upscale_test_1024.png`）：cold 31.59 s、warm 19.7 s；輸出 `~/Downloads/output/z-image-nvfp4-2k-upscale-4xultrasharp_00001_.png`（2048×2048，5,109,079 B）與 `…-warm_00001_.png`（2048×2048，5,118,173 B）。
- 文件：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §18、本 handoff；Node0 mirror 仍未同步新增 NVFP4/UltraSharp 檔與工作流。

### Validation evidence — Z-Image Turbo NVFP4 2K Upscale（2026-12-30）

- **Test environment**：Node1 `comfyui-jdaln` v1.3.0（ComfyUI 0.46.2）、Node0 35b single；4x-UltraSharp sha256 與 HF LFS oid 相符。
- **Commands／結果**：`/prompt` 兩次 status success；`/api/userdata?dir=workflows` 含 `Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json`；輸出尺寸 2048×2048。
- **Pass／Fail／Skip**：工作流與測試 **PASS**；RealESRGAN_x4plus **SKIP**（使用者決定不考慮）。
- **Unverified**：未做不同 denoise 的主觀品質比較；Node0 mirror 未更新。
### 2026-12-30 補記 — Z-Image Turbo upscale 解析度（2048×1152）

- 確認平台無關的 16 對齊規則：2048×1152 可行（2048=16×128、1152=16×72）；純 upscale 保持長寬比，1024×1024 會得 2048×2048。
- 官方模板內 `ImageScaleToTotalPixels(1MP)` 會先正規化：1024×576 → 2728×1536（實測）。已從自訂 `Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json` 移除該節點，改為直接 4x-UltraSharp 4× → ImageScaleBy 0.5：**1024×576 → 2048×1152**（14.62 s，`~/Downloads/output/z-image-upscale-16x9-direct_00001_.png`）、1024×1024 → 2048×2048。Node1 使用者工作流與 repo 檔已同步更新；詳見部署文件 §18。
## 2026-12-30（再續）— Z-Image Turbo NVFP4 三比例 preset 與 headless CLI

- 依使用者決定以三組比例提供生圖（全部 16 對齊、upscale 淨 2× 對稱）：1:1 **1024×1024**→2048×2048；16:9 **1024×576**→2048×1152；9:16 **576×1024**→1152×2048。
- 建立三個 UI 工作流（repo + Node1 `ComfyData/user/default/workflows/`）：`Z-Image-Turbo-NVFP4-1024x1024-1x1.json`、`Z-Image-Turbo-NVFP4-1024x576-16x9.json`、`Z-Image-Turbo-NVFP4-576x1024-9x16.json`（NVFP4 diffusion + qwen_3_4b_fp8_mixed、8 steps/cfg1/res_multistep simple）。
- 新增 headless CLI `scripts/comfyui-zimage.py`（stdlib only；`--size 1:1|16:9|9:16`、`--prompt`、`--seed`、`--steps`（預設 8）、`--url`/`COMFYUI_URL` 預設 `http://192.168.23.216:8188`、`-o`）；Windows 端實測三比例皆 success（wall 5.39/2.68/3.15 s、輸出尺寸正確）。文件：remote guide §13、部署文件 §18、本 handoff。
- 注意：經 gateway 呼叫 Host 必須在 `COMFY_GATEWAY_HOSTS` allowlist（預設含 `192.168.23.216`；其他 Host 421）。

### Validation evidence — Z-Image NVFP4 三比例 headless（2026-12-30）

- **Test environment**：Windows 11 維護機執行 `scripts/comfyui-zimage.py` → Node1 `comfyui-jdaln` v1.3.0 gateway `http://192.168.23.216:8188`（Node0 35b single 同時運行）。
- **Commands／結果**：`python scripts/comfyui-zimage.py --size {1:1,16:9,9:16} --prompt ... --seed 42 -o <tmp>` → 3/3 OK；PNG header 驗證 dims：1024×1024／1024×576／576×1024；bytes 1,225,740／698,710／696,944；`/api/userdata?dir=workflows` 可見三個 preset JSON。
- **Pass／Fail／Skip**：三比例 API 生成／腳本／尺寸驗證 **PASS**；upscale 三比例中 16:9 已於 §18 驗證（2048×1152），9:16 upscale 尚未實測。
- **Unverified**：9:16 2× upscale 未實測；Node0 mirror 未同步新檔。
## 2026-12-30（再續）— `comfyui-jdaln` Qwen-Image 2.1 Turbo 部署與 NVFP4 A/B

- jdaln v1.3.0 查核：Comfy-Org/Qwen-Image-2.1 只有 INT8 ConvRot（7.26GB）與 BF16（14.23GB），無 NVFP4/FP8 mixed；text encoder 是 Qwen3-VL 8B **W4A8**（6.31GB，symlink 名 `qwen3vl_8b_int8_convrot.safetensors`，不是 FP8 mixed）。依「跟 jdaln 配方」採用 INT8 ConvRot 而非 BF16。
- 下載 Node1 `diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors`（7,256,787,829 B，sha256 `8144a018…`）；`.env` 加入 `qwen-image-2.1-turbo-edit` profile；補 edit 範例輸入 `ballet_dancer_photography_minimalist_architecture.png`。
- 三比例 preset 工作流（COMfyUI user workflows + repo `docs/comfyui-workflows/`）：`Qwen-Image-2.1-Turbo-1024x1024-1x1.json`、`-1024x576-16x9.json`、`-576x1024-9x16.json`；headless CLI `scripts/comfyui-qwen21.py`。Windows headless 實測三比例成功（12.61／3.70／3.66 s，bytes 1,705,925／900,087／1,050,570）。
- 社群 NVFP4 下載（實驗）：`qwen_image_2.1_turbo_nvfp4_BdB_SR.safetensors` 5,692,827,192 B sha256 `3e9d61b6…`；`qwen3vl_8b_turbo_nvfp4.safetensors` 9,334,536,360 B sha256 `60216082…`（9.33GB，比 W4A8 大 3GB）。
- A/B/C（1024×1024、8-sigma euler cfg1、同 prompt/seed、同 VAE；warmup 後 3 次 median，兩輪 A→B→C 與 C→B→A）：
  - A jdaln INT8+W4A8：weights 13.57GB，8.12/8.15 s median（兩輪），cmp bytes 1,903,447
  - B NVFP4 BdB_SR+W4A8：weights 12.00GB，8.63/8.61 s，cmp bytes 1,909,228
  - C NVFP4 BdB_SR+NVFP4 encoder：weights 15.02GB，7.55/7.40 s，cmp bytes 1,915,856
  - 影像差異（同 prompt/seed）：A vs B PSNR 24.29 dB（mad 7.37）；B vs C PSNR 23.32 dB（mad 10.5）；A vs C PSNR 20.64 dB（mad 14.11）。作者表：官方 INT8 LPIPS 0.057 vs 社群 BdB_SR 0.136（vs BF16）。
  - 結論：預設維持 A（jdaln INT8+W4A8，官方、品質最接近 BF16）；C 最快但多吃 1.45GB；B 最省 1.57GB 但最慢且品質較差。社群檔不加入 `.env`。
  - artifacts：`~/Downloads/gb10-workspace/output/bench-qwen21-turbo-ab-20261230.log`、`…-rev-20261230.log`、`~/Downloads/output/qw21-ab-*.png`。
- 文件：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §19、remote guide §14、本 handoff；Node0 mirror 尚未同步。

### Validation evidence — Qwen-Image 2.1 Turbo 部署與 A/B（2026-12-30）

- **Test environment**：Node1 `comfyui-jdaln` v1.3.0（ComfyUI 0.46.2）；Node0 35b single `:1234` 200。
- **Commands／結果**：下載 sha256 全對 HF LFS oid；`scripts/comfyui-qwen21.py` 三比例從 Windows 成功；`/api/userdata?dir=workflows` 可見三個 Qwen preset；A/B/C 共 36 次 API 生成全部 success；PIL/numpy 影像比較完成。
- **Pass／Fail／Skip**：部署／三比例／A/B/C **PASS**；BF16 diffusion 下載 **SKIP**（依使用者偏好不採用）；社群 NVFP4 encoder 下載為額外比較用（已完成）。
- **Unverified**：新 Qwen Turbo 預設之外的 edit 工作流未在本機實測；Node0 mirror 未更新。
### 2026-12-30 決定 — Qwen-Image 2.1 Turbo 維持 A 方案

- 使用者確認：Qwen-Image 2.1 Turbo 正式維持 **A 方案**（jdaln INT8 ConvRot diffusion 7.26 GB + Qwen3-VL 8B W4A8 text encoder 6.31 GB）；社群 NVFP4 diffusion BdB_SR 與 NVFP4 encoder 僅留作實驗、不納入 `.env` / profiles。部署文件 §19 已註記。
### 2026-12-30 標記 — 待統一清理（保留）

- 使用者指示：社群 NVFP4 兩檔先保留標記，等所有需要的服務部署完成後再與其他不需要的檔案一起清除：
  - `ComfyData/models/diffusion_models/qwen_image_2.1_turbo_nvfp4_BdB_SR.safetensors`（5.69 GB）
  - `ComfyData/models/text_encoders/qwen3vl_8b_turbo_nvfp4.safetensors`（9.33 GB）
- 尚未刪除；清理階段先列清單確認。其他待辦：Node0 mirror 尚未同步新模型/工作流、`COMFY_IDLE_UNLOAD_MINUTES` 待全部服務部署後調整。
### 2026-12-30 補記 — Qwen-Image 2.1 Turbo native 2K（比例驅動，不硬編像素）

- 使用者原則：不寫死固定像素×像素；沿用官方模板 ResolutionSelector（aspect_ratio + megapixels + multiple 32），以比例與官方最佳化為準。
- 重新產生 base Qwen preset 工作流（仍為 1MP 輸出尺寸 1024×1024／1024×576／576×1024，改用 ResolutionSelector：1:1=1.0MP、16:9/9:16=0.5625MP、multiple 32）；新增 native 2K presets：`Qwen-Image-2.1-Turbo-2K-1x1.json`（2048×2048）、`-2K-16x9.json`（2720×1536）、`-2K-9x16.json`（1536×2720），megapixels 4.0、multiple 32；已安裝 Node1 與 repo `docs/comfyui-workflows/`。
- `scripts/comfyui-qwen21.py` 新增 `--resolution {1mp,2k}`（尺寸由同樣 ResolutionSelector 公式計算）；Windows headless 實測 2K 三比例皆成功：2048×2048 40.18 s／2720×1536 38.45 s／1536×2720 37.80 s，bytes 6,439,403／6,068,090／7,306,624。
- Qwen native 2K 不需 4x-UltraSharp upscale；官方表 2752×1536 vs 本公式 2720×1536 差異為公式取整（不強求固定值）。文件：部署文件 §19、remote guide §14、本 handoff。
### 2026-12-30 修正 — Qwen native 2K 改 ResolutionSelector multiple 64，重現官方 2752×1536／1536×2752

- 使用者指出官方 2752×1536 本身可被 32 整除，應直接用官方組合。查明：16:9 + 4MP + multiple 32 因取整成 85×32=2720；改 **multiple 64**（仍為 32 倍數）→ round(2730.67/64)=43×64=**2752**，寬高得 2752×1536；9:16 → 1536×2752；1:1 → 2048×2048。base 1MP 輸出亦不變（1024×1024／1024×576／576×1024）。
- 已更新 6 個 Qwen UI 工作流（ResolutionSelector multiple=64）、`scripts/comfyui-qwen21.py`（MULTIPLE=64）並重裝 Node1；Windows headless 重測 16:9 2752×1536 38.54 s（6,112,842 B）、9:16 1536×2752 38.12 s（6,944,069 B），1:1 先前 2048×2048 40.18 s 不變。文件：部署文件 §19、remote guide §14、本 handoff。
### 2026-12-30 決定 — 模型角色分工

- 使用者確認：Z-Image Turbo 只負責**快速草稿出圖**；Qwen-Image 2.1 Turbo（A 方案 INT8 ConvRot+W4A8）負責正式出圖（含 native 2K）與圖像編輯／修改（官方 edit/background-removal 模板已齊，模型不需另下載）。headless edit CLI 待有需要再加。已記於部署文件 §20、本 handoff。
## 2026-12-30（再續）— Qwen-Image 2.1 去背比較與 Turbo 去背服務

- 比較測試（輸入 angry_broccoli.png 896×1152、prompt "Remove the background, and output a PNG image"、resolution 0、seed 4242/5555）：
  - Base 原生模板 `image_qwen_image_2_1_background_removal`（`qwen_image_2.1_int8_convrot`，25 steps cfg1 euler）：RGBA 896×1152、透明 57.65%／不透明 41.75%／半透明 0.60%、1,278,343 B、暖機 **25.51 s**。
  - Turbo 等價流程（`qwen_image_2.1_turbo_int8_convrot`，8-sigma cfg1 euler）：RGBA 896×1152、透明 57.78%／不透明 41.04%／半透明 1.18%、1,372,222 B、暖機 **8.63 s**；alpha mask IoU **0.9953**（base_only 0.16%、turbo_only 0.04%）、alpha mad 1.06、前景 RGB mad 2.50。
- 結論：Turbo 去背與原生 Base 幾近等價且快 ~3×，**直接採 Turbo 去背**，不新增非 Turbo 專用工作流（官方 base 去背模板仍在模板庫）。
- 新增/更新：UI 工作流 `Qwen-Image-2.1-Turbo-RemoveBackground.json`（repo + Node1 user workflows）；`scripts/comfyui-qwen21.py` 加 `--mode {t2i,edit,bgremove}`、`--image`（自動上傳）、`--reference-resolution`；Windows headless 實測 bgremove 896×1152 RGBA、12.54 s（首次含載入）、1,280,759 B。文件：部署文件 §21、remote guide §14、本 handoff。
- 註：此時 FLUX 3 Klein 三個模型檔仍在背景下載中。

### Validation evidence — Qwen-Image 2.1 去背 A/B（2026-12-30）

- **Test environment**：Node1 `comfyui-jdaln` v1.3.0（ComfyUI 0.46.2）；Node0 35b single `:1234` 200。
- **Commands／結果**：API 兩組成功輸出 RGBA 896×1152；PIL/numpy alpha stats/IoU 如上；`python scripts/comfyui-qwen21.py --mode bgremove --image <local> --seed 42 -o <out>` → PNG color type 6 RGBA 896×1152；`/api/userdata?dir=workflows` 含 `Qwen-Image-2.1-Turbo-RemoveBackground.json`。
- **Pass／Fail／Skip**：Turbo 去背／Base 對照／CLI／工作流安裝 **PASS**；非 Turbo 專用新工作流 **SKIP**（效果相同，不需）。
### 2026-12-30 決定 — Qwen 去背以 Turbo 為預設，Base 不常駐

- 預設去背使用 Qwen-Image 2.1 Turbo（`--mode bgremove`／`Qwen-Image-2.1-Turbo-RemoveBackground.json`）；非 Turbo Base 模型檔保留在磁碟但不預設載入／不常駐，視特殊需求保留彈性，觀察一陣子後再評估去留。
### 2026-12-30 補充 — 所有生圖模型統一 preset 規範

- 使用者指示：所有生圖模型都必須提供 **1M 1:1／16:9／9:16**（1024×1024／1024×576／576×1024，快速簡單輸出檢查），再加個別設定：
  - Z-Image Turbo：upscale to 2K 三比例（2048×2048／2048×1152／1152×2048）— 目前單一 upscale 工作流已可涵蓋，待補明確 preset／headless 對應。
  - Qwen-Image 2.1 Turbo：native 2K 三比例（2048×2048／2752×1536／1536×2752）— 已完成。
  - FLUX 3 Image Klein：1M 三比例＋native 2K（2048×2048／2048×1152／1152×2048）＋native 4K（4096×4096／4096×2304／2304×4096）— 待下載完成後建立 preset/CLI。
  - Ideogram 4.0（規劃）：1M 三比例先提供；FHD 1920×1088（裁 8 rows → 1920×1080）作簡報擴充。
- 已記於部署文件 §22、本 handoff。

### 2026-12-30（再續）— FLUX 3 驗證完成、Z-Image 2K 三 preset、Ideogram 4.0 NVFP4 部署與驗證

- **FLUX 3 Image Klein distilled int8**：下載 sha256 全部符合（unet 847d8933… 5,827,874,779 B；textenc 32de113c… 4,858,559,240 B；upsampler e5d85a74… 6,724,090,780 B；VAE 沿用 flux2-vae）。`scripts/comfyui-flux3.py` 完成；實測 1M 16:9 17.23 s（1024×576）、2K 16:9 32.31 s（2048×1152）、4K 16:9 133.38 s（4096×2304）、edit 24.99 s（1376×752）、multi-ref 53.98 s（1376×752）。11 個 UI 工作流（9 T2I preset＋Edit＋MultiRef）安裝 Node1，無 Base profiles。
- **Z-Image Turbo 2K upscale**：補 3 個明確 preset 工作流（2048×2048／2048×1152／1152×2048）；`comfyui-zimage.py` 加 `--mode upscale --image`；實測 1024×576→2048×1152 15.09 s。
- **Ideogram 4.0 NVFP4**：下載 pair 兩檔各 5,490,550,037 B，sha256 `e7923b4b…`／`639e37bd…` 均符合；`.env` 備份 `.env.bak-20261230-ideogram` 並加入 `ideogram-4-nvfp4` profile。**共用 encoder 驗證成功**：`qwen3vl_8b_w4a8.safetensors` 可用 `CLIPLoader type=ideogram4`；建相對 symlink `qwen3vl_8b_fp8_scaled.safetensors -> qwen3vl_8b_w4a8.safetensors` 相容 jdaln 預設名稱（省 10.59 GB）。`scripts/comfyui-ideogram4.py` 與 9 個 UI preset（1M／FHD／2K × 1:1／16:9／9:16）安裝；全部 9 preset 實測成功（1M 16:9 28.6–30.7 s、1:1 52.1 s、9:16 27.0 s；FHD 16:9 105.5 s、1:1 62.5 s、9:16 105.7 s；2K 16:9 124.2 s、1:1 2048×2048 success、9:16 123.7 s）。JSON caption 修正：bbox 為 `[y_min,x_min,y_max,x_max]` 0–1000、text element 用 `type=text`＋`text` 欄位、非照片 style 用 `art_style`；範本 `docs/comfyui-workflows/ideogram4-caption-zh-en-slide.json`，實測繁中「年度技術回顧」＋英文標題正確。
- **後續模型 preset 規劃定案**：順序 Ideogram→Krea 2 Turbo Style LoRAs→NoobAI-XL 1.1 Epsilon→MOSS-Image。Krea 2：1M/FHD/native2K × 3 = 9（NVFP4 7.67 GB 優先；encoder 可能共用 FLUX3 Qwen3-VL-4B）；NoobAI：1M×3＋SDXL 原生 6 buckets（832×1216／1216×832／896×1152／1152×896／1344×768／768×1344）＋FHD 放大×3（1M 生成＋4x-UltraSharp 至 1080×1080／1920×1080／1080×1920），不設 native 2K；MOSS：1M/FHD/native2K × 3 = 9（官方 int8 5.41 GB＋encoder 7.34 GB＋small VAE 0.25 GB，Apache-2.0，無官方 NVFP4）。Krea2/NoobAI/MOSS 均尚未下載或部署。
- **使用者指示**：目前**不急著 commit/push、不同步 Node0 mirror**，全部完成後再一起處理；社群 Qwen NVFP4 檔案清理留待下週。
- 相關文件已更新（未 commit）：`docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §22 表格＋§23–§25、`docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md` §15–§16。


### 2026-12-30（再續）— Krea 2 完成、NoobAI-XL 1.1 Epsilon 完成

- **Krea 2 Turbo NVFP4 + Style LoRAs**：下載 `krea2_turbo_nvfp4.safetensors` 7,673,668,448 B（sha `61527003…` 符合）、`qwen_image_vae.safetensors` 253,806,246 B（sha 符合）、9 個 style LoRA 各 469,291,992 B（sha 全 MATCH），共 12.15 GB。encoder 共用 FLUX3 `qwen3vl_4b_int8_convrot.safetensors`，建相對 symlink `qwen3vl_4b_fp8_scaled.safetensors -> qwen3vl_4b_int8_convrot.safetensors`（省 5.24 GB）；`.env.bak-20261230-krea2`＋加入 `krea-2-turbo-nvfp4` profile（未啟用 styleloras profile 避免拉 fp8 13.14 GB）。`scripts/comfyui-krea2.py` 與 9 UI preset 完成；實測 1M retroanime（raw）19.81 s、1M softwatercolor（refine ON）21.43 s、FHD 16:9 36.57 s（1920×1088）、2K 16:9 35.55 s（2048×1152）；user workflows 45（當時）／57（含 NoobAI）。
- **NoobAI-XL 1.1 Epsilon**：下載 `checkpoints/NoobAI-XL-v1.1.safetensors` 7,105,349,958 B sha `6681e8e4…` 符合（HF Laxhar/noobai-XL-1.1；非 jdaln profile，自訂；非商用授權）。`scripts/comfyui-noobai.py` 完成（1M×3、SDXL native 7 ratios、FHD×3 via SDXL base + 4x-UltraSharp + ImageScale center crop、官方品質詞/負面詞、LoRA stack `--lora name[:strength]`）；12 個 UI 工作流安裝 Node1（現 57 個 user workflows）。實測：1m 1:1 15.52 s（1024×1024）、1m 16:9 6.91 s、1m 9:16 6.88 s、sdxl 2:3 11.57 s（832×1216）、sdxl 16:9 11.56 s（1344×768）、fhd 1:1 20.47 s（1080×1080）、fhd 16:9 v2 base 1344×768 → 1920×1080 19.82 s、fhd 9:16 v2 base 768×1344 → 1080×1920 19.91 s。實際社群 SDXL LoRA 尚未下載測試。
- **文件更新（未 commit）**：部署文件 §26 Krea 結果補齊＋§27 NoobAI；remote guide §17 Krea＋§18 NoobAI；§22 表格 Krea/NoobAI 改為已完成。
- **下一步**：MOSS-Image（最後順位；官方 int8 SFT 5.41 GB＋qwen3.5_9b_w4a8_gptq 7.34 GB＋flux2-vae_small 0.25 GB，9 presets 1M/FHD/2K；尚待下載/部署/驗證）。其餘 commit/push/mirror 與下週清理仍延後。


### 2026-12-30（完成）— MOSS-Image SFT int8 部署與全部模型部署完成

- **MOSS-Image**：下載 `moss_image_sft_int8_convrot.safetensors` 5,413,698,958 B sha `b4d1475b…`、`qwen3.5_9b_w4a8_gptq.safetensors` 7,343,591,088 B sha `4cc6a154…`、`flux2-vae_small.safetensors` 249,521,340 B sha `d8d52ba0…`，全部符合 HF（jdaln 無 profile，自訂；Apache-2.0；未改 .env）。`scripts/comfyui-moss.py` 完成（影射 core template：25 steps CFG 2.5 er_sde/simple、prompt enhancer ON 預設與 8398 字 system prompt 逐字一致、`--no-enhancer`、`--slg` 可開 SkipLayerGuidanceDiTSimple single 22 0–0.5、官方 negative）；9 個 UI 工作流安裝 Node1（user workflows 共 66）與 repo。實測：1m 16:9 raw 17.28 s、enhancer ON 19.74 s（兩者皆正確渲染繁體中文「年度技術回顧」＋英文副標）；1m 1:1 24.68 s；1m 9:16 13.09 s；fhd 16:9 66.18 s（1920×1088）；fhd 1:1 28.06 s；fhd 9:16 67.10 s；2k 16:9 79.40 s；2k 1:1 173.31 s（2048×2048）；2k 9:16 80.52 s。
- 文件更新（未 commit）：部署文件 §22 表格 MOSS 改已完成＋§28、remote guide §19、本 handoff。
- **全部規劃模型部署完成**：Z-Image Turbo、Qwen-Image 2.1 Turbo、FLUX 3 Klein、Ideogram 4.0、Krea 2 Turbo + Style LoRAs、NoobAI-XL 1.1 Epsilon、MOSS-Image；每模型 1M/FHD 及對應 2K/4K presets 均已實測／建立。
- **仍待使用者指示**：commit／push（origin＋github）、Node0 mirror 同步、下週清理社群 Qwen NVFP4 檔案、AGENTS.md／README 等最終文件整理；實際 NoobAI 社群 LoRA 尚未測試。


### 2026-12-30（完成）— MiniMax H3 Image 部署、w4a8 vs NVFP4 A/B、第一次整理

- **MiniMax H3 Image**：下載 `minimax_h3_image_pruned_w4a8.safetensors` 12,549,794,530 B sha `517cc19b…`、`minimax_h3_image_pruned_nvfp4.safetensors` 12,537,595,250 B sha `62006e39…`、`minimax_h3_image_vae_fp16.safetensors` 1,168,505,312 B sha `d80e9c2e…`，全符合 HF；共用 Qwen3-VL-32B NVFP4 AWQ（15.69 GB）與 Qwen3.5 9B w4a8 GPTQ（7.34 GB），建 symlink `minimax_h3_image_pruned_int8_convrot → w4a8`、`qwen3vl_32b_minimax_h3_int8_convrot → nvfp4_awq`；`.env.bak-20261230-h3img` 加 `minimax-h3-image-t2i`、`minimax-h3-image-edit`（active profiles 24）。`scripts/comfyui-h3image.py` 完成 15 presets（1M/FHD/2K/4K/16MP × 3）＋ 15 UI 工作流＋jdaln edit 模板（edit 未 API smoke），Node1 user workflows 82。w4a8 實測：1M 3.7–4.8 s（首載 19.9 s）、FHD 5.3–7.9 s、2K 8.4–15.2 s、4K 32–63 s、16MP 62 s；refine prompt ON FHD 60.3 s（PE thinking 佔 ~52 s）。w4a8 vs NVFP4（seed42 raw）NVFP4 全面快 ~20–23%（FHD 16:9 7.92→6.28 s、2K 16:9 8.37→6.73 s、4K 16:9 32.21→25.00 s、16MP 16:9 62.64→47.96 s），兩者繁中文字都正確；預設仍 w4a8，CLI `--unet ..._nvfp4` 可切。
- **第一次整理**：文件更新部署文件 §22/§29、remote guide §20、README doc index、AGENTS 新 bullet、本 handoff；所有 24 profiles / 82 workflows 已記錄；接下來依使用者順序進入影片模型部署（LTX-2.5 NVFP4 → MiniMax H3 影片 → Wan 2.2 → Wan Animate 2）。commit/push/mirror 於本次整理執行。


### 2026-12-30（再續）— MiniMax H3 Image 改採 NVFP4 為主；影片 profiles 決策
- MiniMax H3 Image：採用 NVFP4 為主（w4a8 保留 fallback）；`scripts/comfyui-h3image.py` DEFAULT_UNET 與 15 T2I＋Edit UI 工作流改指 `minimax_h3_image_pruned_nvfp4.safetensors`（已同步 Node1 user workflows）。w4a8 vs NVFP4 A/B：NVFP4 快約 20–23%、輸出皆正常。
- `.env` 備份 `.env.bak-20261230-video-profiles`；active profiles 29：新增 `minimax-h3-t2v`、`minimax-h3-i2v`、`minimax-h3-i2v-turbo`、`wan-animate-2-distilled`、`wananimate-preprocess`；`minimax-h3-easy`／`minimax-h3-ref2v`／`ltx-2.5-latent-upscale` 原已 active 且資產齊全；補下載 `input/transparent_rgb_gaming_mouse.png`（1.38 MB）。
- 使用者決定：MiniMax H3 使用核心 4 條＋easy＋LTX latent upscale 2×（保留音軌）；Wan Animate 2 部署 `wan-animate-2-distilled`＋`wananimate-preprocess`（資產尚未下載）；LTX-2.5 NVFP4 仍是影片第一順位，Wan 2.2 風格 LoRA 待後續。


### 2026-12-31 — 影片模型部署與 smoke 驗證完成
- 下載：LTX-2.5 NVFP4、Wan Animate 2、Wan 2.2 全部完成（ALL_VIDEO_DONE 01:48:16）；補齊 input `transparent_rgb_gaming_mouse.png`、`example.png`、`neon_cyborg_portrait.png`、`robot_hand_energy.png`、`robot_hand.png`、`vintage_yellow_taxi.png`、`ref_doll_realistic.png`、`drive_doll_street_dance.mp4`、`video_wan2_2_14B_i2v_input_image.jpg`。`.env.bak-20261231-video-active` 加入 `ltx-2.5-distilled-nvfp4`、`wan2.2-t2v-bundled`、`wan2.2-i2v-bundled`（active profiles 32）。
- LTX-2.5 NVFP4 另建 `LTX-2.5-I2V-NVFP4.json`、`LTX-2.5-FLF2V-NVFP4.json`（core template 複製，UNetLoader 與外層 promoted widget 都改 NVFP4），與 jdaln `Text to Video (LTX-2.5 NVFP4)` 一併驗證：T2V 105 s、I2V 95 s、FLF2V 105 s PASS。
- run_lanes smoke（9/10 PASS）：Wan 2.2 T2V 558 s / I2V 567 s；MiniMax H3 T2V 280 s / I2V 276 s / Ref2V 305 s / I2V-turbo 135 s / Easy 245 s；Wan Animate 2 distilled 396 s；LTX-2.5 latent upscale 145 s；`wananimate-preprocess` node example FAIL（stock JSON 硬編舊 Windows 路徑且缺 Wan2.2 Animate 14B 模型；detection 模型已齊，不影響 Wan Animate 2 直吃影片的模板）。
- 文件更新部署 §30、remote guide §21–§22、AGENTS 影片 bullet；commit 待執行。


### 2026-12-31 — 清理舊 ComfyUI image 與社群 Qwen NVFP4 檔案
- Node1 刪除舊 image `comfyui-dgx-spark-docker-opinionated-comfy:v1.0.0-pre-v130`（sha 49dfc620ade2，17.2 GB；Untagged+Deleted）與社群 Qwen NVFP4 兩檔：`qwen_image_2.1_turbo_nvfp4_BdB_SR.safetensors`（5.69 GB）、`qwen3vl_8b_turbo_nvfp4.safetensors`（9.33 GB），共回收約 32.2 GB。Node1 只剩 `:latest`（6b130deebf44，17.5 GB）；磁碟 1.7T 可用。
- Node0 同步刪除舊 tag `:v1.0.0-pre-v130`（5b9bfc51ba55，10.3 GB）；Node0 沒有上述社群 Qwen NVFP4 檔案。


### 2026-12-31 — 決定 ACE Music V1 Flash 延後
- 使用者決定：ACE Music V1 Flash 等 jdaln 升級 ComfyUI ≥0.50 後再部署（Flash 節點 0.49.0+；Flash+YuE2/cover 模板 0.50.0+）。目前 jdaln v1.3.0（0.46.2）無 Flash profile／模板。已記錄於部署文件 §31；現有替代 `ace-step-1.5-core`／`yue2` 等尚未下載。


### 2026-12-31 — 影片自訂 preset 工作流（Wan 2.2／MiniMax H3／Wan Animate 2，24 個）
- 依使用者要求，比照生圖模型把影片工作流做成固定命名 preset：由 jdaln/core 原始模板複製，只改解析度／比例與 SaveVideo prefix，建立 24 個 JSON（480p 級 ~0.4 MP × 1:1／16:9／9:16）：Wan 2.2 T2V/I2V（832×480、480×832、640×640）、MiniMax H3 T2V/I2V/I2V-Turbo/Ref2V/Easy（864×480、480×864、640×640）、Wan Animate 2（832×480、480×832、640×640）；已安裝 Node1 `ComfyData/user/default/workflows/`（85 → 109 JSON）與 repo `docs/comfyui-workflows/`，會直接出現在左側 Workflows 面板；jdaln 原生 Ours/core 模板維持在 Templates。
- 全部 24 個以 wf_smoke.ui_to_api 乾跑展開為預期參數；實跑抽驗（一次一 lane）：7/7 PASS（Wan2.2 T2V/I2V 9:16 537/549 s、H3 T2V 9:16 271 s、H3 I2V-Turbo 9:16 135 s、H3 Ref2V 9:16 301 s、H3 Easy 9:16 271 s、Wan Animate 2 16:9 386 s）；另外 24 個 preset 與 jdaln `wf_smoke.ui_to_api` 轉換結果逐一比對 0 mismatch。新增 `scripts/comfyui-video.py` headless CLI（`--list/--preset/--prompt/--pose-prompt/--seed/--image/--video/--prefix/--width/--height/--dry-run`）；由本機 Windows/opencode 直接經 `http://192.168.23.216:8188` 實測 `MiniMax-H3-I2V-Turbo-480p-640x640-1x1`：上傳 PNG、seed/prefix 覆寫、132.95 s 下載 592,751 B mp4（`headless-cli-check_00001_.mp4`）成功。。
- 文件更新部署文件 §32、remote guide §23、AGENTS.md；commit 待 smoke 完成後執行。


### 2026-12-31（續）— Headless Wan Animate 2 人物替換測試（Uptown Funk 片段）
- Commit `2367ea2`：24 個影片 preset 工作流（Node1 user workflows 85→109、repo `docs/comfyui-workflows/`）、`scripts/comfyui-video.py` headless CLI（全部 24 preset 轉換與 jdaln `wf_smoke.ui_to_api` 0 mismatch；7/7 代表 preset 實跑 PASS；本機 Windows/opencode 經 gateway 實測 H3 I2V-Turbo headless 132.95 s 下載 592,751 B）、部署文件 §32、remote guide §23、README、AGENTS 更新；已 push origin＋github，Node0 pull 到 `2367ea2`。
- 使用者第一項實作任務：用 headless Wan Animate 2 對 `C:\Users\Sawaichi\Downloads\Uptown_Funk_848x480.mp4`（6483 frames、23.976 fps、4:30）替換男主角，參考圖為 `1735042017360.jpg`／`1796367180376.jpg`／`PXL_20260907_121509956.jpg` 中唯一的女生。取 `PXL_20260907_121509956.jpg` 高解析正面裁切為 16:9 人物參考（temp `ref_woman.jpg`），驅動影片取 22.0–25.38 s 共 81 frames（`uptown_22s_81f.mp4`，含原音訊），以 `scripts/comfyui-video.py --preset Wan-Animate-2-480p-832x480-16x9 --width 848 --height 480` 產生 `C:\Users\Sawaichi\Downloads\Uptown_Funk_wananimate2_22s_848x480.mp4`（848×480、23.976 fps、81 frames=3.378 s、含切片音訊、389.84 s、1,144,269 B；背景沿用參考照餐廳色調）。全片需 80 chunks≈8.7 h，待使用者確認是否背景跑全片。Node1 ComfyUI output 已清除本次產物（保留 `qwen3-tts_voices`）。


### 2026-12-31 — SCAIL-2 部署與 NVFP4 vs INT8 A/B（預設 NVFP4）
- 下載（全部尺寸吻合；約 31.4 GB）：`wan2.1_14B_SCAIL_2_nvfp4_mxpf8_mix.safetensors` 11,023,570,536 B、`wan2.1_14B_SCAIL_2_int8_convrot.safetensors` 16,654,506,256 B、DPO LoRA 1,226,936,552 B、lightx2v I2V 480p rank64 LoRA 738,005,744 B、`sam3.1_multiplex_fp16.safetensors` 1,745,546,848 B、sample `girl_eats_apple.mp4`／`asian_model_in_white_clothes.png`。`.env` 備份 `.env.bak-20261231-scail2`，加入 `scail-2-int8`（active profiles 33）。授權：Comfy-Org/SCAIL-2 MIT、code zai-org/SCAIL-2 Apache-2.0、SAM3.1 other。
- A/B（同範例、fixed seed、896×512、Base+Extend 121 frames/5.04 s、每次 `/free`）：INT8 wall 359.28 s（min ram_free 84.38 GB、min vram_free 4.87 GB）vs NVFP4 wall 317.81 s（−11.5%；min ram_free 85.18 GB、min vram_free 6.31 GB）；輸出檔 1,538,726 B vs 1,643,995 B；SSIM All 0.8363／PSNR avg 21.16 dB，視覺品質相近。**決策：預設 NVFP4，INT8 留備用。**
- 新增 UI preset `SCAIL-2-CharReplace-NVFP4.json`（預設）與 `SCAIL-2-CharReplace-Int8.json`，已安裝 Node1 user workflows（109→111）與 repo `docs/comfyui-workflows/`。`scripts/comfyui-video.py` 擴充 `scail2` family（26 影片 presets、`--sam3-video-object`／`--sam3-image-object`、`--width/--height` 32 倍數、修正 shared subgraph input 傳遞；`ui_to_api` 與 jdaln 對 SCAIL-2 及舊 24 presets 皆 0 mismatch）。
- Headless CLI 實測（NVFP4 preset）：由本機 Windows／opencode 直接經 `http://192.168.23.216:8188` 執行 `python scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 --width 896 --height 512 --image asian_model_in_white_clothes.png --video girl_eats_apple.mp4 --seed 1 --prompt "..." --sam3-video-object "girl, handkerchief" --sam3-image-object human -o scail_cli_check.mp4`：315.15 s 完成，下載 Final output `scail_cli_check_00001_.mp4`（1,665,705 B），First Segment 另存為 `scail_cli_check_first_00001_.mp4`；`--list`（26 個 preset）與 `--dry-run` 正常。
- 文件：部署 §33、remote guide §24／§0、AGENTS、README、本 handoff；commit 待執行。Node1 output 稍後清理。


### 2026-12-31 — SCAIL-2 NVFP4 重做 Uptown Funk 10 秒版本
- 依使用者「好」以 SCAIL-2 NVFP4 重做 `Uptown_Funk_848x480.mp4` 22.0–32.14 s（男主角換成參考照片女生、保留目標影片街景/背景）：以 `SCAIL-2-CharReplace-NVFP4` headless CLI 分兩段 121-frame 驅動片（22.0–27.05 s、27.05–32.10 s，各 262.49 s / 262.39 s）生成，SAM3 文字 driving=`man in pink suit and white hat`、reference=`woman in red striped shirt`，864×480 輸出後縮放 848×480，合併原音訊成 `C:\Users\Sawaichi\Downloads\Uptown_Funk_scail2_nvfp4_10s_848x480.mp4`（848×480、23.976 fps、241 frames、10.09 s、3,703,314 B）。街景/店面/車輛保留，女主角替換男主角；背景舞者外觀被模型重繪略有差異；兩段拼接約 5.05 s 有接縫。Node1 暫存 output/input 已清理。


### 2026-12-31 — SCAIL-2 NVFP4 多角色版 Uptown Funk 10 秒（主角女成員＋其他成員用三張照片男生）
- 依使用者指示，保留主角為同一女成員，其他樂團成員以三張照片的 4 位男生替換。以 Lucida 去背裁切 4 男（manA 年長者、manC 年輕眼鏡、manB 白 T 吊牌、manD 紅格襯衫）＋女生成 5 身份複合參考圖 `scail_ref5.png` 與手建彩色參考遮罩 `scail_ref5_mask.png`（左至右藍/紅/綠/洋紅/青）；用 SCAIL-2 NVFP4 core 多角色（WanSCAILToVideo 原生多參考 + 自建 reference_image_mask）配 SAM3 `man`（threshold 0.35、max_objects 6、object_indices="0,1,2,3,5"）排除背景路人，分兩段 121-frame 驅動片（22.0–27.05、27.05–32.10 s）各約 274.9 s／259.4 s 生成，輸出 864×480 後縮放 848×480、合併原音訊成 `C:\Users\Sawaichi\Downloads\Uptown_Funk_scail2_multi_10s_848x480.mp4`（848×480、23.976 fps、241 frames、10.09 s、3,635,838 B）。主角女成員穩定；其他成員由 4 位男生依 SCAIL-2 顏色順序／鏡頭位置替換（切鏡時個別男生位置可能互換，且部分鏡頭僅出現部分成員）。Node1 暫存 output/input 稍後清理；保留 input `scail_ref5.png`／`scail_ref5_mask.png` 以備後續。


### 2026-12-31 — 移除 SCAIL-2 INT8 備用版節省空間
- 使用者指示移除不需要的 INT8 備用：刪除 repo 與 Node1 user workflows 的 `SCAIL-2-CharReplace-Int8.json`（user workflows 111 → 110；CLI presets 26 → 25），並刪除 Node1 `wan2.1_14B_SCAIL_2_int8_convrot.safetensors` 16,654,506,256 B（15.51 GiB），保留 NVFP4。
- `.env` active profile 改為自訂 `scail-2-nvfp4`（備份 `.env.bak-20261231-scail2-nvfp4`）；`asset-profiles.json` 新增 group `scail-2-nvfp4-model` 與 profile `scail-2-nvfp4`（備份 `asset-profiles.json.bak-20261231-scail2-nvfp4`；原 `scail-2-int8` profile 保留但 inactive，之後要 INT8 可重新下載）；active profiles 維持 33。文件部署 §33／remote guide §24／AGENTS／README 同步更新。
