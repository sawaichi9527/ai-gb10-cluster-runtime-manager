#!/usr/bin/env python3
"""Headless Z-Image Turbo NVFP4 generation via the ComfyUI HTTP API (node1 gateway).

Presets (all multiples of 16, net-2x upscale friendly):
  1:1  -> 1024x1024  -> upscale 2048x2048
  16:9 -> 1024x576   -> upscale 2048x1152
  9:16 -> 576x1024   -> upscale 1152x2048

Uses z_image_turbo_nvfp4.safetensors + qwen_3_4b_fp8_mixed.safetensors
(+ ae.safetensors VAE), 8 steps, cfg 1, res_multistep/simple by default.

Upscale mode (--mode upscale --image <1M image>): 4x-UltraSharp 4x then
ImageScaleBy 0.5 (net exact 2x, aspect preserved) + Z-Image img2img redraw
(5 steps, denoise 0.33, dpmpp_2m_sde/beta), mirrors the UI workflow
Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp:
  1024x1024 -> 2048x2048 (1:1)
  1024x576  -> 2048x1152 (16:9)
  576x1024  -> 1152x2048 (9:16)

Example:
  python scripts/comfyui-zimage.py --size 16:9 --prompt "a red fox in snow" --seed 42 -o fox.png
  python scripts/comfyui-zimage.py --mode upscale --image fox.png --seed 42 -o fox_2k.png
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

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


def build_upscale_prompt(image_name, prompt, negative, seed, steps, denoise, prefix,
                         unet, encoder, vae, upscale_model):
    return {
        "load": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": encoder, "type": "lumina2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": vae}},
        "4": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": 3}},
        "upmodel": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": upscale_model}},
        "up": {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["upmodel", 0], "image": ["load", 0]}},
        "scale": {"class_type": "ImageScaleBy", "inputs": {"image": ["up", 0], "upscale_method": "lanczos", "scale_by": 0.5}},
        "enc_latent": {"class_type": "VAEEncode", "inputs": {"pixels": ["scale", 0], "vae": ["3", 0]}},
        "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": prompt}},
        "7": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": negative}},
        "8": {"class_type": "KSampler", "inputs": {
            "model": ["4", 0], "positive": ["6", 0], "negative": ["7", 0],
            "latent_image": ["enc_latent", 0], "seed": int(seed), "steps": int(steps),
            "cfg": 1.0, "sampler_name": "dpmpp_2m_sde", "scheduler": "beta", "denoise": float(denoise),
        }},
        "9": {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": prefix}},
    }


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def upload_image(base, path):
    if not os.path.isfile(path):
        return path
    boundary = "----comfyui" + uuid.uuid4().hex
    with open(path, "rb") as f:
        data = f.read()
    name = os.path.basename(path)
    parts = []

    def field(k, v, filename=None, ctype=None):
        h = f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"'
        if filename:
            h += f'; filename="{filename}"\r\nContent-Type: {ctype or "application/octet-stream"}'
        h += "\r\n\r\n"
        parts.append(h.encode() + v + b"\r\n")

    field("overwrite", b"true")
    field("type", b"input")
    field("image", data, filename=name, ctype="image/png")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(base + "/upload/image", data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.load(r)
    sub = (j.get("subfolder") or "").strip("/")
    return f"{sub}/{j['name']}" if sub else j["name"]


def main():
    ap = argparse.ArgumentParser(description="Headless Z-Image Turbo NVFP4 generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--mode", default="t2i", choices=["t2i", "upscale"],
                    help="t2i (default) or upscale (4x-UltraSharp net 2x img2img redraw to 2K)")
    ap.add_argument("--image", help="input image path (uploaded) or existing ComfyUI input name; required for --mode upscale")
    ap.add_argument("--size", default="1:1", choices=sorted(SIZES), help="preset ratio (1:1, 16:9, 9:16)")
    ap.add_argument("--prompt", help="text prompt (default for upscale: 'masterpiece, 8k')")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="seed (default: time-based)")
    ap.add_argument("--steps", type=int, default=None, help="sampling steps (t2i default 8, upscale default 5)")
    ap.add_argument("--denoise", type=float, default=0.33, help="upscale img2img denoise (default 0.33)")
    ap.add_argument("--prefix", default="z-image-nvfp4", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path (default: z-image-nvfp4_<tag>_<seed>.png in cwd)")
    ap.add_argument("--timeout", type=int, default=600, help="max seconds to wait for the job")
    ap.add_argument("--unet", default="z_image_turbo_nvfp4.safetensors")
    ap.add_argument("--encoder", default="qwen_3_4b_fp8_mixed.safetensors")
    ap.add_argument("--vae", default="ae.safetensors")
    ap.add_argument("--upscale-model", default="4x-UltraSharp.pth")
    ap.add_argument("--list-sizes", action="store_true", help="print the three presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for k, (w, h) in SIZES.items():
            uw, uh = int(w) * 2, int(h) * 2
            print(f"{k}: {w}x{h} -> upscale 2K {uw}x{uh}")
        return 0

    base = args.url.rstrip("/")
    w = h = None
    if args.mode == "t2i":
        if not args.prompt:
            ap.error("--prompt is required for --mode t2i")
        steps = args.steps if args.steps is not None else 8
        w, h = SIZES[args.size]
        prompt_graph = build_prompt(args.prompt, w, h, args.seed, steps, args.prefix,
                                    args.unet, args.encoder, args.vae)
    else:
        if not args.image:
            ap.error("--image is required for --mode upscale")
        steps = args.steps if args.steps is not None else 5
        image_name = upload_image(base, args.image)
        prompt = args.prompt or "masterpiece, 8k"
        prompt_graph = build_upscale_prompt(image_name, prompt, "", args.seed, steps, args.denoise,
                                            args.prefix, args.unet, args.encoder, args.vae, args.upscale_model)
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
    if args.mode == "t2i":
        out = args.out or f"z-image-nvfp4_{tag}_{args.seed}.png"
        desc = f"mode=t2i size={w}x{h} steps={steps}"
    else:
        out = args.out or f"z-image-nvfp4_upscale_{tag}_{args.seed}.png"
        desc = f"mode=upscale image={args.image} steps={steps} denoise={args.denoise} target=2x ({args.size})"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} {desc} seed={args.seed} "
          f"wall={time.time()-t0:.2f}s file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
