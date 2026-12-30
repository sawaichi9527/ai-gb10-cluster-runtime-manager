#!/usr/bin/env python3
"""Headless Qwen-Image 2.1 Turbo generation via the ComfyUI HTTP API (node1 gateway).

Model (jdaln v1.3.0 recipe, int8_convrot):
  diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors
  text_encoders/qwen3vl_8b_int8_convrot.safetensors (w4a8 symlink)
  vae/qwen_image_2.1_vae_bf16.safetensors
Graph mirrors the official image_qwen_image_2_1_turbo_t2i template:
UNETLoader -> QwenImage21Cache -> CFGGuider(cfg 1) -> SamplerCustomAdvanced with
ManualSigmas + euler, TextEncodeQwenImage21, EmptyLatentImage. Prompt enhancer is
off (raw prompt).

Sizes follow the official template's ResolutionSelector formula:
  aspect_ratio x megapixels x 1024^2, rounded to multiple 64 (not hardcoded).
  1mp mode: 1:1 -> 1.0 MP -> 1024x1024; 16:9 / 9:16 -> 0.5625 MP -> 1024x576 / 576x1024.
  2k mode:  all ratios -> 4.0 MP -> 2048x2048 / 2752x1536 / 1536x2752 (official Qwen presets).

Examples:
  python scripts/comfyui-qwen21.py --size 16:9 --prompt "a red fox in snow" --seed 42 -o fox.png
  python scripts/comfyui-qwen21.py --size 16:9 --resolution 2k --prompt "poster" --seed 42 -o poster_2k.png
"""
import argparse
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
import uuid

RATIOS = {
    "1:1": (1, 1),
    "16:9": (16, 9),
    "9:16": (9, 16),
}
MULTIPLE = 64
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
SIGMAS = "1.0, 0.978453, 0.95418, 0.926626, 0.89508, 0.845148, 0.704534, 0.414568, 0"
DEFAULT_UNET = "qwen_image_2.1_turbo_int8_convrot.safetensors"
DEFAULT_CLIP = "qwen3vl_8b_int8_convrot.safetensors"
DEFAULT_VAE = "qwen_image_2.1_vae_bf16.safetensors"


def selector_dims(ratio, resolution):
    """Same math as ComfyUI ResolutionSelector (round to nearest multiple)."""
    w_r, h_r = RATIOS[ratio]
    if resolution == "2k":
        megapixels = 4.0
    else:
        megapixels = 1.0 if ratio == "1:1" else 0.5625
    scale = math.sqrt((megapixels * 1024 * 1024) / (w_r * h_r))
    width = round(w_r * scale / MULTIPLE) * MULTIPLE
    height = round(h_r * scale / MULTIPLE) * MULTIPLE
    return width, height, megapixels


def build_prompt(prompt, width, height, seed, prefix, unet, clip_name, vae_name, resolution=1024):
    return {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "cache": {"class_type": "QwenImage21Cache", "inputs": {"model": ["unet", 0], "device": "auto", "dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "qwen_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
        "enc": {"class_type": "TextEncodeQwenImage21", "inputs": {
            "clip": ["clip", 0], "prompt": prompt, "negative_prompt": "", "resolution": int(resolution),
        }},
        "latent": {"class_type": "EmptyLatentImage", "inputs": {"width": int(width), "height": int(height), "batch_size": 1}},
        "guider": {"class_type": "CFGGuider", "inputs": {
            "model": ["cache", 0], "positive": ["enc", 0], "negative": ["enc", 1], "cfg": 1.0,
        }},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIGMAS}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed)}},
        "samp": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["latent", 0],
        }},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["samp", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    }


def build_edit_prompt(prompt, image_name, seed, prefix, unet, clip_name, vae_name, resolution=0):
    return {
        "load": {"class_type": "LoadImage", "inputs": {"image": image_name}},
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "cache": {"class_type": "QwenImage21Cache", "inputs": {"model": ["unet", 0], "device": "auto", "dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "qwen_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
        "enc": {"class_type": "TextEncodeQwenImage21", "inputs": {
            "clip": ["clip", 0], "prompt": prompt, "negative_prompt": "",
            "resolution": int(resolution), "vae": ["vae", 0], "images.image_1": ["load", 0],
        }},
        "guider": {"class_type": "CFGGuider", "inputs": {
            "model": ["cache", 0], "positive": ["enc", 0], "negative": ["enc", 1], "cfg": 1.0,
        }},
        "sampler": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "ManualSigmas", "inputs": {"sigmas": SIGMAS}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed)}},
        "samp": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["enc", 2],
        }},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["samp", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    }


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def upload_image(base, path):
    """Upload a local image via /upload/image; return the input name. If path is not a
    local file, treat it as an existing ComfyUI input filename."""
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
    # if a subfolder is returned, LoadImage accepts "subfolder/name"
    sub = (j.get("subfolder") or "").strip("/")
    return f"{sub}/{j['name']}" if sub else j["name"]


def main():
    ap = argparse.ArgumentParser(description="Headless Qwen-Image 2.1 Turbo generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=sorted(RATIOS), help="aspect ratio preset (1:1, 16:9, 9:16)")
    ap.add_argument("--resolution", default="1mp", choices=["1mp", "2k"],
                    help="1mp (1024-class base) or 2k (native 2K, ~4MP via ResolutionSelector 4.0 @ multiple 64 -> official presets)")
    ap.add_argument("--prompt", help="text prompt/instruction (required unless --list-sizes or --mode bgremove)")
    ap.add_argument("--mode", default="t2i", choices=["t2i", "edit", "bgremove"],
                    help="t2i (default); edit (--image + --prompt); bgremove (--image, runs Turbo background removal)")
    ap.add_argument("--image", help="input image path (local file uploaded via /upload/image) or existing ComfyUI input name; required for edit/bgremove")
    ap.add_argument("--reference-resolution", type=int, default=0,
                    help="edit/bgremove reference resolution (0 = keep input size rounded to 32; template default 0)")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--prefix", default="qwen-image-2.1-turbo", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path (default: qwen-image-2.1-turbo_<mode>_<tag>_<seed>.png in cwd)")
    ap.add_argument("--timeout", type=int, default=900, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--list-sizes", action="store_true", help="print the computed presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for resolution in ("1mp", "2k"):
            for k in sorted(RATIOS):
                w, h, mp = selector_dims(k, resolution)
                print(f"{resolution} {k}: {w}x{h} (megapixels {mp}, multiple {MULTIPLE})")
        return 0

    base = args.url.rstrip("/")
    w = h = None
    if args.mode == "t2i":
        if not args.prompt:
            ap.error("--prompt is required unless --list-sizes is given")
        w, h, mp = selector_dims(args.size, args.resolution)
        graph = build_prompt(args.prompt, w, h, args.seed, args.prefix, args.unet, args.clip_name, args.vae)
    else:
        if not args.image:
            ap.error(f"--image is required for --mode {args.mode}")
        prompt = args.prompt
        if args.mode == "bgremove" and not prompt:
            prompt = "Remove the background, and output a PNG image"
        if not prompt:
            ap.error("--prompt is required for --mode edit")
        image_name = upload_image(base, args.image)
        graph = build_edit_prompt(prompt, image_name, args.seed, args.prefix, args.unet, args.clip_name,
                                  args.vae, args.reference_resolution)
        mp = None
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-qwen21-cli"})
    pid = res.get("prompt_id")
    if not pid or res.get("node_errors"):
        print("ERROR: submit failed:", json.dumps(res)[:1200], file=sys.stderr)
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
        print("ERROR: job failed:", json.dumps(status)[:1200], file=sys.stderr)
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
        out = args.out or f"qwen-image-2.1-turbo_{tag}_{args.resolution}_{args.seed}.png"
    else:
        out = args.out or f"qwen-image-2.1-turbo_{args.mode}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    if args.mode == "t2i":
        desc = f"ratio={args.size} resolution={args.resolution} requested={w}x{h} (mp={mp}, multiple={MULTIPLE})"
    else:
        desc = f"mode={args.mode} image={args.image} reference_resolution={args.reference_resolution}"
    print(f"OK prompt_id={pid} {desc} seed={args.seed} wall={time.time()-t0:.2f}s "
          f"file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
