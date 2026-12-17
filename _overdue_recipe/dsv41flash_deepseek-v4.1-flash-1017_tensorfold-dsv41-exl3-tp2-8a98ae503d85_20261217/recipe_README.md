# DeepSeek-V4.1-Flash-1017 — 退役封存（`dsv41flash` / `dsv41flash-256k8`，2026-12-17）

**狀態：退役。** 依使用者決定（2026-12-17），**DeepSeek-V4.1-Flash-1017** 版本的兩條
Mia TensorFold Zig lane（1M × 4 的 `dsv41flash` 與 256K × 8 的 `dsv41flash-256k8`）
一併退役，僅保留最新的 **DeepSeek-V4.1-Flash-1214** lane `dsv41flash`。
兩節點上的 image、DeepSeek-V4.1-Flash-1017 body checkpoint、Engram、kit clone、
NFS export、caches／logs 已於同日刪除；repo 端封存於本目錄。

> **版本標註**：本封存是 **DeepSeek-V4.1-Flash-1017（EAQ v1 2.9bpw）**，不是 1214。
> 1214（現役 lane 名稱 `dsv41flash`，原 `dsv41flash-1214`）使用不同的 recipe／checkpoint／
> Engram／image／kit clone。
> **注意**：現役 `dsv41flash` 現在指的是 1214；還原本 1017 封存時不可把 `dsv41flash.conf`
> 直接覆蓋回 `cluster-profiles.d/`（會蓋掉 1214），需改用不同 profile 名（例如
> `dsv41flash-1017`）並重新登記。

## Identity（DeepSeek-V4.1-Flash-1017）

| item | value |
|---|---|
| profiles | `dsv41flash`（CONTEXT 1048576 × PARALLEL 4，max_tokens 262144）＋ `dsv41flash-256k8`（CONTEXT 262144 × PARALLEL 8，max_tokens 65536） |
| model | `Mia-AiLab/DeepSeek-V4.1-Flash-1017-EXL3-EAQ-v1-2.9-bpw` @ `45ee5d0fd106c94a3d77f721e09cbb2f50e5a16b`（210.6 GB，39 shards）＋ drowzeys `keys-DeepSeek-V4.1-Flash-1017-Abliterated` @ `0bdc2036`（`exl3_wo_b_l10_35_mia29.safetensors`，`ABLIT=1`） |
| Engram | `deepseek-ai/DeepSeek-V4.1-Flash-1017` @ `1bae0e10` shards 47/48 (`models/deepseek-v4.1-flash-1017-engram`, 190G) |
| recipe / kit | `MiaAI-Lab/DeepSeek-V4.1-Flash-1017-2x-DGX-Sparks` @ `c7f2b851`（flat checkout；TensorFold `fbbc97132cd0` ＋ inputs `59402086381a`；53 engine + 2 inputs patches；Zig 0.17.0）；kit clone 當時為 `~/docker-stacks/mia-TensorFold-dsv41flash/`（已刪；該路徑現由 1214 kit 使用） |
| image | `tensorfold-dsv41:exl3-tp2-8a98ae503d85`（node0 本地建置，24.9 GB） |
| contract | 1M × 4 / 256K × 8 · vision · thinking on · `temperature 1.0`, `top_p 1.0`, `top_k 20`（recipe 值）· `aeon` / `:1234` · API key `tf-api-key` |
| kit override | 見本目錄 `kit-local.sh`（原 `scripts/local.sh`：ABLIT=1、TOP_K=20、container `dsv41-1017-exl3-tf`、NFS export 等） |
| 啟動 | `LAUNCH_STYLE=kit`（**沒有 compose**：rank1 需要 rank0 rendezvous 位址與相同 argv） |

## 為什麼退役

- 使用者決定（2026-12-17）：1214 lane（Mia v1214 v1.4.2 + DeepSeek-V4.1-Flash-1214 EXL3 v3
  2.9bpw + drowzeys ABLIT graft）已上線並完成 gate，只保留 1214 以簡化 inventory、節省
  GB10 統一記憶體與兩節點磁碟（1017 body＋Engram＋cache／prepared 合計約 0.6–0.8 TB／節點）。
- 同 harness 實測 1017 vs 1214（見 `docs/BENCHMARKS.md` §14.2／§14.8）：短 context 1214 慢
  5–8 %，長 context 1214 反而快 12–19 %；1214 為現行官方配方，不再維護 1017。

## 歷史量測（退役前記錄，`docs/BENCHMARKS.md` §13，2026-12-09）

- `dsv41flash`（1M × 4）C1–C4：**97.3 / 117.5 / 142.8 / 176.9** tok/s
- `dsv41flash-256k8`（256K × 8）C1–C8：**97.7 / 118.1 / 143.1 / 177.5 / 184.1 / 186.0 / 185.2 / 187.5** tok/s
- 200K prefill **2,414.9** tok/s（82.8 s）；200K prompt 重送 1.08 s（cached 198,656 tok）
- 2026-12-17 同 harness A/B（`bench-c.sh`、200 tok、temp 0/seed 0、thinking off，4 次中位）：
  1017 `dsv41flash` C1–C4 **70.5 / 121.2 / 145.2 / 157.9**；1214 v1.4.2 **66.6 / 111.5 / 136.8 / 149.6**
  （1214 短 context −5.3…−8.0 %）。長 context probe（實際 prompt 40K/160K）：1017 decode
  87.7／74.1 vs 1214 98.5／88.0 tok/s（1214 +12.3 %／+18.8 %）。

## Contents

- `dsv41flash.conf`、`dsv41flash-256k8.conf` — byte-identical archived profiles
  （SHA256 記在 `_overdue_recipe/README.md`）
- `kit-local.sh` — 1017 kit 的 `scripts/local.sh` 快照（ABLIT=1、TOP_K=20 等；無密鑰，
  `API_KEY_FILE` 只是路徑）
- 無 rendered compose（kit lane 刻意沒有 compose）

## 節點資產（已於 2026-12-17 刪除）

- node0／node1：image `tensorfold-dsv41:exl3-tp2-8a98ae503d85`
- `~/docker-stacks/models/deepseek-v4.1-flash-1017-Abliterated-drowzeys/`（hub 快照／
  tensorfold-dsv41 prepared/assets/engram/logs）
- `~/docker-stacks/models/deepseek-v4.1-flash-1017-engram/`
- `~/docker-stacks/mia-TensorFold-dsv41flash/`（kit clone；node0）
- node1 `~/.cache/dsv41-tensorfold/`（`rank-cache-45ee5d0f-ablit-0bdc2036` 等 1017 cache）；
  node0 `~/.cache/dsv41-tensorfold/`（logs）
- node0 `/etc/exports` 的 `…/deepseek-v4.1-flash-1017-Abliterated-drowzeys` export 列（已移除）
- `~/docker-stacks/logs/dsv41flash/`、`logs/dsv41flash-256k8/`

## Restore (if ever needed)

```sh
# 注意：現役 `dsv41flash` 現在是 DeepSeek-V4.1-Flash-1214；還原 1017 版時請改用不同
# profile 名稱（例如 dsv41flash-1017），不要直接覆蓋 cluster-profiles.d/dsv41flash.conf。
# 1. restore confs + re-register names in bin/gb10
cp _overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/dsv41flash.conf \
   cluster-profiles.d/dsv41flash-1017.conf   # 需同步改 PROFILE_ID 並重新登記
cp _overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/dsv41flash-256k8.conf \
   cluster-profiles.d/dsv41flash-256k8.conf
# 2. clone Mia recipe @ c7f2b851 -> ~/docker-stacks/mia-TensorFold-dsv41flash
#    cp kit-local.sh -> scripts/local.sh; rebuild image via prepare.sh (yields
#    tensorfold-dsv41:exl3-tp2-8a98ae503d85) and sync to node1
# 3. re-download the 1017 EAQ v1 2.9bpw checkpoint + Engram shards 47/48
#    (Mia-AiLab/DeepSeek-V4.1-Flash-1017-EXL3-EAQ-v1-2.9-bpw @ 45ee5d0f;
#     deepseek-ai/DeepSeek-V4.1-Flash-1017 @ 1bae0e10) on node0, mirror node1,
#    re-add NFS export for the 1017 HF cache, rerun prepare.sh (ABLIT=1)
~/bin/gb10 use dsv41flash
```
