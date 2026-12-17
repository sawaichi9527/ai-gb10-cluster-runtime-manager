# Recipe archive — `deepseek` on `eugr/spark-vllm-b12x:nightly-20261102`

**Archived 2026-12-17** (user decision: retire the three DeepSeek-V4-Flash 0731
vLLM lanes and delete their node-side assets; the repo-side settings, rendered
composes and patches are kept here).

## Identity

| item | value |
|---|---|
| profile | `deepseek` (cluster-only service, `LAUNCH_STYLE=compose`) |
| model | `models/deepseek-v4-flash-0731-dspark-ablit` (166.9 GB / 48 shards; drowzeys `keys-DeepSeekV4-Flash-GA-0731-Dspark-Abliterated-Anchored-Tensors`, HF sha `a1e6937…`; 26 body `wo_b` tensors edited, MTP/draft byte-identical to official) — **deleted from both nodes 2026-12-17** |
| image | `eugr/spark-vllm-b12x:nightly-20261102` (dated tag; 26 layers, ~9.5 GB compressed; FlashInfer `9873d7a3…`) — **deleted from both nodes 2026-12-17** |
| node0 digest | `sha256:19ab778dd57f019c44caf5df91a671cf688923d1c9fa8ce92be0c9acb46d215` |
| node1 digest | `sha256:75a6822a2416648586f99dda1dc6632d75e294bc5960bcb5795bd669ceb0e0ba` |
| stack dir | `~/docker-stacks/eugr-spark-vllm-b12x-deepseek` (deleted 2026-12-17) |
| contract | TP2 · 262144 ctx · 8 seqs · KV fp8 · DSpark k=7 probabilistic B12X · `CUDAGRAPH_CAPTURE=64` · batched 8192 · GMU 0.85 · prefix caching ON · `SECURITY_OPT=("seccomp=unconfined")` · `aeon` / `:1234` |
| patches | none (`CMD_WRAPPER`/`SYNC_DIRS` absent; b12x loader needs io_uring seccomp=unconfined only) |

## Why it was retired

User decision **2026-12-17**: retire the old DeepSeek-V4-Flash 0731 vLLM family
(`deepseek`, `deepseek-vision`, `deepseek-nvfp4` plus the `deepseek-nvfp4-tune`
A/B lane) in favour of the Mia TensorFold DeepSeek-V4.1-Flash lanes
(1214 `dsv41flash`, plus the retired 1017 `dsv41flash`/`dsv41flash-256k8`). All node-side assets
(image, 3 checkpoints, caches/stacks/logs) were deleted from both nodes the same
day; restore requires re-downloading the checkpoint and re-pulling the image.

## Benchmark record at archival time (image `nightly-20261102`, 2026-11-05)

`bench-c` `BENCH_IGNORE_EOS=1`, 400 tok/stream, 2 boots × x3 medians:

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| tok/s | 45.0 | 65.9 | 80.3 | 94.9 | 103.5 | 105.9 | 109.0 | 122.0 | **686.5** |

- accept 31–33 %; cold start 17m46s; KV pool **499,760 tok** (old 407,775, +22.6 %);
  prefix-hit **40.0×** with byte-identical completions; 261K prefill 1947 tok/s
  (2026-10-09 record); garble soak 3/3 PASS.
- History / full tables: `docs/BENCHMARKS.md` §12, §3.2;
  `docs/DEEPSEEK_B12X_RECIPE_AB_2026-10-09.md`.
- Earlier Anemll recipe archived at
  `_overdue_recipe/deepseek_anemll-dspark-vllm-gx10-011_20261009/`.

## Contents

- `deepseek.conf` — byte-identical archived profile (SHA256 in `_overdue_recipe/README.md`)
- `docker-compose.deepseek.yml` — deploy-contract compose re-rendered from the
  archived conf on 2026-12-17 (`--api-key` → `<REDACTED:from-cluster.env>`)

## Restore (if ever needed)

```sh
cp _overdue_recipe/deepseek_eugr-spark-vllm-b12x-nightly-20261102_20261217/deepseek.conf \
   cluster-profiles.d/deepseek.conf
# re-register 'deepseek' in bin/gb10 (PROFILES_BY_NAME, list/help, case patterns)
docker pull eugr/spark-vllm-b12x:nightly-20261102          # node0 (verify digest 19ab778d…)
docker save eugr/spark-vllm-b12x:nightly-20261102 | \
  ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 docker load  # node1 (verify 75a682a2…)
# re-download the checkpoint to ~/docker-stacks/models/deepseek-v4-flash-0731-dspark-ablit
# on both nodes (drowzeys HF repo, sha a1e6937…; verify 48 shards)
~/bin/gb10 use deepseek
```

Notes: the image tag is a dated tag; if Docker Hub no longer serves it, rebuild
pull/save steps from the upstream `eugr/spark-vllm-docker` recipe. `gb10` no
longer accepts the retired profile names until the `bin/gb10` registration is
restored.
