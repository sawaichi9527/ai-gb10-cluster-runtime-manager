# AGENTS.md — ai-gb10-cluster-runtime-manager

Rules for any agent/maintainer working in this repo (DGX Spark GB10 runtime manager).

## Facts (don't "fix" these)

- **Two CLIs, both in `bin/`:**
  - `gb10` = **cluster (TP2)** — thin layer over `scripts/cluster-*`. Default target is
    the 2-node cluster; Node0 is the single side of control, Node1 is headless.
  - `gb10-single` = **single-node** runtime manager. `node0` runs compose locally,
    `node1` reaches it over `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102`.
- **Canonical repo path (fixed 2026-09-09; branch corrected 2026-09-29):** the only live
  checkout is `~/workspace/ai-gb10-cluster-runtime-manager` (branch **`main`** — verified
  on node0 2026-09-29: `git rev-parse --abbrev-ref HEAD` = `main`, upstream `origin/main`,
  clean tree. The older `keystone` branch was merged into `main` at `496c9b1` and is **not**
  the checked-out branch; origin =
  `http://192.168.23.167:3000/829522/ai-gb10-cluster-runtime-manager`). `~/bin/gb10`
  and `~/bin/gb10-single` are symlinks into its `bin/`. The pre-restructure checkout
  `~/ai-gb10-cluster-runtime-manager` was archived to `~/_archieve/` (2026-09-09): its
  `tp2-*` scripts still look for `tp2-node*` containers and would report a false
  `down` against the live `cluster-node*` stacks (plus a stray debug `:` line, fixed
  in `e9d9602`). Do not resurrect it or re-point the symlinks.

- **`cluster-common.sh` auto-resolves `REPO_DIR`** from its own path — the scripts are
  portable and do NOT need the repo to live at a fixed path. Keep it that way.
- **Compose = source of truth; CLI = convenience layer.** Day-to-day ops go through
  `gb10`/`gb10-single`; compose files under `~/docker-stacks/` are the deploy contract.
- **Unified AEON stack dir = `~/docker-stacks/aeon-vllm-ultimate/` (renamed from
  `aeon-vllm-omni` 2026-11-26; unified 2026-09-13, filenames updated 2026-09-20).** 27b and
  35b share one dir that holds **only deployment artifacts**: the four composes
  (`docker-compose-27b-{cluster,single}.yml` + `docker-compose-35b-{cluster,single}.yml`) and
  `flash_attn_029_patched.py` (a **0.29-only** archived bind; it must NOT be mounted on 0.33/0.35).
  **The weights moved to the shared pool `~/docker-stacks/models/` in the same change** (they
  were `aeon-vllm-omni/models/`; 27b/35b were the last two lanes overriding `MODELS_BASE`).
  The dir is named after the **image source**, never a generation or a deployment mode.
  **Both lanes are on the unified 0.35.0 generation since 2026-12-17** (same image tag
  on TP2 and single): `ghcr.io/aeon-7/aeon-vllm-ultimate:2026-12-15-v0.35.0-omni-dflash2-ngram-disk-qwen4-sm121-slim-attnin-lmfp8`,
  `IMG_SHA256=sha256:b6fefb133ea668ced7fdd276c5950cb0da07722870d95e53a2941d1540a9b95e`
  （決策與驗證紀錄：`docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md`）。On that date:
  - **35b switched body/drafter** from Qwen3.6-35B-A3B (heretic) to
    `aeon4-35b-a3b-liberated-nvfp4` (`AEON-7/AEON4-35B-A3B-LIBERATED-NVFP4` @ `143463c…`)
    + `qwen4-35b-a3b-dflash2` (`incoai/Qwen4-35B-A3B-DFlash2` @ `c5a9152…`); contract
    **`1048576 / 8`** (1M × 8; native `max_position_embeddings=1048576`, no YaRN), GMU
    `0.80`, **prefix caching ON**, official Qwen4 flags (`--block-size 2304`,
    `--moe-backend flashinfer_cutlass`, `--engram-config '{"disk_offload": true}'` with
    `AEON_PLE_FILE_DIR=` empty, qwen4 parsers, `--async-scheduling`, DFlash2 schedule n=6,
    `AEON_DRAFT_LMHEAD_FP8=1`, `AEON_TARGET_LMHEAD_FP8=1`) + existing TP2 RoCE
    safeguards. Official measured recipe is 65536×64; 1M×8 is an operator extension.
    **Sampling (updated 2026-12-19 per official model-repo commit `f5aca500` / HF `2bc98267`,
    2026-12-17; image repo still showed the old override)**: `--override-generation-config
    '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.5,"repetition_penalty":1.0}'`
    in both `cluster-profiles.d/35b.conf` and the node-side 35b single compose
    (`b3260ee4…`, backup `.bak-20261219-sampling`). The 2026-12-17 C1–C8/prefill/needle/soak
    numbers were measured BEFORE this sampling change (old repetition_penalty-only override);
    do not compare them as same-sampling numbers. 27b is unaffected.
  - **27b model and all operator parameters stay unchanged** (`262144 / 8 / GMU 0.85`,
    TRITON_ATTN, fp8 KV, qwen3/qwen3_coder parsers, **prefix caching OFF**, DFlash2 fixed
    n=7 probabilistic TP2 / K9+lattice single); official 0.35 docs have no current
    Qwen3.8-27B recipe and removed the older ones as not measured on 0.35. Only the image
    changed. **The vendor's 27B TP=2 "seat" (1M ctx + YaRN, 16 seqs, util 0.70) remains
    deliberately NOT adopted** (2026-11-27 operator decision) — do not "align to the card"
    as a drive-by change.
  - **27b sampling follow-up (2026-12-24)**: upstream HF
    `AEON-7/Qwen3.8-27B-AEON-ULTIMATE-UNCENSORED-NVFP4-MIXED` rev `2800b09d1f7a` (2026-12-17)
    changed `generation_config.json` `repetition_penalty` 1.05 -> 1.0 ("values >1 break
    tool-call XML"; weights/config/tokenizer unchanged). Added the official TP=2 model-card
    `--override-generation-config '{"temperature":0.6,"top_p":0.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0}'`
    to `cluster-profiles.d/27b.conf` `EXTRA_ARGS` (commit `a60ca1e`) and both nodes'
    `docker-compose-27b-single.yml` (byte-identical sha256
    `2ad1925a561f1e74324088f015e2c97dffa8adb1575988c362f98fdfaf4eae22`; backup
    `.bak-20261224-sampling`; old `eea955b6…`). Contract (`262144/8/GMU 0.85`, TRITON_ATTN,
    fp8 KV, prefix caching OFF, DFlash2 n=7, no YaRN) unchanged; local 27b model dir still
    has generation_config 1.05 (runtime override enforces 1.0). Verified: TP2 boot 3m50s,
    `cluster-compose-verify 27b` PASS 2/2, `gb10 smoke` DONE, default-sampling plain
    (`27B-SAMPLING-OK`) + tool call 200, both rank args/log show override six keys; single
    node0 (5m36s) and node1 (4m55s) args/log/tool PASS, node1 plain `27B-SINGLE1-OK`.
    Full rerun 15:03–16:11: C1–C8 cluster Σ 1012.2 (43.5/82.0/113.2/122.0/143.9/166.4/170.2/171.0;
    +11.5% vs old sampling) / single Σ 705.1 (30.0/56.4/73.0/83.8/100.0/109.5/104.9/147.5;
    +9.2%), 245K prefill 695.9/389.3 tok/s, needle both exact ✓, soak cluster r2 61 req/0 err/
    0 probe mismatch/63.1 tok/s (r1 had one medium+probe truncated at the 512-token budget) and
    single 44 req/0/0/45.5 tok/s; dsv41flash restored online 16:14:24. Image unchanged
    (digest `b6fefb13…`); 35b unchanged.
  - **Old 0.33 assets were DELETED on both nodes on 2026-12-17 (late) by user decision**:
    images `2026-11-23-v0.33.0-omni-dflash2` (node0 tag `2893164a…` / node1 `71c2b82b…`) and
    `2026-11-25-…-ngram-disk` (node0 `2e8751e4…` / node1 `4749bd06…`), plus old 35b model dirs
    `qwen3.6-35b-a3b-heretic-nvfp4` (22G) / `qwen3.6-35b-a3b-dflash` (905M) are GONE from
    both nodes. Only the 0.35.0 image and `aeon4-35b-a3b-liberated-nvfp4` +
    `qwen4-35b-a3b-dflash2` remain. Rollback to 0.33 now requires re-pulling those
    images on both nodes (`71c2b82b…` / `4749bd06…`) and re-downloading the old 35b weights
    from `AEON-7/Qwen3.6-35B-A3B-heretic-NVFP4` @ `a4837491…` and
    `AEON-7/AEON-DFlash-Qwen3.6-35B-A3B` @ `7f5324ae…`, then restoring `IMAGE`/`IMG_SHA256`,
    `BODY_REL`/`DRAF_REL`, `standalone.env AEON_IMAGE`, and node-side
    `docker-compose-35b-single.yml.bak-20261217-v035` (backup file itself is still present);
    27b single compose is unchanged.
  - **Both single composes read plain `${AEON_IMAGE}`** and must stay byte-identical on
    node0/node1; `docker-compose-35b-single.yml` sha256 `b3260ee4…` (2026-12-19 sampling) and
    `docker-compose-27b-single.yml` sha256 `2ad1925a…` (2026-12-24 sampling override; old
    `eea955b6…`) as of 2026-12-24.
  - **Upstream recheck (2026-12-26, no change)**: GHCR `:latest` digest = pinned `b6fefb13…`
    (latest dated tag still `2026-12-15-…`; `edge` is the old 2026-08-17 v0.27.1 image); image repo
    last push 2026-12-16, latest release still `v0.35.0-aeon-dflash2-qwen4`. 35b HF body moved to
    `643f0ce8…` (2026-12-26) but the tree diff is docs/assets only (no safetensors/config/index);
    35b drafter `c5a91526…`, 27b body `2800b09d…` unchanged; 27b drafter latest `f9e5c246…`
    (12-14) metadata only. 35b recipe repo has 4 new docs/quickstart commits since `f5aca500`;
    new `compose/nvfp4-tp2.yaml` pins the same digest/model rev and the same sampling/flags as
    `35b.conf`. Details `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §7.
  - **Upstream recheck (2026-12-30, 35b no functional change)**: GHCR `:latest` digest still
    `b6fefb13…` == pinned (30 tags, latest dated tag `2026-12-15-…`; `edge` old v0.27.1); image repo
    last push 2026-12-16, latest release `v0.35.0-aeon-dflash2-qwen4`. 35b recipe `main` still
    `50c83bcc` (no new commit since 12-26; ahead 5 of `f5aca500`, all Quick Start/docs/compose;
    single/shared scripts only default maxlen→262144 + bind 127.0.0.1; TP2 flags/sampling unchanged;
    `compose/nvfp4-tp2.yaml` pins same digest `b6fefb13…`/revs `143463c…`/`c5a91526…`). HF body
    latest `cf67998e` (2026-12-26) vs pin `143463c`: docs/assets only (`.gitattributes`/
    README-tokenizer/README changed + `AGENTS.md`/`assets/*` added; 0 safetensors/config/index/
    tokenizer changes; config 84,671 B / generation_config 201 B / index 14,729,845 B unchanged).
    Drafter latest `c57d1bbc` (2026-12-26) vs pin `c5a91526`: README only (model.safetensors
    790,326,328 B unchanged). Details `docs/QWEN_27B_35B_AEON_035_AEON4_UPGRADE_2026-12-17.md` §8.
  - **Upstream recheck 2026-12-30 (27b, no update)**: shared image unchanged (`b6fefb13…`); 27b has
    no standalone recipe repo (official 0.35 dropped the Qwen3.8-27B recipe; the body model card is
    the recipe) and body `2800b09d` (2026-12-17) == pinned, drafter `f9e5c246` (2026-12-14) ==
    pinned; no new commits, sampling guidance unchanged. Details same doc §9.
  `aeon-vllm-reasoning-eos/` is retired. **The two nodes' `docker-compose-*-single.yml` are
  the deploy contract and must stay byte-identical**: a 2026-11-26 audit found node1's
  `docker-compose-27b-single.yml` still binding three `*_029_patched.py` files that had been
  archived on 2026-09-20 (node0's copy did not), which made node1's 27b single un-bootable —
  Docker creates a **directory** for a missing bind source and masks the `.py`, so the failure
  only surfaces as an import error. Compare hashes, not intentions.
- **Big image layers come in through node1, not node0 (2026-11-26).** node0's classic
  `overlay2` fetcher restarts a whole layer on every retry, so a multi-GB layer on a flaky WAN
  never lands: pulling `aeon-vllm-ultimate:2026-11-23` died with `unexpected EOF` on the
  7.45 GB layer after ~45 min of 5-second retries (measured 2.1 MB/s on that blob). node1 runs
  the **containerd image store** (`docker info` → `driver=overlayfs`), whose fetcher is chunked
  and resumable (3.5 MB/s on the same blob) — pull there, then
  `ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 'docker save <ref>' | docker load` on node0
  over CX7. **`docker load` does not restore `RepoDigests`** (docker-archive carries RepoTags
  only), so an `IMG_SHA256` gate on a tar-transferred image needs one `docker pull` afterwards
  to re-attach the registry digest (the layers are already there) — otherwise prove content
  identity with `.Config` + `.RootFS.Layers` hashes, exactly as for the b12x node1 transfer.
- **Node-local layout (2026-09-20; retired stacks pruned 2026-12-17).** Every runtime's
  node-side artifacts live under `~/docker-stacks/<stack>/`, the stack named after
  the image source: `aeon-vllm-ultimate` (27b/35b), `mia-TensorFold-qwen38fn-nvfp4` /
  `mia-TensorFold-qwen38fn-ablit`, `tonyd2wild-vllm-mimo26flash`, `mia-TensorFold-dsv41flash`,
  `comfyui-dgx-spark`. A stack dir holds the materialized compose, `patches/` (SYNC_DIRS staging),
  etc. **Nothing deploys at the `~/` root.** Lanes that run BOTH cluster and single (27b/35b)
  suffix the compose `-cluster`/`-single`; cluster-only lanes use `docker-compose.<profile>.yml`.
  Retired stacks (`eugr-spark-vllm-b12x{,-deepseek,-vision,-tune}`, old `anemll-*`, `mia-vllm-*`) were
  deleted with their lanes. The retired 1017 kit's path `mia-TensorFold-dsv41flash` was reused by the
  1214 kit after the 2026-12-17 rename (`mia-TensorFold-dsv41flash-1214` -> `mia-TensorFold-dsv41flash`).
- **`~/` root is not a scratch area (2026-12-01).** Ad-hoc agent artefacts (bench logs, one-off
  scripts, maintenance tooling) go under **`~/Downloads/gb10-workspace/`**, whose
  `space-rules.md` is the authoritative rulebook for both nodes (`_archive/ bin/ data/ input/
  output/ projects/ script/ tmp/ tools/`). Three tiers are fixed: **resident service CLI →
  `~/bin`** (`gb10`/`gb10-single` symlinks into this repo, never moved), **reusable maintenance
  tool → `gb10-workspace/bin`**, **one-off script → `gb10-workspace/script`**. `~/_archieve` is
  now a **compat symlink** to `…/gb10-workspace/_archive`, so every documented
  `~/_archieve/<dir>` restore path still resolves. Never move `~/docker-stacks/`,
  `~/workspace/ai-gb10-cluster-runtime-manager/` or `~/Downloads/output/` (ComfyUI bind).
  The node copy is authoritative but **versioned as a byte-identical mirror at
  `docs/space-rules.md`**; `scripts/check-space-rules.sh` compares repo ↔ node0 ↔ node1 by
  sha256 (`NODE0=local` when run on node0; two hops use two keys — `SSH_KEY` for node0,
  `NODE1_KEY` for the CX7 hop). Edit the repo copy, push it to both nodes, then re-run the
  check — never edit a node copy directly.
- **DeepSeek-V4-Flash 0731 vLLM family RETIRED 2026-12-17 (user decision).**
  `deepseek`, `deepseek-vision`, `deepseek-nvfp4` and A/B `deepseek-nvfp4-tune` were retired
  together; confs, rendered composes and the nvfp4 draft-MXFP4 hotfix (`patches/eugr-spark-vllm-b12x/`)
  are archived under
  `_overdue_recipe/{deepseek,deepseek-vision,deepseek-nvfp4}_eugr-spark-vllm-b12x-nightly-20261102_20261217/`.
  Node assets were deleted on BOTH nodes: image `eugr/spark-vllm-b12x:nightly-20261102`
  (pins node0 `19ab778d…`, node1 `75a682a2…`), checkpoints
  `deepseek-v4-flash-0731-dspark-ablit` / `deepseek-v4-flash-vision-exp-ablit` /
  `deepseek-v4-flash-0731-nvfp4` (~156–164 GB each), caches/stacks/logs (~520 GB/node
  reclaimed). `bin/gb10` no longer registers the retired names; restore requires copying the
  conf back, re-registering in `bin/gb10`, pulling the image and re-downloading weights (steps
  in each archive `recipe_README.md`). Older Anemll / `nightly-20261006` generations remain
  archived in `_overdue_recipe/`; historical details live in those archives and
  `docs/BENCHMARKS.md` §12.
- **Caches are per-lane and never shared**: `~/.cache/vllm-<profile>` (cluster-only) or
  `~/.cache/vllm-<profile>-{cluster,single}`. The cluster `AUTOTUNE_CACHE_REL` in each
  conf points the per-boot FlashInfer reset at the lane's own root. **Logs are unified**
  under `~/docker-stacks/logs/<profile>/` (boot + compose/container), not per-stack.
- **Cluster profiles are data-driven** (verified 2026-09-05) from `cluster-profiles.d/`
  and loaded by `scripts/cluster-common.sh` (`load_profile`/`build_vllm_args`/`build_docker_env`).
  27b = body `qwen3.8-27b-aeon-ultimate-uncensored-nvfp4-mixed` + drafter
  `qwen3.8-27b-dflash2-aeon` (dflash n=7, maxlen 262144, GMU 0.85, num_seqs 8,
  API :1234). That drafter is the **AEON DFlash2 NVFP4 W4A16 pack (1.93 GB),
  promoted 2026-11-27 together with `draft_sample_method=probabilistic`** —
  TP2 keeps the fixed 7 drafts, single-node adds the vendor's per-batch-size
  lattice; evidence in `docs/QWEN_27B_35B_AEON_033_UPGRADE_2026-11-26.md` §9
  (+14.1 % TP2, +32.1 % single, same image, same body). 35b (from 2026-12-17) =
  body `aeon4-35b-a3b-liberated-nvfp4` + drafter `qwen4-35b-a3b-dflash2`
  (Qwen4-35B-A3B LIBERATED NVFP4; n=6 depth schedule, maxlen 1048576, GMU 0.80,
  num_seqs 8, prefix caching ON, qwen4 parsers; AEON4 `config.json` carries
  `quantization_config=modelopt_mixed` and `max_position_embeddings=1048576`). Both on
  `:1234` through Node0. Do NOT re-hard-code profile data in `cluster-*` scripts — the
  registry is the only authoritative set.
- **`mimo26flash` model preprocessor + official sampling audit (2026-12-24)**: image
  unchanged `ghcr.io/tonyd2wild/vllm-glm53-flash:sm121-v11-dflash2` (digest
  `4def0ef644cb…`; upstream recipe main `9c699a2d02` vs pinned `13621bb3` only touches
  unused `tools/toolcap-proxy.cjs` — no serve/patch change). Model dir
  `models/mimo-v2.6-flash-mopd` on both nodes synced to HF
  `XiaomiMiMo/MiMo-V2.6-Flash-MOPD` rev `a4e75e0c97f4` (2026-11-27): only
  `preprocessor_config.json` (min_pixels 8192, max_pixels 8388608, image mean/std
  ImageNet) and `README.md` changed vs pinned `2479e2d0`; 4 weight shards/config/
  generation_config/dflash unchanged; `SHA256SUMS` (154 lines) updated on both nodes
  (old files backed up on node0 at
  `~/Downloads/gb10-workspace/output/mimo26flash-model-prev-2479e2d0/`). Sampling:
  official model card (rev `a4e75e0c`) and vLLM recipe (`MiMo-V2.6-Flash-RL`, MOPD
  default) recommend only **`temperature=1.0`, `top_p=0.95`**; TP2 recipe commit
  `18705d68` adds **`repetition_penalty=1.05`** (tool-call repetition); Xiaomi API docs
  only specify temperature/top_p (thinking forces 1.0/0.95); **no official recommended
  values for top_k / min_p / presence_penalty** (models.dev notes top_k is a runtime
  feature; PowerTokens defaults presence/frequency 0; vLLM log warns min_p is ignored
  with spec decode) — left at vLLM defaults. Profile `EXTRA_ARGS` explicitly sets
  `--generation-config auto --override-generation-config '{"temperature":1.0,"top_p":0.95,"repetition_penalty":1.05}'`.
  Node0 image RepoDigests had been empty; restored with no-op `docker pull`
  (digest reattached; image gate PASS both nodes). Validation: `gb10 verify-models
  mimo26flash` 154/154 checksums OK both nodes; boot 16:38:31→16:53:42 (15m11s);
  compose-verify PASS 2/2; container sees new `preprocessor_config.json` hash
  `fbe073cc…`; vLLM log effective defaults temperature 1.0/top_p 0.95/repetition_penalty
  1.05; plain + tool 200; `scripts/bench-mm-mimo.py` image (red square/blue circle/green
  triangle/"MIMO 42"), audio, video PASS. Full rerun under official sampling 17:02–17:52:
  boot 14m56s; C1–C8 28.5/35.1/36.6/46.1/55.2/63.4/65.0/67.3 (Σ 397.2 vs 10-22 408.2,
  −2.7% within T=1.0 variance; all any_errors=0), 245K prefill 722.5 tok/s (339.149s),
  needle 245K exact ✓ (340.239s, 720.2 tok/s), soak C=4×300s 127 req/0 err/0 probe mismatch/
  0 truncated/58.6 tok/s (p50 5.683s/p95 32.564s); dsv41flash restored online 17:51:56.
  Upstream recheck 2026-12-26: no change — GHCR tags still only `sm121-v11-dflash2`
  (digest `4def0ef6…` == pinned) + old `sm121-v8`; recipe repo main still `9c699a2d02`
  (ahead 6 vs `13621bb3`, toolcap proxy/tests only; 1 open PR #11); HF model latest still
  `a4e75e0c` (same as local); `XiaomiMiMo/MiMo-V2.6-Flash-RL` latest `9ab15d2b` (2026-11-27),
  sampling guidance unchanged. Details `docs/MIMO26FLASH_TP2_2026-10-03.md` §13.
  Upstream recheck 2026-12-30: no change — GHCR tags still 2 (`sm121-v11-dflash2` digest
  `4def0ef6…` == pinned + old `sm121-v8`); recipe main still `9c699a2d02` (ahead 6 vs `13621bb3`,
  toolcap proxy/tests only, 1 open PR #11); HF model `a4e75e0c` (2026-11-27) == local;
  `MiMo-V2.6-Flash-RL` still `9ab15d2b` (2026-11-27), sampling guidance unchanged. Details same
  doc §14.
- **Single launch lane = compose (since 2026-09-20) — plus one opt-in `kit` style.**
  `scripts/cluster-up` renders `docker-compose.yml` per launch from the same profile data
  (`build_vllm_args`/`build_docker_env`); the old docker-run branch was removed. The
  default `LAUNCH_STYLE` is `compose`. A profile may instead declare
  `LAUNCH_STYLE="kit"` (added 2026-10-20 for the now-retired 1017 vLLM kit), meaning it names
  its own two-node launcher via `KIT_DIR`/`KIT_START`/`KIT_STOP` (and
  `KIT_HEAD_CONTAINER`/`KIT_WORKER_CONTAINER` for status); `cluster-up` then runs that
  launcher, waits for `/health` and writes the ready marker, skipping the compose render,
  the image-manifest gate and the FlashInfer autotune reset. `cluster-down` runs the
  lane's `KIT_STOP` for the last selected kit profile. `SERVED_MODEL` names the id used
  by `gb10 smoke`/`gb10 load`. All kit fields are reset by `load_profile`, so they can
  never leak into a compose lane. Four generic, model-agnostic profile
  fields exist for things the shared builders do not cover: `COMPILATION_JSON` (raw
  `--compilation-config` override), `CAP_ADD=(...)` and `ULIMITS=(NAME=VALUE ...)`
  (compose `cap_add` / `ulimits` extras), and `SECURITY_OPT=(...)` (compose
  `security_opt` entries — e.g. retired `deepseek-nvfp4` needed `seccomp=unconfined` because
  the Docker default seccomp profile blocks io_uring, which the b12x loader requires;
  upstream eugr hides this behind `--privileged`). All four are no-ops when unset —
  keep it that way so active compose lanes stay byte-identical.
  `cluster-compose-verify` treats `SecurityOpt` as a subset match and tolerates
  exactly one Compose-added token: **Compose v5 (v5.0.2) injects
  `security_opt: ["label=disable"]` for any service with `ipc: host`**, which is every
  TP2 lane, and these hosts run apparmor+seccomp only (no SELinux) so it is a no-op.
  Do not "fix" that by declaring `SECURITY_OPT=("label=disable")` in profiles — that
  would change every render; keep the tolerance in the verifier.
- **DeepSeek-V4.1-Flash-1017 lanes RETIRED 2026-12-17 (user decision).**
  The two serving shapes of the DeepSeek-V4.1-Flash-1017 Mia TensorFold Zig recipe
  (`MiaAI-Lab/DeepSeek-V4.1-Flash-1017-2x-DGX-Sparks` @ `c7f2b851`: `dsv41flash` 1M × 4 and
  `dsv41flash-256k8` 256K × 8; EAQ v1 2.9bpw + ABLIT; image
  `tensorfold-dsv41:exl3-tp2-8a98ae503d85`) were retired together; only the 1214 lane
  `dsv41flash` remains. Confs, `kit-local.sh` and `recipe_README.md` are archived at
  `_overdue_recipe/dsv41flash_deepseek-v4.1-flash-1017_tensorfold-dsv41-exl3-tp2-8a98ae503d85_20261217/`.
  Node assets were deleted on BOTH nodes: the image, `models/deepseek-v4.1-flash-1017-Abliterated-drowzeys`,
  `models/deepseek-v4.1-flash-1017-engram`, node0 kit (path later reused by the 1214 kit),
  `~/.cache/dsv41-tensorfold`, `logs/dsv41flash*`, and the 1017 NFS export line. Restore requires
  re-cloning the recipe, rebuilding the image, re-downloading the 1017 checkpoint + Engram, and
  re-registering the 1017 names in `bin/gb10` — note the active 1214 lane is now named `dsv41flash`,
  so a restored 1017 profile must use a different name (e.g. `dsv41flash-1017`); steps in the archive README.
  Earlier 1017 vLLM (`dsv41flash-exl3-vllm`) / Python TF (`dsv41flash-tensorfold`) archives remain
  in `_overdue_recipe/` (2026-12-09).
- **`dsv41flash` is the 1214 generation lane, added 2026-12-17 (originally `dsv41flash-1214`,
  renamed to `dsv41flash` after the 1017 lanes retired the same day) — now the only DeepSeek-V4.1
  lane.** It is a kit lane (`LAUNCH_STYLE=kit`) on its own clone (renamed `...-1214` ->
  `~/docker-stacks/mia-TensorFold-dsv41flash`) pinned at
  `MiaAI-Lab/DeepSeek-V4.1-Flash-1214-2x-DGX-Sparks` @ `ca808fb5` (`main`, 2026-12-29 merge PR #372 =
  `d4a0adcd` + `ca808fb5`, adding patch **0136** `dsml-unoffered-tool-calls`; ahead 2 of tag `v1.6.1`
  `1035d447`, no new tag; patches 0001–0136; TensorFold `83b5b7f1`; 2026-12-30 upgrade from v1.6.1);
  image locally built `tensorfold-dsv41:dsv41-mul1-tp2-fc426bea2c73` (node0 `97a17d48f9b3` 25.1G /
  node1 `b9c393d0332c` 51.5G; `tf.hash=fc426bea2c73`). The previous v1.6.1 image
  `…-84df67098562` (node0 `4dfdca180be0` / node1 `1da579c02e1a`) was deleted from both nodes on
  2026-12-30 per user (v1.5.2/v1.4.6/v1.4.2 already deleted earlier), leaving only the patch-0136
  image on each node; rollback requires checking out an older commit/tag and rebuilding.
  `scripts/local.sh` unchanged (sha256 `1241ca53…`, backups `dsv41flash-local.sh-v1{42,46,52}.bak`
  + `dsv41flash-local.sh-v161.bak` under `~/Downloads/gb10-workspace/output/`). Patch 0136 fixes
  issue #296: well-formed DSML tool-call blocks naming tools not in `tools[]` (or omitted/empty tools)
  now parse into structured `tool_calls` instead of dumping raw DSML into `content` (streaming,
  `parallel_tool_calls: false`, `tool_choice: none`; malformed/truncated DSML still falls back to
  raw prose by design). Repro probe `~/Downloads/gb10-workspace/script/probe-dsml-unoffered.py`:
  v1.6.1 2/7 PASS (A–D raw DSML, F raw DSML), `ca808fb5` 7/7 PASS ×3; 20-trial repeat: only malformed
  model output (missing `｜` closer / duplicated attributes) fell back raw. 2026-12-30 gate: `gb10 smoke`
  DONE, `tools/smoke.py` all PASS, `validate.py` PASS except `concurrent == solo` 3/8 (#160),
  `prompt_reuse` OK 99%, `toolcheck` OK, `anthropiccheck` 7/7, `vision_order` 22/22,
  `concurrent_check` 4/4 (latter two need `API_KEY` env; `API_KEY_FILE` alone gives 401); warm boot
  2m35s (10:38:50→10:41:25); no benchmark rerun (no serving-parameter change). Details
  `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §11.
  v1.5.2 memory reclaim defaults remain active (`ENGINE_NCCL_TRIM=1` → NCCL 8 connections;
  `ENGINE_MALLOC_TUNING=1`; `ARENA=pack` → 3087 buffers/104.46 GiB/1 mapping; `EX_STACKS=1` →
  258 stacks in place 0.55 GiB saved; `STREAM_LAZY=1`; vision streaming/page-cache drop);
  v1.6.x adds `TOOL_GRAMMAR=0`, `SESSION_DISK=1`, `PREPARED_ONLY=0`, `VISION_ON_WORKER=0`
  (supports `auto`), `VISION_ADAPTIVE_TOKENS=0`, `PF_MOE_*=0` — all new opt-ins unset; load
  leaves 7.1 GiB node0 / 9.0 GiB node1 (v1.5.2 7.3/9.1). v1.6.1 gate: `gb10 smoke` DONE,
  `tools/smoke.py` all PASS, `validate.py` PASS except `concurrent == solo` 4/8 (still issue
  #160), `prompt_reuse` OK 99%, `vision_order.py` 22/22, `concurrent_check` 4/4, `toolcheck` OK,
  `anthropiccheck` 7/7; `session_marks_check` skipped (opt-in off). Decode C1–C4 medians
  68.35/114.9/137.5/156.15 tok/s (vs v1.5.2 66.4/113.9/135.5/156.6 → +2.9/+0.9/+1.5/−0.3 %),
  cold prefill 20K 3,368.1 tok/s (−0.5% vs v1.5.2), soak C=4×300s rerun 110 req/0 err/0 probe
  mismatch/119.5 tok/s (+0.9% vs v1.5.2; run1 had one medium+probe HTTP 200 finish=length where
  thinking consumed the 512-token budget, partial content 80 chars → probe token missing; not a
  server error); needle 194,871 tok and 942,597 tok both CORRECT (74.9 s / 619.0 s total).
  Long-context same harness: 40K 106.3 tok/s (TTFT 13.098 s; +8.6% vs v1.4.6, +31.7% vs v1.5.2),
  160K 6 reps median 78.4 tok/s (TTFT ~59.0 s; −17.1% vs v1.4.6, −5.0% vs v1.5.2, per-rep
  59.9–112.1) — open observation (non-blocking). v1.4.6 baseline kept for history: C1–C4
  67.8/112.3/138.3/148.4, prefill 3,303.8, soak 101 req/111.7, long-context 97.9/94.6, needle
  194,871/942,597 CORRECT. Do NOT import individual reporter tuning knobs from issue #170 —
  follow official tags only. zerozik overlay repo moved `b14b2a45` → `35da4bbd` (2026-12-21)
  with docs/SVG only; the overlay safetensors is still 682,276,176 B sha256 `7d6d6c06…` so the
  grafted `…-Ablit` checkpoint is unchanged. 24–48h observation explicitly not run (user
  decision); build cache pruned on both nodes 2026-12-24 per user (`docker builder prune -af`,
  reclaimed 12.17 GB node0 / 79.86 GB node1; Build Cache now 0; disk 53% / 45%); details
  `docs/BENCHMARKS.md` §14.8–§14.11 and `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §7–§9.
  Base checkpoint `Mia-AiLab/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw` @ `deadcf390b305…`
  (41 shards, 199 GiB) with the drowzeys 1214 Keys overlay (`drowzeys/keys-DeepSeekv4.1-1214-unleashed-diablo`
  @ `1a12e48d`, `wo_b_l10_35_1214.safetensors`) converted to EXL3 5.0bpw mul1 by
  `zerozik/DeepSeek-V4.1-Flash-1214-EXL3-mul1-wo_b-drowzeys-ablit` @ `0a33e2e9` and grafted once
  with `graft_exl3_wo_b.py` into `…/deepseek-v4.1-flash-1214-Abliterated-drowzeys/DeepSeek-V4.1-Flash-1214-EXL3-v3-2.9bpw-Ablit`
  (104 tensors, layers 10–35, 26 rewritten shards, 41 shards total; stock dir kept alongside).
  The v1214 upstream recipe has **no `ABLIT` flag** (only `DERISKED=0|1`), so the ablit dir is a
  prepared checkpoint rather than a kit toggle. 1214 Engram is `deepseek-ai/DeepSeek-V4.1-Flash-1214`
  @ `1589ebaa` shards 47/48 (raw dir `models/deepseek-v4.1-flash-1214-engram/` with `SHA256SUMS`;
  packed per rank under `tensorfold-dsv41/engram-1589ebaa-r{0,1}`); it is NOT the 1017 Engram.
  `scripts/local.sh` overrides the upstream 1017 defaults: `CONTAINER_NAME=dsv41-1214-exl3-tf`,
  `VISION_CONTAINER=dsv41-1214-vision`, `NFS_VOLUME=dsv41-1214-exl3-hf`, isolated
  `CACHE_ROOT`/`STATE_DIR`/`LOG_DIR`/`WORKER_*` under the new model dir, `PORT=1234`,
  `SERVED_NAME=aeon`, `API_KEY=1`, `API_KEY_FILE=~/docker-stacks/config/tf-api-key`,
  `MAX_TOKENS=262144`. NFS export added for the new HF cache path to `10.0.101.102(ro)`.
  Boot is ~8 min first time / ~5 min warm (each boot reads ~199G weights — not the 1017 ~38 s).
  **Known upstream bug (not ours): GitHub issue #160** — greedy outputs are not exact on 1214:
  DSpark drafts change/vary greedy replies and `concurrent != solo` even with drafts off /
  `EXPERT_TOPP` off (our `validate.py` `concurrent == solo` 4/8 and solo-vs-solo 6/8 match it).
  `gb10 status`'s RDMA/NET and KV sections are blank on this recipe's log format. Node0 memory
  headroom is tighter (~4.1 GiB vs node1 ~6.4 GiB); `VISION_ON_WORKER=1` is the option if needed.
  Upstream recheck 2026-12-26: recipe `main` still `1035d447` (v1.6.1; no new tag/commit/release),
  all HF pins unchanged (`deadcf39`/`1a12e48d`/`35da4bbd`/`1589ebaa`), recipe publishes no registry
  image and `image_hash()` inputs are unchanged (local `…84df67098562` still current; TensorFold
  `83b5b7f1` is far behind upstream main but the recipe has not bumped `TF_REF` — do not follow
  independently). Details `docs/DSV41FLASH_1214_DEPLOY_2026-12-17.md` §10.
  Upstream recheck 2026-12-30: recipe `main` = `ca808fb5` (ahead 2 of v1.6.1; merge PR #372 adding
  patch 0136; no new tag/release); TF_REF still `83b5b7f1` (upstream has v1.5.0/v1.5.1 but recipe
  has not bumped — do not follow); HF pins unchanged (`deadcf39`/`1a12e48d`/`1589ebaa`); zerozik
  repo `35da4bbd`→`3f01460a` (2026-12-29) docs/card/metadata only, overlay LFS oid `7d6d6c06…`
  682,276,176 B unchanged. Adopted patch 0136 on 2026-12-30 (image `…fc426bea2c73`, §11).
- **Two Qwen3.8 Flash-Next lanes share one engine: `qwen38fn-nvfp4` (stock) and `qwen38fn-ablit` (abliterated).**
  The vLLM lane was retired 2026-12-09 and the original lane was renamed from `qwen38flash-tensorfold`
  the same day. Both are kit lanes on the SAME local image `tensorfold-qwen38fn:zig-db28187`, each with its
  own kit clone (`mia-TensorFold-qwen38fn-nvfp4` / `mia-TensorFold-qwen38fn-ablit`) because `.env` is the
  only settings source and carries the checkpoint id. They are mutually exclusive like every TP2 lane.

  `qwen38fn-ablit` (added 2026-12-09) serves `dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` @ `be794b99`
  (`~/docker-stacks/models/qwen3.8-flash-next-abliterated-nvfp4-dealignai`, 135.3 GB, ModelOpt 0.46.0 NVFP4 +
  FP8 PLE). **Its checkpoint is locally modified and that is load-bearing:** the pack ships the MTP experts
  packed in BF16 while this engine wants one tensor an expert in FP8 E4M3 with a 128x128 `weight_scale_inv`
  (`w ~= q * s`, NOT the reciprocal — a reciprocal loads but gives 0 % acceptance), and the engine refuses
  any tensor it does not consume. `scripts/mtp-repack-qwen38fn.py` does all three edits (new
  `mtp-experts-fp8.safetensors`, the two packed tensors dropped from `model-bf16-00011.safetensors`, index
  `weight_map` + `total_size` refreshed → 207 shards / 299545 tensors). A fresh download needs it again; the
  boot fails loudly (`MissingTensor` / `unused checkpoint tensor`) until then. Measured after the repack:
  MTP acceptance 47.6 %, drafted == serial, C1 64.9 tok/s (31.3 with drafts off).

  Naming: `qwen38fn` (Qwen3.8 Flash-Next) + the checkpoint suffix — `-nvfp4` is the stock NVIDIA pack
  (**not** abliterated), `-ablit` / `-uncensored` a refusal-ablated sibling. Every sibling is a TP2 lane with
  its own kit clone and `.env`, so all of them are mutually exclusive with each other and with everything
  else on `:1234`. The stock checkpoint (`~/docker-stacks/models/qwen3.8-flash-next-nvfp4`,
  `nvidia/…-NVFP4` @ `fc694b54`, 25 files / 124 GiB on BOTH nodes) is **never deletable as "residue"**.
  The vLLM lane (`qwen38flash`, TP2+EP MTP3) was retired on 2026-12-09: its conf and the vendored
  `patches/qwen38flash/` are archived under `_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/`,
  its image/cache were deleted. Consequence: the repo no longer offers vLLM-only request fields
  (`response_format`/`guided_*`, `logprobs`, `n>1`) for this model; the TF engine **refuses** those
  three with HTTP 400. tools, vision, prompt reuse and `tool_choice:"required"` work.
  - `LAUNCH_STYLE="kit"`: kit dir `~/docker-stacks/mia-TensorFold-qwen38fn-nvfp4/` (named per lane, NOT per
    upstream repo, because a sibling checkpoint lane needs its own clone: `.env` is the only settings
    source) = an upstream
    clone of `MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold` **pinned at `dc05c912` (2026-10-26, patches 0010-0012)**
    plus `.env` (mode 600, the only settings source). `KIT_START=./start.sh`, `KIT_STOP=./stop.sh`,
    containers `qwen38-fn-tf` on both ranks. **There is no compose file and there must not be one** —
    rank 1 needs rank 0's rendezvous address and the identical argv on the other node.
  - Image: the published tag `zig-db28187-57a020c8d666` does **not** match this checkout's
    `image_hash()` (it is `3dfe459421d5`), so `prepare.sh` builds locally (`tensorfold-qwen38fn:zig-db28187`);
    see the profile conf for the current pin. The checkout pin is load-bearing: prepare.sh compares its
    own `image_hash()` with the image label `tf.patches`.
  - **Three things that will bite** (all measured 2026-10-22):
    (a) `cluster-up`'s kit preflight only checks that the conf's `IMAGE` string exists — after a
    `docker pull`, also `docker tag <ref> tensorfold-qwen38fn:zig-db28187` **and** tag the local name
    with the registry ref, or the boot dies `kit image not present on node0`;
    (b) the checkpoint must be reachable *inside* the container, where `start.sh` mounts `HF_CACHE` at
    `/root/.cache/huggingface` — the bridge is `HF_CACHE=~/docker-stacks/models` plus a **relative**
    symlink `models/hub/models--nvidia--Qwen3.8-Flash-Next-NVFP4/snapshots/fc694b54… -> ../../../qwen3.8-flash-next-nvfp4`
    on both nodes (an absolute symlink dangles in the container);
    (c) `scripts/prepare.sh` needs `MEM_CHECK=0 PULL=0 HF_HUB_OFFLINE=1` when run beside a live TP2
    lane (memory floor is 10 GiB, node1 must not pull over WAN, and the 124 GiB download must not start).
  - Measured same-session A/B (fixed 400 tok, `BENCH_IGNORE_EOS=1`): TF **55.0/82.5/150.3/287.2** tok/s
    at C1/C2/C4/C8 vs vLLM 40.6/42.0/89.5/157.6; cold prefill 3,465/3,240/2,989 vs 2,770/2,809/2,559;
    boot → `/health` **1m53s** vs 13m58s. Details + caveats:
    `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md`.
  - Sustained-load harness: **`scripts/bench-soak.py`** (stdlib, threads; N streams for a wall-clock
    duration, mixed short/3k/12k prompts, exact-token probe every 10th request, per-request JSONL,
    and it separates `truncated` (thinking ate `max_tokens`, `finish_reason=length`, empty content —
    the documented contract) from real errors). 2026-10-22 baseline on this lane: C=8 × 1200 s →
    893 requests, **0 errors / 0 probe mismatch**, 199.9 tok/s, p50 8.3 s / p95 22.7 s.
    With `TF_FLASHNEXT_GRAPH_LOG=1` the engine's CUDA-graph counters appear **only in rank 1's
    docker log on node1** (`docker logs qwen38-fn-tf`), never in `kit.log` — read node1 when
    checking the v1.1 graph fix.
- **`qwen38fn-nvfp4` / `qwen38fn-ablit` upstream + official sampling audit (2026-12-24)**:
  no changes required. Kit `MiaAI-Lab/Qwen3.8-Flash-Dual-DGX-Sparks-TensorFold` main == pinned
  `dc05c912` (0 ahead; no new tags/releases). Registry `latest`=`zig-db28187-f3e1300f4f62`
  (digest `e188128ddabdc67a…`, `tf.patches=f3e1300f4f62`, created 2026-10-08) is OLDER than
  our local build `tensorfold-qwen38fn:zig-db28187` (`tf.patches=3dfe459421d5`, created
  2026-12-09) — keep local. HF `nvidia/Qwen3.8-Flash-Next-NVFP4` latest still `fc694b54…`
  and `dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4` latest still `be794b99…`; local
  generation_config/config/chat_template match. Official `Qwen/Qwen3.8-Flash-Next` model
  card rev `812d96e…` (2026-11-07, also FP8 card) recommends: thinking `temperature=1.0,
  top_p=0.95, top_k=20, min_p=0.0, presence_penalty=0.0, repetition_penalty=1.0`; instruct
  (non-thinking) `temperature=0.7, top_p=0.80, top_k=20, min_p=0.0, presence_penalty=1.5,
  repetition_penalty=1.0`; presence_penalty adjustable 0–2 (higher may mix languages /
  slightly reduce quality). Engine has no server sampling flags: serves checkpoint
  `generation_config.json` (temp 1.0/top_p 0.95/top_k 20 → matches thinking set with engine
  defaults min_p 0/presence 0/rep 1.0). Kit README (deployed `dc05c912`, "Thinking and sampling")
  documents per-request overrides for `temperature`, `top_p`, `top_k`, `min_p`, `seed` only,
  plus thinking via `reasoning_effort`/`chat_template_kwargs` (`enable_thinking`,
  `reasoning_effort`); it does NOT list `presence_penalty`/`repetition_penalty`. 2026-12-24 spot
  test both lanes: boots 1m35s each, `/v1/models` `aeon`, default thinking + thinking-off replies
  correct, request carrying the official instruct six keys (incl. `presence_penalty=1.5`,
  `repetition_penalty=1.0`, `seed=42`) returned HTTP 200 (API accepted; effect of the two
  undocumented keys NOT verified), tool call 200; stopped and restored `dsv41flash` online
  18:04:23 health ok. No profile/config/file changes; details
  `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §10.
  Upstream recheck 2026-12-26: no change — kit main still `dc05c912` (no tags/releases; 4 open
  PRs incl. #15 upstream-v142, unmerged), GHCR still 3 tags (latest `e188128d…` older than local
  `3dfe459421d5`; keep local), HF checkpoints latest still `fc694b54…` / `be794b99…`, official Qwen
  cards still `812d96e…` / `7fb48d70…`, sampling guidance unchanged. Details
  `docs/QWEN38FLASH_TENSORFOLD_DEPLOY_2026-10-22.md` §11.
  Upstream recheck 2026-12-30: no change — kit main still `dc05c912` (pushed 2026-10-26; no
  tags/releases; same 4 open PRs #15/#14/#13/#5), GHCR still 3 tags (`latest`=`f3e1300f4f62`
  digest `e188128d…` older than local `3dfe459421d5`; keep local), HF stock `fc694b54…` (2026-09-05)
  and ablit `be794b99…` (2026-08-28) unchanged, official cards `812d96e…` / `7fb48d70…` unchanged.
  Details same doc §12.
- **`gb10 restart` stops a lane ONCE, and a dead kit launcher now fails fast (2026-10-21, `74ca594`).**
  `restart` runs `cluster-down` synchronously and then passes `--skip-down` to
  `gb10-boot-cluster` (`use`/`start` keep the full teardown) — the second stop used to
  race the first one's container teardown and could relaunch into a name still in use.
  For kit lanes `cluster-down` now waits (≤90 s) until `KIT_*_CONTAINER` really disappears,
  `cluster-up` records the launcher exit code in `state/kit.<profile>.rc` and exits 1 with
  the log tail when it is non-zero, and `restart` exits 1 (instead of printing "launched")
  when the background job dies immediately. Do not "simplify" these away: the kit launcher
  legitimately exits **0** several minutes before `/health`, so liveness must be judged by
  the exit code, never by "is the process still running".
- **Thinking is ON by default on the DeepSeek-V4.1 / qwen38fn TensorFold lanes (user decision 2026-10-21).**
  The downside is budget, not correctness: a small `max_tokens` is consumed entirely by
  reasoning and the response comes back with `finish_reason=length` and **empty `content`**
  (measured 2/20 at 256 tokens on the retired 1017 TF lane; `dsv41flash` ships
  `MAX_TOKENS` 262144 for exactly this reason). Do not disable thinking on the
  service side; clients that need formatted output must allow ≥1024 tokens (or send
  `chat_template_kwargs: {"thinking": false}` themselves). `scripts/bench-1017.py` does the
  latter by default (`--thinking` restores the long path) because a validation run measures
  the format contract, not reasoning.
- **`aeon` is THE external model id (aligned 2026-10-21).** Clients never need to know which
  runtime is live: compose lanes default to `SERVED_MODEL=aeon`, and `dsv41flash` declares
  `SERVED_MODEL="aeon"`. The Mia TF recipe serves `aeon` natively (`SERVED_NAME=aeon` in its
  `scripts/local.sh`), so `/v1/models` advertises it as-is. (The retired vLLM kit needed a
  node-side `SERVED_MODEL_NAME=aeon` fix, and the retired Python TF lane advertised
  `deepseek-flash` because the name was baked into the vendored server — both are gone.)
  Key parsing note: `cluster.env` holds `export VLLM_API_KEY=...` and mentions the same name
  in a comment first, so any parser must skip `#` lines and let the **last** assignment win.
  `dsv41flash` reuses that key: `~/docker-stacks/config/tf-api-key` (mode 600) holds it for
  the kit's `API_KEY_FILE`.
- **Image input is a CLIENT declaration; `aeon` cannot advertise it (established 2026-11-26).**
  vLLM's `/v1/models` has no capability field (only `id/root/max_model_len/permission`), and the
  three clients in use never ask the endpoint: dsh (pi-ai) resolves `input` → bundled catalog →
  route `defaultInput` → `["text"]` and **refuses the image before attaching it**; OpenCode reads
  `models.<id>.modalities`; hermes-agent reads models.dev or `model.supports_vision`. So patching
  `/v1/models`, adding a served name, or injecting capability metadata does **nothing** for them —
  the bytes never leave the client. Each client needs a ONE-OFF declaration (the `aeon` id is
  stable, so it survives every `gb10 use`): dsh `input: [text, image]` (dsh 0.2.2's live config is
  `~/.dsh/profiles/<profile>/cordis.patch.yml`; `~/.dsh/settings.yaml` was migrated to
  `.imported` and is dead), OpenCode `modalities.input`, hermes `supports_vision: true`. Cost: on
  text-only lanes (`27b`/`35b`) the provider answers
  400 `"aeon is not a multimodal model"` and dsh does not fall back; a graceful-degradation
  (image→placeholder) patch is still pending. dsh's modality vocabulary is `text|image` only
  (pi-ai `ModelInputModalitySchema`), so never declare `audio` there; tools are not gated by dsh
  at all (its `compat` switches only reshape the request). Full write-up:
  `docs/CLIENT_VISION_CAPABILITY_2026-11-26.md`.
- **`qwen38flash` draft vocab（已退役 2026-12-09，僅供查閱）: default `zh` (measured 2026-10-21), not the upstream 47k.**
  `Q38_DRAFT_VOCAB=en_code_47k|es|zh|ja|de|pt|fr|ru` selects the MTP drafter head for one
  launch. The default is `zh` because the measured Chinese decode gain is large and the
  English control did not move beyond this lane's own boot-to-boot drift
  (`docs/QWEN38FLASH_DRAFT_VOCAB_AB_2026-10-21.md`: zh **+45…61 %** decode, acceptance
  **+30 pp** in all four concurrency cells; the lane's A/A drift upper bound was 0.80–1.32).
  `Q38_DRAFT_VOCAB=en_code_47k` restores the upstream default — use it for English-heavy
  traffic. An unknown value aborts in `load_profile` (fail-closed). It changes **drafting
  only**: `compute_logits` keeps the full 248,320 vocabulary and any draft outside the
  subset is rejected at verification, so replies are bit-identical. The vendored pin is
  upstream `cd839d0b` (2026-09-29, `main` HEAD at the time of writing); all ten patchers are
  byte-identical to it and the seven 65k language vocabularies are the only functional
  addition since `2c86a1d0`. Re-verify with `scripts/bench-draft-vocab.py` (English control,
  `ignore_eos`, `--reps 6` so C=1 also sees every prompt), never with a single arm's tok/s.
- **SGLang launcher removed (2026-09-20).** `build_sglang_args` and every `ENGINE=sglang`
  branch were deleted from `cluster-common.sh`, `cluster-up` and `cluster-compose-verify` —
  the SGLang route was abandoned (it was only ever an early DeepSeek-Vision experiment) and
  no profile ever set `ENGINE=sglang`. `ENGINE` remains as a defaulted field (`vllm`) but is
  effectively fixed. Verified byte-identical renders for all five lanes after the removal.
- **Unified LLM endpoint**: all LLM runtimes (TP2 + single, node0 & node1) serve the
  OpenAI API on **port 1234** sharing one `VLLM_API_KEY`. Set the same key in
  `~/docker-stacks/config/cluster.env` and both nodes' `~/docker-stacks/config/standalone.env`.
  TP2 and node0 single LLM share the
  port → they are **mutually exclusive**: `gb10 use` frees node0+node1 singles;
  `gb10-single use/start` on either node tears down TP2 first. `scripts/cluster-smoke/load/
   status` pass the [REDACTED:bearer-auth:10] `api_curl()` (or their own header) when a key is configured.
- **`scripts/cluster-*`**: `up [27b|35b]`, `down`, `status`, `smoke`, `load`. Never edit
  silently — `gb10` just forwards to them.
- **Lazy sudo**: `scripts/cluster-common.sh` exposes `sudo_pass()` (private `_sudo_pass`).
  It reuses an exported `SUDO_PASS` (from `~/docker-stacks/config/cluster.env`) with no
  prompt; if unset it only prompts interactively and otherwise errors rather than hanging.
  `sdk()`, `cluster-down`, `cluster-status` and the `cluster-up` heredoc all go through
  `sudo_pass()` so they never block on a non-tty password read. Credentials never echo to
  stdout/logs.
- **Placeholder runtimes** (`PLACEHOLDER=true` in conf): CLI skeleton only. `gb10` and
  `gb10-single` must print "not deployed yet" and never touch a missing stack.
- **Exclusive groups**: `runtimes.d/*.conf` use `MODE=exclusive` + `GROUP` for isolation
  (llm vs image vs video). `use` switches *within a group*; `start` on an exclusive runtime behaves
  like `use`. This mirrors the legacy behavior — don't rearchitect without a reason.
- **User-approved exception (2026-09-01, MiniMax H3)**: an exclusive `use` frees every OTHER
  active *exclusive* runtime on the same node **across groups** (originally minimaxh3 `video`
  vs comfyui `image`; both retired 2026-10-14, so the live instance is `comfyui-jdaln` `image`
  vs `27b`/`35b` `llm`). Placeholders stay untouched and TP2 is handled by
  `ensure_tp2_down`, never the exclusive stop loop.
- **Secrets**: `~/docker-stacks/config/{cluster,standalone}.env`, `~/docker-stacks/*/.env`,
  keys — never commit. `.gitignore` covers `config/cluster.env`, `state/last-runtime`, logs.
- **DeepSeek cluster lanes.** The three DeepSeek-V4-Flash 0731 vLLM lanes and the two
  DeepSeek-V4.1-Flash-1017 lanes are retired (2026-12-17, see above); the only active DeepSeek
  lane is `dsv41flash` (Mia TensorFold DeepSeek-V4.1-Flash-1214, cluster-only,
  `LAUNCH_STYLE=kit`). The legacy single-node `runtimes.d/deepseek.conf` placeholder was retired
  2026-09-05.
- **Node1 doesn't host the repo.** Only Node0. Node1 needs image + model dirs + sudo docker.
- **Cold start** for TP2 is ~7-15 min (weight load + FlashInfer autotune + torch.compile);
  `cluster-up`/`gb10 use` waits for `/health` 200 and reports READY.
- **Prefix caching is DELIBERATELY OFF for the TP2 27B (DFlash2) runtime.** See
  `[REDACTED:entropy:42].md` for rationale + the pre-requisites
  (vLLM #53479/#52244/#50457/#50897/#53420/#53426) to check before a new image re-enables it.
- **DeepSeek historical records** (Anemll E5, eugr-b12x succession, A/B harnesses and noise
  floor): archived confs/patches + `recipe_README.md` under `_overdue_recipe/` and
  `docs/BENCHMARKS.md` §3–§5, §12.
- **ComfyUI on Node1 = `comfyui-jdaln` only (since 2026-10-14).** It runs
  `jdaln/ComfyUI-DGX-Spark-Docker-opinionated` (self-built image, ComfyUI 0.38.0,
  2811 node types — was 2812 until `ComfyUI-SAM3-DGX-Spark` was blacklisted on
  2026-10-15; see the asset-profile bullet below) under
  `~/docker-stacks/comfyui-dgx-spark/`, UI at `:8188`.
  The legacy `comfyui` lane (`comfyui-aeon` / Flux 2 Dev) was **retired 2026-10-14** —
  stack (~71 GB) + image (26.7 GB) deleted from Node1, `runtimes.d/comfyui.conf` removed.
  Do not resurrect it, and do not bring back the older `comfyui-personal` / `comfyui-work`
  split. Its HF token now lives at `~/docker-stacks/config/hf_token` (mode 600).
  **Remote clients must load models with `UNETLoader` + `CLIPLoader` + `VAELoader` —
  `models/checkpoints/` is intentionally absent** (`CheckpointLoaderSimple` therefore
  returns an empty list; that is not a missing install). **Output width and height must be
  multiples of 16** — anything else is silently padded and not cropped back (1920×1080 delivers
  1920×1088, which letterboxes in a 16:9 slide deck; render 1088 and crop 8 rows). Verified API
  payloads for z-image, MiniMax H3 (i2v/t2v) and Qwen-Image 2.1 (t2i/edit/background-removal,
  plus the measured resolution/quality modes), and the `/prompt` → `/history` → `/view`
  contract, are in `docs/COMFYUI_JDALN_REMOTE_USAGE_GUIDE_2026-10-15.md` (**rev 7**: §0 agent
  TL;DR + decision table, §2/§4/§5/§5b/§5c/§5d payloads, §5.1–§5.3 the MiniMax H3 ladder,
  §9 node0 failover, **§10 presentation-deck workflow**, **§11 model portfolio + how to add a
  family**, **§12 the slide prompt template + the `scripts/comfy-slide.py` helper**).
- **`comfyui-jdaln` upgraded to v1.3.0 (`953acaf`, ComfyUI 0.46.2) on 2026-12-30 — single Node1 only.**
  Node1 checkout now `v1.3.0`; `ComfyUI` submodule `f52c5c52` (**0.46.2**); upstream main == v1.3.0
  (no dual-Spark; user decision single-node Node1 only; new workflows/asset profiles deferred).
  Compose is the v1.2/v1.3 hardened 4-service layout: `comfy-setup` (only internet service;
  `docker compose --profile setup run --rm comfy-setup` after pull/rebuild/profile changes),
  `comfy-folders` (chowns input/output/user/caches to uid 65532), `comfy` (uid 65532, read-only,
  offline, no HF_TOKEN, only `comfy_internal`), `gateway` (nginx `1.31-alpine@sha256:7fc0fb4a…`,
  only published port). `.env` has `COMFY_HOST_BIND=0.0.0.0`, `COMFY_GATEWAY_HOSTS="localhost
  127.0.0.1 host.docker.internal 192.168.23.216 spark-8095"`, `UPDATE_DEPS=true`, UID/GID 1000,
  `COMFY_SHM_SIZE=32g`, HF_TOKEN, blacklist, 16 profiles, `COMFY_OUTPUT_DIR=/home/eye/Downloads/output`.
  Local divergences reapplied: `SelfBuiltWheels/*` → `DGX-Spark-WheelsBuilder/Wheels/`; compose output
  mounts (2) `${COMFY_OUTPUT_DIR:-../ComfyData/output}`; allowlist `${...-}`; `custom_nodes.txt`
  VDN-H3 still commented. New image `comfyui-dgx-spark-docker-opinionated-comfy:latest` =
  node1 `6b130deebf44` (17.5GB) / node0 `799cb996a2e7` (10.4GB; saved/loaded from node1; storage
  representation differs, expected); old image kept as tag
  `:v1.0.0-pre-v130` (node1 `49dfc620ade2` 17.2GB / node0 `5b9bfc51ba55` 10.3GB). Node0 mirror
  re-synced (rsync rc=0, excluding `cache/comfyui/` — uid 65532 mode 700, regenerable);
  files 131,003 both ends, compose/.env md5 match; new image + nginx gateway loaded on Node0.
  `comfy-setup` completed (`Setup done`); its only error is blacklisted `ComfyUI-SAM3-DGX-Spark`
  (`comfy-env==0.2.61` missing) and one skipped patch warning (`wananimate-detection-onnx-extension.patch`).
  Boot `gb10-single use node1 comfyui-jdaln` READY 26s; `/system_stats` ComfyUI 0.46.2 / torch
  2.10.0+cu130 / templates 0.11.114; `/object_info` 2668 node types; gateway 200 from LAN
  (`192.168.23.216:8188`) and 421 for wrong Host; z-image-turbo smoke render OK
  (`z-image-v130-smoke_00001_.png`, 716,624 B, owner 65532; `~/Downloads/output` now owned by uid
  65532 via comfy-folders). comfyui containers stopped after validation; `dsv41flash` TP2 restored
  on Node0. Details `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` §16.
- **ComfyUI image-model stack on Node1 `comfyui-jdaln` v1.3.0 (2026-12-30).** Eight image families are
  deployed and validated with unified presets (every model has 1M 1:1/16:9/9:16 = 1024×1024/1024×576/576×1024
  and FHD 16-aligned sizes; model-specific 2K/4K/16MP as documented) and headless CLIs in `scripts/`:
  `comfyui-zimage.py` (Z-Image Turbo NVFP4; 2K upscale via 4x-UltraSharp net 2x + img2img 5 steps denoise 0.33),
  `comfyui-qwen21.py` (Qwen-Image 2.1 Turbo A-plan int8+Qwen3-VL-8B w4a8; native 2K via ResolutionSelector 4MP multiple 64;
  bgremove/edit modes; base non-turbo kept on disk only), `comfyui-flux3.py` (FLUX 3 Klein distilled int8; 1M/2K/4K;
  t2i/edit/multi-reference), `comfyui-ideogram4.py` (Ideogram 4.0 NVFP4 pair; 1M/FHD/2K; structured JSON caption required;
  license non-commercial), `comfyui-krea2.py` (Krea 2 Turbo NVFP4 + 9 official style LoRAs; 1M/FHD/2K; prompt enhancer
  default ON), `comfyui-noobai.py` (NoobAI-XL 1.1 Epsilon custom SDXL checkpoint 7.105 GB; 1M + SDXL native buckets incl.
  832×1216/1216×832/896×1152/1152×896/1344×768/768×1344 + FHD via 4x-UltraSharp upscale; no native 2K; non-commercial),
  `comfyui-moss.py` (MOSS-Image SFT int8; 1M/FHD/2K; prompt enhancer ON default, `--no-enhancer` for layout; Apache-2.0),
  `comfyui-h3image.py` (MiniMax H3 Image: NVFP4 adopted as primary/default (~20–23% faster on GB10), w4a8 kept
  as fallback via `--unet minimax_h3_image_pruned_w4a8.safetensors`; 15 presets 1M/FHD/2K/4K/16MP; 6 steps CFG 1
  euler/simple; prompt expander default ON adds ~50 s; license region-restricted).
  Shared via relative symlinks or existing files: `qwen3vl_8b_fp8_scaled -> qwen3vl_8b_w4a8` (Ideogram),
  `qwen3vl_4b_fp8_scaled -> qwen3vl_4b_int8_convrot` (Krea 2), `qwen3vl_32b_minimax_h3_int8_convrot ->
  qwen3vl_32b_minimax_h3_nvfp4_awq` and `minimax_h3_image_pruned_int8_convrot -> ..._w4a8` (MiniMax H3 Image),
  `qwen3.5_9b_w4a8_gptq` shared MOSS/MiniMax H3 Image; `flux2-vae` shared FLUX 2/3/Ideogram. 110 workflow JSONs live in
  Node1 `ComfyData/user/default/workflows/` and repo `docs/comfyui-workflows/`; Node1 `.env` now has 33 active
  `COMFY_ASSET_PROFILES` (backups `.env.bak-20261231-scail2` / `.env.bak-20261231-scail2-nvfp4`; see video and SCAIL-2 bullets below).
  Details: deployment doc §13–§33, remote guide §13–§24.
- **ComfyUI video models deployed on Node1 (2026-12-31).** Active profiles 32 at video deploy (later 33 with `scail-2-nvfp4`; backups `.env.bak-20261231-video-active` / `.env.bak-20261231-scail2-nvfp4`):
  `ltx-2.5-distilled-nvfp4` + `ltx-2.5-latent-upscale`, MiniMax H3 `t2v`/`i2v`/`i2v-turbo`/`ref2v`/`easy`,
  `wan2.2-t2v-bundled`/`wan2.2-i2v-bundled`, `wan-animate-2-distilled` + `wananimate-preprocess`. Weights downloaded
  (LTX-2.5 NVFP4 transformer 18.72 GB + Gemma4 12B/E2B + audio VAE; Wan Animate 2 distilled 16.65 GB + UMT5/CLIP
  Vision/detection; Wan 2.2 T2V+I2V 4×14.29 GB + 4 Lightx2V LoRAs). Extra LTX NVFP4 workflows
  `LTX-2.5-{T2V,I2V,FLF2V}-NVFP4.json` installed in Node1 user workflows/repo (core I2V/FLF2V copied with UNetLoader
  + outer promoted widget switched to NVFP4; jdaln only shipped T2V NVFP4). Smoke results (jdaln run_lanes/wf_smoke,
  one lane at a time, 65–93 GiB available): LTX T2V 105 s / I2V 95 s / FLF2V 105 s / latent upscale 145 s; Wan 2.2
  T2V 558 s / I2V 567 s; MiniMax H3 T2V 280 s / I2V 276 s / Ref2V 305 s / I2V-turbo 135 s / Easy 245 s; Wan Animate 2
  distilled 396 s. `wananimate-preprocess` node-example lane fails on the stock JSON (stale Windows paths + missing
  Wan 2.2 Animate 14B model); detection models are installed and Wan Animate 2 itself passes. **24 custom video preset
  workflows** (480p ~0.4 MP × 1:1/16:9/9:16, copied from the same jdaln/core templates and installed in Node1 user
  workflows/repo, lifting user workflows 85 → 109) appear in the left Workflows panel: `Wan2.2-{T2V,I2V}-480p-*`,
  `MiniMax-H3-{T2V,I2V,I2V-Turbo,Ref2V,Easy}-480p-*` (864×480/480×864/640×640) and `Wan-Animate-2-480p-*`
  (832×480/480×832/640×640); jdaln's original Ours/core templates stay in Templates. All 24 passed UI→API dry-run
  expansion; 7/7 representative smoke PASS (Wan2.2 T2V/I2V 9:16 537/549 s; H3 T2V 271 s; H3 I2V-Turbo 9:16 135 s; H3 Ref2V 9:16 301 s; H3 Easy 9:16 271 s; Wan Animate 2 16:9 386 s). Headless: `scripts/comfyui-video.py` (stdlib) converts these UI presets to API prompts
  (bit-identical to jdaln `wf_smoke.ui_to_api` on all 24) and supports `--list`/`--preset`/`--prompt`/`--seed`/
  `--image`/`--video`/`--dry-run`, POST `/prompt` and `/view` download straight to the LAN gateway from
  opencode/agents; headless verification verified from local Windows/opencode via gateway: H3 I2V-Turbo 640x640 headless run in 132.95 s (upload image, seed/prefix override, 592,751 B mp4 downloaded). Details deployment doc §30/§32 and remote guide §21–§23.
  **Node0 mirror is stale for these models/workflows** (no rsync since 2026-10-15); flagged community Qwen NVFP4 files
  were still awaiting cleanup review.
- **SCAIL-2 deployed on Node1 (2026-12-31; NVFP4 only; INT8 removed to save space).** Native core template `video_wan21_scail2_character_replacement` needs Base+Extend; custom profile `scail-2-nvfp4` is active in `.env` (added to `asset-profiles.json`: group `scail-2-nvfp4-model` = NVFP4 file + DPO LoRA + shared groups; backups `.env.bak-20261231-scail2-nvfp4` and `asset-profiles.json.bak-20261231-scail2-nvfp4`; active profiles 33; original `scail-2-int8` profile retained inactive). Model files present: `wan2.1_14B_SCAIL_2_nvfp4_mxpf8_mix.safetensors` (11.02 GB, **only/default**) + DPO LoRA (1.23 GB) + lightx2v I2V 480p LoRA (0.74 GB) + `sam3.1_multiplex_fp16.safetensors` (1.75 GB) + sample inputs `girl_eats_apple.mp4`/`asian_model_in_white_clothes.png`. **INT8 removed 2026-12-31 per user**: deleted `wan2.1_14B_SCAIL_2_int8_convrot.safetensors` (16,654,506,256 B = 15.51 GiB) and `SCAIL-2-CharReplace-Int8.json` from Node1/repo (re-download if needed via git history + `scail-2-int8` profile). Custom UI preset `SCAIL-2-CharReplace-NVFP4.json` only (Node1 user workflows now **110** JSONs). A/B history: same sample 896×512 121 frames/5.04 s: INT8 359.28 s vs NVFP4 317.81 s (−11.5%); visual comparable (SSIM 0.836/PSNR 21.16 dB). SCAIL-2 preserves driving scene/background; `sam3_video_object`/`sam3_image_object` and width/height multiples of 32; template Base+Extend only (~5–6.5 s). Multi-character replacement works via native `WanSCAILToVideo` batch refs + prebuilt colored reference mask (`scail_ref5.png`/`scail_ref5_mask.png` in Node1 input) + SAM3 `man` max_objects=6 object_indices `0,1,2,3,5`. `scripts/comfyui-video.py` has **25** presets incl SCAIL-2 NVFP4, `--sam3-video-object/--sam3-image-object`, shared-subgraph value propagation (exact match to jdaln `wf_smoke.ui_to_api`; old 24 presets regression 0 mismatch). Headless verified: NVFP4 sample 315.15 s, Final output 1,665,705 B; Uptown Funk 10s single-character & multi-character (4 male friends from photos + female lead) clips produced. Details deployment doc §33 and remote guide §24.
- **Node1 deployment/test rule (2026-12-30): avoid LLM outage.** When Node1 GPU is needed for
  deployment/testing (e.g. comfyui), first run `gb10-single use node0 35b` on Node0 (tears down
  TP2, keeps `:1234` `aeon` served by single-node 35b; ~3 min warm boot), do the Node1 work, then
  restore with `gb10 use dsv41flash` (or keep 35b single if desired).
- **`comfyui-jdaln` asset profiles (expanded 2026-10-15, now **16**).** Node1's
  `ComfyUI-DGX-Spark-Docker-opinionated/.env` (gitignored upstream) sets
  `COMFY_ASSET_PROFILES=` to sixteen profiles — up from the single `z-image-turbo-core`
  the lane launched with: `z-image-turbo-core`, `z-image-turbo-union-control`,
  `frame-interpolation-film`, `lucida-background-removal`, `lotus-depth-support`,
  `ltx-2.5-latent-upscale`, `whisper-subtitles`, `seedvr2-video-upscale`,
  `qwen3-tts-voice-design` (first expansion, ~20 GB), **`qwen-image-2.1-t2i`,
  `qwen-image-2.1-edit`, `qwen-image-2.1-remove-background`** (second, ~33 GB),
  **`flux2-klein-4b-edit`, `qwen-image-layered-core`** (third, ~33 GB as fp8mixed), then
  **`minimax-h3-easy`, `minimax-h3-ref2v`** (fourth, the H3 extensions; `ComfyData/models`
  106 GB → 124 → 173 → 186 → ~222 GB). **Z-Image Base
  (`z_image_bf16.safetensors`, 12.31 GB) is installed as a MANUAL file** — no pack profile
  exists for it (see the guide §10.3), so it is not part of the pack's asset bookkeeping and
  simply travels with the mirror rsync. **Qwen-Image Layered ships as bf16 (40.86 GB) in the
  manifest but is installed as `fp8mixed` (20.53 GB)** with a
  `qwen_image_layered_bf16 → fp8mixed` symlink so the boot bootstrap skips the 40 GB file.
  **The H3 3D latent upscaler's manifest URL is WRONG** (404 → a 15-byte error page); the file
  was fetched from its real path in `LBH-123-AI/Minimax_h3_latent_Upscaler`
  (`minimax_h3_latent_upscaler_3d_conv_v1/…_fp16.safetensors`, 690,592,672 B) and installed under
  the manifest's expected name so the bootstrap skips it.
  The compose reads `.env` twice — for variable substitution AND via `env_file: - .env`
  (line 64) — so every rule below depends on that one file:
  - **`HF_TOKEN` sits on `.env` line 5**, copied from `~/docker-stacks/config/hf_token`
    and reaching the container through the upstream `env_file` key. **The compose file was
    NOT edited**, so this lane still carries only its two pre-existing local divergences
    (the `${COMFY_OUTPUT_DIR:-…}` default and the allowlist default). Never add an
    `HF_TOKEN:` entry under `environment:` — it would create a third divergence for
    something `env_file` already does.
  - **`.env` line 11 `COMFY_NODE_BLACKLIST=ComfyUI-SAM3-DGX-Spark` is deliberately ON.**
    That pack cannot import (`No module named 'comfy_env'`) against the image's baked
    `torch 2.10.0+cu130`; blacklisting silences a per-boot `[ERROR]` and costs exactly
    one node type (2812 → 2811). Do not remove it to "restore" the count — the import
    failure is upstream, not ours.
  - **`Lightricks/LTX-2.5` is `gated: auto`**: `ltx-2.5-latent-upscale`'s two files
    (1.47 GB video VAE + 1.00 GB spatial upscaler) need a one-time "Agree and access
    repository" click in a browser **as the token's account**. A valid-but-un-accepted
    account gets **HTTP 403, not 401** — so a 403 here is NOT a bad token, it means the
    licence was never accepted. `Lightricks/LTX-2` (the LTX 2.0 / 2.3 lanes) is
    `gated: false` and needs nothing.
  - **Adding profiles never re-downloads weights already on disk**:
    `scripts/bootstrap_comfy_assets.sh` `download_if_missing()` returns early on an
    existing file (`if [ -f "$dest" ]; then return 0; fi`). Per-dest `.asset-profile-complete`
    markers apply only to `hf_snapshot`-type assets. The lane's `TIMEOUT="14400"`
    (`runtimes.d/comfyui-jdaln.conf`) is sized for exactly this — a multi-GB WAN pull
    during boot — and the compose healthcheck passes on a running `.part` download so
    the container is not declared unhealthy mid-pull.
  - **Dry-run before adding a profile**:
    `python3 scripts/smoke/plan_downloads.py <profiles…>` — host-side, read-only, skips
    what is present, asks Hugging Face for real sizes, and **exits non-zero on any
    401/403**. Run it on the HOST, not in the container (`/workspace/scripts` is baked
    into the image and is not bind-mounted). Note its "to download" totals are inflated
    on the host: the existence check uses the manifest's raw `/workspace/ComfyUI/models/…`
    paths, which only resolve inside the container — that is a false positive, not a
    real re-download.
- **`comfyui-jdaln` has a failover mirror on Node0 (built 2026-10-14, brought level four
  times 2026-10-15 over CX7).** Node0 holds a copy of the whole lane at
  `~/docker-stacks/comfyui-dgx-spark/` (236 GB, 114,412 files / 16,320 dirs / 9 symlinks,
  byte-identical to node1) plus the image
  `comfyui-dgx-spark-docker-opinionated-comfy:latest`.
  - **It is a MANUAL rsync, not a scheduled job — verify before trusting it.** It fell behind
    four times on 2026-10-15 (asset-profile expansion; Qwen-Image 2.1; Z-Image Base / FLUX.2 Klein
    / Qwen-Image Layered; then the H3 extensions — the last one: **rc=0, 21.68 GB, 447 MB/s**).
    A cleanup on 2026-10-16 removed the pack's stale Git-LFS staging (537 MB) and the intermediate
    `.env.bak-*` files, leaving **114,404 files / 16,320 dirs / 9 symlinks** on both nodes
    (`.env` md5 `f3525434…`). Verify the file/dir/link counts, the `.env` md5 and one >2 GB
    weight's sha256 on **both** nodes before trusting a failover — never assume it is current just
    because it exists.
  - **Node0↔Node1 data movement goes over CX7, always** (`10.0.101.101`↔`10.0.101.102`,
    key `~/.ssh/id_gb10_cluster`, rsync 3.2.7 on both) — not through the Windows host,
    not over the `192.168.23.x` LAN. Both nodes lack passwordless sudo, so every rsync
    runs as `eye`.
  - Stack pulled with `rsync -aHAX --no-o --no-g --delete` — 335 s, ~396 MB/s
    (disk-bound; the NIC has far more headroom). **`--no-o --no-g` is deliberate**: the
    source has exactly one non-`eye` entry (`ComfyUI-DGX-Spark-Docker-opinionated/ComfyUI/user`,
    uid 0), and dropping ownership keeps the mirror free of root-owned files rather than
    reproducing the trap that has bitten this repo twice.
  - Image moved **Node1 → Node0** via `ssh eye@10.0.101.102 'docker save <img>' | docker load`
    (128 s). Get the direction right: Node1 owns the image, so Node1 saves — putting
    `docker save` on Node0 fails with `reference does not exist`.
  - **Verified**: file/dir/symlink counts match exactly on both ends, and a >2 GB
    weight's sha256 (`hunyuan_video_720_fp8_e4m3fn.safetensors` =
    `07ae20b5c60574414c4102bebaec79f3024f5e8db78ae27819b22d0e61d62426`) is identical
    on both. The image differs in *bytes shown* but not in content: Node0 uses the
    classic `overlay2` graph driver (31 layers unpacked, `.Size` 10.28 GB) while Node1
    uses the containerd image store (31 layers compressed, `.Size` 6.87 GB) — the
    diff-ID chains are byte-identical, the `Created`/`Entrypoint`/arch match, and a
    `--entrypoint /bin/sh` smoke test runs (Python 3.12.3, `/workspace` intact). **Do
    not "fix" the image-ID or size mismatch; it is a storage-representation artifact.**
  - **Not boot-tested on Node0** — Node0 was serving the 27b TP2 cluster, and starting
    ComfyUI there contends for the same GB10 GPU. Failover is therefore a manual
    `gb10-single use comfyui-jdaln node0` (`runtimes.d/comfyui-jdaln.conf` has no `NODE`
    field; `gb10-single` takes the node as an argument), not an automatic switch, and it
    requires TP2 down first. Re-mirror with the same rsync line, excluding nothing.
    After the 2026-10-15 re-sync Node0 is at `1.8T used / 1.8T avail / 50%`
    (`46%` before the mirror, `49%` after the initial pull).
  - **Outputs go to `~/Downloads/output/`, not `ComfyData/output/` (since 2026-10-14).**
    The output bind mount lives in the *upstream git-tracked* compose
    (`ComfyUI-DGX-Spark-Docker-opinionated/docker-compose.yml`), and
    `scripts/gb10-single-boot` invokes compose with an explicit `-f "$COMPOSE_FILE"`, so a
    `docker-compose.override.yml` would **not** be auto-loaded — the edit had to go into
    the compose itself, as a defaults-preserving parameter:
    `- ${COMFY_OUTPUT_DIR:-../ComfyData/output}:/workspace/ComfyUI/output`. The actual value
    lives in the gitignored `.env` (`COMFY_OUTPUT_DIR=/home/eye/Downloads/output`) and
    travels with the mirror rsync. Both nodes carry it, and compose+`.env` sha256 match.
    - **The compose file is upstream-tracked and now diverges by 2 lines.** A future
      `git pull` from `jdaln/ComfyUI-DGX-Spark-Docker-opinionated` may conflict here; the
      other local line (a `COMFY_CUSTOM_NODE_EXAMPLE_WORKFLOWS_ALLOWLIST` default) predates
      this change and is redundant with `.env`. Resolve conflicts by keeping
      `${COMFY_OUTPUT_DIR:-../ComfyData/output}`.
    - **`~/Downloads/output/` is OUTSIDE the mirrored tree** (`~/docker-stacks/comfyui-dgx-spark/`),
      so rendered outputs are **not** carried to Node0 by the mirror. That is intentional —
      outputs are regenerable. Both nodes have the dir created and empty.
    - **`ComfyData/output/` is kept, now empty** (it remains the upstream default if
      `COMFY_OUTPUT_DIR` is ever unset), and still holds two empty custom-node dirs
      (`qwen3-tts_voices/`, `exp_data/`) that ComfyUI recreates at startup.
    - The two deployment-test artefacts were deleted from **both** nodes
      (`MiniMax_H3_verify_00001_.mp4` 935,097 B and `z-image_00001_.png` 709,670 B, plus the
      empty `video/` subdir); the mp4 was fetched to the operator's Windows
      `Downloads\` first, sha256-verified identical. Verify any change by
      `docker inspect comfyui` showing `/home/eye/Downloads/output -> /workspace/ComfyUI/output`
      and a writable probe inside the container; after the recreate, `:8188` was READY in
      ~10 s with `health=healthy`.
- **`minimaxh3` retired 2026-10-14.** The vLLM-API MiniMax H3 lane (`:8000`,
  OpenAI-compatible, stack `~/docker-stacks/minimax-h3/` 135 GB + image
  `minimax-h3-dgx-spark:sm121-fp8` 32 GB + `~/Downloads/minimax-h3-output`) was deleted
  **only after** jdaln's native ComfyUI MiniMax H3 nodes were render-verified end-to-end
  (i2v `prompt_id d91692b7`, `status=success`, 204.5 s → `MiniMax_H3_verify_00001_.mp4`;
  record in `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md`). `runtimes.d/minimaxh3.conf`
  and `src/minimax-h3/` are gone. The sibling `~/docker-stacks/minimax-h3-sglang/`
  was **also removed 2026-10-14** on a follow-up operator instruction: dir 56 GB
  (all of it `models/quantized`) + 2 images ≈ 105 GB, both `Untagged`+`Deleted`
  rc=0, image count 11→9. It was a never-promoted 2026-09-04 SGLang experiment
  with no repo conf, never a lane; three of its weights duplicated what
  `comfyui-jdaln` already had, the rest were SGLang-only conversions (one already
  `.corrupt`). Its `FAILURE_ANALYSIS.md` — the stop-loss record (`audio_vae`
  custom Diffusers class → `ComponentCheckpointUnsupportedError`, not fixable
  within the allowed rules) — was preserved verbatim in `handoff.md` before
  deletion. Nothing under `~/docker-stacks/` matches `sglang` anymore.
  - **Node0's leftovers were also cleared 2026-10-14** (follow-up operator instruction):
    Node0 had been holding its own copies of BOTH retired runtimes — `minimax-h3` 135 GB
    (217 files, newest mtime 2026-09-01 23:17; this was the "failover mirror rsync in
    progress" from the 2026-09-01 deployment) and `comfyui-aeon` 54 GB (3,919 files,
    5,054 non-`eye` entries, newest mtime 2026-07-31 — older than Node1's copy was) —
    plus the image `ghcr.io/aeon-7/comfyui-aeon-spark:slim` 16.8 GB. Both dirs went
    through one in-container `rm` (`rc=0`; `comfyui-aeon` was the root-owned one) and
    the image through `Untagged`+`Deleted` (`rc=0`): **~204 GB reclaimed on Node0**,
    disk `1.8T used / 1.8T avail / 51%` → `1.6T / 2.0T / 46%`. Checked before deleting:
    no repo conf referenced either path, no `state/` marker existed, and no container in
    any state used them.
    `minimax-h3-sglang` never existed on Node0. Node0's `~/docker-stacks/` now has no
    trace of any retired runtime.
  - **One stray container is NOT ours and was left alone**: Node0 has `c0918` in
    `Created` state since 2026-09-18 (`ghcr.io/aeon-7/aeon-vllm-ultimate:2026-09-18-v0.29.0-omni`,
    `cmd=null`, no mounts) — a leftover `docker create` for the AEON runtime, unrelated
    to these retirements.

## TP2 profile refactor (completed 2026-09-05)

The TP2 profile layer is **data-driven** (see `docs/TP2_PROFILE_REFACTOR_VALIDATION_2026-09-05.md`):

```text
cluster-profiles.d/
  27b.conf           # deployed + live-validated (world_size=2, maxlen 262144)
  35b.conf           # deployed + live-validated (world_size=2, maxlen 262144)
  mimo26flash.conf      # MiMo V2.6 Flash MOPD (MXFP4) TP2 + in-checkpoint DFlash
  dsv41flash.conf  # DeepSeek-V4.1-Flash-1214 EXL3 v3 2.9bpw + drowzeys ABLIT graft via
                        # Mia's v1214 TensorFold recipe @ e3eaf5b8 / v1.4.2 (kit; 1M × 4;
                        # max_tokens 262144; added 2026-12-17; the only remaining DeepSeek
                        # V4.1 lane after the DeepSeek-V4.1-Flash-1017 two lanes retired the
                        # same day — archived under _overdue_recipe/)
  qwen38fn-nvfp4.conf      # Qwen3.8 Flash-Next 125B NVFP4 **stock** (not abliterated) on
                           # MiaAI's TensorFold TP2 recipe (LAUNCH_STYLE=kit; locally built
                           # image tensorfold-qwen38fn:zig-db28187, tf.patches=3dfe4594;
                           # 256K native, no YaRN; 8 at once; fp8 KV; vision on)
                           # — the ONLY Qwen lane since the vLLM one was retired
                           #   (2026-12-09, archived under _overdue_recipe/); renamed from
                           #   qwen38flash-tensorfold so a future qwen38fn-ablit /
                           #   qwen38fn-uncensored lane has its own naming space
```

Key rules:

- Preserve existing 27B and 35B effective launch behavior first; they are the regression controls.
- Profile data lives in `cluster-profiles.d/*.conf` only — no hard-coded per-model branch in
  `cluster-common.sh`, and no second copy in `cluster-up`. Rank0 constructs the authoritative argv;
  rank1 receives it as a shell-escaped array (no eval, no serialize+re-eval).
- The image is **profile-scoped** (`IMG` in each conf), so a future DeepSeek-derived AEON image
  can be selected per-profile rather than assuming a single cluster-global `IMG`.
- Networking/orchestration stays generic: TP2, SSH, RoCE/NCCL, auth, port 1234 and
  `--disable-custom-all-reduce` remain cluster concerns.
- Model-specific settings (KV dtype, attention/linear/MoE backend, speculative method, parser,
  graph mode, context/concurrency/GMU) belong to the cluster profile conf.
- **`qwen38flash` (retired 2026-12-09)** was the first lane whose runtime support was *patched into
  the image at container start*: `patches/qwen38flash/` vendored the MiaAI-Lab patchers (AGPL-3.0,
  `NOTICE.md`) and `CMD_WRAPPER` applied them in place — no image rebuild. Both the conf and that
  patch directory now live in `_overdue_recipe/qwen38flash_mia-vllm-qwen38flashNext_20261209/`;
  the lane's image and cache were deleted. Nothing in the live tree depends on them.
- The TP2 structural refactor (2026-09-05) originally scoped DeepSeek as a correctness/control
  bring-up; that NVFP4 AEON lane has since been **archived**
  (`~/_archieve/cluster-profiles.d/deepseek-nvfp4.conf`) in favor of the **mainline** DeepSeek
  lane (since 2026-09-07): official deepseek-ai fp8 checkpoint + public Anemll runtime
  `ghcr.io/anemll/dspark-vllm-gx10:0.1.1` (manifest revision 9e165c…, SHA256SUMS-gated;
  gate-passed 40K reference, retuned to the 256KB + DSpark + 8-stream production contract).
  **(superseded 2026-10-09 → `eugr/spark-vllm-b12x:latest` + `deepseek-v4-flash-0731-dspark-ablit`;
  the Anemll recipe is archived in `_overdue_recipe/` as a backup only.)**

## Conventions

- Keep `runtimes.d/*.conf` in sync with what's actually deployed on the nodes. A conf
  whose stack/model hasn't landed must be `PLACEHOLDER=true`, not a broken path.
- Keep `cluster-profiles.d/*.conf` in sync with what's actually deployable as a TP2 profile;
  a profile whose image/model hasn't landed must be `PLACEHOLDER=true`.
- **Retired recipes live in repo-root `_overdue_recipe/<profile>_<image+tag>_<yyyymmdd>/`**
  (user decision 2026-10-09; replaced `cluster-profiles.d/_backup/`). Each dir is a
  self-contained bundle: the byte-identical archived conf (+ tune `.base`), the compose
  rendered from it (API key placeholder `<REDACTED:from-cluster.env>`), a copy of
  `patches/dspark-vision/`, and a `recipe_README.md` carrying the recipe's historical
  benchmark record + restore steps. **Docker images and model weights are NOT uploaded
  there** — pins/paths are recorded instead. The loader only scans
  `cluster-profiles.d/*.conf`, so this repo-root dir is never live; restoring a recipe
  means copying its conf (and `patches/dspark-vision/`) back to their repo paths first.
- **Documentation layout (2026-10-22 v2.0.0 → slimmed 2026-12-24, v2.8.0)**: `README.md` is a
  short entry point + navigation doc (~250 lines, version-pinned at the top): quick start, current
  state (endpoint/互斥, lane table, sampling contract), **latest-measurement snapshot tables**
  (C1–C8 decode in one table per arm — never as prose, plus prefill/needle/soak and boot time),
  CLI usage, architecture rules, layout, doc index, and a **History table at the end**. Detailed
  benchmark/A-B history lives in **`docs/BENCHMARKS.md`** — do not paste it back into README
  (README keeps only the latest measurement per lane and must not carry stacked dated "現況"
  blocks). Before rewriting README, move the previous full file to
  **`docs/_archive/README_ARCHIVE_<YYYY-MM-DD>.md`** (original bytes + a short HTML-comment provenance
  header) and link it from the new README; older revisions (`README_ARCHIVE_2026-10-22.md`,
  `README_ARCHIVE_2026-12-09.md`) remain there. When adding a lane or re-measuring, update README's
  lane/sampling/snapshot tables **and** `docs/BENCHMARKS.md` **and** the History table.
- **`gb10-single` must treat kit lanes as TP2 (2026-10-22, `91ab20c`).** `tp2_active()` originally
  matched only the compose container `cluster-node0`, so a live **kit** TP2 lane (no compose by
  design) was invisible: `gb10-single use node0 27b` started the 27b container beside `qwen38-fn-tf`,
  the health probe answered from the TP2 endpoint that still owned `:1234`, and the boot logged
  READY **one second** after start (`/v1/models` still said `owned_by: tensorfold`). The detector now
  also matches every `KIT_HEAD_CONTAINER`/`KIT_WORKER_CONTAINER` declared in
  `cluster-profiles.d/*.conf`, and `ensure_tp2_down()` takes the runtime's `HEALTH_URL` and **fails
  closed** if that endpoint still answers after `cluster-down`. Do not "simplify" this back to the
  single container-name check.
- `comfyui-jdaln` is the current (and only) Node1 ComfyUI runtime since 2026-10-14.
  Both older ComfyUI identities are retired: `comfyui`/aeon/Flux 2 Dev was dismantled
  2026-10-14 (see its bullet above), and the `comfyui-personal`/`comfyui-work` split is
  retired — do not resurrect either unless a future design explicitly requires it.
- Scripts are LF, `#!/usr/bin/env bash`, `set -Eeuo pipefail`. No Windows CRLF.
- **TP2 FlashInfer autotune cache must be reset before every boot.** It is rank-keyed
  (the persisted `file_key` embeds `tp_rank`/`ep_rank`/`cluster_rank`) and vLLM only
  persists it on world rank 0, then broadcasts that leader-authored file to every rank.
  A follower can never hit those keys, so the ranks profile different tactic counts and
  the per-tactic `dist.all_reduce` deadlocks (rank0 spin-wait, rank1 idle, `/health` never
  ready). `scripts/cluster-up` calls `ensure_autotune_cache_reset` (in `cluster-common.sh`)
  to clear both nodes before launch (`AUTOTUNE_CACHE_POLICY=clear|off`, default `clear`).
  Keeping single-node LLM runtimes on their OWN cache root (`~/.cache/vllm`, `~/.cache/vllm-<id>`,
  never TP2's `vllm-cache`); `gb10-single-boot` warns if a compose violates this.
- `.env.example`/`cluster.env.example` are the sanitized templates; never add real keys.
- Structural refactors and model/image patch work should be separate commits/PRs so regression
  ownership is obvious.
- **Marking a version creates a Release on BOTH remotes (since 2026-10-14).** A pushed
  annotated tag creates only a **tag** — never a Release. A Release is a per-platform
  object that must be POSTed to each host separately, so marking a version on only one
  side silently leaves the other's releases page stale. That went unnoticed for six
  versions: `v1.3.1`…`v1.7.0` were tagged on both hosts, but only GitHub ever received
  the release objects, so Forgejo's page still read `v1.2.0`. For every new version
  create the release on **both** `origin` (Forgejo `http://192.168.23.167:3000`) and
  `github`, with `name` = tag name, `body` = the annotated tag message verbatim,
  `draft=false`, `prerelease=false`, `target_commitish=main`. Get credentials from the
  local store with `git credential fill` (LF-only request file + `cmd /c`) — never write
  them to any file in this repo and never echo them. The 2026-10-14 repair took both
  hosts to 13/13 byte-identical releases (`v1.0.0`…`v1.7.0`); details in `handoff.md`.
- **Never run a destructive batch over `Invoke-RestMethod` output without flattening it
  (2026-11-27).** PowerShell hands back a JSON array from `Invoke-RestMethod` wrapped in a
  single object, so `$list | Where-Object { $_.tag_name -eq $tag }` evaluates
  `[array] -eq 'v2.3.0'`, which returns the matching element(s) and passes the **whole
  array** through. A `foreach (… | Where-Object …) { DELETE }` then deletes every release
  — that is how all 19 releases on BOTH hosts were destroyed while publishing `v2.3.0`.
  Rules: flatten first (`$a = @($x); if ($a.Count -eq 1 -and $a[0] -is [array]) { $a = @($a[0]) }`),
  print the candidate list **and its count**, and refuse to delete when the count is not
  the expected 1. Recovery is possible because the **annotated tag message is the source
  of truth**: `git cat-file -p <tag>`, take everything after the first blank line, POST it
  back with `name=<tag>`, `draft=false`, `prerelease=false`, `target_commitish=main`. The
  2026-11-27 restore recreated all 19 on both hosts and verified `body -ceq tag message`
  per tag, tight enough to also catch the wrapping bug above (which had made an earlier
  verification claim "0 mismatches" while actually comparing whole arrays).

## Handoff lineage

Operational history lives in the sibling maintenance repo handoffs
(`[REDACTED:entropy:46]?3.md`, `...08-18.md`, `...08-10.md`)
and this repo's `docs/TP2_DEPLOYMENT_2026-08-30.md` (verified cluster facts).
`docs/RESTRUCTURE_2026-08-31.md` describes this repo's unification.

`[REDACTED:entropy:42].md` records why TP2 27B prefix caching is off (and when to re-evaluate).

`[REDACTED:entropy:56].md` is the (now-completed) handoff that made the TP2 profile layer
data-driven; `docs/TP2_PROFILE_REFACTOR_VALIDATION_2026-09-05.md` records the static + live
validation that closed it.
