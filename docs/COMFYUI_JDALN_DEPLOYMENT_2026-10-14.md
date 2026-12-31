# ComfyUI (jdaln / DGX-Spark opinionated) Deployment — Node1

**Date:** 2026-10-14
**Runtime:** `comfyui-jdaln` (`runtimes.d/comfyui-jdaln.conf`, GROUP=image, MODE=exclusive)
**Host:** Node1 (192.168.23.216)
**Upstream:** `https://github.com/jdaln/ComfyUI-DGX-Spark-Docker-opinionated`
**Result:** ✅ `http://192.168.23.216:8188` → 200 · ComfyUI **0.38.0** · **2812** node types registered

> This is a **second, independent** ComfyUI runtime on Node1, sitting alongside the
> existing `comfyui` (comfyui-aeon / Flux 2 Dev). Both are `GROUP=image` +
> `MODE=exclusive`, so `gb10-single use` switches between them and frees the other.
> Port 8188 cannot collide because only one exclusive runtime runs at a time.

---

## 1. Why a new runtime instead of replacing `comfyui`

The existing `comfyui` runtime is the aeon-spark lane serving Flux 2 Dev — it is a
working, validated production lane (`docs/ComfyUI_DEPLOYMENT_2026-08-31.md`). The
jdaln fork is a *different* stack (own Dockerfile, own prebuilt aarch64 wheels, 33
custom node packs, multi-workflow template gallery). Replacing would have destroyed
the rollback path for no benefit.

**Decision:** add `comfyui-jdaln` as a new exclusive runtime; keep `comfyui` untouched
as the rollback.

---

## 2. Stack layout (no deploy artifacts at `~/` root)

| Purpose | Path |
|---|---|
| Repo clone + compose | `~/docker-stacks/comfyui-dgx-spark/ComfyUI-DGX-Spark-Docker-opinionated/` |
| Model / user / IO data | `~/docker-stacks/comfyui-dgx-spark/ComfyData/{models,user,input,output}` |
| Boot + compose logs | `~/docker-stacks/logs/comfyui-jdaln/` |
| Runtime conf (in repo) | `runtimes.d/comfyui-jdaln.conf` |

The stack is nested one level under `comfyui-dgx-spark/` because the upstream repo
must live at a directory whose lowercased name equals `PROJECT`; keeping it under a
non-conflicting parent avoids name clash with any future stack.

---

## 3. Clone / build record

- **Clone SHA:** `ef7a677bd1f31242271cde9d21203ca887bcacc6`
- **Submodule:** `ComfyUI @ a5a00900`
- **Build:** rc=0 in **144 s** → image `comfyui-dgx-spark-docker-opinionated-comfy:latest`
  (the upstream compose has `build: .` and **no `image:`** key, so Compose derives the
  tag as `<project>-<service>`; `PROJECT` is pinned to the directory-derived default
  so a manual `docker compose build` produces the same tag).
- **git-lfs:** installed permanently at `~/.local/bin/git-lfs`. **Required** — the
  upstream `DGX-Spark-WheelsBuilder/Wheels/` holds prebuilt aarch64 wheels (flash-attn,
  onnxruntime-gpu, SageAttention) in Git LFS. Without lfs those are pointer files and
  the build silently recompiles from source (hours).

### 3.1 Upstream gap fixed: empty `Wheels/`

The cloned tree had `DGX-Spark-WheelsBuilder/Wheels/` containing only `.gitkeep` —
the LFS content was not present in our checkout. Fixed by copying
`SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`.

**Reapply after any upstream `git pull` + rebuild**, or the build regresses to
compiling onnxruntime from source.

---

## 4. Entrypoint stages (all before the HTTP listener)

```
venv create → torch cu130 → /opt wheels → ComfyUI requirements
  → 33 custom node packs (clone + pip install)
  → bootstrap_asset_profiles        ← the long stage
  → python /workspace/ComfyUI/main.py --listen 0.0.0.0 --port 8188 ...
```

There is **no `set -e` and no `trap`**, so a failed step does *not* abort the
entrypoint — a failed `git clone` is merely skipped and the loop continues (except
that a clone hanging on a credential prompt blocks forever, see §5).

---

## 5. Incident: 17.5 h hang on a 404 custom node repo

**Symptom:** pid1 alive 17.5 h, `bootstrap_asset_profiles` never reached, `:8188`
never listening, container disk reads flat.

**Root cause:** `custom_nodes.txt` line 29/33 points at
`https://github.com/Saganaki22/ComfyUI-VDN-H3.git`, which returns **404**. `git clone`
fell back to a credential prompt on the container's open stdin
(`wchan=anon_pipe_read`, `read_bytes=0`).

**Fix (order matters):**

```bash
rm -rf <partial-dir>                              # 1. remove the partial clone FIRST
pkill -9 -f 'ComfyUI-VDN-H3[.]git'                # 2. then kill the hung git
# 3. comment the dead line in custom_nodes/custom_nodes.txt
```

The order matters: killing first lets the loop's *next* iteration re-issue the clone
and re-hang.

The line is now commented out in `custom_nodes/custom_nodes.txt:56`. That edit is
safe only *after* the entrypoint's read loop has completed — editing mid-loop shifts
the fd offset, which is why it was deferred until after first boot.

---

## 6. Bug fixed and shipped: false READY on health timeout

`scripts/gb10-single-boot` could write the `boot-ready.<node>.<runtime>` marker
**even when the health probe never succeeded**, so `gb10-single wait` reported READY
while `:8188` was dead. This bit us directly during §5 (stale marker
`state/boot-ready.node1.comfyui-jdaln` claiming READY at `2026-10-12 21:52:30`).

**Fix:** commit **`537c64e`** — "fix(gb10-single-boot): never mark READY on a health
timeout" (+14/−2). A `_ready` flag is set only on a real probe success; a zero flag
after the loop now `exit 1` instead of falling through, and the in-loop timeout
branch merely `break`s.

- `bash -n` passed; both simulation scenarios (probe succeeds / probe never succeeds)
  tested.
- Pushed to origin + github, pulled on node0, `check-git-sync` = SYNC_OK.
- The stale false marker was deleted on node0.

---

## 7. Asset download: the scope explosion, and how it was cut

### 7.1 What was expected vs what happened

First deployment chose asset profile **`z-image-turbo-core`** (3 files, 19.27 GiB).

The actual expansion came from `.env` carrying an **uncommented**
`COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST`. The bootstrap helper does:

```python
profiles = [p for p in COMFY_ASSET_PROFILES.split(",") ...]      # z-image-turbo-core
for module in effective_modules:                                  # 6 allowlisted packs
    profiles.extend(module_profile_map.get(module, []))           # → +2 profiles
```

so the effective set became `['z-image-turbo-core', 'leapfusion-hunyuanvideo-i2v',
'minimax-h3-easy']` — **93 GiB** instead of 19.27 GiB.

Then stage ② hit: the helper walks each allowlisted pack's `example_workflows/*.json`,
parses `widgets_values`, and downloads **every model reference it can resolve to a URL**.
118 workflow JSONs → **204 model references**. Of those, 54 resolved by direct HF URL;
9 were already on disk, leaving **45 files / 174 GiB ≈ 8.8 h** — a floor, not a ceiling,
because the WanVideoWrapper pack resolves through the helper's *repo-candidate* path
(97 refs, not fully quantified) rather than direct URLs.

Disk measured at that moment: **111 GiB already written**, 1.5 T free.

### 7.2 Three traps found before editing

1. **The default is not in `.env`.** `.env`'s allowlist line is a *comment*; the real
   default sits in `docker-compose.yml:49` as `${VAR:-ComfyUI-WanVideoWrapper,...}`.
   Commenting `.env` would have been a no-op.
2. **`${VAR:-}` treats empty as unset**, so setting the var to empty in `.env` would
   still fall back to the 6-pack default. The compose line had to become `${VAR-}`.
3. **`UPDATE_DEPS=true`** makes the entrypoint `git pull` every pack on restart — 32
   packs over the ~150 KB/s GitHub link we measured, each one a fresh chance to hang
   on a since-deleted remote.

### 7.3 The trim (user decision: "砍 ALLOWLIST，先讓服務上線")

| File | Change |
|---|---|
| `custom_nodes/custom_nodes.txt:56` | commented the dead 404 VDN-H3 URL |
| `docker-compose.yml:49` | `${VAR:-<6 packs>}` → `${VAR-}` (default removed) |
| `.env` | `UPDATE_DEPS=false`, `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST=` (empty) |

With an empty explicit allowlist and `COMFY_CUSTOM_NODE_MODULES_ALLOWLIST=true`, the
helper's emit function hits `raise SystemExit(0)` before it ever consults
`selection_metadata` → `effective_modules` is empty → **no workflow JSON is scanned**.
`profiles` still holds `z-image-turbo-core`, but those 3 files are already on disk and
`download_if_missing` skips them.

### 7.4 Result

```
2026-10-14 00:13:46  background boot started (PID 1676144)
2026-10-14 00:14:32  READY
```

**46 seconds** from `use` to READY, versus the 9–15 h the untrimmed path would have
taken. 111 GiB of already-fetched models were preserved (nothing deleted).

To re-enable a workflow gallery later: put the pack names back on the `.env` line and
flip `UPDATE_DEPS` back to `true`. Downloads are idempotent (`download_if_missing`
skips existing files), so nothing already fetched is repeated.

---

## 8. Verification (2026-10-14 00:21)

| Check | Result |
|---|---|
| container | `status=running health=healthy restarts=0` |
| `GET http://127.0.0.1:8188/` | **200** |
| `GET http://192.168.23.216:8188/` | **200** |
| `/system_stats` | ComfyUI **0.38.0**, frontend 1.53.10, templates 0.11.76 |
| `/object_info` | **2812** node types registered |
| `gb10-single status node1` | `comfyui-jdaln  exclusive image  running  READY` |
| `state/boot-ready.node1.comfyui-jdaln` | written 00:14:32 by the **fixed** boot script |
| disk `ComfyData` | 106 G, 1.5 T free |
| GPU | GB10; `nvidia-smi` reports `[N/A]` memory (driver quirk on this platform) |

`z-image-turbo-core` (the profile chosen for this deployment) — all three present:

```
OK  diffusion_models/z_image_turbo_bf16.safetensors   12GiB
OK  text_encoders/qwen_3_4b.safetensors               7.5GiB
OK  vae/ae.safetensors                                320MiB
```

### 8.0 Render smoke test — PASSED

A real z-image turbo text-to-image job was queued through `POST /prompt` (the exact
graph from `ComfyUI-Simple-Prompt-Batcher/examples/z-image_simple_prompt_batcher.json`,
converted to API format):

| Param | Value |
|---|---|
| loader | `UNETLoader` `z_image_turbo_bf16.safetensors` + `CLIPLoader` `qwen_3_4b` (`type=lumina2`) + `VAELoader` `ae.safetensors` |
| sampling | `ModelSamplingAuraFlow` shift 3 → `EmptySD3LatentImage` 1024×576 → `KSampler` **4 steps, cfg 1, res_multistep / simple**, denoise 1 |
| prompt | `a room with neon light, a teddybear` |

```
POST /prompt  → {"prompt_id":"3c6f7ee4-228e-43a7-b5aa-4f871cc2297d","node_errors":{}}
history       → status: success  completed: True   (no execution_error)
output        → ComfyData/output/z-image_00001_.png  (709,670 bytes, valid PNG)
```

~30 s end-to-end (3 poll intervals). This exercises model load + text encode + sampling +
VAE decode + disk write, i.e. the whole pipeline, not just the HTTP listener.


### 8.1 Known caveat: `ComfyUI-SAM3-DGX-Spark` fails to import

The pack's `requirements.txt` pins `comfy-env==0.2.61` / `comfy-3d-viewers==0.2.41`.
**`0.2.61` no longer exists on PyPI** — the oldest published `comfy-env` is `0.3.0`
(latest `0.4.46`). The prestartup script therefore cannot install it, and
`__init__.py` (`from comfy_env import register_nodes`) raises → the whole pack is
skipped. Log line: `ComfyUI-SAM3-DGX-Spark/prestartup_script.py / No module named 'comfy_env'`.

**Impact: none on the SAM3 nodes themselves.** All 11 `SAM3_*` node types in
`/object_info` carry full specs and are registered by ComfyUI **core**, not by the
pack:

```json
"python_module": "comfy_extras.nodes_sam3d_body"
```

`ComfyUI-BFSNodes/bfs_shot_loop.py` also imports `comfy_extras.nodes_sam3.SAM3_Detect`
directly. So the third-party pack contributes **zero** nodes and nothing is missing;
it is dead weight, not a functional gap. Left as-is (upstream pin, not our regression).

---

## 9. Operational notes

- **Exclusive pair:** ~~`comfyui` (aeon/Flux2)~~ + `comfyui-jdaln` were both `GROUP=image`,
  so `use` stopped the other and port 8188 could not collide. **Since 2026-10-14 only
  `comfyui-jdaln` exists** — `comfyui` was retired (§11) — so the pair no longer applies;
  `MODE=exclusive` + `GROUP=image` are kept so future image lanes stay isolated from
  `27b`/`35b` (`llm`).
- **Upstream healthcheck is a false positive** — `curl ... || pgrep -af 'curl .* models/...'`
  matches the healthcheck's *own* `sh -c` command line, so `pgrep` finds itself and the
  container always reports `healthy`. **The authoritative gate is gb10-single's loopback
  curl to `:8188/`.** Do not trust `docker ps` health for this stack.
- **After an upstream `git pull`:** re-copy `SelfBuiltWheels/*` →
  `DGX-Spark-WheelsBuilder/Wheels/` before rebuilding (§3.1).
- **Boot log lives on node0**, not node1:
  `~/docker-stacks/logs/comfyui-jdaln/boot-single-node1.log` (node0 runs the boot script
  over ssh; only the container runs on node1).
- `gb10 down` is illegal (rc=2); use `gb10 stop`.

---

## 10. Repo history for this deployment

| Commit | Content |
|---|---|
| `72716a8` | `runtimes.d/comfyui-jdaln.conf` + `bin/gb10-single` + `README.md` |
| `537c64e` | `fix(gb10-single-boot): never mark READY on a health timeout` (+14/−2) |

Pushed to both remotes, pulled on node0, `check-git-sync --block` = SYNC_OK.

---

## 11. Retirement of `comfyui` (comfyui-aeon / Flux 2 Dev) — 2026-10-14

Operator decision: **"不要複製 flux2, 直接退役移除 Comfy-aeon 相關檔案"**. Executed the
same day, after `comfyui-jdaln` had been deployed and render-verified.

### 11.1 Order of operations (the HF token had to move FIRST)

1. **HF token relocated before anything was deleted.** It lived at
   `~/docker-stacks/comfyui-aeon/workspace/.cache/huggingface/token` — i.e. *inside the
   tree about to be destroyed*, and it was still the live credential for
   `src/minimax-h3/launch-download.sh`. Moved to
   `~/docker-stacks/config/hf_token` (mode `600`, 37 B, sha256 prefix
   `7f871a56841c699c`); `launch-download.sh`'s `TOKEN_FILE` was repointed to
   `${HF_TOKEN_FILE:-$HOME/docker-stacks/config/hf_token}` on both the repo copy and the
   deployed copy on node1.
2. Image `ghcr.io/aeon-7/comfyui-aeon-spark:slim` removed (26.7 GB).
3. Stack `~/docker-stacks/comfyui-aeon/` removed (~71 GB).
4. Residual `grep -rn comfyui-aeon ~/docker-stacks` → clean.

### 11.2 Deleting it took THREE attempts — and produced two false-success signals

Worth recording because both are reusable traps:

- **`rm -rf` silently leaves root-owned subtrees.** The container had created
  `workspace/` contents as `root:root`, so `eye` had no write permission on the parent
  directories and could not unlink them: `rm: 拒絕不符權限的操作`. 1949 files survived the
  first pass. Fix: delete *inside* a container (`docker run --rm -v <dir>:/t …`), where you
  are root in the namespace — no `sudo` password needed (the operator is in `docker`).
- **A `DONE` marker written with `;` is worthless.** `bash -c "rm -rf …; echo DONE > file"`
  writes `DONE` regardless of `rm`'s exit status, so it reported success over a tree that
  was never deleted. The retry captured the real codes instead (`echo "$rc" > file`, two
  separate files) and returned `[0 0]`.
- **SSH timeouts do not mean failure.** Several `Invoke-SSHCommand` calls returned
  `has timed out` while the remote had already completed — and conversely, a timeout can
  also kill the remote mid-`rm`. Always *verify state* (`dir gone?`, `image in
  docker images?`, `token sha256`) before re-sending an idempotency-sensitive script.

### 11.3 Irreversibly deleted flux2 weights (not mirrored anywhere)

| file | size |
|---|---|
| `flux2_dev_fp8mixed.safetensors` | 34 GiB |
| `mistral_3_small_flux2_bf16.safetensors` | 34 GiB |
| `Flux2TurboComfyv2.safetensors` | 2.6 GiB |
| `flux2-vae.safetensors` | 321 MiB |
| `full_encoder_small_decoder.safetensors` | 238 MiB |
| 4 × KJNodes intrinsic LoRAs | 4 × 6.2 MiB |

`comfyui-jdaln` carries **zero** flux2 weights, so nothing was migrated — re-obtaining
these means re-downloading from HF.

### 11.4 Repo changes

`git rm runtimes.d/comfyui.conf`; `README.md` (runtime table, cross-group example,
"two independent lanes" section → single lane, `Layout` stack list); `AGENTS.md`
(ComfyUI bullet rewritten); `bin/gb10-single` header + `usage` runtime list + the
`stop_group_except` comment.

---

## 12. Retirement of `minimaxh3` — 2026-10-14

Operator decision, in answer to *"comfyui-dgx-spark 範本裡也有 MiniMax H3 圖生影片，是不是與
`minimax-h3/`、`minimax-h3-sglang/` 重複？"*.

### 12.1 Why it is not a duplicate, and why it was retired anyway

The three MiniMax things on Node1 were **three different layers**, so the honest answer to
"重複嗎" was *capability overlaps, interface does not*:

| | `minimaxh3` (lane) | `minimax-h3-sglang` | `comfyui-jdaln` |
|---|---|---|---|
| engine | vLLM (`vllm/vllm-omni:minimax-h3`) | SGLang `v0.5.18-cu130` | ComfyUI 0.38.0 native + packs |
| interface | OpenAI-compatible API `:8000` | (never promoted) | node graph + UI `:8188` |
| weights | original HF shards ≈ 64 GB | NVFP4 `pruned_nvfp4` 12.5 GB | `pruned_int8_convrot` 20.9 GB |
| state | live lane until 2026-10-14 | **already dead** — `archive_sglang_experiment_2026-09-04/` holds `FAILURE_ANALYSIS.md`, `compose.*.failed.yaml`, `launch.*.failed.sh`; last touched 2026-09-04, never referenced by any conf | live |

Three different quantizations → not interchangeable; two different interfaces → scripted
callers and interactive users were served separately. Despite that, the operator chose to
**retire the lane**: interactive i2v is the actual use case, and jdaln covers it.

### 12.2 Verification gate (operator chose "先跑一次 i2v 驗證")

Nothing had ever exercised jdaln's MiniMax path — only `z-image` had been render-tested.
So the retirement was blocked on a real render:

- Graph built from the **native blueprint's own wiring**
  (`ComfyUI/blueprints/Image to Video (MiniMax H3).json`, expanded out of its litegraph
  subgraph), *not* hand-invented — which is why the result contains **no**
  `MiniMaxH3SigmaShift`, **no** `MiniMaxH3AddGuide` and **no** `EmptyMiniMaxH3LatentAV`:
  `MiniMaxH3ImageToVideo` produces both `positive` and `LATENT`, and `first_frame` does the
  anchoring. Defaults are no-LoRA + 20 steps (the blueprint's `PrimitiveBoolean` is `false`).
- Submitted as API-format 15-node graph → `node_errors: {}`.
- `prompt_id d91692b7-5ca7-4e3e-a2b9-8cb5d2c717d5` → `status=success`,
  `completed=True`, **204.52 s**.
- Output `ComfyData/output/video/MiniMax_H3_verify_00001_.mp4`, 935,097 B, magic
  `\0\0\0 ftyp isom` (valid MP4).
- Server log confirmed all four pieces loaded: `MiniMaxH3TEModel_` 14956 MB,
  `MiniMaxH3VideoVAE` 4965 MB, `MiniMaxH3` 19995 MB (`model_type FLOW_AV`),
  `MiniMaxH3AudioVAE` 312 MB; native ops incl. `nvfp4, convrot_w4a4, int8_tensorwise`.

**Known gap:** `minimax_h3_ref2va` was never downloaded (cut by the §7 asset trim), so
`MiniMaxH3ReferenceToVideo` and the *Reference to Video* template still do not run.
`ImageToVideo` / `TextToVideo` are fine. Of jdaln's 51 MiniMax node types, 39 are local and
12 are cloud API nodes (`ComfyCloudMiniMaxH3*`, `MinimaxHailuo*`) that call remote services.

### 12.3 What was deleted

| target | size | note |
|---|---|---|
| `~/docker-stacks/minimax-h3/` | **135 G** | 64 G weights + 73 G HF cache + 1.6 G `.git`; `MINIMAX_H3_MODEL_DIR` pointed *inside* it → no external dependents |
| `~/Downloads/minimax-h3-output/` | 19 M | operator: "一起刪"; `storage/*` was root-owned → container fallback |
| image `minimax-h3-dgx-spark:sm121-fp8` | **32 GB** | `Untagged` + `Deleted`, rc 0 |
| `runtimes.d/minimaxh3.conf` | — | `git rm` |
| `src/minimax-h3/` | — | `git rm -r` (45 files, incl. the in-flight `launch-download.sh` token edit — moot once retired) |

**Not deleted:** `~/docker-stacks/models/` (shared 453 G pool) — verified to contain **no**
minimax copy, so nothing outside the lane depended on these weights.

**Deleted later the same day (follow-up operator instruction, 2026-10-14):**
`minimax-h3-sglang` — originally out of scope for the lane retirement, then cleared on
request. Dir `~/docker-stacks/minimax-h3-sglang/` **56 GB** (entirely
`models/quantized`) + images `429ac2d-cu134-ffmpeg` (45.8 GB) and `429ac2d-nvfp4`
(59.2 GB), each `Untagged` + `Deleted` rc=0; node1 image count 11 → 9, no
`sglang` path remains under `~/docker-stacks/`. Safe because three of its weights
(`qwen3vl_32b_minimax_h3_nvfp4_awq` 15 GiB, `minimax_h3_video_vae_fp16` 4.9 GiB,
`minimax_h3_audio_vae_fp32` 578 MiB) are duplicated inside `comfyui-jdaln`'s
`ComfyData/models/`, while the other three (`.sglang` / `.upstream` / `.corrupt`,
12 GiB each) were SGLang-only conversions of a checkpoint jdaln does not use.
`.cache` was root-owned → container `rm`, `rc=[0 0]`.
Its `FAILURE_ANALYSIS.md` (the 2026-09-04 stop-loss record: sanitization verified,
but `audio_vae`'s custom Diffusers class blocks a weights-only override →
`ComponentCheckpointUnsupportedError`, unfixable within the allowed rules) was
preserved verbatim in `handoff.md` **before** deletion.

Disk: `used 2.1T → 1.9T`, `avail 1.5T → 1.7T`, `59% → 53%` (both retirements combined).

### 12.4 What was lost

The OpenAI-compatible **API endpoint on `:8000`** (with `H3_API_KEY`, `network_mode: host`,
batch/scripted access) no longer exists. Any automated caller must move to the ComfyUI
`/prompt` API on `:8188`. Weights are re-downloadable via the recipe in
`docs/MINIMAX_H3_DEPLOYMENT_2026-09-01.md` but that is a multi-hour fetch at the measured
~5–7 MB/s.

## 13. Node0 leftovers cleared + `comfyui-jdaln` failover mirror — 2026-10-14

Same day, after §§11–12 closed, an operator note about moving data between Node0 and Node1
over CX7 with rsync prompted a cross-node check. It found the retirement was only half done,
and produced a new artifact: a Node0 mirror of this lane.

### 13.1 Node0 still held both retired runtimes (~204 GB)

| Path on Node0 | Size | What it was |
|---|---|---|
| `~/docker-stacks/minimax-h3/` | 135 GB, 217 files | the "failover mirror rsync in progress" from the 2026-09-01 deployment (newest mtime 2026-09-01 23:17, `compose.yaml` + `.env` 600) |
| `~/docker-stacks/comfyui-aeon/` | 54 GB, 3,919 files, 5,054 non-`eye` | newest mtime 2026-07-31 — older than Node1's copy was |
| image `ghcr.io/aeon-7/comfyui-aeon-spark:slim` | 16.8 GB | Node1's was 26.7 GB; the two nodes had diverged |

Checked before deleting: no repo conf referenced either path, no `state/` marker existed, and
no container in any state used them. `minimax-h3-sglang` never existed on Node0. Both dirs
went through one in-container `rm` (`rc=0`; `comfyui-aeon` was the root-owned one) and the
image through `Untagged`+`Deleted` (`rc=0`).

Disk: `1.8T used / 1.8T avail / 51%` → `1.6T / 2.0T / 46%`.

Left alone: Node0's `c0918`, a `Created`-state container since 2026-09-18
(`ghcr.io/aeon-7/aeon-vllm-ultimate:2026-09-18-v0.29.0-omni`, `cmd=null`, no mounts) — a
stray `docker create` for the AEON runtime, unrelated to these retirements.

### 13.2 Mirror built over CX7

Operator decision: mirror this lane to Node0. Everything was initiated from Node0 over the
CX7 interconnect (`10.0.101.101` ↔ `10.0.101.102`, key `~/.ssh/id_gb10_cluster`, rsync 3.2.7
on both, no passwordless sudo on either node so everything runs as `eye`):

```bash
# stack
rsync -aHAX --no-o --no-g --delete \
  -e 'ssh -i ~/.ssh/id_gb10_cluster -o BatchMode=yes -o StrictHostKeyChecking=no' \
  eye@10.0.101.102:~/docker-stacks/comfyui-dgx-spark/ ~/docker-stacks/comfyui-dgx-spark/

# image -- Node1 owns it, so Node1 saves and Node0 loads
ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 \
  'docker save comfyui-dgx-spark-docker-opinionated-comfy:latest' | docker load
```

Result: rsync **rc=0** in 335 s — **114,316 files / 132.79 GB at ~396 MB/s** (disk-bound; the
NIC has far more headroom). Image **rc=0/0** in 128 s.

`--no-o --no-g` is deliberate rather than cosmetic: the source contains exactly one non-`eye`
entry (`ComfyUI-DGX-Spark-Docker-opinionated/ComfyUI/user`, uid 0), and dropping ownership
keeps the mirror free of root-owned files instead of reproducing the trap that had already
bitten this deployment twice (§§11–12 both needed a container-based `rm`).

**Direction bug worth remembering:** the first attempt ran `docker save` on Node0 and failed
with `reference does not exist` / `unrecognized image format` — Node0 had no such image. The
transfer must be Node1 save → Node0 load.

### 13.3 Verification

| Check | Node1 | Node0 |
|---|---|---|
| files / dirs / symlinks | 114,316 / 16,298 / 6 | **114,316 / 16,298 / 6** |
| `du -sh` | 124 G | 124 G |
| non-`eye` entries | 1 (the `ComfyUI/user` dir) | **0** |
| sha256 of `hunyuan_video_720_fp8_e4m3fn.safetensors` | `07ae20b5c60574414c4102bebaec79f3024f5e8db78ae27819b22d0e61d62426` | **identical** |

The image looks different but is not:

| | Node1 | Node0 |
|---|---|---|
| storage | containerd image store (layers compressed) | classic `overlay2` (layers unpacked) |
| `.Size` | 6,867,543,464 | 10,285,271,216 |
| `docker images` SIZE | 17.2 GB | 10.3 GB |
| layers | 31 | 31 — **diff-ID chain byte-identical** |
| image ID | `sha256:49dfc620…` | `sha256:5b9bfc51…` (config re-serialised) |
| `Created` / `Entrypoint` / arch | `2026-10-12T17:30:30+08:00` / `["/entrypoint.sh"]` / `linux/arm64` | **identical** |

`docker save`'s tarball measures 6,867,579,904 bytes — Node1's `.Size` plus 36 KB of tar
metadata — which confirms the gap is compression, not content. A `--entrypoint /bin/sh`
smoke test on Node0 runs clean (Python 3.12.3, `/workspace` populated with
`asset-profiles.json` / `models-cutter` / `patches`); `ComfyUI`, `custom_nodes` and `venv`
are bind-mounted at runtime and are correctly *absent* from the image. **Do not "fix" the
image-ID or size mismatch.**

### 13.4 What this mirror is — and is not

It is a **passive byte-mirror**, not an automatic failover lane. ComfyUI was **not
boot-tested on Node0**: at the time Node0 was serving the 27b TP2 cluster, and starting
ComfyUI there contends for the same GB10 GPU. `runtimes.d/comfyui-jdaln.conf` carries no
`NODE` field — `gb10-single` takes the node as an argument — so a real switchover would be
manual: `gb10 stop` (TP2) then `gb10-single use comfyui-jdaln node0`, and **that path is
untested**. Re-mirroring uses the same rsync line with no exclusions.

Node0 ends at `1.8T used / 1.8T avail / 49%`.

## 14. Output directory moved to `~/Downloads/output/` — 2026-10-14

Operator instruction: from now on this lane's renders land in `~/Downloads/output/` instead
of `ComfyData/output/`, and the two deployment-test artefacts should be cleared from both
nodes.

### 14.1 Why an override file was not an option

`scripts/gb10-single-boot` runs compose as
`cd "$STACK_DIR" && docker compose -p "$PROJECT" -f "$COMPOSE_FILE" …`. Passing an explicit
`-f` disables Compose's default file discovery, so a `docker-compose.override.yml` would be
silently ignored. The output mount therefore had to change inside the compose itself — which
is an **upstream git-tracked** file (`jdaln/ComfyUI-DGX-Spark-Docker-opinionated`,
`docker-compose.yml`, line 30).

The edit was made defaults-preserving so upstream behaviour survives a lost variable and a
future conflict is a one-line resolve:

```yaml
      - ${COMFY_OUTPUT_DIR:-../ComfyData/output}:/workspace/ComfyUI/output
```

The value itself lives in the gitignored `.env` (line 22, `COMFY_OUTPUT_DIR=/home/eye/Downloads/output`),
which rides along with the mirror rsync. Compose still parses (`config --quiet` rc=0) on both
nodes, and `docker-compose.yml` + `.env` have **matching sha256 across Node0 and Node1**.

### 14.2 Pre-flight that made it safe

`ComfyData/user/default/comfy.settings.json` (13 KB) contains **no output-related key**, so
ComfyUI has no persisted absolute `output_directory` that would override the mount. `.env`
carries `UID=1000 GID=1000`, matching `eye`, and `~/Downloads` is `drwxrwxr-x eye:eye`, so the
container's `user: "${UID}:${GID}"` can write to the new bind target without a permission fix.

### 14.3 What changed on each node

On Node1 the compose and `.env` were backed up, `~/Downloads/output` created (0775), line 30
rewritten, and the container recreated (`Container comfyui Recreated`). Verification after the
recreate:

| Check | Result |
|---|---|
| mount | `/home/eye/Downloads/output -> /workspace/ComfyUI/output`, `rw=true` |
| write probe inside the container | `touch` succeeds |
| `:8188` | READY in **~10 s**, `health=healthy`, `restarts=0` |
| `/` and `/system_stats` | both `200` |

Cleared from **both** nodes: `MiniMax_H3_verify_00001_.mp4` (935,097 B) and
`z-image_00001_.png` (709,670 B), plus the empty `video/` subdir. The mp4 was fetched to the
operator's Windows `Downloads\` first and sha256-verified identical
(`3b2a4753c7f3c83f91418475a32130448f31166e6d1c99eedd079e64ae2a1ab4`).

`ComfyData/output/` itself is **kept, now empty** — it remains the upstream default if
`COMFY_OUTPUT_DIR` is unset — and still contains two empty custom-node dirs
(`qwen3-tts_voices/`, `exp_data/`) that ComfyUI recreates at startup.

### 14.4 Propagating to Node0

Node0 was brought in line by **re-running the same mirror rsync** rather than hand-editing:
`--delete` removed exactly `3 (reg: 2, dir: 1)` — the two artefacts and the `video/` dir —
rc=0 in 4 s, and the parameterised compose plus the `.env` line arrived with it. Node0's
compose parses rc=0. Node0 still has no ComfyUI container (it remains a passive mirror); only
`aeon-vllm-27b` (Up 2 days) and the unrelated `c0918` are present.

### 14.5 Three limits to remember

1. **The compose now diverges from upstream by 2 lines** — this one, and a pre-existing
   `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST` default that is redundant with `.env`. A
   future `git pull` may conflict on either; keep `${COMFY_OUTPUT_DIR:-../ComfyData/output}`.
2. **`~/Downloads/output/` sits outside the mirrored tree** (`~/docker-stacks/comfyui-dgx-spark/`),
   so renders are **not** carried to Node0. Deliberate: outputs are regenerable, the models and
   venv that produce them are what the mirror protects.
3. Nothing enforces the directory. A caller that writes to `/workspace/ComfyUI/output` still
   lands in the new bind; a caller that uses an absolute host path to `ComfyData/output` will
   bypass it.

## 15. 2026-12-30 comfyui 服務檢討（上游 drift；未升級）

- **目前部署狀態**：Node1 checkout 仍 `ef7a677`（tag **v1.0.0**，2026-10-07）；
  stack `~/docker-stacks/comfyui-dgx-spark` 235G（Node0 mirror 同 235G）；image 舊版
  `comfyui-dgx-spark-docker-opinionated-comfy:latest`（Node1 `49dfc620ade2` 17.2GB／Node0
  `5b9bfc51ba55` 10.3GB）；`.env` md5 `f3525434…`、compose md5 `fd541eed…`（含 2 行本地分歧）。
  目前 comfyui 容器不存在（未運行；Node1 正跑 `dsv41flash` TP2 rank1，若要啟用需先停 TP2）。
- **上游 drift**：`jdaln/ComfyUI-DGX-Spark-Docker-opinionated` 自 v1.0.0 後已推出 **v1.1.0**
  （2026-10-28）、**v1.2.0**（2026-11-26）、**v1.3.0**（`953acaf26c04`，2026-12-21；main ==
  v1.3.0，local 落後 **46 commits**）。主要變化：
  - **容器架構硬化（v1.2/v1.3）**：compose 改為 4 個服務——`comfy-setup`（`profiles: [setup]`，
    唯一有網路，裝 venv/依賴/node packs/patches/模型下載：`docker compose --profile setup run --rm comfy-setup`）、
    `comfy-folders`（啟動前把 input/output/user/caches 交給 uid 65532、清舊 cache）、`comfy`
    （ComfyUI uid 65532、read-only、`comfy_internal` 無對外網路、`HF_HUB_OFFLINE=1`、無 HF_TOKEN、
    不載 ComfyUI-Manager）、`gateway`（`nginx:1.31-alpine@sha256:7fc0fb4a…`，唯一發佈 port）。
  - **Gateway 存取控制**：預設 `COMFY_HOST_BIND=127.0.0.1`、`COMFY_GATEWAY_HOSTS` 預設
    `localhost 127.0.0.1 host.docker.internal`（其他 Host 回 421）；本 repo 的 LAN 用法需
    `COMFY_HOST_BIND=0.0.0.0` 且把 `192.168.23.216`（及 client 使用的名稱）加入 allowlist。
  - **資產與節點擴充**：README 稱 **127 個 asset profiles**（原 16 個全數仍存在；本 lane 的 16 個
    `.env` 設定可沿用），新增 speech engines（Ming 3／Audio8／Nemotron 3.5／Parakeet／Cohere／
    Canary／MossFormer2 分離）、MovieRoll、Iris-Z depth、Gemma 4 12B、Poro 2 8B、SAM 3D Body、
    LTX-2.5／2.3 新工作流、Krea 2、Ideogram 4、FLUX 3 Klein、MiniMax H3 Image 等。
  - Dockerfile 仍 `COPY DGX-Spark-WheelsBuilder/Wheels/`（本 repo 的 `SelfBuiltWheels/*` 複製
    修正仍需重套，否則 LFS pointer 會退回源碼編譯）；新 `.env.example` 增 `UID`/`GID`、
    `COMFY_HOST_BIND`、`COMFY_GATEWAY_HOSTS`、`COMFY_SERVE_SKIP_NODES`、`DISABLE_ALL_CUSTOM_NODES` 等。
  - 上游 `dr-vij/ComfyUI-DGX-Spark-Docker-opinionated`（fork 父）2026-12-27 有 push，但本 lane
    跟的是 `jdaln` fork。
- **若要升級需要（未執行，待使用者決定）**：
  1. Node1 `git fetch`→`checkout v1.3.0`（注意 git-lfs 在 PATH：非互動 ssh 曾出現
     `git-lfs filter-process not found`）；重套 `SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`。
  2. 新 compose 的 output 掛載已從 `${COMFY_OUTPUT_DIR:-…}` 改為硬編 `../ComfyData/output`
     （comfy / comfy-folders / comfy-setup 多處），需重套 `~/Downloads/output` 分歧；且
     `comfy-folders` 會把該目錄交給 uid 65532（需確認權限／a1）。
  3. `.env` 補 `UID=1000`／`GID=1000`、`COMFY_HOST_BIND=0.0.0.0`、`COMFY_GATEWAY_HOSTS=... 192.168.23.216`
     （LAN 遠端 client 需要），保留 `HF_TOKEN`、`COMFY_NODE_BLACKLIST=ComfyUI-SAM3-DGX-Spark`、
     16 個 `COMFY_ASSET_PROFILES`、`COMFY_OUTPUT_DIR`。
  4. 重建 image（新 Dockerfile，venv/node packs 需 `comfy-setup` 重新安裝，可能下載新模板模型）、
     Node1→Node0 rsync/鏡像更新＋image 搬移、跑 `scripts/smoke`／實際 render 驗證、更新
     `docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md`（payload／端口行為不變但 gateway Host
     限制要寫入）。
- **結論**：目前服務停用中（TP2 佔用），上游已大幅演進（安全硬化＋大量新模型/工作流）；
  本次僅檢討記錄，未做任何升級或檔案變更。

## 16. 2026-12-30 升級 jdaln 配方至 v1.3.0（ComfyUI 0.46.2）

- **決定**：使用者定案——維持單機部署在 Node1、不做雙 Spark；跟隨 jdaln 配方 v1.3.0
  （`953acaf26c04`）不自行 bump submodule；相關新生成／新工作流與新 asset profiles 另行處理。
- **服務不中斷安排**：先於 Node0 `gb10-single use node0 35b`，11:21:54 拆 `dsv41flash` TP2 →
  **11:25:06 READY**（約 3m12s，暖機）；Node1 升級期間 `:1234` 由 35b single（`aeon-vllm-35b`）
  提供 `aeon`、health 200。
- **Node1 備份**：`.env`、`docker-compose.yml`、`custom_nodes.txt`、舊 wheels 備份到
  `~/Downloads/gb10-workspace/output/…-v100.*`；舊 image 打 tag
  `comfyui-dgx-spark-docker-opinionated-comfy:v1.0.0-pre-v130`（`49dfc620ade2`，17.2GB）。
- **Git／submodule**：`git fetch --tags` → `git checkout v1.3.0`（`953acaf26c04`）；`ComfyUI`
  submodule → `f52c5c52`（ComfyUI **0.46.2**，前版 0.38.0）。
- **本地修正重套**：`SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`（v1.3.0 的
  SelfBuiltWheels LFS 實體 wheels 已 smudge，同套複製）；compose 2 處 output 改回
  `${COMFY_OUTPUT_DIR:-../ComfyData/output}`、allowlist 改 `${...-}`；`custom_nodes.txt` 的
  VDN-H3 404 repo 維持註解；`.env` 加
  `COMFY_GATEWAY_HOSTS="localhost 127.0.0.1 host.docker.internal 192.168.23.216 spark-8095"`、
  `UPDATE_DEPS=true`（其餘 UID/GID 1000、`COMFY_HOST_BIND=0.0.0.0`、`COMFY_SHM_SIZE=32g`、
  HF_TOKEN、blacklist、16 profiles、`COMFY_OUTPUT_DIR=/home/eye/Downloads/output` 保留）。
  `docker compose config --quiet` OK。
- **重建／setup**：
  - `docker compose -p comfyui-dgx-spark-docker-opinionated -f docker-compose.yml build comfy`
    → **`comfyui-dgx-spark-docker-opinionated-comfy:latest`＝node1 `6b130deebf44`（17.5GB，
    11:37:55）**；gateway image `nginx:1.31-alpine@sha256:7fc0fb4a…` pull 完成。
  - `docker compose --profile setup run --rm comfy-setup` 完成（`Setup done`；log
    `~/Downloads/gb10-workspace/output/comfyui-v130-setup-20261230.log`）：更新 venv 依賴、
    33 node packs、patches，既有 16 profiles 之模型沿用（ComfyData 218G 未增加）。唯一 ERROR
    為已 blacklist 的 `ComfyUI-SAM3-DGX-Spark`（`comfy-env==0.2.61` 找不到）與 1 個 warning
    `wananimate-detection-onnx-extension.patch skipped`；service 不載入 SAM3，運作正常。
- **啟動與驗證**：
  - `gb10-single use node1 comfyui-jdaln` **11:55:04 → READY 11:55:30（26s）**；容器
    `comfyui`＋`comfyui-gateway` healthy、`comfy-folders` exit 0。
  - `/system_stats`：**ComfyUI 0.46.2**、frontend 1.59.6、templates 0.11.114、torch
    **2.10.0+cu130**、Python 3.12.3；`/object_info` **2668** node types。
  - Gateway：Windows 直連 `http://192.168.23.216:8188/` **200**、`Host: evil.example` **421**、
    `Host: 192.168.23.216` **200**；`comfyui` inspect：`user 65532:65532`、
    `ReadonlyRootfs true`、`CapDrop [ALL]`、僅 `comfyui-dgx-spark-docker-opinionated_comfy_internal`。
  - Smoke render（既有 z-image-turbo payload，1024×576）：`prompt_id 5b77dd86-…` success，
    `~/Downloads/output/z-image-v130-smoke_00001_.png` **716,624 B**、owner uid 65532。
    `~/Downloads/output` 已被 `comfy-folders` 改為 `65532:65532`（上游設計）。
- **Node0 failover mirror**：停止 comfyui 後 Node1→Node0 rsync：
  - 首次 rc=23 因 `cache/comfyui`（uid 65532、mode 700）eye 不可讀；改
    `--exclude 'ComfyUI-DGX-Spark-Docker-opinionated/cache/comfyui/'` 重跑 **rc=0**（該目錄為
    可重建之 serve cache）。
  - 驗證：檔案數 **131,003 == 131,003**；dirs node0 21,000／node1 20,999（差 1 為排除之
    cache/comfyui）；`docker-compose.yml` sha256 `65e7cfe1…`、`.env` md5
    `eb028a37e5a7b1b2dce8c3952c304bdb` 兩端相同。
  - 新 image 以 `docker save | docker load` 搬到 Node0：**node0 `799cb996a2e7`（10.4GB，
    created 11:37:55；與 node1 `6b130deebf44` 的 ID/大小差異為 overlay2 vs containerd 儲存表示，
    內容相同）**；nginx gateway image（`nginx:1.31-alpine@sha256:7fc0fb4a…`，node0 image id
    `7f2d42982b61`）已在 Node0 取得；舊 image 在 Node0 tag 為 `v1.0.0-pre-v130`（`5b9bfc51ba55`）。
- **收尾狀態**：comfyui 停止（no comfy containers）；Node0 以 `gb10 use dsv41flash` 還原 TP2
  online；Node0 35b single 期間服務不中斷；舊 v1.0.0 image 保留 rollback tag。
- **工作流清單**：由 v1.3.0 `docs/workflows.md`＋`example_workflows` 產生獨立 HTML 參考清單
  `docs/COMFYUI_JDALN_WORKFLOWS_V130_2026-12-30.html`（83 條生圖／修圖／影片工作流，含 56 張 Ours
  縮圖、profile/disk/run、本機已啟用 profile 標記；Speech／Music／3D／Utility／Text 不含）。

## 17. 2026-12-30 Z-Image Turbo NVFP4 自訂工作流與 encoder A/B

- **下載（Node1）**：
  - `ComfyData/models/diffusion_models/z_image_turbo_nvfp4.safetensors`（4,509,509,600 B；sha256
    `a553c889dbcb910de4c98293237573219a37007c1074a3f04576646a088bd5c8`）
  - `ComfyData/models/text_encoders/qwen_3_4b_fp8_mixed.safetensors`（5,631,994,051 B；sha256
    `72450b19758172c5a7273cf7de729d1c17e7f434a104a00167624cba94f68f15`）
  - VAE 沿用 `ae.safetensors`；BF16 原版主模型與 `qwen_3_4b.safetensors` 保留。
- **自訂工作流**：`docs/comfyui-workflows/Z-Image-Turbo-NVFP4-DGX-Spark.json`（repo）＋已安裝到
  Node1 `ComfyData/user/default/workflows/Z-Image-Turbo-NVFP4-DGX-Spark.json`（以官方 BF16 模板為底，
  `UNETLoader z_image_turbo_nvfp4.safetensors` + `CLIPLoader qwen_3_4b_fp8_mixed.safetensors`；
  `/api/userdata?dir=workflows` 可見）。
- **A/B（1024×1024、8 steps、CFG 1、res_multistep/simple、同 prompt/seed；warmup 後 3 次 median）**：
  - NVFP4 + `qwen_3_4b_fp8_mixed`：**5.55 s**（6.04/5.55/5.55）
  - NVFP4 + `qwen_3_4b`（BF16 encoder）：**5.20 s**（6.05/5.20/5.05）
  - BF16 diffusion + BF16 encoder（對照）：**7.06 s**（7.06/7.32/7.05）
  - 同 prompt/seed 影像差異：fp8_mixed vs BF16 encoder mean abs diff 14.66、87.7% 像素 >2、PSNR
    19.67 dB；NVFP4+BF16 encoder vs BF16+BF16 mean abs diff 25.05、98.1%、PSNR 16.69 dB。
  - 輸出：`~/Downloads/output/cmp-nvfp4-fp8_00001_.png`、`cmp-nvfp4-bf16_00001_.png`、
    `cmp-bf16-diffusion_00001_.png`；log `~/Downloads/gb10-workspace/output/bench-zimage-nvfp4-encoders-20261230.log`。
- **決定（2026-12-30 使用者）**：維持 **NVFP4 diffusion + `qwen_3_4b_fp8_mixed`**（memory-first、
  損失可控；在 128 GB 統一記憶體且需與其他模型共存下，weights 約 10.5 GB vs BF16 ~20.6 GB）；
  **不考慮 `qwen_3_4b_fp4_mixed`**；ComfyUI `COMFY_IDLE_UNLOAD_MINUTES=60` 調整等全部服務部署
  完成後再談。目前 Node1 comfyui 運行中、Node0 35b single 運行中；Node0 mirror 尚未再同步本次新增
  的 NVFP4 檔（~10 GB）與工作流。

## 18. 2026-12-30 Z-Image Turbo NVFP4 2K Upscale（4x-UltraSharp）自訂工作流

- **決定**：與另一台 AMD ROCm 平台部署保持一致，採用 **`4x-UltraSharp`**；不考慮
  `RealESRGAN_x4plus`（官方 2K 模板預設）。Denoise 預設沿用模板 0.33（保守可調 0.15–0.3）。
- **下載放大模型**：Node1
  `ComfyData/models/upscale_models/4x-UltraSharp.pth`（66,961,958 B；sha256
  `a5812231fc936b42af08a5edba784195495d303d5b3248c24489ef0c4021fe01`，HF `lokCX/4x-Ultrasharp`）。
- **自訂工作流**：`docs/comfyui-workflows/Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json`（repo）＋已安裝到
  Node1 `ComfyData/user/default/workflows/`。以官方 `utility_z_image_turbo_2k_upscaler.app.json` 為底：
  `LoadImage → ImageScaleToTotalPixels(1MP) → UpscaleModelLoader(4x-UltraSharp.pth)/ImageUpscaleWithModel
  → ImageScaleBy(0.5) → VAEEncode → KSampler(Z-Image Turbo NVFP4 + qwen_3_4b_fp8_mixed, 5 steps,
  cfg 1, dpmpp_2m_sde/beta, denoise 0.33) → VAEDecode → SaveImage`；LoadImage 預設範例改為已存在的
  `image_z_image_turbo_fun_union_controlnet_input_image.png`。
- **測試（Node1，輸入 `cmp-nvfp4-fp8_00001_.png` 1024×1024 → 複製為 input `z_image_upscale_test_1024.png`）**：
  - cold run（含載入模型）成功：**31.59 s** → `z-image-nvfp4-2k-upscale-4xultrasharp_00001_.png`
    **2048×2048、5,109,079 B**
  - warm run（另一 prompt/seed）成功：**19.7 s** → `z-image-nvfp4-2k-upscale-4xultrasharp-warm_00001_.png`
    **2048×2048、5,118,173 B**
  - 備註：此為 4×→0.5→約 2K 的 Z-Image img2img redraw；`4x-UltraSharp` 為非商用（CC BY-NC-SA 4.0）
    授權，與 ROCm 平台保持一致使用。
- **解析度行為（16:9 / 2048×1152 與 ROCm 平台一致）**：
  - 原始官方模板的 `ImageScaleToTotalPixels(1MP)` 會先把輸入正規化到 ~1MP：實測 1024×576 →
    4×→0.5 得 **2728×1536**（非 2048×1152）；1024×1024 → 2048×2048。
  - 已從自訂工作流移除該 1MP 正規化節點，改為 `LoadImage → 4x-UltraSharp 4× → ImageScaleBy 0.5`
    （淨 2×、保持長寬比）：**1024×576 → 2048×1152**（實測 14.62 s，`z-image-upscale-16x9-direct_00001_.png`）；
    **1024×1024 → 2048×2048**。2048 與 1152 都是 16 的倍數（2048=128×16、1152=72×16），符合 VAEs
    stride／矩陣對齊；若來源是 1024×1024 又要 2048×1152，需先裁切／letterbox 成 16:9，純 upscale
    不會改變長寬比。
  - 建議 T2I 生圖：1024×1024（方形基準，易整除）或 16:9 用 **1024×576**（倍數 16，可直接
    upscale 成 2048×1152）。

## 19. 2026-12-30 Qwen-Image 2.1 Turbo 部署與 NVFP4 A/B

- **jdaln 配方查核**：`Comfy-Org/Qwen-Image-2.1` 只提供 `qwen_image_2.1_turbo_int8_convrot.safetensors`
  （7.26 GB）與 `qwen_image_2.1_turbo_bf16.safetensors`（14.23 GB）；**沒有 NVFP4 或 FP8 mixed**
  （jdaln v1.3.0 的 `qwen-image-2.1-turbo-edit` profile 用 INT8 Convrot）。因此採用 jdaln 官方
  **INT8 Convrot**（不用 BF16）；text encoder 為 Qwen3-VL 8B **W4A8**
  （`qwen3vl_8b_w4a8.safetensors` 6.31 GB，symlink `qwen3vl_8b_int8_convrot.safetensors`；
  不是 FP8 mixed）。VAE `qwen_image_2.1_vae_bf16.safetensors`；prompt enhancer
  `qwen3.5_9b_qwen_image_2.1_pe_t2i/i2i.int8_convrot` 已存在（模板預設關閉）。
- **下載**：Node1 `diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors`
  7,256,787,829 B；sha256 `8144a0182964aa8403ad6dbc011db837304167d235161b9aabaa8532e967314c`。
  `.env` 已加入 `qwen-image-2.1-turbo-edit` profile；edit 範例輸入圖已補（ballet dancer）。
- **三比例 T2I preset（與 Z-Image 相同）**：`docs/comfyui-workflows/Qwen-Image-2.1-Turbo-1024x1024-1x1.json`、
  `…-1024x576-16x9.json`、`…-576x1024-9x16.json`，已安裝 Node1 `ComfyData/user/default/workflows/`
  （以官方 `image_qwen_image_2_1_turbo_t2i.json` 為底，移除 ResolutionSelector，固定
  width/height；保留 ManualSigmas 8-step euler、CFG 1、QwenImage21Cache、prompt enhancer 關閉）。
  新增 headless CLI `scripts/comfyui-qwen21.py`。
- **headless 實測（jdaln INT8+W4A8，從 Windows）**：1:1 1024×1024 **12.61 s**（首次含模型載入，
  1,705,925 B）／16:9 1024×576 **3.70 s**（900,087 B）／9:16 576×1024 **3.66 s**（1,050,570 B）。
- **社群 NVFP4 A/B 下載（僅供實驗，非 jdaln profile）**：
  - `BennyDaBall/Qwen-Image-2.1-Turbo-NVFP4` 選 **BdB_SR** 版
    `diffusion_models/qwen_image_2.1_turbo_nvfp4_BdB_SR.safetensors`（5,692,827,192 B；sha256
    `3e9d61b6cacada4ccd8cfecbaf65603d77879a3ea7c3d63028d726e56326a3c1`）
  - 社群 NVFP4 text encoder `text_encoders/qwen3vl_8b_turbo_nvfp4.safetensors`
    （9,334,536,360 B；sha256 `602160828d364b158b390869950a85b535778b4b5af9e63279ba7a5c31a12a00`）
  - 注意：社群 NVFP4 text encoder 9.33 GB 比 jdaln W4A8 6.31 GB 大 3 GB；社群 NVFP4 全套 weights
    15.02 GB 反而比 jdaln INT8+W4A8 13.57 GB 大。
- **A/B/C（1024×1024、8-sigma euler、cfg 1、同 prompt/seed、同 VAE；warmup 後 3 次 median，兩輪順序 A→B→C 與 C→B→A）**：
  | 組 | Diffusion | Text encoder | Weights | Round1 median | Round2 median | 同 seed 輸出 bytes |
  |---|---|---|---:|---:|---:|---:|
  | A jdaln | INT8 ConvRot 7.26 GB | W4A8 6.31 GB | 13.57 GB | 8.12 s (6.34/8.34/8.12) | 8.15 s (8.13/8.27/8.15) | 1,903,447 |
  | B 只換 diffusion | NVFP4 BdB_SR 5.69 GB | W4A8 6.31 GB | 12.00 GB | 8.63 s (6.75/8.63/8.77) | 8.61 s (8.66/8.61/8.39) | 1,909,228 |
  | C 社群全套 | NVFP4 BdB_SR 5.69 GB | NVFP4 encoder 9.33 GB | 15.02 GB | 7.55 s (6.85/7.55/7.60) | 7.40 s (7.40/7.53/7.36) | 1,915,856 |
  - 影像差異（同 prompt/seed）：A vs B mean abs diff 7.37／80.4% 像素 >2／PSNR **24.29 dB**；
    B vs C mean abs 10.5／88.6%／PSNR **23.32 dB**；A vs C mean abs 14.11／93.0%／PSNR **20.64 dB**。
  - 結論：**A（jdaln INT8+W4A8）為預設**（官方、最接近 BF16 品質；作者表 LPIPS 0.057 vs 社群
    BdB_SR 0.136）；C 最快（約 −9% 時間）但多吃 1.45 GB 且品質差異最大；B 最省 1.57 GB 但最慢
    （+6%）且品質較 A 差。兩輪順序反轉後排序一致（C < A < B）。
  - **使用者決定（2026-12-30）：Qwen-Image 2.1 Turbo 維持 A 方案**（jdaln INT8 ConvRot +
    Qwen3-VL 8B W4A8）；社群 NVFP4 diffusion／encoder 檔案僅保留作實驗，不納入正式設定。
  - **清理待辦（標記保留）**：`qwen_image_2.1_turbo_nvfp4_BdB_SR.safetensors`（5.69 GB）、
    `qwen3vl_8b_turbo_nvfp4.safetensors`（9.33 GB）先保留；等所有需要的服務部署完成後，再與其他
    無用檔案一起清除（屆時先列清單確認）。
  - artifacts：`~/Downloads/gb10-workspace/output/bench-qwen21-turbo-ab-20261230.log`、
    `bench-qwen21-turbo-ab-rev-20261230.log`；輸出 `~/Downloads/output/qw21-ab-*.png`。
- **未採用/待辦**：未下載 BF16 diffusion（14.23 GB）；社群 NVFP4 檔案僅實驗用途，不加入 `.env`
  profiles；Node0 mirror 尚未同步新增檔案；`COMFY_IDLE_UNLOAD_MINUTES` 等服務部署完後再調。
- **Native 2K（比例驅動，2026-12-30 補；multiple 修正為 64）**：依使用者決定——不寫死固定像素，
  沿用官方模板 **ResolutionSelector**（aspect_ratio + megapixels + **multiple 64**），以比例輸出；
  先前 multiple 32 造成 16:9 得 2720×1536，改 multiple 64（仍為 32 倍數）即精確重現 Qwen 官方
  native 2K 表（2048×2048／2752×1536／1536×2752），避免硬編像素：
  - base 1MP presets（ResolutionSelector 版，輸出尺寸不變）：1:1 = 1.0 MP → **1024×1024**；
    16:9 = 0.5625 MP → **1024×576**；9:16 = 0.5625 MP → **576×1024**。
  - **native 2K presets**（4.0 MP、multiple 64）：1:1 → **2048×2048**；16:9 → **2752×1536**；
    9:16 → **1536×2752**（與 Qwen 官方表一致；2752=43×64、1536=24×64）。
  - Node1 新工作流：`Qwen-Image-2.1-Turbo-2K-1x1.json`、`-2K-16x9.json`、`-2K-9x16.json`（repo
    `docs/comfyui-workflows/`）；`scripts/comfyui-qwen21.py` 加 `--resolution {1mp,2k}`，尺寸由同一
    ResolutionSelector 公式計算（multiple 64）。
  - 實測（jdaln A 方案 INT8+W4A8，從 Windows）：1:1 2048×2048 **40.18 s**（6,439,403 B）／
    16:9 2752×1536 **38.54 s**（6,112,842 B）／9:16 1536×2752 **38.12 s**（6,944,069 B）；
    輸出尺寸全部正確。Qwen native 2K 不需 4x-UltraSharp upscale。

## 20. 2026-12-30 模型角色分工（使用者確認）

- **Z-Image Turbo NVFP4**：只用於**快速草稿出圖**（1:1 1024×1024、16:9 1024×576、9:16 576×1024；
  可選 4x-UltraSharp 2K upscale redraw 作細節重建）；不承擔語意級修圖。
- **Qwen-Image 2.1 Turbo（A 方案 INT8 ConvRot + W4A8）**：正式出圖（1MP／native 2K 三比例）與
  **圖像編輯／修改**（官方 `image_qwen_image_2_1_turbo_image_edit`、`image_qwen_image_2_1_image_edit`、
  `image_qwen_image_2_1_background_removal` 模板；模型已齊、不需新下載）。Flagship 高解析、文字、
  編輯與透明背景都交給 Qwen。
- **headless edit**：`scripts/comfyui-qwen21.py` 已加 `--mode edit`／`--mode bgremove`（見 §21）。

## 21. 2026-12-30 Qwen-Image 2.1 去背比較：Base 原生模板 vs Turbo

- **目的**：確認 Qwen-Image 2.1 Turbo 是否也能做原生 RGBA 去背；若效果接近，就直接把去背服務掛在
  Turbo 既有流程，不另建非 Turbo 專用工作流。
- **測試條件**：輸入 `angry_broccoli.png`（896×1152）、prompt
  `Remove the background, and output a PNG image`、`resolution=0`（保留輸入尺寸 rounded 32）、
  seed 4242（計時另跑 seed 5555）、相同 VAE `qwen_image_2.1_vae_bf16` 與 Qwen3-VL 8B encoder。
  - Base 原生模板（`image_qwen_image_2_1_background_removal`）：`qwen_image_2.1_int8_convrot`，
    25 steps、CFG 1、euler/simple。
  - Turbo 等價流程（edited turbo dump）：`qwen_image_2.1_turbo_int8_convrot`，8-sigma
    ManualSigmas、CFG 1、euler、QwenImage21Cache。
- **結果**：
  | 指標 | Base（原生模板） | Turbo |
  |---|---:|---:|
  | 輸出 | RGBA 896×1152 | RGBA 896×1152 |
  | 透明像素（alpha<128） | 57.65% | 57.78% |
  | 不透明（alpha>240） | 41.75% | 41.04% |
  | 半透明（128–240） | 0.60% | 1.18% |
  | 檔案大小 | 1,278,343 B | 1,372,222 B |
  | 暖機耗時 | **25.51 s** | **8.63 s**（約 3× 快） |
  | alpha mask IoU（>=128） | — | **0.9953**（base_only 0.16%、turbo_only 0.04%） |
  | alpha mean abs diff／前景 RGB diff | — | 1.06／2.50 |
- **結論／動作**：Turbo 去背與原生 Base 模板幾近等價（mask IoU 99.53%）、快約 3 倍，因此**直接採
  Turbo 去背**，不新增非 Turbo 專用工作流（官方 base 背景移除模板仍在模板庫，必要時可手動用）。
  - UI 工作流：`docs/comfyui-workflows/Qwen-Image-2.1-Turbo-RemoveBackground.json`（repo）＋已安裝
    Node1 `ComfyData/user/default/workflows/`（以官方 Turbo edit 模板為底、prompt 預設去背、resolution 0）。
  - Headless CLI：`scripts/comfyui-qwen21.py` 新增 `--mode {edit,bgremove}`、`--image`（本機檔案
    會自動 `/upload/image` 上傳，或直接給已存在 input 名稱）、`--reference-resolution`（預設 0）；
    bgremove 預設 prompt 為去背指令，輸出 RGBA PNG。Windows 實測：
    `python scripts/comfyui-qwen21.py --mode bgremove --image angry_broccoli.png -o out.png`
    → 896×1152 RGBA、12.54 s（首次含模型載入）、1,280,759 B。
- **後續運維決定（2026-12-30）**：**預設只用 Turbo 去背**；非 Turbo base 模型檔保留在磁碟上（7.26 GB）
  但不常駐／不預設載入，僅作為特殊困難案例的彈性備案；觀察一段時間後再決定是否續留或清理。

## 22. 所有生圖模型統一 preset 規範（2026-12-30 使用者補充）

- **共同必備 1M 三比例**（快速／簡單輸出檢查，所有生圖模型都必須有）：
  - 1:1 = **1024×1024**；16:9 = **1024×576**；9:16 = **576×1024**（皆為 16/32 對齊）。
- **個別模型擴充設定**（先 1M，再 model-specific）：

| 模型 | 1M（必備） | 個別設定 |
|---|---|---|
| Z-Image Turbo NVFP4 | 1024×1024／1024×576／576×1024（UI 三工作流＋`comfyui-zimage.py --size`，已完成） | **upscale to 2K**：1:1 **2048×2048**、16:9 **2048×1152**、9:16 **1152×2048**（4x-UltraSharp net 2×；3 個明確 preset 工作流＋`comfyui-zimage.py --mode upscale`，已完成） |
| Qwen-Image 2.1 Turbo（A 方案） | 1024×1024／1024×576／576×1024（UI 三工作流＋`comfyui-qwen21.py --resolution 1mp`，已完成） | **native 2K**：1:1 **2048×2048**、16:9 **2752×1536**、9:16 **1536×2752**（ResolutionSelector multiple 64；UI 三工作流＋`--resolution 2k`，已完成） |
| FLUX 3 Image Klein（distilled int8） | 1024×1024／1024×576／576×1024（已完成） | **native 2K**：2048×2048／2048×1152／1152×2048；**native 4K**：4096×4096／4096×2304／2304×4096（9 個 T2I preset＋Edit＋Multi-Reference＋`comfyui-flux3.py`，已完成） |
| Ideogram 4.0（NVFP4 pair） | 1024×1024／1024×576／576×1024（已完成） | **FHD（16 對齊，裁 8px 成精確 1080 級）**：1:1 **1088×1088** → 1080×1080、16:9 **1920×1088** → 1920×1080、9:16 **1088×1920** → 1080×1920；**native 2K**：1:1 **2048×2048**、16:9 **2048×1152**、9:16 **1152×2048**（9 個 preset＋`comfyui-ideogram4.py`，已完成） |
| Krea 2 Turbo Style LoRAs（已完成） | 1024×1024／1024×576／576×1024 | **FHD**：1088×1088／1920×1088／1088×1920（裁 8px 成 1080 級）；**native 2K**：2048×2048／2048×1152／1152×2048（共 9 presets；NVFP4 7.67 GB 已部署，encoder 已共用 FLUX3 `qwen3vl_4b_int8_convrot`，9 個官方 style LoRA 已下載） |
| NoobAI-XL 1.1 Epsilon（已完成，自訂） | 1024×1024／1024×576／576×1024 | **SDXL 原生 buckets（64 對齊）**：832×1216（2:3）、1216×832（3:2）、896×1152（3:4）、1152×896（4:3）、1344×768（約16:9）、768×1344（約9:16）；**FHD 輸出（SDXL 原生 base 生成＋4x-UltraSharp 放大＋center crop）**：1080×1080／1920×1080／1080×1920；**不設 native 2K**（已部署 7.105 GB 單檔，12 presets） |
| MOSS-Image（已完成，自訂） | 1024×1024／1024×576／576×1024 | **FHD（16 對齊，裁 8px）**：1088×1088／1920×1088／1088×1920；**native 2K**：2048×2048／2048×1152／1152×2048（共 9 presets；官方 SFT int8 5.41 GB＋qwen3.5_9b_w4a8_gptq 7.34 GB＋flux2-vae_small 0.25 GB 已部署，Apache-2.0） |
| MiniMax H3 Image（已完成，自訂） | 1024×1024／1024×576／576×1024 | **FHD**：1088×1088／1920×1088／1088×1920；**native 2K**：2048×2048／2048×1152／1152×2048；**native 4K**：4096×4096／4096×2304／2304×4096；**native 16MP（官方推薦）**：4096×4096／5472×3072／3072×5472（共 15 presets；NVFP4 已採用為主、w4a8 保留備援；6 steps、CFG 1、euler/simple、prompt expander 預設 ON） |

- 使用者定案順序：**FLUX 3 → Ideogram 4.0 → Krea 2 Turbo Style LoRAs → NoobAI-XL 1.1 Epsilon → MOSS-Image**（MOSS 排在 Krea2/NoobAI 之後）。
- 所有模型都必須同時提供 **1M 三比例**與 **FHD 三比例**（使用者螢幕多為 1080p）；FHD 因 1080 非 16 倍數，支撐 16 對齊的模型用 1088 級生成後裁 8px，NoobAI/SDXL 則用 1M 生成再放大到精確 1080 級。




## 23. 2026-12-30 FLUX 3 Image Klein（distilled int8）部署與驗證

- **下載（Node1 `ComfyData/models/`，sha256 全部符合 HF）**：
  - `diffusion_models/flux3-image-klein-int8-convrot.safetensors` 5,827,874,779 B → `847d8933…`
  - `text_encoders/qwen3vl_4b_int8_convrot.safetensors` 4,858,559,240 B → `32de113c…`
  - `text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors` 6,724,090,780 B → `e5d85a74…`
  - VAE 沿用既有 `flux2-vae.safetensors`。
- **jdaln `.env` profiles**：加入 `flux-3-klein-t2i`、`flux-3-klein-edit`、`flux-3-klein-multi-reference`（只部署 distilled，不安裝 Base profiles）；備份 `.env` 於既有 env 備份目錄。
- **Headless CLI**：`scripts/comfyui-flux3.py`：`--mode t2i|edit|multi-reference`、`--size 1:1|16:9|9:16`、`--resolution 1m|2k|4k`（長邊 1024/2048/4096，multiple 64）、`--upsample/--no-upsample`（預設跟官方一样開 Qwen3.5 9B prompt upsampler）、edit/multi-reference 支援 `--image` 1..10 張與 `--reference-megapixels`（預設 1.0）。
- **Graph**：T2I = 官方 `image_flux3_klein_distilled_t2i`（16 steps、CFG 1、euler/simple、EmptyFlux2LatentImage、Qwen3-VL 4B flux3 text encode、Qwen3.5 9B upsampler）；Edit/Multi = 官方 `image_flux3_klein_distilled_image_edit`＋jdaln Multi-Reference（ReferenceMultiLatent resize 1.0 MP、ConditioningZeroOut、16 steps）。
- **實測（Node1 ComfyUI API）**：
  | 測試 | 輸出 | 耗時 |
  |---|---:|---:|
  | T2I 1M 16:9（upsample on） | 1024×576（1,153,293 B） | 17.23 s（首次含載入） |
  | T2I 2K 16:9 | 2048×1152（4,002,103 B） | 32.31 s |
  | T2I 4K 16:9 | 4096×2304（19,417,629 B） | 133.38 s |
  | Edit（sample portrait，upsample on） | 1376×752（1,257,570 B） | 24.99 s |
  | Multi-Reference（3 sample refs） | 1376×752（1,529,286 B） | 53.98 s |
- **工作流**：9 個 T2I preset（`FLUX3-Klein-Distilled-{1M,2K,4K}-<dims>-<ratio>.json`）＋`FLUX3-Klein-Distilled-Edit.json`＋`FLUX3-Klein-Distilled-MultiReference.json`，已安裝 Node1 `user/default/workflows/` 與 repo `docs/comfyui-workflows/`。
- 注意：API dynamic combo / autogrow 的 flat key 需用點號（例如 `sampling_mode.temperature`、`resolution.megapixels`、`images.image0`）；TextGenerate（非 V2）的參考圖輸入是單一 `image` 而非 `images.*`。

## 24. 2026-12-30 Ideogram 4.0（NVFP4 pair）部署與驗證

- **模型（jdaln profile `ideogram-4-nvfp4`，已加入 `.env`，備份 `.env.bak-20261230-ideogram`）**：
  - `diffusion_models/ideogram4_nvfp4_mixed.safetensors` 5,490,550,037 B sha256 `e7923b4b…`
  - `diffusion_models/ideogram4_unconditional_nvfp4_mixed.safetensors` 5,490,550,037 B sha256 `639e37bd…`
  - VAE 沿用既有 `flux2-vae.safetensors`（336,211,292 B）。
- **共用 text encoder（省下 10.59 GB 下載）**：
  - Ideogram 4 官方 template 期待 `qwen3vl_8b_fp8_scaled.safetensors`（type `ideogram4`，Qwen3-VL-8B 13-layer tap）；既有 Qwen-Image 2.1 的 `qwen3vl_8b_w4a8.safetensors`（6,312,105,364 B，Qwen3-VL-8B w4a8）經實測可被 `CLIPLoader type=ideogram4` 正常載入並輸出一致結果。
  - 已建立**相對 symlink** `ComfyData/models/text_encoders/qwen3vl_8b_fp8_scaled.safetensors -> qwen3vl_8b_w4a8.safetensors`（host 與 container 皆可解析，jdaln profile / UI preset 的預設檔名可直接用，不需要下載 10.59 GB；若未來要換回原生 fp8 encoder，先移除 symlink 再下載）。ComfyUI 實測 `--clip qwen3vl_8b_fp8_scaled.safetensors` 成功出圖。
- **Presets（9 組，16 對齊；`scripts/comfyui-ideogram4.py --list-sizes`）**：
  - 1M：1024×1024／1024×576／576×1024
  - FHD（16 對齊，裁 8px 成精確 1080 級）：1088×1088→1080×1080／1920×1088→1920×1080／1088×1920→1080×1920
  - native 2K（長邊 2048）：2048×2048／2048×1152／1152×2048
- **UI 工作流**：`Ideogram-4.0-NVFP4-{1M,FHD,2K}-<dims>-<ratio>.json` 共 9 個，基於 jdaln「Text to Image (Ideogram v4 NVFP4)」Ours 工作流（含 Ideogram4PromptBuilderKJ；28 steps、ModelSamplingAuraFlow shift 5、CFGOverride 3.0 0.9–1.0、DualModelGuider cfg 7、euler/simple），已安裝 Node1 `user/default/workflows/` 與 repo `docs/comfyui-workflows/`。
- **Headless CLI**：`scripts/comfyui-ideogram4.py`（`--size 1:1|16:9|9:16`、`--resolution 1m|2k|fhd`、`--prompt "@caption.json"`、`--seed`、`--steps` 預設 28、`--clip` 預設 `qwen3vl_8b_w4a8.safetensors`、`--vae` 等），graph 完全鏡射 jdaln Ours NVFP4 工作流。
- **結構化 JSON caption（必須）**：`high_level_description`（選填但強烈建議）、`style_description`（photo 型用 `photo`，非照片用 `art_style`；key 順序固定：aesthetics, lighting, (photo|medium, art_style), medium, color_palette）、`compositional_deconstruction` {background, elements}。元素 `type:"text"` 時 key 順序 `type,bbox,text,desc,color_palette`；**bbox 格式為 `[y_min,x_min,y_max,x_max]` 正規化 0–1000，origin top-left**（先前誤用 [x,y,x,y] 會變直排／錯位）。`color_palette` 用大寫 `#RRGGBB`。純文字 prompt 容易觸發 safety filter，範本見 `docs/comfyui-workflows/ideogram4-caption-zh-en-slide.json`。
- **實測（seed 42、28 steps、jdaln Ours NVFP4 graph）**：
  | preset | 輸出 | 耗時 |
  |---|---:|---:|
  | 1m 16:9（w4a8 首次） | 1024×576 | 30.67 s |
  | 1m 16:9（symlink encoder，fhd 測試前） | 1024×576 | 28.56 s |
  | 1m 1:1 | 1024×1024 | 52.11 s |
  | 1m 9:16 | 576×1024 | 26.97 s |
  | fhd 16:9 | 1920×1088 | 105.45 s |
  | fhd 1:1 | 1088×1088 | 62.54 s |
  | fhd 9:16 | 1088×1920 | 105.68 s |
  | 2k 16:9 | 2048×1152 | 124.15 s |
  | 2k 1:1 | 2048×2048 | success（server metadata 2048×2048） |
  | 2k 9:16 | 1152×2048 | 123.72 s |
  - 1M 16:9 視覺確認：繁體中文「年度技術回顧」＋英文「ANNUAL TECHNOLOGY REVIEW 2026」可讀、位置正確（結構化 JSON 修正後）。
- **授權**：Ideogram 4 Non-Commercial（模型卡）；商業用途需另行確認授權。

## 25. 後續模型規劃（2026-12-30 討論定案，尚未部署）

- 順序：**Krea 2 Turbo Style LoRAs → NoobAI-XL 1.1 Epsilon → MOSS-Image**。
- **Krea 2 Turbo**：jdaln 原生 profile；NVFP4 `krea2_turbo_nvfp4` 7.67 GB 優先（另有 fp8_scaled 13.14 GB／jdaln `krea-2-turbo-styleloras` 21 GB）；9 個官方 style LoRA（4.22 GB）+ VAE；text encoder Qwen3-VL-4B 可能可共用 FLUX 3 的 `qwen3vl_4b_int8_convrot.safetensors`（待測）；diffusion 不可跨模型共用。
- **NoobAI-XL 1.1 Epsilon**：自訂部署（jdaln 無 profile），HF 單檔 7.105 GB（Fair AI Public License 1.0-SD＋禁止商業化）；無官方 NVFP4（社群只有 FP8／GGUF）；presets = 1M×3 ＋ SDXL 原生 6 buckets（832×1216／1216×832／896×1152／1152×896／1344×768／768×1344）＋ FHD 放大×3（1M 生成＋4x-UltraSharp 至 1080×1080／1920×1080／1080×1920）；不設 native 2K。
- **MOSS-Image**：OpenMOSS 5B、Apache-2.0、LLTB 長文本強（中文長文渲染 92.4%、整體 96.3%）；jdaln 無 profile 但 ComfyUI 0.46.2 已有 core templates（`image_moss_image_t2i` 等）；官方 `moss_image_sft_int8_convrot` 5.41 GB＋`qwen3.5_9b_w4a8_gptq` 7.34 GB＋`flux2-vae_small` 0.25 GB（合計 ~13 GB）；官方無 NVFP4（社群有 `BennyDaBall/MOSS-Image-SFT-NVFP4` 4.49 GB）；presets = 1M×3 ＋ FHD×3（1088 級裁 8px）＋ native 2K×3（共 9）。


## 26. 2026-12-30 Krea 2 Turbo NVFP4 + Style LoRAs 部署與驗證

- **下載（Node1，sha256 全部符合 HF）**：
  - `diffusion_models/krea2_turbo_nvfp4.safetensors` 7,673,668,448 B sha256 `61527003b2d53705…`
  - `vae/qwen_image_vae.safetensors` 253,806,246 B sha256 `a70580f0213e6796…`
  - 9 個官方 style LoRA（`loras/krea2_{darkbrush,dotmatrix,kidsdrawing,neondrip,rainywindow,retroanime,softwatercolor,sunsetblur,vintagetarot}.safetensors`，各 469,291,992 B，sha 全部 MATCH）
  - 合計新增約 12.15 GB；未下載官方 fp8 encoder（5.24 GB）與 fp8_scaled diffusion（13.14 GB）。
- **共用 text encoder 驗證成功**：FLUX 3 既有的 `qwen3vl_4b_int8_convrot.safetensors`（4.86 GB，Qwen3-VL-4B int8 convrot）可被 `CLIPLoader type=krea2` 正常載入；已建相對 symlink `ComfyData/models/text_encoders/qwen3vl_4b_fp8_scaled.safetensors -> qwen3vl_4b_int8_convrot.safetensors`，以 `--clip qwen3vl_4b_fp8_scaled.safetensors` 實測成功（含 prompt enhancer），相容 jdaln 預設檔名並省下 5.24 GB。若未來要換原生 fp8 encoder，先移除 symlink 再下載。
- **jdaln `.env`**：備份 `.env.bak-20261230-krea2`，加入 profile `krea-2-turbo-nvfp4`（因 encoder/VAE 已存在/symlink，bootstrap 不需再下載）；**未啟用 `krea-2-turbo-styleloras`**（會額外拉 fp8_scaled 13.14 GB），9 個 LoRA 以手動下載方式放在 `models/loras/`。
- **Presets（9 組；`scripts/comfyui-krea2.py --list-sizes`）**：
  - 1M：1024×1024／1024×576／576×1024
  - FHD（16 對齊，裁 8px 成 1080 級）：1088×1088／1920×1088／1088×1920
  - native 2K（長邊 2048）：2048×2048／2048×1152／1152×2048
- **Headless CLI**：`scripts/comfyui-krea2.py`（`--size 1:1|16:9|9:16`、`--resolution 1m|fhd|2k`、`--style <9 styles>` 或 `--lora krea2_*.safetensors`、`--lora-strength` 預設 0.8（jdaln Ours template；官方 Comfy 表建議 1.0）、`--refine-prompt/--no-refine-prompt` 預設 ON、`--max-length 512`、`--seed`、`--steps 8`、`--clip` 預設 `qwen3vl_4b_int8_convrot.safetensors`、`--vae` 等）。Graph 鏡射 jdaln「Text to Image (Krea 2 Turbo Style LoRA)」：UNETLoader→LoraLoaderModelOnly→KSampler(8 steps, CFG 1, euler/simple)、CLIPTextEncode + ConditioningZeroOut、EmptyLatentImage、TextGenerate prompt enhancer（同一顆 Qwen3-VL-4B，system prompt 與 jdaln template 逐字一致，flat key 用 `sampling_mode.*`）、trigger word 以 `", "` 接在 prompt 後方。
- **官方 style LoRA / trigger / 建議 strength（均 1.0；jdaln template default 0.8）**：
  - `darkbrush` = `monochrome ink wash style`；`dotmatrix` = `monochrome stippling style`；`kidsdrawing` = `naive expressive sketch style`；`neondrip` = `textured abstract style`；`rainywindow` = `rainy window style`；`retroanime` = `purple retro anime style`；`softwatercolor` = `art deco watercolor style`；`sunsetblur` = `ethereal motion blur style`；`vintagetarot` = `vintage tarot style`。
- **UI 工作流**：`Krea-2-Turbo-{1M,FHD,2K}-<dims>-<ratio>.json` 共 9 個（基於 jdaln Ours NVFP4 template，NVFP4 model、encoder 指向 symlink 名 `qwen3vl_4b_fp8_scaled.safetensors`、預設啟用 `krea2_darkbrush.safetensors` strength 0.8 與 trigger `monochrome ink wash style`、ResolutionSelector multiple 64），已安裝 Node1 `user/default/workflows/` 與 repo。
- **實測（seed 42，8 steps）**：
  - 1M 16:9 retroanime（raw prompt、no refine）1024×576、758,868 B、**19.81 s**（首次含模型載入）。
  - 1M 16:9 softwatercolor（refine prompt ON、symlink encoder）1024×576、1,096,642 B、**21.43 s**；畫面確認水彩風格明顯。
  - FHD 16:9（retroanime、raw）1920×1088、2,351,374 B、**36.57 s**。
  - native 2K 16:9（retroanime、raw）2048×1152、2,669,466 B、**35.55 s**。
- **授權**：Krea 2 Community License（HF gated，下載使用 `.env` 的 HF_TOKEN）。


## 27. 2026-12-30 NoobAI-XL 1.1 Epsilon（自訂 SDXL checkpoint）部署與驗證

- **下載**：`ComfyData/models/checkpoints/NoobAI-XL-v1.1.safetensors` 7,105,349,958 B sha256 `6681e8e4b134c81f…`（HF `Laxhar/noobai-XL-1.1`，符合）。jdaln v1.3.0 無 SDXL/NoobAI profile；自訂部署、無 NVFP4（官方 fp16 單檔約 7.1 GB）。
- **授權**：Fair AI Public License 1.0-SD＋NoobAI 共同條款，**禁止商業化（包含生成成品）**；衍生模型需開源。
- **Headless CLI**：`scripts/comfyui-noobai.py`：
  - `--resolution 1m|sdxl|fhd`、`--size 1:1|16:9|9:16|3:2|2:3|4:3|3:4`
  - 1M：1024×1024／1024×576／576×1024
  - SDXL native buckets：1:1 1024×1024、16:9 1344×768、9:16 768×1344、3:2 1216×832、2:3 832×1216、4:3 1152×896、3:4 896×1152
  - FHD 輸出：SDXL 原生 base（1:1 1024×1024／16:9 1344×768／9:16 768×1344）→ 4x-UltraSharp 4x → ImageScale(lanczos, crop=center) → 精確 1080×1080／1920×1080／1080×1920
  - 取樣：Euler a（`euler_ancestral`）／normal、28 steps、CFG 5.5；預設前置官方品質詞 `masterpiece, best quality, newest, absurdres, highres, safe, ` 與官方負面詞（可用 `--no-quality-prefix`／`--negative` 覆寫）
  - LoRA stack：`--lora name.safetensors[:strength]` 可重複；使用 ComfyUI 原生 `LoraLoader`（model+clip）；UI 工作流中也內建 bypassed（mode 4）`LoraLoader`，Ctrl+B 啟用後選 LoRA 即可。
- **UI 工作流**：12 個（`NoobAI-XL-1.1-1M-*` ×3、`NoobAI-XL-1.1-SDXLNative-*` ×6、`NoobAI-XL-1.1-FHD-*` ×3），已安裝 Node1 `user/default/workflows/`（含其餘模型共 57 個）與 repo `docs/comfyui-workflows/`。
- **實測（seed 42，tag prompt，28 steps CFG 5.5）**：
  | 測試 | 輸出 | 耗時／備註 |
  |---|---:|---|
  | 1m 1:1（首次含載入） | 1024×1024（1,214,891 B） | 15.52 s |
  | 1m 16:9 | 1024×576（644,601 B） | 6.91 s |
  | 1m 9:16 | 576×1024（779,870 B） | 6.88 s |
  | sdxl 2:3 | 832×1216（1,367,684 B） | 11.57 s |
  | sdxl 16:9 | 1344×768（1,450,051 B） | 11.56 s |
  | fhd 16:9（初版 base 1024×576） | 1920×1080 | 12.20 s |
  | fhd 1:1 | 1080×1080（1,329,377 B） | 20.47 s |
  | fhd 9:16（初版 base 576×1024） | 1080×1920 | 12.02 s |
  | fhd 16:9 v2（base 1344×768、crop=center） | 1920×1080（2,634,428 B） | 19.82 s；畫面細節明顯較好 |
  | fhd 9:16 v2（base 768×1344、crop=center） | 1080×1920（2,143,612 B） | 19.91 s |
  - 1M 1:1 與 FHD 16:9 v2 視覺確認二次元角色畫風正常；FHD 以 SDXL 原生 16:9／9:16 bucket 為 base 再放大優於 1024×576／576×1024 base。
- **注意**：實際 Illustrious／NoobAI 社群 LoRA 尚未下載測試，待使用者提供或選定 LoRA 後驗證相容性。


## 28. 2026-12-30 MOSS-Image SFT int8（自訂部署）與驗證

- **下載（Node1，sha256 全部符合 HF Comfy-Org/MOSS-Image）**：
  - `diffusion_models/moss_image_sft_int8_convrot.safetensors` 5,413,698,958 B sha256 `b4d1475bc7eeffd7…`
  - `text_encoders/qwen3.5_9b_w4a8_gptq.safetensors` 7,343,591,088 B sha256 `4cc6a1543ad20618…`
  - `vae/flux2-vae_small.safetensors` 249,521,340 B sha256 `d8d52ba036475f5f…`
  - jdaln v1.3.0 無 MOSS profile；ComfyUI 0.46.2 已內建 core templates（`image_moss_image_t2i` 等）；未更動 `.env`。
  - 官方無 NVFP4（社群有 BennyDaBall/MOSS-Image-SFT-NVFP4 4.49 GB，未採用）；官方 int8_convrot 5.41 GB 已符合 memory-first。授權 Apache-2.0（商用友善）。
- **Headless CLI**：`scripts/comfyui-moss.py`：
  - `--size 1:1|16:9|9:16`、`--resolution 1m|fhd|2k`
  - Presets（9）：1M 1024×1024／1024×576／576×1024；FHD 16 對齊 1088×1088／1920×1088／1088×1920（裁 8px → 1080 級）；native 2K 2048×2048／2048×1152／1152×2048。
  - `--prompt`、`--negative`（預設官方 `nsfw, worst quality, bad anatomy, watermark, jpeg artifact`）、`--enhancer/--no-enhancer`（預設 ON，與 core template 相同；用 JSON layout 時建議 `--no-enhancer` 避免被改寫）、`--enhancer-seed 0`、`--max-length 4096`、`--slg`（預設關閉）、`--seed`、`--steps 25`、`--cfg 2.5`、`--sampler er_sde`、`--scheduler simple`。
- **Graph**：鏡射 core `image_moss_image_t2i`：UNETLoader（SFT int8_convrot）→ KSampler（er_sde/simple、25 steps、CFG 2.5；template 快速設定；官方為 50 steps／CFG 3／Euler）→ VAEDecode；CLIPLoader type `moss_image`（`qwen3.5_9b_w4a8_gptq.safetensors`）同時供文字編碼與 prompt enhancer；TextGenerate prompt enhancer 使用 template 的 8398 字 system prompt（逐字一致），flat key 使用 `sampling_mode.*`；`--slg` 時加 `SkipLayerGuidanceDiTSimple`（double_layers 空、single_layers `22`、start 0.0、end 0.5），對應 template SLG 開關。
- **UI 工作流**：`MOSS-Image-SFT-{1M,FHD,2K}-<dims>-<ratio>.json` 共 9 個（基於 core template，保留 prompt enhancer 預設 ON、SLG OFF、ResolutionSelector multiple 16），已安裝 Node1 `user/default/workflows/`（目前共 66 個）與 repo。
- **實測（seed 42，raw prompt 25 steps CFG 2.5 er_sde/simple）**：
  | preset | 輸出尺寸 | 耗時 |
  |---|---:|---:|
  | 1m 16:9（raw，首次含載入） | 1024×576（291,370 B） | 17.28 s |
  | 1m 16:9（enhancer ON，中文短 prompt） | 1024×576（366,944 B） | 19.74 s |
  | 1m 1:1 | 1024×1024（493,551 B） | 24.68 s |
  | 1m 9:16 | 576×1024（249,103 B） | 13.09 s |
  | fhd 16:9 | 1920×1088（1,002,206 B） | 66.18 s |
  | fhd 1:1 | 1088×1088（455,447 B） | 28.06 s |
  | fhd 9:16 | 1088×1920（960,360 B） | 67.10 s |
  | 2k 16:9 | 2048×1152（1,358,938 B） | 79.40 s |
  | 2k 1:1 | 2048×2048（1,400,822 B） | 173.31 s |
  | 2k 9:16 | 1152×2048（1,187,578 B） | 80.52 s |
  - 視覺確認：1M 16:9 以英文 raw prompt 要求繁體中文「年度技術回顧」＋英文副標「ANNUAL TECHNOLOGY REVIEW 2026」，文字完全正確、版面簡潔；中文短 prompt 經 enhancer 自動擴寫後同樣正確輸出兩行文字。2K 1:1 約 4.19MP 在官方外推上限附近，耗時較長（173 s），其餘 FHD/2K 16:9 約 66–80 s。


## 29. 2026-12-30 MiniMax H3 Image 部署、量化 A/B 與 15 presets

- **模型與共用**：
  - 下載 `diffusion_models/minimax_h3_image_pruned_w4a8.safetensors` 12,549,794,530 B sha256 `517cc19b85348386…`（HF 符合，jdaln Ours 預設）。
  - 下載 `diffusion_models/minimax_h3_image_pruned_nvfp4.safetensors` 12,537,595,250 B sha256 `62006e3974873e34…`（官方 NVFP4，供 A/B）。
  - 下載 `vae/minimax_h3_image_vae_fp16.safetensors` 1,168,505,312 B sha256 `d80e9c2e5cfc9844…`（HF 符合）。
  - 共用既有 `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` 15.69 GB（MiniMax H3 影片 profiles 已有；symlink `qwen3vl_32b_minimax_h3_int8_convrot.safetensors ->`）、`text_encoders/qwen3.5_9b_w4a8_gptq.safetensors` 7.34 GB（MOSS-Image 同檔，sha `4cc6a154…` 相同，作 prompt expander）、`input/vintage_yellow_taxi.png`（edit sample）。
  - 建相對 symlink `diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors -> minimax_h3_image_pruned_w4a8.safetensors`（core template 的 int8 檔名）。
  - `.env` 備份 `.env.bak-20261230-h3img`；新增 profiles `minimax-h3-image-t2i`、`minimax-h3-image-edit`（Node1 active profile 共 24 個）。
- **Headless CLI**：`scripts/comfyui-h3image.py`：
  - Presets（5 層 × 3 比例 = 15）：1M（1024×1024／1024×576／576×1024）；FHD 16 對齊（1088×1088／1920×1088／1088×1920，裁 8px → 1080 級）；native 2K 長邊 2048（2048×2048／2048×1152／1152×2048）；native 4K 長邊 4096（4096×4096／4096×2304／2304×4096）；native 16MP 官方推薦（4096×4096／5472×3072／3072×5472）。
  - Graph 鏡射 jdaln「Text to Image (MiniMax H3 Image)」：UNETLoader → optional LoraLoaderModelOnly → KSampler（6 steps、CFG 1、euler/simple；負面 ConditioningZeroOut 不讀）；CLIPLoader type=minimax（Qwen3-VL-32B）＋VAE → MiniMaxH3ImageConditioning（prompt/width/height → positive + latent）；prompt expander 用 TextGenerateV2（Qwen3.5 9B w4a8、thinking=True、max_length=8192、task prompt 15,823 字以 `{input text}` 替換用戶 prompt、system prompt 326 字逐字一致）→ JsonExtractString key=expanded_caption；`--no-enhancer` 直接使用 raw prompt（精確文字/layout 時建議）；`--slg` 未使用（H3 Image 模板無 SLG）。
- **UI 工作流**：`MiniMax-H3-Image-{1M,FHD,2K,4K,16MP}-<dims>-<ratio>.json` 共 15 個＋jdaln `MiniMax-H3-Image-Edit.json`（edit 模板原樣，未做 API smoke），已安裝 Node1 user workflows（累計 82 個）與 repo。
- **實測（w4a8、seed 42、raw prompt、無 enhancer）**：
  | preset | 1:1 | 16:9 | 9:16 |
  |---|---:|---:|---:|
  | 1M | 1024×1024 4.83 s | 1024×576 19.86 s（首次含載入） | 576×1024 3.72 s |
  | FHD | 1088×1088 5.29 s | 1920×1088 7.92 s | 1088×1920 7.95 s |
  | 2K | 2048×2048 15.15 s | 2048×1152 8.37 s | 1152×2048 8.54 s |
  | 4K | 4096×4096 62.94 s | 4096×2304 32.21 s | 2304×4096 32.39 s |
  | 16MP | 4096×4096 62.40 s | 5472×3072 62.64 s | 3072×5472 61.80 s |
  - FHD 16:9 enhancer ON（中文短 prompt）：60.33 s（prompt expander thinking 約佔 52 s），輸出仍正確渲染「年度技術回顧」＋英文副標；raw prompt 亦正確。
- **w4a8 vs NVFP4 A/B（seed 42、raw prompt、no enhancer、同一台 Node1）**：
  | preset | w4a8 | NVFP4 | NVFP4 加速 |
  |---|---:|---:|---:|
  | FHD 16:9 | 7.92 s | 6.28 s | −20.7% |
  | 2K 16:9 | 8.37 s | 6.73 s | −19.6% |
  | 2K 1:1 | 15.15 s | 11.96 s | −21.1% |
  | 4K 16:9 | 32.21 s | 25.00 s | −22.4% |
  | 4K 1:1 | 62.94 s | 48.18 s | −23.5% |
  | 16MP 16:9 | 62.64 s | 47.96 s | −23.4% |
  - NVFP4 全面約快 **20–23%**、檔案略小（12.538 vs 12.550 GB）；1M 16:9 NVFP4 5.23 s（暖機）。視覺上兩者在此繁中簡報題目皆正確清晰；**2026-12-30 決定：MiniMax H3 Image 採用 NVFP4 為主**。`scripts/comfyui-h3image.py` 預設與 15 個 T2I UI preset＋Edit 工作流已改指向 `minimax_h3_image_pruned_nvfp4.safetensors`；w4a8 保留磁碟作 fallback，可用 `--unet minimax_h3_image_pruned_w4a8.safetensors` 選用。
- **授權**：MiniMax H3-Image Community License（第三方報導有地域限制（美／歐／英／韓），商用前需確認）。


### 2026-12-30 影片模型設定決定（尚未部署影片權重）
- **MiniMax H3 影片**：核心 `minimax-h3-ref2v`＋`minimax-h3-i2v-turbo`＋`minimax-h3-t2v`＋`minimax-h3-i2v`（base），另加 `minimax-h3-easy`（長影片拼接）；`minimax-h3-easy`、`minimax-h3-ref2v` 與 `ltx-2.5-latent-upscale` 原本已在 active profiles 且資產齊全；`minimax-h3-t2v`/`i2v`/`i2v-turbo` 已加入 `.env`（assets 已存在；補下載 `input/transparent_rgb_gaming_mouse.png`）。`ltx-2.5-latent-upscale` 3/3 資產存在（2× 補解析度並保留音軌）。
- **Wan Animate 2**：核准 `wan-animate-2-distilled`（25 GB，396 s）＋`wananimate-preprocess`（2 GB，185 s）；profiles 已加入 `.env`，資產尚未下載。
- **LTX-2.5**：`ltx-2.5-distilled-nvfp4` 為主力第一順位（38 GB，尚待下載；gated 需 HF 授權）；Wan 2.2 風格 LoRA 路線尚待部署。
- `.env` 備份 `.env.bak-20261230-video-profiles`，目前 29 個 active profiles。


## 30. 2026-12-31 影片模型部署（第一波：LTX-2.5 NVFP4、Wan Animate 2、Wan 2.2、MiniMax H3 影片）

- **`.env`**：備份 `.env.bak-20261231-video-active`，加入 `ltx-2.5-distilled-nvfp4`、`wan2.2-t2v-bundled`、`wan2.2-i2v-bundled`（active profiles 共 32 個）。影片 profile 清單：`ltx-2.5-latent-upscale`、`ltx-2.5-distilled-nvfp4`、`minimax-h3-t2v`/`i2v`/`i2v-turbo`/`ref2v`/`easy`、`wan-animate-2-distilled`、`wananimate-preprocess`、`wan2.2-t2v-bundled`/`wan2.2-i2v-bundled`。
- **下載完成（2026-12-31 01:48:16 ALL_VIDEO_DONE，下載鏈 `/tmp/dl_video_sequence.py`）**：
  - LTX-2.5 NVFP4：`ltx-2.5-22b-distilled-transformer-nvfp4.safetensors` 18,721,548,408 B、`gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors` 15,372,969,374 B、`gemma4_e2b_it_int8_convrot.safetensors` 5,199,997,904 B、`ltx-2.5-audio-vae-bf16.safetensors` 364,866,540 B（video VAE 與 spatial upscaler 既有）。
  - Wan Animate 2：`wan_animate_2_distill_int8_convrot.safetensors` 16,653,175,528 B、`umt5_xxl_fp8_e4m3fn_scaled.safetensors` 6,735,906,897 B、`clip_vision_h.safetensors` 1,264,219,396 B、`vitpose-l-wholebody.onnx` 1,234,579,166 B、`yolov10m.onnx` 61,659,339 B、`sam2.1_hiera_base_plus.safetensors` 323,474,320 B、input `ref_doll_realistic.png` 1,457,347 B / `drive_doll_street_dance.mp4` 660,559 B。
  - Wan 2.2：T2V/I2V 各 high/low noise fp8 4 檔各 14,293,923,632／14,294,742,832 B；4 個 Lightx2V 4-step LoRA 各 1,226,977,424 B；`wan_2.1_vae.safetensors` 253,815,318 B；i2v sample `video_wan2_2_14B_i2v_input_image.jpg` 728,760 B；UMT5/detection 共用。
  - 另外補進 input：`transparent_rgb_gaming_mouse.png`、`example.png`、`neon_cyborg_portrait.png`、`robot_hand_energy.png`、`robot_hand.png`、`vintage_yellow_taxi.png`。
- **LTX-2.5 NVFP4 工作流**：jdaln 只有 T2V 的 NVFP4 副本；本次另建 `LTX-2.5-I2V-NVFP4.json`、`LTX-2.5-FLF2V-NVFP4.json`（從 core template 複製，UNETLoader 與外層 promoted 值改指 NVFP4 transformer）＋`LTX-2.5-T2V-NVFP4.json`（jdaln 原 NVFP4 副本），已安裝 Node1 user workflows 與 repo。
- **LTX-2.5 NVFP4 smoke（jdaln `wf_smoke.py`，Node1 ComfyUI）**：
  | 工作流 | 結果 | 耗時 | 輸出 |
  |---|---|---:|---|
  | T2V（jdaln `ltx-2.5-distilled-nvfp4` lane） | PASS | 105 s | `LTX_2.5_t2v_00001_.mp4`（最低可用記憶體 68.8 GiB） |
  | I2V（`LTX-2.5-I2V-NVFP4.json`） | PASS | 95 s | `LTX-2.5_i2v_00001_.mp4` |
  | FLF2V（`LTX-2.5-FLF2V-NVFP4.json`） | PASS | 105 s | `ltx2.5_flf2v_00001_.mp4` |
- **影片 model smoke 批次（2026-12-31 完成，9/10 PASS；log `~/Downloads/gb10-workspace/output/video-smoke-20261231.log`、report `/tmp/lane_report.json`）**：
  | Lane | 結果 | 耗時 | 最低可用記憶體 | 輸出 |
  |---|---|---:|---:|---|
  | `ltx-2.5-distilled-nvfp4` (T2V) | PASS | 105 s | 68.8 GiB | `LTX_2.5_t2v_00001_.mp4` |
  | `LTX-2.5-I2V-NVFP4.json` | PASS | 95 s | — | `LTX-2.5_i2v_00001_.mp4` |
  | `LTX-2.5-FLF2V-NVFP4.json` | PASS | 105 s | — | `ltx2.5_flf2v_00001_.mp4` |
  | `wan2.2-t2v-bundled` | PASS | 558 s | 66.0 GiB | `ComfyUI_00001_.mp4` |
  | `wan2.2-i2v-bundled` | PASS | 567 s | 65.9 GiB | `Wan2.2_i2v_00001_.mp4` |
  | `minimax-h3-t2v` | PASS | 280 s | 67.3 GiB | `MiniMax_H3_00001_.mp4` |
  | `minimax-h3-i2v` | PASS | 276 s | 66.6 GiB | `MiniMax_H3_00002_.mp4` |
  | `minimax-h3-ref2v` | PASS | 305 s | 66.0 GiB | `MiniMax_H3_00003_.mp4` |
  | `minimax-h3-i2v-turbo` | PASS | 135 s | 65.8 GiB | `MiniMax_H3_00004_.mp4` |
  | `minimax-h3-easy` | PASS | 245 s | 65.6 GiB | `H3Seg_Regular_00001_.mp4` |
  | `wan-animate-2-distilled` | PASS | 396 s | 66.3 GiB | `ComfyUI_00002_.mp4`、`ComfyUI_00003_.mp4` |
  | `ltx-2.5-latent-upscale` | PASS | 145 s | 92.7 GiB | `LTX2.5_upscaled_00001_.mp4` |
  | `wananimate-preprocess`（node example） | FAIL（已知） | 0 s | 107.1 GiB | 無 |
  - `wananimate-preprocess` 失敗原因：`WanAnimate_native_example_01.json` 是舊版 Wan 2.2 Animate 14B node example，硬編 Windows 路徑 `WanVideo\2_2\...` 且要求本機沒下載的 `Wan2_2-Animate-14B_high_fp8_e4m3fn_native_KJ.safetensors`（jdaln docs 已註明此 example 需在 GUI 重新選檔）；其 detection/preprocess 模型本身已下載齊全（ViTPose/YOLOv10m/SAM2），**不影響 Wan Animate 2**——`wan-animate-2-distilled` 直接吃驅動影片，smoke PASS。
  - 各 lane 皆一次只跑一個、自動 free models；最低可用記憶體 65.6–92.7 GiB（GB10 121.7 GiB 總量），符合 jdaln「run these one at a time」原則。


## 31. 待啟用規劃：ACE Music V1 Flash（等 jdaln 升級 ComfyUI ≥0.50）

- **2026-12-31 決定**：ACE Music V1 Flash 延後部署，等 jdaln 升級到 **ComfyUI ≥0.50**（Flash 節點自 0.49.0 起；Flash+YuE2 Text to Music／Music Cover 模板需 0.50.0+）後再說。
- 現況：jdaln v1.3.0 綁 ComfyUI 0.46.2，沒有 Flash profile／模板；現有純音樂替代為 `ace-step-1.5-core`（14 GB、40 s、Apache-2.0）與 `yue2`／`yue2-cover`（13 GB、45–50 s、CC BY-NC）。
- 未來升級後規劃：ACE Music V1 Flash 單檔 `ace_music_v1_flash_int8_convrot.safetensors` 6.92 GB（Comfy-Org，非 gated）＋YuE2 既有資產（`yue2_3b_*`、`sheetsage2_bf16`）；定位完整歌曲（10 分鐘／30 語言／48 kHz stereo）／器樂（歌詞留空）／翻唱（Flash+YuE2＋SheetSage2 ABC 樂譜）。授權：ACE Music v1 Flash Community License（商用營收門檻／需標示）；YuE2 為 CC BY-NC 4.0（商用前確認）。

## 32. 2026-12-31 影片自訂 preset 工作流（Wan 2.2／MiniMax H3／Wan Animate 2，24 個）

- **依 2026-12-31 使用者決定**：影片模型也比照生圖模型建立固定命名的自訂工作流，放在 Node1 `ComfyData/user/default/workflows/`（左側 **Workflows** 面板直接開啟）與 repo `docs/comfyui-workflows/`；jdaln 原始 Ours/core 模板仍留在 **Template Browser**，不受影響。安裝後 user workflows **85 → 109 個 JSON**（含 Ideogram caption 範本）。
- **共同設定**：全部由 jdaln/core 原始模板複製，只改解析度／比例（與 `SaveVideo` 輸出 prefix），其餘模型檔、steps、LoRA、取樣器、seed、prompt 皆與模板相同。每個模型提供 **480p 級（約 0.4 MP）× 1:1（640×640）／16:9／9:16** 三比例；長度維持模板預設：Wan 2.2 與 MiniMax H3 為 **5 s**（MiniMax H3 24 fps＋立體音訊；Wan 2.2 16 fps 無音訊），MiniMax H3 Easy 為 **10 s（5+5 s 兩段）**，Wan Animate 2 為 **81 frames**（依 driving video fps，範例 30 fps ≈2.7 s、無音訊）。
- **各模型 preset 與修改點**：

| 模型／模式 | 比例與輸出尺寸 | 檔名（repo `docs/comfyui-workflows/`＋Node1 已安裝） |
|---|---|---|
| Wan 2.2 T2V | 16:9 **832×480**、9:16 **480×832**、1:1 **640×640** | `Wan2.2-T2V-480p-{832x480-16x9,480x832-9x16,640x640-1x1}.json` |
| Wan 2.2 I2V | 同上 | `Wan2.2-I2V-480p-{832x480-16x9,480x832-9x16,640x640-1x1}.json` |
| MiniMax H3 T2V | 16:9 **864×480**、9:16 **480×864**、1:1 **640×640** | `MiniMax-H3-T2V-480p-{864x480-16x9,480x864-9x16,640x640-1x1}.json` |
| MiniMax H3 I2V | 同上 | `MiniMax-H3-I2V-480p-{864x480-16x9,480x864-9x16,640x640-1x1}.json` |
| MiniMax H3 I2V Turbo（8-step） | 同上 | `MiniMax-H3-I2V-Turbo-480p-{864x480-16x9,480x864-9x16,640x640-1x1}.json` |
| MiniMax H3 Ref2V | 同上 | `MiniMax-H3-Ref2V-480p-{864x480-16x9,480x864-9x16,640x640-1x1}.json` |
| MiniMax H3 Easy（10 s 兩段） | 同上 | `MiniMax-H3-Easy-480p-{864x480-16x9,480x864-9x16,640x640-1x1}.json` |
| Wan Animate 2 distilled | 16:9 **832×480**、9:16 **480×832**、1:1 **640×640** | `Wan-Animate-2-480p-{832x480-16x9,480x832-9x16,640x640-1x1}.json` |

  - **Wan 2.2 T2V**：subgraph outer node 無數值，改內層 `EmptyHunyuanLatentVideo` 的 width/height（640×640 → preset 尺寸）；duration 仍 5 s（`floor(a*b)+1` → 81 frames）。
  - **Wan 2.2 I2V**：外層 subgraph node widget（`[prompt,width,height,duration,seed,...]`）與內層 `WanImageToVideo` width/height 同步改；維持模板預設輸入圖 `video_wan2_2_14B_i2v_input_image.jpg`。
  - **MiniMax H3 T2V／I2V／I2V Turbo**：外層 `ResolutionSelector` 設為對應 aspect_ratio、megapixels **0.4**、multiple **32**（輸出 864×480／480×864／640×640）；外層 subgraph node 與內層 `MiniMaxH3ImageToVideo` 的 width/height 預設值同步更新。I2V/Turbo 保留模板 `ImageScaleToTotalPixels` 1.0 MP 輸入縮放與預設輸入圖 `transparent_rgb_gaming_mouse.png`。
  - **MiniMax H3 Ref2V**：`ResolutionSelector` 透過 links 控制 `MiniMaxH3ReferenceToVideo` 的 width/height；duration 5 s → length 124，其餘（最多 9 圖／3 影片／3 音訊參考、取樣器）與模板相同。
  - **MiniMax H3 Easy**：`MiniMaxH3EasyContextSegments` 設 `resolution=480P`、`aspect_ratio` 改三比例（Easy 的選項是無後綴 `1:1`／`16:9`／`9:16`，與 ResolutionSelector 的 `(Square)`／`(Widescreen)` 標籤不同），並同步 width/height 欄位；維持 10 s、`segment_seconds="5,5"` 兩段。
  - **Wan Animate 2**：原模板外層 width/height 預設為 **482×854**（9:16 級非標準尺寸，不是文件常寫的 832×480），本次三比例明確設為 832×480／480×832／640×640；同步更新 active 節點 261、bypassed 重複節點 603，以及兩個同名 `Motion Transfer (Wan Animate 2 Distilled)` subgraph 內的 `WanAnimate2ToVideo`／`ResizeImageMaskNode` 預設值；維持 81 frames 與模板輸入 `ref_doll_realistic.png`／`drive_doll_street_dance.mp4`。
  - 每個 preset 的 `SaveVideo` filename prefix 改為可辨識名稱（例如 `video/minimax-h3-t2v-480p-9x16`、`video/wan2.2-t2v-480p-16x9`），方便區分輸出。
  - **Headless CLI**：新增 `scripts/comfyui-video.py`（stdlib；UI 子圖展開→API prompt 轉換、輸入上傳、送出 `/prompt`、等待 `/history`、下載 `/view`），支援 `--list`、`--preset`、`--prompt`、`--pose-prompt`、`--seed`、`--image`、`--video`、`--prefix`、`--width/--height`（Wan 16 倍數、H3 32 倍數）、`--dry-run [--print-graph]`、`--timeout`、`--url`／`COMFYUI_URL`。轉換輸出與 jdaln `wf_smoke.ui_to_api` 對全部 24 個 preset 完全相同；已從 opencode 所在的本機 Windows 直接打 LAN gateway 做 headless 全流程實測（見 remote guide §23；由 opencode 所在的本機 Windows 直接執行 `python scripts/comfyui-video.py --preset MiniMax-H3-I2V-Turbo-480p-640x640-1x1 --image <local png> --prompt "..." --seed 20261231 --prefix video/headless-cli-check -o headless_check.mp4`（未經 UI／SSH，直接打 `http://192.168.23.216:8188`）：成功上傳 PNG、排隊 `/prompt`、132.95 s 完成、下載 592,751 B MP4（`headless-cli-check_00001_.mp4`）；`--list`、`--dry-run`（含 24 個 preset 轉換比對）亦通過。）。
- **驗證（2026-12-31）**：
  - 全部 24 個 preset 以 jdaln `wf_smoke.ui_to_api` 做 UI→API 展開乾跑，無錯誤／警告，展開後的 width/height、ResolutionSelector、subgraph 參數均為預期值。
  - 實跑抽驗（`wf_smoke.py`，一次一個，Node1 ComfyUI；涵蓋每個模板家族與非預設比例）：7/7 PASS（`wf_smoke.py`，一次一個，Node1 ComfyUI，皆非預設比例）：`Wan2.2-T2V-480p-480x832-9x16` 537 s、`Wan2.2-I2V-480p-480x832-9x16` 549 s、`MiniMax-H3-T2V-480p-480x864-9x16` 271 s、`MiniMax-H3-I2V-Turbo-480p-480x864-9x16` 135 s、`MiniMax-H3-Ref2V-480p-480x864-9x16` 301 s、`MiniMax-H3-Easy-480p-480x864-9x16` 271 s、`Wan-Animate-2-480p-832x480-16x9` 386 s（全部 rc=0，輸出 prefix 與尺寸正確）。

## 33. 2026-12-31 SCAIL-2 部署（NVFP4 vs INT8 A/B，預設 NVFP4）

- **決策（2026-12-31，使用者指示）**：優先下載 SCAIL-2 **NVFP4**，同時下載 **INT8** 比較；若表現相近則預設採用 NVFP4。A/B 結果確認 NVFP4 更快、品質相近，**預設 `SCAIL-2-CharReplace-NVFP4.json`**（INT8 版與模型已於同日稍後依使用者指示移除，見本節末；A/B 數據保留為歷史）。
- **模型來源/授權**：`Comfy-Org/SCAIL-2`（非 gated，HF model card MIT；程式碼 zai-org/SCAIL-2 為 Apache-2.0）＋ `Comfy-Org/sam3.1`（`other` 授權）＋ Kijai lightx2v LoRA。
- **下載（2026-12-31，全部尺寸吻合，並行續傳約 56 分鐘；合計約 31.4 GB）**：
  - `diffusion_models/wan2.1_14B_SCAIL_2_nvfp4_mxpf8_mix.safetensors` 11,023,570,536 B（預設）
  - `diffusion_models/wan2.1_14B_SCAIL_2_int8_convrot.safetensors` 16,654,506,256 B（比較／備用）
  - `loras/wan2.1_SCAIL_2_DPO_lora_bf16.safetensors` 1,226,936,552 B
  - `loras/lightx2v_I2V_14B_480p_cfg_step_distill_rank64_bf16.safetensors` 738,005,744 B
  - `checkpoints/sam3.1_multiplex_fp16.safetensors` 1,745,546,848 B
  - 共用既有：UMT5 XXL fp8、`Wan2_1_VAE_bf16`、`clip_vision_h`
  - 範例輸入：`input/girl_eats_apple.mp4` 7,166,107 B、`input/asian_model_in_white_clothes.png` 3,665,486 B
- **`.env`**：備份 `.env.bak-20261231-scail2`，`COMFY_ASSET_PROFILES` 加入 `scail-2-int8`（active profiles 32 → **33**）；NVFP4 檔案原先不在 jdaln `asset-profiles.json` 內，當日稍後已加入自訂 profile `scail-2-nvfp4` 並用它取代 `.env` 的 `scail-2-int8`（見本節末）。
- **工作流**：repo `docs/comfyui-workflows/SCAIL-2-CharReplace-NVFP4.json`（唯一保留，預設），已安裝 Node1 `ComfyData/user/default/workflows/`（最終 user workflows **110**）。源於 core `video_wan21_scail2_character_replacement_int8.json`；保留 Base + Extend 兩個 subgraph（範例 121 frames≈5.04 s、24 fps、896×512、含原音訊）；兩個 `UNETLoader` 改指 NVFP4 檔，輸出 prefix 為 `video/SCAIL2_nvfp4`。
- **Headless CLI**：`scripts/comfyui-video.py` 新增 `scail2` family（`--list` 共 **25** 個影片 preset），新增 `--sam3-video-object`／`--sam3-image-object`；`--image` 參考人物圖、`--video` 驅動影片、`--prompt` 同時套用到 Base/Extend 的正面 prompt、`--seed` 套用到 SamplerCustom、`--width/--height` 需 32 倍數（以 PrimitiveInt 同步調整 driving ResizeImageMaskNode）、`--prefix` 自動令 Final SaveVideo 用指定 prefix、First Segment 用 `<prefix>_first`。轉換器補上 shared subgraph input 值同步（供 `ComfyMathExpression` 的 `length`／`previous_frame_count` 使用），SCAIL-2 Int8 UI→API 展開結果與 jdaln `wf_smoke.ui_to_api` 完全一致，原本 24 個影片 preset 回歸 0 mismatch。
- **A/B（2026-12-31，同一範例 `girl_eats_apple.mp4`＋`asian_model_in_white_clothes.png`、固定 seed、預設替換模式、每次先 `/free` 清模型、896×512、Base+Extend=121 frames/5.04 s；單次依序執行）**：
  | 指標 | INT8 convrot | NVFP4 mxpf8 mix |
  |---|---:|---:|
  | Wall time | 359.28 s | **317.81 s（−11.5%）** |
  | 最低可用 RAM（`ram_free`） | 84.38 GB（78.6 GiB） | **85.18 GB（79.3 GiB）** |
  | 最低 `vram_free`（含 cache 計入） | 4.87 GB | **6.31 GB** |
  | Final 輸出檔 | `video_SCAIL2_int8_00001_.mp4` 1,538,726 B | `video_SCAIL2_nvfp4_00001_.mp4` 1,643,995 B |
  | 與對方像素差異（ffmpeg SSIM / PSNR） | — | SSIM All 0.8363、PSNR avg 21.16 dB（視覺品質相近；髮型/衣物細節略異） |
  - 兩者皆成功替換人物並保留果園場景/動作/音訊；臉部/衣著一致，無明顯崩壞。**結論：表現相近且 NVFP4 更快、記憶體餘裕略佳 → 預設 NVFP4。**
- **Headless CLI 實測（`SCAIL-2-CharReplace-NVFP4`）**：由本機 Windows／opencode 直接經 `http://192.168.23.216:8188` 執行 `python scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 --width 896 --height 512 --image asian_model_in_white_clothes.png --video girl_eats_apple.mp4 --seed 1 --prompt "..." --sam3-video-object "girl, handkerchief" --sam3-image-object human -o scail_cli_check.mp4`：315.15 s 完成，下載 Final output `scail_cli_check_00001_.mp4`（1,665,705 B），First Segment 另存為 `scail_cli_check_first_00001_.mp4`；`--list`（26 個 preset）與 `--dry-run` 正常。
- **2026-12-31 稍後清理（使用者指示）**：移除備用 INT8 以節省空間。
  - 刪除 Node1 user workflows 與 repo 的 `SCAIL-2-CharReplace-Int8.json`（user workflows 111 → **110**；CLI 影片 preset 26 → **25**）。
  - 刪除 Node1 `diffusion_models/wan2.1_14B_SCAIL_2_int8_convrot.safetensors`（16,654,506,256 B＝15.51 GiB）。NVFP4 仍為唯一部署版本；需要 INT8 時可由舊 workflow（git 歷史）＋ `scail-2-int8` profile 重新下載。
  - `.env` active profile 由 `scail-2-int8` 改為自訂 `scail-2-nvfp4`（備份 `.env.bak-20261231-scail2-nvfp4`）；`asset-profiles.json` 新增 group `scail-2-nvfp4-model`（NVFP4＋DPO LoRA）與 profile `scail-2-nvfp4`（備份 `asset-profiles.json.bak-20261231-scail2-nvfp4`；原 `scail-2-int8` profile 保留但 inactive），active profiles 維持 **33**，避免下次 jdaln bootstrap 重新下載 INT8。
