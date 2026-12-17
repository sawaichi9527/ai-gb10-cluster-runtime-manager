# Recipe archive — `deepseek-vision` on `eugr/spark-vllm-b12x:nightly-20261102`

**Archived 2026-12-17** (user decision: retire the three DeepSeek-V4-Flash 0731
vLLM lanes and delete their node-side assets; repo-side settings and rendered
compose are kept here).

## Identity

| item | value |
|---|---|
| profile | `deepseek-vision` (cluster-only service, `LAUNCH_STYLE=compose`) |
| model | `models/deepseek-v4-flash-vision-exp-ablit` (167.8 GB / 48 shards; abliterated official Vision-EXP, ABLIT_META 26 tensors layers 10–35 `wo_b`, all MTP/draft tensors byte-identical hardlinks of official) — **deleted from both nodes 2026-12-17** |
| image | `eugr/spark-vllm-b12x:nightly-20261102` (dated tag; 26 layers) — **deleted from both nodes 2026-12-17** |
| node0 digest | `sha256:19ab778dd57f019c44caf5df91a671cf688923d1c9fa8ce92be0c9acb46d215` |
| node1 digest | `sha256:75a6822a2416648586f99dda1dc6632d75e294bc5960bcb5795bd669ceb0e0ba` |
| stack dir | `~/docker-stacks/eugr-spark-vllm-b12x-vision` (deleted 2026-12-17) |
| contract | TP2 · 262144 ctx · 8 seqs · KV fp8 · native vision `--limit-mm-per-prompt {"image":8}` · DSpark k=6 probabilistic B12X · `CUDAGRAPH_CAPTURE=56` · batched 8192 · GMU 0.85 · prefix caching ON · `SECURITY_OPT=("seccomp=unconfined")` · `aeon` / `:1234` |
| patches | none (`CMD_WRAPPER`/`SYNC_DIRS` absent — native vision, no MiaAI hotfixes) |

## Why it was retired

User decision **2026-12-17**: retire the DeepSeek-V4-Flash 0731 vLLM family in
favour of the Mia TensorFold DeepSeek-V4.1-Flash lanes (1214 `dsv41flash`;
retired 1017 `dsv41flash`/`dsv41flash-256k8`). The 1017/1214 lanes carry vision
natively via their kit, so this lane's multimodal role is covered. Node assets
(image, checkpoint, caches/stacks/logs) were deleted from both nodes the same
day; restore requires re-downloading the checkpoint and re-pulling the image.

## Benchmark record at archival time (image `nightly-20261102`, 2026-11-05)

`bench-c` `BENCH_IGNORE_EOS=1`, 400 tok/stream, 3 boots × x3 medians:

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| tok/s | 33.2 | 46.6 | 58.5 | 73.7 | 80.5 | 88.7 | 90.9 | 92.0 | **536.1** |

- accept ~25 %; cold start 17m46s; KV pool **487,718 tok** (old 413,967, +17.8 %);
  prefix-hit **44.1×** with byte-identical completions; image input 1img
  C=1 47.3 / C=8 151.0 tok/s, 0 error.
- History / full tables: `docs/BENCHMARKS.md` §12, §4;
  `docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md`.
- Earlier Anemll recipe (with `patches/dspark-vision/` and 17 hotfixes) archived at
  `_overdue_recipe/deepseek-vision_anemll-dspark-vllm-gx10-011_20261009/`.

## Contents

- `deepseek-vision.conf` — byte-identical archived profile (SHA256 in `_overdue_recipe/README.md`)
- `docker-compose.deepseek-vision.yml` — deploy-contract compose re-rendered from
  the archived conf on 2026-12-17 (`--api-key` → `<REDACTED:from-cluster.env>`)

## Restore (if ever needed)

```sh
cp _overdue_recipe/deepseek-vision_eugr-spark-vllm-b12x-nightly-20261102_20261217/deepseek-vision.conf \
   cluster-profiles.d/deepseek-vision.conf
# re-register 'deepseek-vision' in bin/gb10
docker pull eugr/spark-vllm-b12x:nightly-20261102          # node0 (verify 19ab778d…)
docker save eugr/spark-vllm-b12x:nightly-20261102 | \
  ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 docker load  # node1 (verify 75a682a2…)
# re-download the Vision-EXP abliterated checkpoint to
# ~/docker-stacks/models/deepseek-v4-flash-vision-exp-ablit on both nodes
# (source/material details in docs/DEEPSEEK_VISION_B12X_RECIPE_AB_2026-10-09.md;
#  verify 48 shards / ABLIT_META)
~/bin/gb10 use deepseek-vision
```
