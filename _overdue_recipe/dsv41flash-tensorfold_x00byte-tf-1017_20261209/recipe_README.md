# dsv41flash-tensorfold — 退役封存（2026-12-09）

**狀態：退役。** 由 `dsv41flash` / `dsv41flash-256k8`（Mia TensorFold Zig + EAQ v1 +
ABLIT）取代；舊的 Python TensorFold 0.6.0 image、x00byte 配方 checkout 與其
`engram-slim`／`engram-packed` 已從兩節點刪除。

## 這是什麼

DeepSeek-V4.1-Flash-1017 EXL3 2.9bpw 的**第一條 TensorFold 路線**：x00byte 的
雙引擎配方（`DeepSeek-V4.1-Flash-1017-Dual-Spark`）＋自建 Python TensorFold 0.6.0
image，`LAUNCH_STYLE="kit"`（`python3 scripts/cluster.py start`）。

| 項目 | 值 |
|---|---|
| 配方 repo | `x00byte/DeepSeek-V4.1-Flash-1017-Dual-Spark` @ `2df9e96`（2026-10-18） |
| 引擎 pin | TensorFold `c464617`（**v0.6.0**，Python）＋ jayleaton `2dcce030`（未用於本 image） |
| Image | `deepseek41-tensorfold:1017`（本地建置，nvcr.io/nvidia/pytorch:26.07-py3，24.5 GB） |
| 權重 | `LibertAIDAI/…-EXL3-2.9bpw`（43 shards） |
| Engram | `engram-src-1017`（190 G，綁在 x00byte 目錄內）＋ per-rank packed（95 G） |
| 設定 | 262144、8 parallel、drafts off（x00byte 定案 no-spec） |
| 實測 | C1 39.3／C2 61.7／C4 88.2／C8 120.7 tok/s（drafts off） |

## 為什麼退役

- 配方自 2026-10-18 無更新；引擎停在 **Python 0.6.0**。
- 同權重下 Mia 的 **Zig** 版本（`tensorfold-native`）decode 快得多、且原生支援
  `ABLIT=1`、1M 視窗與 EAQ v1。
- 新 lane 的 Engram 直接用共用 `models/deepseek-v4.1-flash-1017-engram`（190 G 保留），
  舊的 pack/slim 副本因此可刪。

## 還原步驟（需要時）

1. 重建 image：在 `x00byte` checkout 內 `./build/…`（需要 nvcr base 與 18 個擴充，
   約 30–60 分鐘；本 repo 未保存 image）。
2. 權重：重新下載 LibertAIDAI 2.9bpw（~210 GB）。
3. Engram：`models/deepseek-v4.1-flash-1017-engram` 仍在；舊配方需要
   `ENGRAM_DIR` 指向它（或重建 packed 版）。
4. 把本目錄 conf 複製回 `cluster-profiles.d/`，並在 `bin/gb10` 重新登記。
