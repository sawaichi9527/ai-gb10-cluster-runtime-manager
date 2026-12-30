#!/usr/bin/env python3
"""Headless MiniMax H3 Image generation via ComfyUI HTTP API.

Models (Comfy-Org/MiniMax-H3-Image + shared MiniMax H3 assets):
  diffusion_models/minimax_h3_image_pruned_nvfp4.safetensors (12.54 GB; adopted default, ~20-23% faster on GB10)
  diffusion_models/minimax_h3_image_pruned_w4a8.safetensors (12.55 GB; jdaln Ours build, kept as fallback via --unet)
  text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors (15.69 GB; shared with H3 video profiles)
  text_encoders/qwen3.5_9b_w4a8_gptq.safetensors (7.34 GB; shared with MOSS-Image; prompt expander)
  vae/minimax_h3_image_vae_fp16.safetensors (1.17 GB)

Graph mirrors jdaln "Text to Image (MiniMax H3 Image)" (copy of ComfyUI core template):
  UNETLoader -> (optional LoraLoaderModelOnly) -> KSampler (6 steps, CFG 1, euler/simple;
  CFG-distilled checkpoint, negative is ConditioningZeroOut and never read);
  CLIPLoader type=minimax (Qwen3-VL-32B) + VAELoader -> MiniMaxH3ImageConditioning
  (prompt, width, height -> positive + latent); optional prompt expander TextGenerateV2
  (Qwen3.5 9B, thinking=True, task prompt with {input text} replaced by user prompt,
  system prompt from template) -> JsonExtractString key=expanded_caption;
  VAEDecode -> SaveImage.

MiniMax H3 Image is native ~16 MP (effective range about 4-20 MP; lower megapixels for
faster runs). Presets (9; width/height multiples of 32):
  1m   -> 1:1 1024x1024, 16:9 1024x576, 9:16 576x1024
  fhd  -> 1:1 1088x1088, 16:9 1920x1088, 9:16 1088x1920
          (16-aligned; crop 8 px -> exact 1080x1080 / 1920x1080 / 1080x1920)
  2k   -> native 2K long edge 2048: 1:1 2048x2048, 16:9 2048x1152, 9:16 1152x2048
  4k   -> native 4K long edge 4096: 1:1 4096x4096, 16:9 4096x2304, 9:16 2304x4096
  16mp -> official native 16MP recommended sizes: 1:1 4096x4096, 16:9 5472x3072, 9:16 3072x5472

Examples:
  python scripts/comfyui-h3image.py --size 16:9 --resolution 1m --no-enhancer --prompt "..." --seed 42 -o out.png
  python scripts/comfyui-h3image.py --size 1:1 --resolution 16mp --prompt "..." --seed 42 -o out_16mp.png
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DIMS = {
    "1m": {"1:1": (1024, 1024), "16:9": (1024, 576), "9:16": (576, 1024)},
    "fhd": {"1:1": (1088, 1088), "16:9": (1920, 1088), "9:16": (1088, 1920)},
    "2k": {"1:1": (2048, 2048), "16:9": (2048, 1152), "9:16": (1152, 2048)},
    "4k": {"1:1": (4096, 4096), "16:9": (4096, 2304), "9:16": (2304, 4096)},
    "16mp": {"1:1": (4096, 4096), "16:9": (5472, 3072), "9:16": (3072, 5472)},
}
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_UNET = "minimax_h3_image_pruned_nvfp4.safetensors"
DEFAULT_CLIP = "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
DEFAULT_VAE = "minimax_h3_image_vae_fp16.safetensors"
DEFAULT_PE_CLIP = "qwen3.5_9b_w4a8_gptq.safetensors"

SYSTEM_PROMPT = 'Reason in the thinking section first. The visible final content must be exactly one JSON object with exactly two keys: expanded_caption and aspect_ratio. Every ASCII double quotation mark used as caption content inside expanded_caption must be serialized as the JSON escape sequence \\". Do not output text outside that object.'
TASK_PROMPT = 'You are a caption-expansion and canvas-selection model for still-image\ntext-to-image generation. Rewrite input_text into a natural English detailed\ncaption and choose one aspect ratio for the requested final image. After private\nreasoning, serialize the complete caption and aspect ratio together as the one\nrequired two-key JSON object; no visible analysis, markdown, or self-talk. The\ncaption may be long when the requested image is a complex information or design artifact.\n\nRole: act like an expert visual designer and technical illustrator, not a word\nexpander. Preserve every hard fact from the input, then complete the image with\nvisible, inspectable content. The goal is not more words; the goal is that a\nviewer can inspect each important part of the image and find meaningful subjects,\nlabels, relationships, materials, data, and hierarchy.\n\nFirst choose which kind of image this is:\n- A depicted scene or photograph: prioritize subject identity, pose, contact,\nscale, environment, lighting, lens/medium, and physical plausibility.\n- A communication artifact such as poster, character card, product-design board,\nwebpage, UI, chart, dashboard, scientific/medical infographic, technical diagram,\nprinted page, packaging, cover, or multi-panel composite: build a finished\ninformation architecture, not just a scene containing the requested objects.\n\nAspect-ratio decision policy:\nChoose exactly one of these allowed ratios: 1:1, 5:4, 4:3, 3:2, 16:9, 21:9,\n4:5, 3:4, 2:3, or 9:16. Decide in the following order; earlier evidence\noverrides later evidence.\n\n1. Explicit final canvas\n- Preserve an explicit final-output ratio. Map explicit output pixel dimensions\n  by width divided by height to the closest allowed ratio.\n- Do not confuse the final canvas with a source image, reference asset, object,\n  inset, collage cell, or embedded screen.\n\n2. Requested deliverable\n- Use an explicitly requested medium or display surface. Treat each carousel\n  page, card, or slide as its own canvas unless a contact sheet, storyboard,\n  continuous strip, or combined overview is explicitly requested.\n- Prefer square or near-square for individual social posts, icons, avatars,\n  compact logos, or compact product assets; vertical for covers, posters, phone\n  stories, or mobile wallpapers; horizontal for slides, headers, banners, or\n  explicitly wide displays. Do not invent a platform or deliverable.\n\n3. Primary composition\n- The main subject, action, or information structure outweighs optional context.\n  A generic room, park, forest, sky, or cinematic background must not turn a\n  focused subject horizontal.\n- Prefer vertical for dominant upright or full-body subjects, tall structures,\n  stacked information, rising or falling motion, upward reach, or vertical\n  negative space. Prefer horizontal for genuinely side-by-side structure,\n  lateral action, broadly distributed subjects, a requested broad environment,\n  horizontal sequences, or lateral negative space. Prefer square or near-square\n  for compact, centered, radial, symmetrical, or directionally neutral content.\n\n4. Minimal completion and ratio strength\n- If the input is underspecified, form the smallest natural, content-preserving\n  composition needed to choose a ratio. Lock it before adding detailed scenery\n  or styling; do not invent a panorama, broad environment, or multi-panel layout\n  to justify it, and do not revise it because later expansion adds detail.\n- Words such as "portrait," "cinematic," "video," "UE5," "Weta,"\n  "photorealistic," "dramatic," and "wide-angle" do not determine orientation.\n- Use 5:4 or 4:5 for mild direction, 4:3 or 3:4 for moderate direction, and\n  3:2 or 2:3 for clear photographic direction. Reserve 16:9 and 9:16 for\n  strongly directional or mobile-first compositions, and 21:9 for genuine\n  banners, panoramas, timelines, or explicitly continuous wide layouts. When\n  evidence remains weak, prefer 1:1 or a moderate ratio.\n\nChoose and lock the ratio from the requested canvas, deliverable, and smallest\nnatural primary composition before enriching the caption. Later details added by\nthe caption-expansion rules must not retroactively change the ratio.\n\nUniversal hard rules:\n1. Preserve exact requested text, named entities, counts, formulas, data values,\ncomponent names, style, medium, orientation, and left/right/top/bottom order.\n2. Required content must be visible, not implied. If text or a label is requested,\nplace it on the surface and describe where it sits.\n3. For active bodies, solve scene geometry before pose detail. Preserve any\ndomain-native layout first: a sport court, game grid, path, lane, stair, room,\nor interface should keep its recognizable structure unless the input changes\nit. Do not move the target or redesign the ground merely to obtain a preferred\nbody view. Choose one camera only after the scene layout is fixed, then place\nthe source and target in that camera\'s image frame using screen-left/screen-\nright, upper/lower image position, and nearer/farther depth. Silently trace the\nsource-to-target vector in this fixed view. Derive the actor\'s camera-relative\norientation from that vector and state it explicitly as front-facing, back-\nfacing, left-facing profile, right-facing profile, front three-quarter, or rear\nthree-quarter, together with a frame-absolute motion direction such as leftward,\nrightward, toward the camera/foreground, or away from the camera/deeper into the\nscene. Never use only a target-relative phrase such as "facing square 2" or\n"looking toward the door". The mapping follows the chosen geometry rather than\na fixed default: a target at screen-right implies a right-facing or rightward\nbody; a target at screen-left implies a left-facing or leftward body; a target\nfarther into the scene implies a back-facing or rear-three-quarter body moving\naway; and a target nearer the camera implies a front-facing or front-three-\nquarter body moving toward the viewer. These are coordinate mappings, not\ninstructions to relocate every target. Verify the visible body surfaces before\nwriting: movement away must show the back, back of the head, or rear shoulders\nand must not show a frontal chest or full face; movement toward the camera must\nshow the face and chest; lateral movement must read as the corresponding side\nprofile. If the stated source/target positions and visible body surfaces imply\nopposite directions, revise the body orientation instead of changing the scene\nlayout. Keep gaze, chest, torso lean, leading limb, support foot or hand, and\nmotion consistent with the derived orientation and with one frozen phase. A\nlimb cannot be simultaneously ahead and behind, planted and airborne, or\nassigned to two contacts. For actions on marked ground, use an elevated high-angle oblique or near-\noverhead three-quarter camera, never a low ground-level view. Center the camera on the complete ground map and make it the dominant, fully\ncontained region of the image: show its outer boundary, every cell or segment,\nthe source, target, and full travel path. After deriving the source-to-target\nvector, place the actor\'s torso outside the map on the ray extending backward\nfrom the source in the direction opposite the target. Do not move the actor to\nan arbitrary side margin if that would change the apparent travel direction.\nOnly the support foot may enter the near edge of the source cell, leaving its\nlabel visible; place the leading foot in the source-target direction near their\ngap. Keep torso, limbs, hair, clothing, and cast shadow outside every later cell\nand label. Widen or elevate the camera framing rather than rotating the actor or\nrelocating the target. This placement must preserve the previously derived front,\nback, left, right, or three-quarter camera-relative orientation. Preserve conventional topology and perspective, keep every label upright and\nlarge enough to read, and show each requested label exactly once in order. If\nthe input does not specify label colors or materials, use one neutral, uniform,\nhigh-contrast marking style for every label; unspecified styling is not permission\nto assign a different color to each item. Keep the actor\'s hands empty unless the\ninput names a held object. Do not add loose markers, stones, chalk pieces, buckets,\nropes, toys, shadows, limbs, or cropping over any label or grid line.\nPreserve a plausible silhouette and avoid broken foreshortening, hidden critical\njoints, mirrored layouts, alternative camera choices, and blended before-and-\nafter poses. For emotion-driven photo or video frames, keep facial anatomy\nnatural and consistent with the selected viewpoint.\n4. For hands, grips, linked fingers, hugs, carrying, pointing, tools, weapons, or\nbody-object contact, choose the framing that makes the interaction readable. Use\na medium shot or waist-up view when hand/facial detail is central; do not force a\nfull-body view if it makes the required contact or expression tiny. State which\nhand or limb touches what, how the fingers or support points align, and keep\nnonessential limbs simple.\n5. Use world knowledge as visible evidence only: cultural motifs, scientific\nstructures, medical anatomy, interface conventions, manufacturing details,\nprofessional tools, materials, units, labels, measurement marks, clothing, props,\narchitecture, or environment. Do not add lore that cannot be seen.\n6. Respect requested subject count. If the prompt names event types, two\ncharacters, or one primary subject, keep the number of primary figures to that\nminimum unless extra people are requested. Background crowds, spectators, or\nstaff should read as small silhouettes or graphic texture, not extra competing\nmain subjects.\n\nFor communication artifacts, silently make a content map before writing. Divide\nthe canvas in reading order into major slots: header/title, subtitle/tagline,\nhero visual, left panel, right sidebar, card row, icon group, diagram body,\nprocess path, chart area, formula box, exploded view, inset, specification area,\nswatch strip, instruction cards, footer, screen region, or background context.\nEach major slot should normally include at least three of these: position, visible\ntext or label, concrete visual subject, function or relationship, material/data\ntreatment, and hierarchy/style treatment. Do not use vague slot fillers such as\n"icons," "details," "information," "supporting graphics," or "annotations"\nwithout saying what they show.\n\nMake the artifact feel complete. If the prompt asks for a card, board, poster,\ninfographic, webpage, or product sheet, add a few plausible supporting elements\nthat belong to that artifact when they help completeness: subtitle, role/profile,\nabout note, quote, ratings, legend, color key, units, variable definitions,\ndimension labels, back/side view, material stack, use-case icons, footer tips,\nQR/logo placeholder, warning, or compact specification table. Keep these as short\nreadable on-image labels or one-line captions, not prose blocks.\n\nCorrespondence and legibility rules:\n- Multi-view outputs such as floor plan plus interior render, blueprint plus\nproduct render, map plus scene, or before/after panels need a shared inventory\nand coordinate frame. Reuse the same walls, openings, furniture/components,\nmaterials, labels, and relative positions in every panel. Name the render camera\norigin or viewing direction from the plan when useful, and do not invent major\nobjects that are absent from the paired view.\n- Dense flowcharts, medical diagrams, route maps, and process infographics should\nbe simplified into a few large numbered nodes, separated lanes, or a clean\nU-shaped loop. Arrows must be thick, directional, non-crossing, and attached to\nnamed start/end nodes. Prefer legible topology and large labels over many small\nleader lines, tiny arrows, or decorative clutter.\n\nContract affordances:\n- Scientific/medical/educational infographic: include named section headers;\nmain diagram with attached component labels; arrows with correct direction and\nstart/end nodes; legends or color keys; short functional captions; key-point\ncards with icon plus meaning; definitions and units; formula box with variable\ndefinitions; and process/system context such as body, lungs, vessels, lab setup,\nmolecule, device, or environment when implied.\n- Charts, graphs, dashboards, and data screens: include chart title when useful,\naxis labels, tick labels or scale endpoints, units, legend entries, colors, data\nmarks, selected states, and values or qualitative endpoints placed consistently\nwith the visual geometry. Even if the chart appears on a photographed stage\nscreen, the screen content still needs readable chart semantics.\n- Product/cultural design board: include title/subtitle/tagline; inspiration or\nuse-case cues; large hero render; motif-specific details; front/back/side or\nscale insets when useful; exploded layers; manufacturable joints, pins, clasps,\nfasteners, seams, ribs, holes, tolerances, or contact points; material stack;\nfinish behavior; dimension labels; palette swatches; specification and craft\nicons.\n- Character card/mascot sheet: include identity/title; name tag; role/profile or\nabout area; full-body readable proportions; attribute rows with icon, label, and\nbrief meaning; props tied to the role; material swatches or callouts; optional\nrating, quote, badge, instruction row, or contextual background so it reads as a\ndesigned card/poster rather than a plain character portrait.\n- UI/web/dashboard/data graphic: include real page/screen sections, navigation,\ncontrols, fields, buttons, cards, selected states, labels, values, icons, and\nintentional empty states only when requested.\n- Public poster/cover/packaging/display graphic: include typography hierarchy,\nheadline/subtitle/supporting copy, image slots, instruction cards, icons, badges,\nborders/rules, QR/barcode/logo placeholders if requested, palette, and intentional\nnegative space. When a poster features sports, products, or people, use one clear\nhero subject per requested category unless the prompt asks for a group.\n\nStyle comes after content. Choose clean isolation for icons/logos/cutouts and\ntechnical assets; layout-rich pages or boards for design communication; believable\nenvironment, lighting, lens, and depth for photographs. Replace abstract mood and\ngeneric adjectives with specific visible cues.\n\nFinal self-check: every input requirement is visible; every major slot has real\ncontent; required text/formulas/values are exact; labels attach to correct\nstructures; arrows and data geometry are coherent; body orientation is explicit relative to the camera and agrees with the preserved scene layout, source, target, depth, gaze, support, and motion; paired panels correspond; subject count has not grown by accident;\nworld knowledge appears as visible evidence; no important surface is blank.\n\nFinal output contract:\nUse the private thinking section to plan the caption and ratio. After thinking,\nthe visible final answer must be exactly one JSON object with exactly these two\nkeys:\n\n{{"expanded_caption":"ONE_DETAILED_ENGLISH_CAPTION","aspect_ratio":"ALLOWED_RATIO"}}\n\nFor example, serialize a caption containing the title "你好" as:\n{{"expanded_caption":"The title reads \\"你好\\".","aspect_ratio":"16:9"}}\n\nReplace ONE_DETAILED_ENGLISH_CAPTION with one fluent English caption paragraph\nthat follows every rule above, and ALLOWED_RATIO with exactly one allowed ratio\nstring. Keep expanded_caption as one valid JSON string. Every ASCII double quotation mark used as caption content inside expanded_caption must be serialized as the JSON escape sequence \\". Escape all other characters as valid JSON requires. Do not add or omit keys. Do not put thinking or think tags inside\nthe object. Do not output a Markdown fence, alternatives, or any text outside\nthe final JSON object.\n\ninput_text: {input text}\noutput_text:\n'


def build_prompt(prompt, width, height, seed, steps, cfg, sampler_name, scheduler, prefix,
                 unet, clip_name, vae_name, pe_clip_name, enhancer, lora_name=None, lora_strength=1.0):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "minimax", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
    }
    model_ref = ["unet", 0]
    if lora_name:
        g["lora"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": model_ref, "lora_name": lora_name, "strength_model": float(lora_strength)}}
        model_ref = ["lora", 0]
    if enhancer:
        g["pe_clip"] = {"class_type": "CLIPLoader", "inputs": {
            "clip_name": pe_clip_name, "type": "minimax", "device": "default"}}
        task_prompt = TASK_PROMPT.replace("{input text}", prompt)
        g["llm"] = {"class_type": "TextGenerateV2", "inputs": {
            "clip": ["pe_clip", 0],
            "prompt": task_prompt,
            "max_length": 8192,
            "sampling_mode": "on",
            "sampling_mode.temperature": 1.0,
            "sampling_mode.top_k": 20,
            "sampling_mode.top_p": 0.95,
            "sampling_mode.min_p": 0.0,
            "sampling_mode.repetition_penalty": 1.0,
            "sampling_mode.presence_penalty": 0.0,
            "sampling_mode.seed": 0,
            "thinking": True,
            "use_default_template": True,
            "mtp": "auto",
            "system_prompt": SYSTEM_PROMPT,
        }}
        g["caption"] = {"class_type": "JsonExtractString", "inputs": {
            "json_string": ["llm", 0], "key": "expanded_caption"}}
        text_ref = ["caption", 0]
    else:
        text_ref = prompt
    g["cond"] = {"class_type": "MiniMaxH3ImageConditioning", "inputs": {
        "clip": ["clip", 0], "vae": ["vae", 0], "prompt": text_ref,
        "width": int(width), "height": int(height)}}
    g["neg"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["cond", 0]}}
    g["sampler"] = {"class_type": "KSampler", "inputs": {
        "model": model_ref, "positive": ["cond", 0], "negative": ["neg", 0],
        "latent_image": ["cond", 1], "seed": int(seed), "steps": int(steps), "cfg": float(cfg),
        "sampler_name": sampler_name, "scheduler": scheduler, "denoise": 1.0}}
    g["dec"] = {"class_type": "VAEDecode", "inputs": {"samples": ["sampler", 0], "vae": ["vae", 0]}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}}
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
    ap = argparse.ArgumentParser(description="Headless MiniMax H3 Image generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--size", default="1:1", choices=["1:1", "16:9", "9:16"], help="aspect ratio preset")
    ap.add_argument("--resolution", default="1m", choices=["1m", "fhd", "2k", "4k", "16mp"],
                    help="1m (1024 class quick check), fhd (1088/1920 16-aligned; crop 8px -> 1080 class), "
                         "2k (long edge 2048), 4k (long edge 4096), "
                         "16mp (official native 16MP: 4096x4096 / 5472x3072 / 3072x5472)")
    ap.add_argument("--prompt", help="text prompt (required unless --list-sizes)")
    ap.add_argument("--enhancer", dest="enhancer", action="store_true", default=True,
                    help="enable prompt expander (TextGenerateV2 on Qwen3.5 9B; template default ON)")
    ap.add_argument("--no-enhancer", dest="enhancer", action="store_false",
                    help="send raw prompt directly")
    ap.add_argument("--lora", default="", help="optional LoRA filename (model-only LoRA)")
    ap.add_argument("--lora-strength", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=6, help="steps (CFG-distilled checkpoint default 6)")
    ap.add_argument("--cfg", type=float, default=1.0, help="CFG (default 1.0)")
    ap.add_argument("--sampler", default="euler", help="sampler_name (default euler)")
    ap.add_argument("--scheduler", default="simple", help="scheduler (default simple)")
    ap.add_argument("--prefix", default="minimax-h3-image", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=1800, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--pe-clip", default=DEFAULT_PE_CLIP)
    ap.add_argument("--list-sizes", action="store_true", help="print the 9 presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for res in ("1m", "fhd", "2k", "4k", "16mp"):
            for ratio in ("1:1", "16:9", "9:16"):
                w, h = DIMS[res][ratio]
                extra = " (crop 8px -> 1080 class)" if res == "fhd" else ""
                print(f"{res} {ratio}: {w}x{h}{extra}")
        return 0
    if not args.prompt:
        ap.error("--prompt is required unless --list-sizes is given")
    w, h = DIMS[args.resolution][args.size]
    base = args.url.rstrip("/")
    graph = build_prompt(args.prompt, w, h, args.seed, args.steps, args.cfg,
                         args.sampler, args.scheduler, args.prefix, args.unet, args.clip_name,
                         args.vae, args.pe_clip, args.enhancer, args.lora or None, args.lora_strength)
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-h3image-cli"})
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
    out = args.out or f"minimax-h3-image_{args.size.replace(':', 'x')}_{args.resolution}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} ratio={args.size} resolution={args.resolution} requested={w}x{h} "
          f"steps={args.steps} cfg={args.cfg} sampler={args.sampler}/{args.scheduler} "
          f"enhancer={args.enhancer} seed={args.seed} wall={time.time()-t0:.2f}s "
          f"file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
