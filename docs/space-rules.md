# space-rules.md — gb10-workspace（GB10 雙節點中央工作區）

> **讀者**：任何人或任何 AI agent，在動 `~/Downloads/` 或 `~` 根目錄之前**先讀本檔**。
> **範圍**：node0（`spark-25d5`, `192.168.23.215`）與 node1（`spark-8095`, `192.168.23.216`）。
> 兩節點的 `space-rules.md` 內容相同；節點差異只以 §7 的表格表示。
> **最後更新**：2026-12-01（建立）

## 1. 這是什麼

`gb10-workspace` 是這台機器的**一般事務性工作區**：系統整理、一次性任務、量測 artifact、
監測輸出、輔助 script 都在這裡。它不是服務區，也不是專案開發區。

本機另外兩個區域**不是**本工作區的範圍，且屬禁區（見 §5）：

| 區域 | 角色 |
|---|---|
| `/home/eye/docker-stacks/` | 部署合約（compose、權重、logs、patches、`.env`），服務由此啟動 |
| `/home/eye/workspace/ai-gb10-cluster-runtime-manager/` | canonical repo（node0 唯一 live checkout） |

## 2. 絕對路徑總表

一律使用絕對路徑（不要用 `~` 或相對路徑；agent 的 cwd 不一定是你以為的那個）。

| 用途 | 絕對路徑 |
|---|---|
| 工作區根 | `/home/eye/Downloads/gb10-workspace/` |
| 封存 | `/home/eye/Downloads/gb10-workspace/_archive/` |
| 維護工具（可執行） | `/home/eye/Downloads/gb10-workspace/bin/` |
| 長期資料 | `/home/eye/Downloads/gb10-workspace/data/` |
| 輸入素材 | `/home/eye/Downloads/gb10-workspace/input/` |
| 產出物 | `/home/eye/Downloads/gb10-workspace/output/` |
| 量測 log | `/home/eye/Downloads/gb10-workspace/output/bench/` |
| 專案入口（symlink） | `/home/eye/Downloads/gb10-workspace/projects/` |
| 一次性 script | `/home/eye/Downloads/gb10-workspace/script/` |
| 暫存 | `/home/eye/Downloads/gb10-workspace/tmp/` |
| 第三方工具 | `/home/eye/Downloads/gb10-workspace/tools/` |
| ComfyUI 成品落點（bind） | `/home/eye/Downloads/output/` |
| 服務入口（node0 專有） | `/home/eye/bin/` |

## 3. 三層語意：服務 / 工具 / 一次性

這是最容易搞混的地方，判準如下：

| 層 | 放哪 | 判準 | 本機實例 |
|---|---|---|---|
| **常駐服務入口** | `/home/eye/bin/`（**不在**工作區內） | 呼叫本機或本叢集的正式模型服務；屬部署合約，由 repo 的 symlink 提供 | `gb10`、`gb10-single` |
| **維護工具** | `/home/eye/Downloads/gb10-workspace/bin/` | 平常整理／檢查時會**重複使用**的可執行工具，與服務無關 | 例：清理前 dry-run、列出 `~` 根目錄散落物 |
| **一次性 script** | `/home/eye/Downloads/gb10-workspace/script/` | 為某次任務寫的，留作證據與可重跑參考，不保證長期相容 | `garble-soak.sh`、`mm-check.sh`、`render-arch.sh`、`rerun.sh` |
| **第三方現成工具** | `/home/eye/Downloads/gb10-workspace/tools/` | 外部下載的二進位／套件，不是我們寫的 | node1 的 `ffmpeg` |

規則：**服務走 `/home/eye/bin`、工具走 `workspace/bin`、一次性走 `workspace/script`。**
`/home/eye/bin` 永遠不搬進工作區，也不列入任何清理清單。

## 4. 子目錄職責

| 子目錄 | 放什麼 | 不要放什麼 |
|---|---|---|
| `_archive/` | 已失效、待刪除前的檔案；`broken/` 放壞掉但留證的東西 | 最終交付物 |
| `bin/` | §3 的「維護工具」 | 服務入口、大型資料 |
| `data/` | 原始資料傾印（json／xml／csv、API 回應） | 產出報告 |
| `input/` | 使用者提供的原始素材 | 中間產物 |
| `output/` | 產出物、量測 log；`bench/` 專放 `bench-*.txt`；`comfyui` 是成品目錄的 symlink | 暫存垃圾 |
| `projects/` | 專案的 symlink 入口（本機 repo 實體仍在原位） | repo 實體搬移 |
| `script/` | 一次性 script | 常駐工具 |
| `tmp/` | 無法分類的暫存；可隨時被清 | 任何唯一副本 |
| `tools/` | 第三方現成工具 | 我們自己寫的 script |

## 5. 禁區（不得移動、改名、刪除）

| 路徑 | 原因 |
|---|---|
| `/home/eye/docker-stacks/` | 部署合約：compose、權重、logs、patches、`.env`。搬動＝服務開不起來 |
| `/home/eye/workspace/ai-gb10-cluster-runtime-manager/` | canonical repo；`/home/eye/bin` 的 symlink 與文件都指向它 |
| `/home/eye/Downloads/output/` | ComfyUI 的 bind mount 目標（`COMFY_OUTPUT_DIR`），由 `.env` 決定 |
| `/home/eye/_archieve` | **compat symlink**，指向 `…/gb10-workspace/_archive`；文件中的 `~/_archieve/...` 還原路徑靠它成立 |
| `/home/eye/bin/gb10`、`/home/eye/bin/gb10-single`（node0） | 服務入口 |

## 6. 操作規則（給 agent）

1. **搬東西前先 grep 引用**：`grep -rn "<basename>" /home/eye/workspace /home/eye/docker-stacks`。
   有引用就改引用或改用絕對路徑，不要先搬再說。
2. **`_archive/` 是「先觀察、後刪除」**：移進去可以，`rm` 一律先問人。agent 不自行刪除。
3. **最終交付物不進 `_archive/`**：要給人拿走的放 `output/` 或 `/home/eye/Downloads/output/`。
4. **寫檔一律用絕對路徑**，不要 `~/`、不要相對路徑。
5. **不動服務資料**：`docker-stacks` 只封存 `.bak-*` 與 dated 備份；live 的 compose／資料／權重不動。
6. **不要 `tree` 大目錄**：`docker-stacks` 是 1.6 T 等級，用 `ls -lh`（depth 1）或 `du -sh`。
7. **規則可改**：新增／移除子目錄時，**同一輪**更新本檔，並同步到另一節點（內容必須相同）。

## 7. Node differences

| 項目 | node0（`spark-25d5`） | node1（`spark-8095`） |
|---|---|---|
| 服務入口 `/home/eye/bin` | 有：`gb10`、`gb10-single`（symlink → repo） | **無**（已移除；node1 不跑 CLI） |
| canonical repo | `/home/eye/workspace/ai-gb10-cluster-runtime-manager` | **無**（node1 不 host repo） |
| `docker-stacks/` | 有（1.6 T，含 logs、weights pool） | 有（同結構，不含 repo 相關產物） |
| `/home/eye/Downloads/output/` | 存在、通常為空（ComfyUI 不在 node0 跑） | ComfyUI 實際輸出（renders） |
| `tools/` 內容 | 目前空 | `ffmpeg.tar.xz` ＋ 解開的 `ffmpeg-master-latest-linuxarm64-gpl/` |
| 節點間存取 | — | 由 node0 發起：`ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`（CX7） |

## 8. 命名慣例

- 檔案：`<type>-<topic>-<yyyymmdd>[-<run>].<ext>`，例：`bench-deepseek-full-20261105.txt`。
- 量測 log 一律落 `output/bench/`，**不准再寫進 `/home/eye` 根目錄**。
- 日期一律西元 `yyyymmdd`；不要用「最新」「final」這種會歧義的名字。

## 9. 服務區特別規則（`docker-stacks`）

`docker-stacks` 是**服務區**，不是垃圾區：

- 動任何東西前先確認狀態：`docker ps -a`、`gb10 status`（node0）。
- 只封存：`*.bak-*`、dated 備份、已退役 stack。**live compose／`app_data`／`models`／`config` 不動。**
- root-owned 的資料夾不要為了小檔案去 `sudo`；記在 `_archive` 待處理即可。
- 大目錄不要 `tree`。

## 10. 變更流程

1. 改本檔 → 2. 兩節點同步（`scp`）→ 3. 驗證 `diff <(ssh node0 cat …) <(ssh node1 cat …)` 為空 →
4. 若改動牽涉 repo 文件（AGENTS／handoff），同一輪一起更新。

## 11. 由來與前案

本工作區源自 playbook **`ai-agent-field-notes/playbooks/0027-one-central-workspace-under-downloads.md`**
（單一中央工作區＋`space-rules.md`）。本機依實際情況做了三處偏離，之後可回饋上游：

1. **canonical repo 不搬進 `projects/`**：被 `/home/eye/bin` symlink 與 AGENTS 釘死在
   `/home/eye/workspace/...`，`projects/` 只放 symlink。
2. **文件已寫死舊路徑**：`~/_archieve/...` 是 AGENTS 記錄的 rollback 還原路徑 → 搬移後留
   compat symlink `/home/eye/_archieve`，文件零修改仍可解析。
3. **多節點**：playbook 假設單主機；本機是兩節點（node1 無 repo／無 CLI），以 §7 表格吸收差異。
4. **`bin/`、`tools/` 由 tentative 改為定案語意**：見 §3 的三層判準。
