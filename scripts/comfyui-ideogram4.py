#!/usr/bin/env python3
"""Headless Ideogram 4.0 (NVFP4 pair) generation via the ComfyUI HTTP API (node1 gateway).

Model files (jdaln v1.3.0 ideogram-4-nvfp4 recipe):
  diffusion_models/ideogram4_nvfp4_mixed.safetensors
  diffusion_models/ideogram4_unconditional_nvfp4_mixed.safetensors
  text_encoders/qwen3vl_8b_fp8_scaled.safetensors  (or shared qwen3vl_8b_w4a8.safetensors)
  vae/flux2-vae.safetensors (shared with FLUX2/FLUX3)

Graph mirrors jdaln's "Text to Image (Ideogram v4 NVFP4)" workflow:
  UNETLoader (cond + unconditional) -> ModelSamplingAuraFlow shift 5 ->
  CFGOverride(cfg 3.0, 0.9..1.0) -> DualModelGuider(cfg 7, unconditional model
  without text) -> SamplerCustomAdvanced(euler, BasicScheduler simple 28 steps),
  CLIPTextEncode structured JSON caption, ConditioningZeroOut, EmptyFlux2LatentImage.

Presets (ratio-driven, 16-aligned; Ideogram 4 requires multiples of 16):
  1m  -> 1:1 1024x1024, 16:9 1024x576, 9:16 576x1024
  2k  -> native 2K max edge 2048: 1:1 2048x2048, 16:9 2048x1152, 9:16 1152x2048
  fhd -> FHD-class short edge 1088 (16-aligned): 1:1 1088x1088, 16:9 1920x1088, 9:16 1088x1920
         (crop 8 px to exact FHD: 1080x1080 / 1920x1080 / 1080x1920)

Prompts: Ideogram 4 is trained on structured JSON captions (high_level_description,
style_description {aesthetics, lighting, photo, medium, color_palette},
compositional_deconstruction {background, elements [{type, bbox, desc, color_palette}]}).
Plain text works but has a higher safety-filter false-positive rate.

Examples:
  python scripts/comfyui-ideogram4.py --size 16:9 --resolution 1m --prompt @caption.json -o slide.png
  python scripts/comfyui-ideogram4.py --size 16:9 --resolution fhd --prompt "..." -o slide_fhd.png
"""
import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RATIOS = {
    "1:1": (1, 1),
    "16:9": (16, 9),
    "9:16": (9, 16),
}
MULTIPLE = 16
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_UNET = "ideogram4_nvfp4_mixed.safetensors"
DEFAULT_UNCOND = "ideogram4_unconditional_nvfp4_mixed.safetensors"
DEFAULT_CLIP = "qwen3vl_8b_w4a8.safetensors"
DEFAULT_VAE = "flux2-vae.safetensors"


def selector_dims(ratio, resolution):
    """Same math as ComfyUI ResolutionSelector (round to nearest multiple)."""
    w_r, h_r = RATIOS[ratio]
    if resolution == "2k":
        # native 2K max-edge tier (2048): 2048x2048 / 2048x1152 / 1152x2048
        if ratio == "1:1":
            return 2048, 2048
        if ratio == "16:9":
            return 2048, 1152
        return 1152, 2048
    if resolution == "fhd":
        # FHD-class, short edge 1088 (16-aligned; crop 8 px for exact 1080)
        if ratio == "1:1":
            return 1088, 1088
        if ratio == "16:9":
            return 1920, 1088
        return 1088, 1920
    megapixels = 1.0 if ratio == "1:1" else 0.5625
    scale = math.sqrt((megapixels * 1024 * 1024) / (w_r * h_r))
    width = round(w_r * scale / MULTIPLE) * MULTIPLE
    height = round(h_r * scale / MULTIPLE) * MULTIPLE
    return width, height


def build_prompt(prompt, width, height, seed, steps, prefix, unet, uncond, clip_name, vae_name):
    return {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "unet_uncond": {"class_type": "UNETLoader", "inputs": {"unet_name": uncond, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": clip_name, "type": "ideogram4", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": prompt}},
        "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {
            "width": int(width), "height": int(height), "batch_size": 1}},
        "shift": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["unet", 0], "shift": 5.0}},
        "cfg": {"class_type": "CFGOverride", "inputs": {
            "model": ["shift", 0], "cfg": 3.0, "start_percent": 0.9, "end_percent": 1.0}},
        "guider": {"class_type": "DualModelGuider", "inputs": {
            "model": ["cfg", 0], "positive": ["pos", 0], "model_negative": ["unet_uncond", 0],
            "negative": ["neg", 0], "cfg": 7.0}},
        "noise": {"class_type": "RandomNoise", "inputs": {"noise_seed": int(seed)}},
        "sampler_sel": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "sigmas": {"class_type": "BasicScheduler", "inputs": {
            "model": ["shift", 0], "scheduler": "simple", "steps": int(steps), "denoise": 1.0}},
        "samp": {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["sampler_sel", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["latent", 0]}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["samp", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    }


def post_json(url, payload, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        print("ERROR: HTTP", e.code, body[:3000], file=sys.stderr)
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser(description="Headless Ideogram 4.0 NVFP4 generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=sorted(RATIOS), help="aspect ratio preset (1:1, 16:9, 9:16)")
    ap.add_argument("--resolution", default="1m", choices=["1m", "2k", "fhd"],
                    help="1m (1024-class base); 2k (native max-edge 2048: 2048x2048 / 2048x1152 / 1152x2048); "
                         "fhd (short edge 1088: 1088x1088 / 1920x1088 / 1088x1920; crop 8 px -> 1080-class)")
    ap.add_argument("--prompt", help="structured JSON caption (or plain text); prefix @path to read a file")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=28, help="steps (jdaln Ours default 28, simple scheduler)")
    ap.add_argument("--prefix", default="ideogram-4.0", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=900, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--uncond", default=DEFAULT_UNCOND)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--list-sizes", action="store_true", help="print the presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for resolution in ("1m", "2k", "fhd"):
            for k in ("1:1", "16:9", "9:16"):
                w, h = selector_dims(k, resolution)
                print(f"{resolution} {k}: {w}x{h} (multiple {MULTIPLE})")
        return 0

    if not args.prompt:
        ap.error("--prompt is required (structured JSON caption recommended)")
    prompt = args.prompt
    if prompt.startswith("@"):
        with open(prompt[1:], "r", encoding="utf-8") as f:
            prompt = f.read()
    # accept JSON text as-is; if it parses as JSON, normalize to a compact valid string
    try:
        parsed = json.loads(prompt)
        prompt = json.dumps(parsed, ensure_ascii=False)
    except Exception:
        pass
    try:
        w, h = selector_dims(args.size, args.resolution)
    except ValueError as e:
        ap.error(str(e))
    base = args.url.rstrip("/")
    graph = build_prompt(prompt, w, h, args.seed, args.steps, args.prefix,
                         args.unet, args.uncond, args.clip_name, args.vae)
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-ideogram4-cli"})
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
    if args.out:
        out = args.out
    else:
        out = f"ideogram-4.0_{args.size.replace(':', 'x')}_{args.resolution}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} ratio={args.size} resolution={args.resolution} requested={w}x{h} "
          f"steps={args.steps} seed={args.seed} clip={args.clip_name} wall={time.time()-t0:.2f}s "
          f"file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
