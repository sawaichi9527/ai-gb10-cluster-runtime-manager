#!/usr/bin/env python3
"""Headless Z-Image Turbo NVFP4 generation via the ComfyUI HTTP API (node1 gateway).

Presets (all multiples of 16, net-2x upscale friendly):
  1:1  -> 1024x1024  -> upscale 2048x2048
  16:9 -> 1024x576   -> upscale 2048x1152
  9:16 -> 576x1024   -> upscale 1152x2048

Uses z_image_turbo_nvfp4.safetensors + qwen_3_4b_fp8_mixed.safetensors
(+ ae.safetensors VAE), 8 steps, cfg 1, res_multistep/simple by default.

Example:
  python scripts/comfyui-zimage.py --size 16:9 --prompt "a red fox in snow" --seed 42 -o fox.png
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

SIZES = {
    "1:1": ("1024", "1024"),
    "16:9": ("1024", "576"),
    "9:16": ("576", "1024"),
}
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")


def build_prompt(prompt, width, height, seed, steps, prefix, unet, encoder, vae):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": encoder, "type": "lumina2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae}},
        "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3}},
        "5": {"class_type": "EmptySD3LatentImage", "inputs": {"width": int(width), "height": int(height), "batch_size": 1}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "7": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["6", 0]}},
        "8": {"class_type": "KSampler", "inputs": {
            "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
            "latent_image": ["5", 0], "seed": int(seed), "steps": int(steps),
            "cfg": 1.0, "sampler_name": "res_multistep", "scheduler": "simple", "denoise": 1.0,
        }},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def main():
    ap = argparse.ArgumentParser(description="Headless Z-Image Turbo NVFP4 generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=sorted(SIZES), help="preset ratio (1:1, 16:9, 9:16)")
    ap.add_argument("--prompt", required=True, help="text prompt")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="seed (default: time-based)")
    ap.add_argument("--steps", type=int, default=8, help="sampling steps (default 8; 4 = faster draft)")
    ap.add_argument("--prefix", default="z-image-nvfp4", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path (default: z-image-nvfp4_<tag>_<seed>.png in cwd)")
    ap.add_argument("--timeout", type=int, default=600, help="max seconds to wait for the job")
    ap.add_argument("--unet", default="z_image_turbo_nvfp4.safetensors")
    ap.add_argument("--encoder", default="qwen_3_4b_fp8_mixed.safetensors")
    ap.add_argument("--vae", default="ae.safetensors")
    ap.add_argument("--list-sizes", action="store_true", help="print the three presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for k, (w, h) in SIZES.items():
            print(f"{k}: {w}x{h}")
        return 0

    w, h = SIZES[args.size]
    base = args.url.rstrip("/")
    prompt_graph = build_prompt(args.prompt, w, h, args.seed, args.steps, args.prefix,
                                args.unet, args.encoder, args.vae)
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": prompt_graph, "client_id": "comfyui-zimage-cli"})
    pid = res.get("prompt_id")
    if not pid or res.get("node_errors"):
        print("ERROR: submit failed:", json.dumps(res)[:1000], file=sys.stderr)
        return 1
    deadline = time.time() + args.timeout
    entry = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base}/history/{pid}", timeout=10) as r:
                hist = json.load(r) or {}
        except Exception:
            hist = {}
        if pid in hist:
            entry = hist[pid]
            break
        time.sleep(0.5)
    if entry is None:
        print(f"ERROR: timeout waiting for prompt_id {pid}", file=sys.stderr)
        return 1
    status = entry.get("status", {})
    if status.get("status_str") != "success":
        print("ERROR: job failed:", json.dumps(status)[:1000], file=sys.stderr)
        return 1
    images = []
    for node, v in (entry.get("outputs") or {}).items():
        for im in v.get("images") or []:
            images.append(im)
    if not images:
        print("ERROR: no output images in history", file=sys.stderr)
        return 1
    im = images[0]
    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""), "type": im.get("type", "output")})
    with urllib.request.urlopen(f"{base}/view?{q}", timeout=60) as r:
        data = r.read()
    tag = args.size.replace(":", "x")
    out = args.out or f"z-image-nvfp4_{tag}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} size={w}x{h} steps={args.steps} seed={args.seed} "
          f"wall={time.time()-t0:.2f}s file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
