# Recipe archive — `deepseek-nvfp4` (+ `-tune`) on `eugr/spark-vllm-b12x:nightly-20261102`

**Archived 2026-12-17** (user decision: retire the three DeepSeek-V4-Flash 0731
vLLM lanes and delete their node-side assets; repo-side settings, rendered
composes and the runtime patch are kept here).

## Identity

| item | value |
|---|---|
| profiles | `deepseek-nvfp4` (cluster-only service) ＋ `deepseek-nvfp4-tune` (A/B lane, `.conf` + `.conf.base`, byte-identical) |
| model | `nvidia/DeepSeek-V4-Flash-0731-NVFP4` (~172 GB / 48 shards, MIT, non-gated) → `models/deepseek-v4-flash-0731-nvfp4` — **deleted from both nodes 2026-12-17** |
| image | `eugr/spark-vllm-b12x:nightly-20261102` (dated tag; 26 layers) — **deleted from both nodes 2026-12-17** |
| node0 digest | `sha256:19ab778dd57f019c44caf5df91a671cf688923d1c9fa8ce92be0c9acb46d215` |
| node1 digest | `sha256:75a6822a2416648586f99dda1dc6632d75e294bc5960bcb5795bd669ceb0e0ba` |
| stack dirs | `~/docker-stacks/eugr-spark-vllm-b12x` and `~/docker-stacks/eugr-spark-vllm-b12x-tune` (deleted 2026-12-17) |
| contract | TP2 · 262144 ctx · 8 seqs · KV fp8 · DSpark k=5 probabilistic B12X · `CUDAGRAPH_CAPTURE=48` · batched 8192 · GMU 0.85 · prefix caching ON · `SECURITY_OPT=("seccomp=unconfined")` · `aeon` / `:1234` |
| runtime patch | `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py` — single-image pinned to vllm `0.1.dev21830+g8244d1c44` (stock `a92f4243…`/5756 B → patched `56dcb6ca…`/6977 B); applies fail-closed at container start via `CMD_WRAPPER`, staged by `SYNC_DIRS` |

## Why it was retired

User decision **2026-12-17**: retire the DeepSeek-V4-Flash 0731 vLLM family in
favour of the Mia TensorFold DeepSeek-V4.1-Flash lanes (1214 `dsv41flash`;
retired 1017 `dsv41flash`/`dsv41flash-256k8`). The A/B `-tune` lane is retired with it
(it was a byte-copy of `deepseek-nvfp4.conf` for single-knob experiments and
cannot exist without its production sibling). Node assets (image, checkpoint,
caches/stacks/logs) were deleted from both nodes the same day; restore requires
re-downloading the checkpoint and re-pulling the image.

## Benchmark record at archival time (image `nightly-20261102`, 2026-11-05)

`bench-c` `BENCH_IGNORE_EOS=1`, 400 tok/stream, 3 boots × x3 medians:

| C | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Σ |
|---|---|---|---|---|---|---|---|---|---|
| tok/s | 45.6 | 68.7 | 81.5 | 92.5 | 100.1 | 104.2 | 107.9 | 128.7 | **729.5** |

- accept ~45 %; cold start 24m26s; KV pool **439,956 tok** (old 344,195, +27.8 %);
  prefix-hit **48.4×** with byte-identical completions; 200K cold prefill 1984.6
  tok/s (2026-10-08 record); temp-0 gate pos0 83.0 %.
- History / full tables: `docs/BENCHMARKS.md` §12, §5;
  `docs/DEEPSEEK_NVFP4_SPECDECODE_AB_2026-10-08.md`.
- Earlier `nightly-20261006` generation (with its older hotfix pin) archived at
  `_overdue_recipe/deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261006_20261105/`.

## Contents

- `deepseek-nvfp4.conf`, `deepseek-nvfp4-tune.conf`, `deepseek-nvfp4-tune.conf.base`
  — byte-identical archived profiles (SHA256 in `_overdue_recipe/README.md`)
- `docker-compose.deepseek-nvfp4.yml`, `docker-compose.deepseek-nvfp4-tune.yml`
  — deploy-contract composes re-rendered from these confs on 2026-12-17
  (`--api-key` → `<REDACTED:from-cluster.env>`)
- `patches/eugr-spark-vllm-b12x/hotfix-dspark-draft-mxfp4.py` — the live patch
  moved out of repo `patches/` (no other profile used it)

## Restore (if ever needed)

```sh
cp _overdue_recipe/deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261102_20261217/deepseek-nvfp4.conf \
   cluster-profiles.d/deepseek-nvfp4.conf
mkdir -p patches/eugr-spark-vllm-b12x
cp _overdue_recipe/deepseek-nvfp4_eugr-spark-vllm-b12x-nightly-20261102_20261217/patches/eugr-spark-vllm-b12x/*.py \
   patches/eugr-spark-vllm-b12x/
# re-register 'deepseek-nvfp4' (and -tune if needed) in bin/gb10
docker pull eugr/spark-vllm-b12x:nightly-20261102          # node0 (verify 19ab778d…)
docker save eugr/spark-vllm-b12x:nightly-20261102 | \
  ssh -i ~/.ssh/id_gb10_cluster eye@10.0.101.102 docker load  # node1 (verify 75a682a2…)
# re-download nvidia/DeepSeek-V4-Flash-0731-NVFP4 to
# ~/docker-stacks/models/deepseek-v4-flash-0731-nvfp4 on both nodes (48 shards)
~/bin/gb10 use deepseek-nvfp4
```
