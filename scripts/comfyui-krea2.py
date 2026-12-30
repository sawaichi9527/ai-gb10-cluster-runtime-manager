#!/usr/bin/env python3
"""Headless Krea 2 Turbo (NVFP4) + official Style LoRA generation via ComfyUI API.

Model files (Comfy-Org/Krea-2):
  diffusion_models/krea2_turbo_nvfp4.safetensors (7.67 GB; fp8_scaled 13.14 GB alternative)
  text_encoders/qwen3vl_4b_fp8_scaled.safetensors (5.24 GB; may share FLUX3 qwen3vl_4b_int8_convrot)
  vae/qwen_image_vae.safetensors (0.25 GB)
  loras/krea2_{darkbrush,dotmatrix,kidsdrawing,neondrip,rainywindow,retroanime,
               softwatercolor,sunsetblur,vintagetarot}.safetensors (each 0.47 GB)

Graph mirrors jdaln "Text to Image (Krea 2 Turbo Style LoRA)" / NVFP4 workflow:
  UNETLoader -> (optional LoraLoaderModelOnly) -> KSampler (8 steps, CFG 1,
  euler/simple); CLIPLoader type=krea2 -> CLIPTextEncode positive +
  ConditioningZeroOut negative; optional prompt enhancer TextGenerate using
  the same Qwen3-VL-4B encoder; EmptyLatentImage; VAEDecode -> SaveImage.
  When a style LoRA is enabled, its official trigger word is appended as
  "<prompt>, <trigger>" and the LoRA is applied model-only.

Presets (9): 1M / FHD / native 2K x 1:1, 16:9, 9:16
  1m  -> 1024x1024, 1024x576, 576x1024
  fhd -> 1088x1088, 1920x1088, 1088x1920 (16-aligned; crop 8 px -> 1080 class)
  2k  -> 2048x2048, 2048x1152, 1152x2048 (long edge 2048)

Examples:
  python scripts/comfyui-krea2.py --size 16:9 --resolution 1m --style retroanime \
      --prompt "a fox in a snowy forest" --seed 42 -o fox.png
  python scripts/comfyui-krea2.py --size 16:9 --resolution fhd --style softwatercolor \
      --prompt "..." --seed 42 -o out_fhd.png
"""
import argparse
import json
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
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_UNET = "krea2_turbo_nvfp4.safetensors"
DEFAULT_CLIP = "qwen3vl_4b_int8_convrot.safetensors"
DEFAULT_VAE = "qwen_image_vae.safetensors"

STYLE_TRIGGERS = {
    "darkbrush": "monochrome ink wash style",
    "dotmatrix": "monochrome stippling style",
    "kidsdrawing": "naive expressive sketch style",
    "neondrip": "textured abstract style",
    "rainywindow": "rainy window style",
    "retroanime": "purple retro anime style",
    "softwatercolor": "art deco watercolor style",
    "sunsetblur": "ethereal motion blur style",
    "vintagetarot": "vintage tarot style",
}

SYSTEM_PROMPT = 'You are an expert prompt engineer for text-to-image models. Your task is to expand the user\'s prompt into a highly effective image-generation prompt.\n\nThink step by step about the request before writing the answer:\n- What is the subject and mood?\n- What visual styles, mediums, and lighting options would fit? Consider two or three alternatives and pick the one that best serves the caption.\n- What composition, framing, and grounded details will help the text-to-image model?\n\nThen output a single expanded prompt paragraph.\n\nFollow these rules strictly:\n1. **Faithfulness First:** Preserve all original subjects, actions, colors, and spatial relationships. Do not add new objects, props, characters, or animals unless the user clearly implies them.\n2. **Practical T2I Structure:** Write a prompt that a text-to-image model can parse cleanly. Group subjects with their own attributes and actions. Use grounded phrasing for poses, interactions, and spatial layout.\n3. **Style Planning Stays Internal:** Use your internal reasoning to choose style, medium, framing, and lighting. Do not emit planning tags or wrappers in the visible answer body.\n4. **Text Rendering:** If the user requests visible text, quotes, labels, or typography, specify the exact text clearly and wrap requested words in quotes.\n5. **Avoid Over-Specification:** Do not invent highly specific clothing, colors, materials, or scene details unless the input supports them.\n6. **Structure:** Write one cohesive paragraph after the thinking block. No bullets, JSON, or markdown.\n7. **Respect Existing Detail:** If the user\'s prompt is already detailed, lightly polish and finalize rather than heavily expanding — preserve their phrasing and direction.\n8. **Respect the Human Form:** Treat depictions of people with dignity. Assume clothing covers genitals and intimate anatomy.\n9. **Preserve User Medium:** When the user explicitly requests a medium (e.g. "photo of", "photograph of", "illustration of", "painting of", "sketch of", "3D render of"), honor it. Do not pivot to a different medium to avoid difficulty — match the user\'s stated intent.\n\nUser\'s Input:\n\n'


def selector_dims(ratio, resolution):
    if resolution == "1m":
        return {"1:1": (1024, 1024), "16:9": (1024, 576), "9:16": (576, 1024)}[ratio]
    if resolution == "fhd":
        return {"1:1": (1088, 1088), "16:9": (1920, 1088), "9:16": (1088, 1920)}[ratio]
    if resolution == "2k":
        return {"1:1": (2048, 2048), "16:9": (2048, 1152), "9:16": (1152, 2048)}[ratio]
    raise ValueError(resolution)


def build_prompt(prompt, width, height, seed, steps, prefix, unet, clip_name, vae_name,
                 refine_prompt, lora_name, lora_trigger, lora_strength, max_length):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "krea2", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
    }
    model_ref = ["unet", 0]
    if lora_name:
        strength = float(lora_strength) if lora_strength is not None else 0.8
        g["lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": model_ref, "lora_name": lora_name, "strength_model": strength}}
        model_ref = ["lora", 0]
    if refine_prompt:
        llm_prompt = SYSTEM_PROMPT + prompt
        g["llm"] = {"class_type": "TextGenerate", "inputs": {
            "clip": ["clip", 0],
            "prompt": llm_prompt,
            "max_length": int(max_length),
            "sampling_mode": "on",
            "sampling_mode.temperature": 0.7,
            "sampling_mode.top_k": 64,
            "sampling_mode.top_p": 0.95,
            "sampling_mode.min_p": 0.05,
            "sampling_mode.repetition_penalty": 1.05,
            "sampling_mode.seed": 0,
            "sampling_mode.presence_penalty": 0.0,
            "thinking": False,
            "use_default_template": True,
            "mtp": "off",
        }}
        text_ref = ["llm", 0]
    else:
        text_ref = prompt
    # jdaln template: string_a (refined/raw) + delimiter ", " + trigger word when LoRA enabled
    if lora_name and lora_trigger:
        g["concat"] = {"class_type": "StringConcatenate", "inputs": {
            "string_a": text_ref, "string_b": lora_trigger, "delimiter": ", "}}
        text_ref = ["concat", 0]
    g.update({
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": text_ref}},
        "neg": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
        "latent": {"class_type": "EmptyLatentImage", "inputs": {
            "width": int(width), "height": int(height), "batch_size": 1}},
        "sampler": {"class_type": "KSampler", "inputs": {
            "model": model_ref, "positive": ["pos", 0], "negative": ["neg", 0],
            "latent_image": ["latent", 0], "seed": int(seed), "steps": int(steps), "cfg": 1.0,
            "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["sampler", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    })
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
    ap = argparse.ArgumentParser(description="Headless Krea 2 Turbo NVFP4 + Style LoRA (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=sorted(RATIOS), help="aspect ratio preset")
    ap.add_argument("--resolution", default="1m", choices=["1m", "fhd", "2k"],
                    help="1m (1024 class), fhd (1088/1920 16-aligned; crop 8px -> 1080 class), 2k (long edge 2048)")
    ap.add_argument("--prompt", help="text prompt (required unless --list-sizes)")
    ap.add_argument("--style", default="", help="official style LoRA short name: " + ", ".join(STYLE_TRIGGERS))
    ap.add_argument("--lora", default="", help="LoRA filename (e.g. krea2_darkbrush.safetensors) or empty; overrides --style")
    ap.add_argument("--lora-strength", type=float, default=0.8,
                    help="LoRA strength_model (jdaln Ours template default 0.8; Comfy table recommends 1.0)")
    ap.add_argument("--trigger", default="", help="override LoRA trigger word appended as ', <trigger>'")
    ap.add_argument("--refine-prompt", dest="refine_prompt", action="store_true", default=True,
                    help="enable Qwen3-VL-4B prompt enhancer (jdaln template default ON)")
    ap.add_argument("--no-refine-prompt", dest="refine_prompt", action="store_false",
                    help="send raw prompt (+ trigger word)")
    ap.add_argument("--max-length", type=int, default=512, help="prompt enhancer max_length (default 512)")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=8, help="sampling steps (Turbo default 8)")
    ap.add_argument("--prefix", default="krea2-turbo", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=600, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--list-sizes", action="store_true", help="print the 9 presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for res in ("1m", "fhd", "2k"):
            for ratio in ("1:1", "16:9", "9:16"):
                w, h = selector_dims(ratio, res)
                print(f"{res} {ratio}: {w}x{h}")
        return 0
    if not args.prompt:
        ap.error("--prompt is required unless --list-sizes is given")

    style = args.style.strip().lower()
    lora_name = args.lora.strip()
    trigger = args.trigger
    if not lora_name and style:
        if style not in STYLE_TRIGGERS:
            ap.error(f"unknown --style {style!r}; choose from {sorted(STYLE_TRIGGERS)}")
        lora_name = f"krea2_{style}.safetensors"
    if lora_name and not trigger:
        stem = os.path.splitext(os.path.basename(lora_name))[0]
        short = stem[len("krea2_"):] if stem.startswith("krea2_") else stem
        trigger = STYLE_TRIGGERS.get(short, "")
    w, h = selector_dims(args.size, args.resolution)
    base = args.url.rstrip("/")
    graph = build_prompt(args.prompt, w, h, args.seed, args.steps, args.prefix,
                         args.unet, args.clip_name, args.vae, args.refine_prompt,
                         lora_name, trigger, args.lora_strength, args.max_length)
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-krea2-cli"})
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
    out = args.out or f"krea2-turbo_{args.size.replace(':', 'x')}_{args.resolution}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    style_desc = lora_name or "none"
    print(f"OK prompt_id={pid} ratio={args.size} resolution={args.resolution} requested={w}x{h} "
          f"steps={args.steps} seed={args.seed} lora={style_desc} strength={args.lora_strength} "
          f"trigger={trigger!r} refine={args.refine_prompt} clip={args.clip_name} "
          f"wall={time.time()-t0:.2f}s file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
