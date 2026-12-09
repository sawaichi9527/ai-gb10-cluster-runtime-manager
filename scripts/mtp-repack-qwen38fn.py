#!/usr/bin/env python3
"""Make an abliterated Qwen3.8-Flash-Next NVFP4 pack loadable by the TensorFold engine.

Why this exists
---------------
dealignai/Qwen3.8-Flash-Next-ABLITERATED-NVFP4 is quantized for vLLM/SGLang: it
stores the MTP MLP experts packed and unquantized
    mtp.layers.0.mlp.experts.gate_up_proj   BF16 [E, 2i, H]
    mtp.layers.0.mlp.experts.down_proj      BF16 [E, H, i]
and keeps the packed tensors inside model-bf16-00011.safetensors.

TensorFold wants exactly what nvidia/Qwen3.8-Flash-Next-NVFP4 ships in
model-fp8-mtp-ple.safetensors:
    mtp.layers.0.mlp.experts.<i>.{gate,up,down}_proj.weight            F8_E4M3
    mtp.layers.0.mlp.experts.<i>.{gate,up,down}_proj.weight_scale_inv  BF16
with 128x128 blocks, q = clamp(w / s) and s = amax(block) / 448, and the engine
**multiplies** the FP8 weight by weight_scale_inv (so that tensor holds s, not 1/s).
It also refuses any checkpoint tensor it does not consume, so the two packed
tensors have to leave the shard, not just the index.

What it does (idempotent-ish: run once on a fresh download)
  1. reads the packed BF16 experts, writes mtp-experts-fp8.safetensors with
     1536 FP8 weights + 1536 block scales, index entries added;
  2. rewrites model-bf16-00011.safetensors without the two packed tensors;
  3. refreshes model.safetensors.index.json (weight_map + metadata.total_size).

Run it inside the engine image (it needs torch + safetensors):
    docker run --rm -v ~/docker-stacks/models:/models \
      -v ~/Downloads/gb10-workspace/bin:/scripts:ro \
      --entrypoint python3 tensorfold-qwen38fn:zig-db28187 \
      /scripts/mtp-repack-qwen38fn.py
The files land as root: chown them back to the owning user before rsync to the worker.

Measured on the dealignai pack (2026-12-09): MTP acceptance 611/1283 = 47.6 %,
C1 decode 31.3 tok/s (drafts off) -> 64.9 tok/s (drafts on).
"""
import json
import os
import sys
import time

import torch
from safetensors.torch import load_file, save_file

D = os.environ.get("MODEL_DIR", "/models/qwen3.8-flash-next-abliterated-nvfp4-dealignai")
SRC = os.path.join(D, "model-bf16-00011.safetensors")
OUT = os.path.join(D, "mtp-experts-fp8.safetensors")
IDX = os.path.join(D, "model.safetensors.index.json")
P = "mtp.layers.0.mlp.experts."
PACKED = (P + "gate_up_proj", P + "down_proj")
E4M3_MAX, BS = 448.0, 128


def q_block(w):
    """[r, c] float -> (fp8 E4M3 [r, c], BF16 scale_inv [r/128, c/128]) with w ~= q * s."""
    r, c = w.shape
    if r % BS or c % BS:
        raise SystemExit("block size mismatch: %s" % ((r, c),))
    w = w.to(torch.float32).contiguous()
    blocks = w.view(r // BS, BS, c // BS, BS)
    amax = blocks.abs().amax(dim=(1, 3), keepdim=True).clamp_min(1e-12)
    s = amax / E4M3_MAX
    q = (blocks / s).clamp(-E4M3_MAX, E4M3_MAX).to(torch.float8_e4m3fn)
    sinv = s.squeeze(1).squeeze(2).to(torch.bfloat16)   # the engine multiplies by this
    return q.reshape(r, c).contiguous(), sinv.contiguous()


def main():
    t0 = time.time()
    if not os.path.isfile(SRC):
        raise SystemExit("missing %s" % SRC)
    print("loading %s (%.2f GB)" % (SRC, os.path.getsize(SRC) / 1e9), flush=True)
    sd = load_file(SRC, device="cpu")
    if PACKED[0] not in sd:
        raise SystemExit("no %s: already repacked, or a different pack" % PACKED[0])

    gu, dp = sd[PACKED[0]], sd[PACKED[1]]
    E, two_i, H = gu.shape
    i = two_i // 2
    print("experts=%d gate/up=[%d,%d] down=%s" % (E, i, H, tuple(dp.shape)), flush=True)

    out = {}
    for e in range(E):
        for name, t in (("gate_proj", gu[e, :i, :]), ("up_proj", gu[e, i:, :]), ("down_proj", dp[e])):
            q, s = q_block(t)
            out["%s%d.%s.weight" % (P, e, name)] = q
            out["%s%d.%s.weight_scale_inv" % (P, e, name)] = s
        if e % 128 == 0:
            print("  %d/%d experts (%.1f min)" % (e, E, (time.time() - t0) / 60), flush=True)

    tmp = OUT + ".tmp"
    save_file(out, tmp, metadata={"format": "pt"})
    os.replace(tmp, OUT)
    print("wrote %s (%.2f GB)" % (OUT, os.path.getsize(OUT) / 1e9), flush=True)

    # the loader refuses tensors it does not consume: drop the packed ones from the shard
    for k in PACKED:
        del sd[k]
    tmp = SRC + ".tmp"
    save_file({k: v.contiguous() for k, v in sd.items()}, tmp, metadata={"format": "pt"})
    del sd
    os.replace(tmp, SRC)
    print("rewrote %s (%.2f GB, packed tensors removed)" % (SRC, os.path.getsize(SRC) / 1e9), flush=True)

    idx = json.load(open(IDX))
    wm = idx["weight_map"]
    for k in out:
        wm[k] = os.path.basename(OUT)
    for k in PACKED:
        wm.pop(k, None)
    shards = sorted(set(wm.values()))
    total = sum(os.path.getsize(os.path.join(D, s)) for s in shards)
    idx.setdefault("metadata", {})["total_size"] = total
    with open(IDX + ".tmp", "w") as f:
        json.dump(idx, f, indent=1)
    os.replace(IDX + ".tmp", IDX)
    print("index: %d shards, %d tensors, total_size=%d" % (len(shards), len(wm), total), flush=True)
    print("REPACK OK in %.1f min" % ((time.time() - t0) / 60), flush=True)


if __name__ == "__main__":
    sys.exit(main())
