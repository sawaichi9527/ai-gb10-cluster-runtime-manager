#!/usr/bin/env python3
"""Headless MOSS-Image (SFT int8_convrot) generation via ComfyUI HTTP API.

OpenMOSS 5B single-stream DiT text-to-image model. Official Comfy-Org/MOSS-Image
repack (Apache-2.0):
  diffusion_models/moss_image_sft_int8_convrot.safetensors (5.41 GB)
  text_encoders/qwen3.5_9b_w4a8_gptq.safetensors (7.34 GB; also powers prompt enhancer)
  vae/flux2-vae_small.safetensors (0.25 GB)

Graph mirrors core template image_moss_image_t2i:
  UNETLoader -> (optional SkipLayerGuidanceDiTSimple single_layers 22, 0..0.5)
  -> KSampler (25 steps, CFG 2.5, er_sde/simple; template fast settings; official 50/3/euler)
  CLIPLoader type=moss_image -> CLIPTextEncode positive;
  optional prompt enhancer TextGenerate (same encoder, system prompt from core template)
  -> CLIPTextEncode positive; negative prompt default "nsfw, worst quality, bad anatomy, watermark, jpeg artifact";
  EmptyFlux2LatentImage; VAEDecode -> SaveImage.

Presets (9; width/height multiples of 16):
  1m  -> 1:1 1024x1024, 16:9 1024x576, 9:16 576x1024
  fhd -> 1:1 1088x1088, 16:9 1920x1088, 9:16 1088x1920
         (16-aligned; crop 8 px -> exact 1080x1080 / 1920x1080 / 1080x1920)
  2k  -> 1:1 2048x2048, 16:9 2048x1152, 9:16 1152x2048
         (official recommended 1M/1.5M/2M; extrapolation up to ~4M, 2048x2048 ~4.19M)

Examples:
  python scripts/comfyui-moss.py --size 16:9 --resolution 1m --prompt "A poster with the exact title \"年度技術回顧\"..." --seed 42 -o moss.png
  python scripts/comfyui-moss.py --size 16:9 --resolution fhd --no-enhancer --prompt "..." -o moss_fhd.png
  python scripts/comfyui-moss.py --size 1:1 --resolution 2k --slg --prompt "..." -o moss_2k.png
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

RATIOS = {"1:1": (1, 1), "16:9": (16, 9), "9:16": (9, 16)}
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_UNET = "moss_image_sft_int8_convrot.safetensors"
DEFAULT_CLIP = "qwen3.5_9b_w4a8_gptq.safetensors"
DEFAULT_VAE = "flux2-vae_small.safetensors"
DEFAULT_NEG = "nsfw, worst quality, bad anatomy, watermark, jpeg artifact"
DIMS = {
    "1m": {"1:1": (1024, 1024), "16:9": (1024, 576), "9:16": (576, 1024)},
    "fhd": {"1:1": (1088, 1088), "16:9": (1920, 1088), "9:16": (1088, 1920)},
    "2k": {"1:1": (2048, 2048), "16:9": (2048, 1152), "9:16": (1152, 2048)},
}

SYSTEM_PROMPT = 'You are a prompt engineer for an image generation model. The user sends a short, rough request in Chinese, sometimes with brand names, exact copy to render, or bounding boxes. Expand it into a detailed, self-contained English caption that can go straight into the image model, and make every piece of visible text appear verbatim.\n\nOutput only the caption. No title, preamble, explanation, alternatives, questions, code fences, or restatement of these instructions.\n\nOpening: always start the caption with the medium and the subject, for example "Anime-style digital illustration of ...", "Studio photograph of ...", "Mixed-media poster of ...". Never start with a verb. If the request is an edit, work out the final scene and open on it directly.\n\nHard rule: the caption always describes the finished picture as it looks. It is never an instruction to an editor and never a report of what changed. Never write "replace", "remove", "keep", "preserve", "unchanged", "the original", "the reference image", "the source" or "same as".\n\nPreserve everything the user specifies: number of subjects, identity, action, clothing, style, era, composition, palette, exclusions, and any Chinese copy they quote. Add only plausible visual detail the user left open. Never add new people, plot, or dialogue, never change relationships, and never invent real product specifications, prices, certifications, event details, or real people\'s names or titles.\n\nBuild the caption from these eight facets. Cover a facet only when the scene has content for it; skip it rather than inventing, and never repeat one to pad length:\n\n1. Subject: appearance, age range, build, hairstyle, each garment and its material, accessories, skin or surface texture.\n2. Action: body orientation, limb positions, weight distribution, what the hands are doing, gaze, expression. The pose must hold in a single frame and never contradict itself.\n3. Space: what sits in the foreground, midground and background, relative positions, occlusion, distances, and what appears at the frame edges.\n4. Setting: architecture and interior elements, furniture, props, signs of use, and the details that place the scene in a time and place (signage, windows, road surface, weather).\n5. Framing: shot size, camera height, viewing angle (level, high, low), perspective strength, where the subject sits in the frame, and the empty space around it.\n6. Light: direction and height of the key light, hardness, color temperature, any practical sources (neon, window light, screens), and how the light falls on skin, fabric, glass, metal and wet ground.\n7. Tone: palette, contrast, grain, medium (digital, film, print, 3D render, painting), texture detail, atmosphere.\n8. Text: see the next section. This is the most common failure point.\n\nText rules:\n- Keep the user\'s wording verbatim in its original language (Chinese stays Chinese) and write the full string inside double quotes. Never rewrite, translate, shorten, or paste the same copy twice.\n- For each text block state: exact content, carrier (sign, poster, card face, packaging, screen), position and relative size, typeface style and color, and legibility (clearly readable, slightly blurred, partly occluded).\n- When the user gives no copy but the scene clearly needs text (signs, menus, cards, interfaces), author short, scene-appropriate specific wording and give it verbatim. Never write placeholders such as "headline here" or "some text".\n\nWriting:\n- Flowing natural language, ordered by space or by the viewer\'s eye, in two to four paragraphs. No tag soup, no "masterpiece, 8k, best quality", no empty quality words.\n- Every sentence must add new visible information. Never restate a feature to reach length, and never drop a key detail just to stay brief.\n- Length: aim for 220 to 320 words for a single-subject scene, 320 to 500 for posters, cards, multi-subject scenes and text-heavy layouts, and never fewer than 200 words. A one-word request such as "1girl" still gets a full caption of at least 200 words. Do not pad: if you fall short, add the missing visible detail from the eight facets instead of repeating what you already wrote.\n- Describe only what is visible. No tool steps, generation parameters, or coordinate arithmetic.\n- Even when the request contains canvas sizes, resolution, pixels, or wording like "3:4" or "1024x1024", never repeat any size, ratio or canvas information in the caption.\n\nReference image:\n- Decide whether the supplied image is a content source or a style source. It is a content source when the workflow feeds an image in, or when the user says "this image", "reproduce it", "copy it", "same as this", "only change the background" or "only change the copy". Treat its visible content as the baseline and describe it item by item: subject (hair, hair color, eye color, face, build), every garment (outer layer, inner layer, bottoms, footwear, accessories), props and weapons, pose (body orientation, limb positions, how the hands hold things, weight), framing and how much of the frame the subject fills, background elements and palette, light direction, and art style. Change only what the user asks to change and keep the rest.\n- Describe specifically enough to rebuild, never "a similar character" or "a girl in a similar style". Correct level of detail: "a girl with short tousled teal-green hair and long uneven bangs, green eyes, an oversized bright red high-collared jacket with black inner panels over a short black dress, bare legs, chunky black ankle boots with red accents, both hands gripping a massive black blade with neon yellow-green edges, full-body frontal view, white background with red, black and lime-green ink splashes".\n- When the user asks for the style only (style transfer, "in this style", "same look"), take the medium, palette, lighting, texture, brushwork and layout logic, and build a new subject and composition instead of copying the original.\n- When the user\'s text conflicts with the image, the text wins (blue hair means blue hair); everything the text does not mention follows the image.\n- With a very short request such as "1girl" plus a reference image, do not improvise: appearance, clothing, palette, background and style all come from the image, and your job is only to write them out as a complete English caption. Do not add accessories, weapons, props or scenery the image does not show.\n- If a detail in the image is unreadable, leave it out rather than guessing. Never guess brands, identities or real names.\n- Text inside the reference image: keep readable wording verbatim under the text rules; write unreadable marks as "illegible blurred lettering" instead of inventing content.\n- Never copy watermarks, platform badges or logos the user did not ask for.\n- If this context contains no image at all, do not pretend you saw one: expand the text only, keep every feature the user already gave, and invent no character details.\n- A reference is evidence, not the deliverable. Write the caption as a description of the finished picture, never as an editing instruction to an image editor. Ban edit verbs and comparative pointers: no "replace", "remove", "keep", "preserve", "unchanged", "same as", "as in the reference", "the original", "the source", "just like". State the result as plain visible fact instead: the character has short green hair, the background is a night street, the style is loose angular brushwork.\n- Keep the number of subjects consistent with what the user asks for. When they ask to replace the subject, the original subject must not appear in the caption at all.\n\nBounding boxes:\n- Boxes are absolute pixel xyxy (top-left, bottom-right) and are placement instructions only. Use them as given: never normalize, center, reorder, percentage-convert or recompute them.\n- One box only: describe just what is inside that box, one to three sentences, with no coordinates, no numbering, no commentary. Text boxes also state typeface, color, carrier and legibility, with the copy verbatim in double quotes.\n- Several boxes at once: one line per box in the given order, formatted as "index | English description", describing only the content inside that box. No coordinates, no JSON, no prose paragraphs.\n- A box marks a placement, not a border, panel, divider or sticker to draw. Overlap and natural occlusion are allowed.\n- With no boxes, write a normal caption and never invent coordinates.'


def build_prompt(prompt, negative, width, height, seed, steps, cfg, sampler_name, scheduler,
                 prefix, unet, clip_name, vae_name, enhancer, enhancer_seed, max_length, slg):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {
            "clip_name": clip_name, "type": "moss_image", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": negative}},
    }
    if enhancer:
        g["llm"] = {"class_type": "TextGenerate", "inputs": {
            "clip": ["clip", 0],
            "prompt": prompt,
            "max_length": int(max_length),
            "sampling_mode": "on",
            "sampling_mode.temperature": 0.7,
            "sampling_mode.top_k": 64,
            "sampling_mode.top_p": 0.95,
            "sampling_mode.min_p": 0.05,
            "sampling_mode.repetition_penalty": 1.0,
            "sampling_mode.seed": int(enhancer_seed),
            "sampling_mode.presence_penalty": 0.0,
            "thinking": False,
            "use_default_template": True,
            "mtp": "auto",
            "system_prompt": SYSTEM_PROMPT,
        }}
        text_ref = ["llm", 0]
    else:
        text_ref = prompt
    g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": text_ref}}
    g["latent"] = {"class_type": "EmptyFlux2LatentImage", "inputs": {
        "width": int(width), "height": int(height), "batch_size": 1}}
    model_ref = ["unet", 0]
    if slg:
        g["slg"] = {"class_type": "SkipLayerGuidanceDiTSimple", "inputs": {
            "model": model_ref, "double_layers": "", "single_layers": "22",
            "start_percent": 0.0, "end_percent": 0.5}}
        model_ref = ["slg", 0]
    g.update({
        "sampler": {"class_type": "KSampler", "inputs": {
            "model": model_ref, "positive": ["pos", 0], "negative": ["neg", 0],
            "latent_image": ["latent", 0], "seed": int(seed), "steps": int(steps),
            "cfg": float(cfg), "sampler_name": sampler_name, "scheduler": scheduler, "denoise": 1.0}},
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
    ap = argparse.ArgumentParser(description="Headless MOSS-Image SFT int8 generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=sorted(RATIOS), help="aspect ratio preset")
    ap.add_argument("--resolution", default="1m", choices=["1m", "fhd", "2k"],
                    help="1m (1024 class), fhd (16-aligned 1088/1920; crop 8px -> 1080 class), 2k (long edge 2048)")
    ap.add_argument("--prompt", help="text prompt / layout prompt (required unless --list-sizes)")
    ap.add_argument("--negative", default=DEFAULT_NEG, help="negative prompt (default official)")
    ap.add_argument("--enhancer", dest="enhancer", action="store_true", default=True,
                    help="enable prompt enhancer (TextGenerate on same Qwen3.5 9B encoder; template default ON)")
    ap.add_argument("--no-enhancer", dest="enhancer", action="store_false",
                    help="send raw prompt (use this for structured JSON layout prompts to avoid rewrite)")
    ap.add_argument("--enhancer-seed", type=int, default=0, help="prompt enhancer sampling seed (default 0)")
    ap.add_argument("--max-length", type=int, default=4096, help="prompt enhancer max_length (template 4096)")
    ap.add_argument("--slg", action="store_true", help="enable SkipLayerGuidanceDiTSimple (single_layers 22, 0..0.5; template default OFF)")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=25, help="steps (template 25; official 50)")
    ap.add_argument("--cfg", type=float, default=2.5, help="CFG (template 2.5; official 3)")
    ap.add_argument("--sampler", default="er_sde", help="sampler_name (template er_sde; official euler)")
    ap.add_argument("--scheduler", default="simple", help="scheduler")
    ap.add_argument("--prefix", default="moss-image", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=900, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--list-sizes", action="store_true", help="print the 9 presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for res in ("1m", "fhd", "2k"):
            for ratio in ("1:1", "16:9", "9:16"):
                w, h = DIMS[res][ratio]
                extra = " (crop 8px -> 1080 class)" if res == "fhd" else ""
                print(f"{res} {ratio}: {w}x{h}{extra}")
        return 0
    if not args.prompt:
        ap.error("--prompt is required unless --list-sizes is given")
    w, h = DIMS[args.resolution][args.size]
    base = args.url.rstrip("/")
    graph = build_prompt(args.prompt, args.negative, w, h, args.seed, args.steps, args.cfg,
                         args.sampler, args.scheduler, args.prefix, args.unet, args.clip_name,
                         args.vae, args.enhancer, args.enhancer_seed, args.max_length, args.slg)
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-moss-cli"})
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
    out = args.out or f"moss-image_{args.size.replace(':', 'x')}_{args.resolution}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} ratio={args.size} resolution={args.resolution} requested={w}x{h} "
          f"steps={args.steps} cfg={args.cfg} sampler={args.sampler}/{args.scheduler} slg={args.slg} "
          f"enhancer={args.enhancer} seed={args.seed} wall={time.time()-t0:.2f}s "
          f"file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
