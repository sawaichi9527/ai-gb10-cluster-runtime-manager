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
| Z-Image Turbo NVFP4 | 1024×1024／1024×576／576×1024（UI 三工作流＋`comfyui-zimage.py --size`，已完成） | **upscale to 2K**：1:1 **2048×2048**、16:9 **2048×1152**、9:16 **1152×2048**（4x-UltraSharp net 2×；目前單一 upscale 工作流可接受任一 1M 圖；待補齊三比例明確 preset／headless 對應） |
| Qwen-Image 2.1 Turbo（A 方案） | 1024×1024／1024×576／576×1024（UI 三工作流＋`comfyui-qwen21.py --resolution 1mp`，已完成） | **native 2K**：1:1 **2048×2048**、16:9 **2752×1536**、9:16 **1536×2752**（ResolutionSelector multiple 64；UI 三工作流＋`--resolution 2k`，已完成） |
| FLUX 3 Image Klein（distilled int8） | 1024×1024／1024×576／576×1024（待下載完成後建立三個 1M preset） | **native 2K**：1:1 **2048×2048**、16:9 **2048×1152**、9:16 **1152×2048**；**native 4K**：1:1 **4096×4096**、16:9 **4096×2304**、9:16 **2304×4096**（ResolutionSelector multiple 64；待建三比例×三級別 preset＋headless CLI） |
| Ideogram 4.0（規劃中） | 1024×1024／1024×576／576×1024（部署時先提供） | FHD 簡報／設計稿：**1920×1088**（16:9、32 對齊；輸出裁 8 rows 成 1920×1080）；2K 不優先；4.6 不做 |

- 實作順序：等 FLUX 3 下載完成 → 先驗證三個 jdaln 工作流（t2i／edit／multi-reference）→ 補齊 FLUX3 的 1M／2K／4K 三比例 preset 與 headless；Z-Image 補上 2K upscale 三比例明確對應；Ideogram 4.0 依此規範另行規劃。


