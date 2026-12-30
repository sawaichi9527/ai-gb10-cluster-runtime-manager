#!/usr/bin/env python3
"""Headless NoobAI-XL 1.1 (Epsilon, SDXL) generation via ComfyUI HTTP API.

Checkpoint (custom deployment, no jdaln profile):
  models/checkpoints/NoobAI-XL-v1.1.safetensors (7.105 GB single file, SDXL arch)
  License: Fair AI Public License 1.0-SD + NoobAI terms (non-commercial output).
  Uses ComfyUI CheckpointLoaderSimple; optional SDXL LoRA stack via LoraLoader;
  recommended sampling: euler_ancestral (Euler a), 28 steps, CFG 5.5,
  quality prefix `masterpiece, best quality, newest, absurdres, highres, safe,`
  and the official negative prompt.

Presets:
  1m    1:1 1024x1024, 16:9 1024x576, 9:16 576x1024
  sdxl  1:1 1024x1024, 16:9 1344x768, 9:16 768x1344,
        3:2 1216x832, 2:3 832x1216, 4:3 1152x896, 3:4 896x1152
  fhd   SDXL native base generation -> 4x-UltraSharp 4x -> lanczos resize
        (center crop) to exact 1:1 1080x1080, 16:9 1920x1080, 9:16 1080x1920
        (bases: 1024x1024 / 1344x768 / 768x1344)

Examples:
  python scripts/comfyui-noobai.py --size 1:1 --prompt "1girl, silver hair, ... " --seed 42 -o out.png
  python scripts/comfyui-noobai.py --resolution sdxl --size 2:3 --lora my_lora.safetensors:0.8 --prompt "..." -o card.png
  python scripts/comfyui-noobai.py --resolution fhd --size 16:9 --prompt "..." -o wallpaper.png
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RATIOS_1M = {"1:1": (1024, 1024), "16:9": (1024, 576), "9:16": (576, 1024)}
RATIOS_SDXL = {
    "1:1": (1024, 1024),
    "16:9": (1344, 768),
    "9:16": (768, 1344),
    "3:2": (1216, 832),
    "2:3": (832, 1216),
    "4:3": (1152, 896),
    "3:4": (896, 1152),
}
RATIOS_FHD = {
    "1:1": ((1024, 1024), (1080, 1080)),
    "16:9": ((1344, 768), (1920, 1080)),
    "9:16": ((768, 1344), (1080, 1920)),
}
POSITIVE_PREFIX = "masterpiece, best quality, newest, absurdres, highres, safe, "
NEGATIVE_DEFAULT = ("nsfw, worst quality, old, early, low quality, lowres, signature, username, logo, "
                    "bad hands, mutated hands, mammal, anthro, furry, ambiguous form, feral, semi-anthro")
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_CKPT = "NoobAI-XL-v1.1.safetensors"
DEFAULT_UPSCALE_MODEL = "4x-UltraSharp.pth"


def dims_for(size, resolution):
    if resolution == "1m":
        if size not in RATIOS_1M:
            raise ValueError("1m preset supports sizes 1:1, 16:9, 9:16")
        return RATIOS_1M[size], RATIOS_1M[size]
    if resolution == "sdxl":
        return RATIOS_SDXL[size], RATIOS_SDXL[size]
    if resolution == "fhd":
        if size not in RATIOS_FHD:
            raise ValueError("fhd preset supports sizes 1:1, 16:9, 9:16")
        return RATIOS_FHD[size]
    raise ValueError(resolution)


def parse_loras(items):
    parsed = []
    for raw in items or []:
        name, strength = raw, 1.0
        if ":" in raw:
            candidate, s = raw.rsplit(":", 1)
            try:
                strength = float(s)
                name = candidate
            except ValueError:
                pass
        parsed.append((name, strength))
    return parsed


def build_prompt(prompt, negative, width, height, seed, steps, cfg, sampler_name, scheduler,
                 prefix, ckpt_name, loras, base_dims=None, target_dims=None, upscale_model=None):
    g = {
        "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": ckpt_name}},
    }
    model_ref = ["ckpt", 0]
    clip_ref = ["ckpt", 1]
    for i, (lora_name, strength) in enumerate(loras):
        nid = f"lora{i}"
        g[nid] = {"class_type": "LoraLoader", "inputs": {
            "model": model_ref, "clip": clip_ref, "lora_name": lora_name,
            "strength_model": float(strength), "strength_clip": float(strength)}}
        model_ref = [nid, 0]
        clip_ref = [nid, 1]
    g.update({
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": clip_ref, "text": prompt}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": clip_ref, "text": negative}},
        "latent": {"class_type": "EmptyLatentImage", "inputs": {
            "width": int(width), "height": int(height), "batch_size": 1}},
        "sampler": {"class_type": "KSampler", "inputs": {
            "model": model_ref, "positive": ["pos", 0], "negative": ["neg", 0],
            "latent_image": ["latent", 0], "seed": int(seed), "steps": int(steps),
            "cfg": float(cfg), "sampler_name": sampler_name, "scheduler": scheduler, "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["sampler", 0], "vae": ["ckpt", 2]}},
    })
    img_ref = ["dec", 0]
    if target_dims is not None:
        g["upscale_loader"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscale_model}}
        g["upscale"] = {"class_type": "ImageUpscaleWithModel", "inputs": {
            "upscale_model": ["upscale_loader", 0], "image": img_ref}}
        g["scale"] = {"class_type": "ImageScale", "inputs": {
            "image": ["upscale", 0], "upscale_method": "lanczos",
            "width": int(target_dims[0]), "height": int(target_dims[1]), "crop": "center"}}
        img_ref = ["scale", 0]
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": img_ref, "filename_prefix": prefix}}
    return g


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        print("ERROR: HTTP", e.code, e.read().decode("utf-8", "replace")[:3000], file=sys.stderr)
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser(description="Headless NoobAI-XL 1.1 Epsilon generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=["1:1", "16:9", "9:16", "3:2", "2:3", "4:3", "3:4"],
                    help="aspect ratio preset (1:1/16:9/9:16 for 1m & fhd; all 7 for sdxl)")
    ap.add_argument("--resolution", default="1m", choices=["1m", "sdxl", "fhd"],
                    help="1m (1024-class quick check), sdxl (NoobAI native buckets), fhd (1M + 4x-UltraSharp -> exact 1080 class)")
    ap.add_argument("--prompt", help="tag prompt (without quality prefix)")
    ap.add_argument("--negative", default=NEGATIVE_DEFAULT, help="negative prompt (default NoobAI official)")
    ap.add_argument("--no-quality-prefix", action="store_true",
                    help="do not prepend 'masterpiece, best quality, newest, absurdres, highres, safe, '")
    ap.add_argument("--lora", action="append", default=[],
                    help="LoRA filename with optional strength: name.safetensors[:1.0]; repeatable")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=28, help="sampling steps (NoobAI default 28)")
    ap.add_argument("--cfg", type=float, default=5.5, help="CFG scale (NoobAI default 5.5; recommended 5-6)")
    ap.add_argument("--sampler", default="euler_ancestral", help="sampler_name (NoobAI recommends Euler a)")
    ap.add_argument("--scheduler", default="normal", help="scheduler (default normal)")
    ap.add_argument("--prefix", default="noobai-xl-1.1", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=600, help="max seconds to wait for the job")
    ap.add_argument("--ckpt", default=DEFAULT_CKPT, help="checkpoint filename")
    ap.add_argument("--upscale-model", default=DEFAULT_UPSCALE_MODEL, help="upscale model for --resolution fhd")
    ap.add_argument("--list-sizes", action="store_true", help="print all presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for s in ("1:1", "16:9", "9:16"):
            print(f"1m {s}: {RATIOS_1M[s][0]}x{RATIOS_1M[s][1]}")
        for s in ("1:1", "16:9", "9:16", "3:2", "2:3", "4:3", "3:4"):
            print(f"sdxl {s}: {RATIOS_SDXL[s][0]}x{RATIOS_SDXL[s][1]}")
        for s in ("1:1", "16:9", "9:16"):
            base, target = RATIOS_FHD[s]
            print(f"fhd {s}: {target[0]}x{target[1]} (base {base[0]}x{base[1]} + 4x-UltraSharp + scale)")
        return 0
    if not args.prompt:
        ap.error("--prompt is required unless --list-sizes is given")
    try:
        base_dims, target_dims = dims_for(args.size, args.resolution)
    except ValueError as e:
        ap.error(str(e))
    prompt = args.prompt if args.no_quality_prefix else POSITIVE_PREFIX + args.prompt
    loras = parse_loras(args.lora)
    if args.resolution == "fhd":
        w, h = base_dims
        out_w, out_h = target_dims
        graph = build_prompt(prompt, args.negative, w, h, args.seed, args.steps, args.cfg,
                             args.sampler, args.scheduler, args.prefix, args.ckpt, loras,
                             target_dims=target_dims, upscale_model=args.upscale_model)
    else:
        w, h = base_dims
        out_w, out_h = w, h
        graph = build_prompt(prompt, args.negative, w, h, args.seed, args.steps, args.cfg,
                             args.sampler, args.scheduler, args.prefix, args.ckpt, loras)
    base = args.url.rstrip("/")
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-noobai-cli"})
    pid = res.get("prompt_id")
    if not pid or res.get("node_errors"):
        print("ERROR: submit failed:", json.dumps(res)[:1500], file=sys.stderr)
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
        print("ERROR: job failed:", json.dumps(status)[:1500], file=sys.stderr)
        return 1
    images = []
    for node, v in (entry.get("outputs") or {}).items():
        for im in v.get("images") or []:
            images.append(im)
    if not images:
        print("ERROR: no output images in history", file=sys.stderr)
        return 1
    im = images[0]
    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im.get("subfolder", ""),
                                "type": im.get("type", "output")})
    with urllib.request.urlopen(f"{base}/view?{q}", timeout=120) as r:
        data = r.read()
    out = args.out or f"noobai-xl-1.1_{args.resolution}_{args.size.replace(':', 'x')}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} resolution={args.resolution} size={args.size} base={w}x{h} "
          f"requested_output={out_w}x{out_h} steps={args.steps} cfg={args.cfg} "
          f"sampler={args.sampler}/{args.scheduler} loras={loras} seed={args.seed} "
          f"wall={time.time()-t0:.2f}s file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
