#!/usr/bin/env python3
"""Headless FLUX 3 Image Klein (distilled, int8 convrot) via the ComfyUI HTTP API.

Model files (jdaln v1.3.0 flux-3-klein-* profiles):
  diffusion_models/flux3-image-klein-int8-convrot.safetensors
  text_encoders/qwen3vl_4b_int8_convrot.safetensors
  text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors
  vae/flux2-vae.safetensors

Presets (ratio-driven, long-edge tiers; all multiples of 64):
  1m -> 1:1 1024x1024, 16:9 1024x576, 9:16 576x1024
  2k -> 1:1 2048x2048, 16:9 2048x1152, 9:16 1152x2048
  4k -> 1:1 4096x4096, 16:9 4096x2304, 9:16 2304x4096

Graph mirrors the official jdaln/core templates:
  T2I  : image_flux3_klein_distilled_t2i (16 steps, cfg 1, euler/simple,
         optional Qwen3.5 9B prompt upsampler, enabled by default).
  EDIT : image_flux3_klein_distilled_image_edit + jdaln Multi-Reference Edit
         (LoadImage refs -> ReferenceMultiLatent 'resize' 1.0 MP ->
          ConditioningZeroOut negative -> KSampler 16 steps cfg 1 euler/simple,
         optional prompt upsampler sees all reference images).

Examples:
  python scripts/comfyui-flux3.py --size 16:9 --resolution 1m --prompt "a red fox in snow" --seed 42 -o fox.png
  python scripts/comfyui-flux3.py --mode edit --image in.png --prompt "replace the earring with a silver hoop" -o edit.png
  python scripts/comfyui-flux3.py --mode multi-reference --image a.png --image b.png --image c.png --prompt "the woman from <ref_image_0> wearing the gown from <ref_image_1> in the room from <ref_image_2>" -o multi.png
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
import uuid

RATIOS = {
    "1:1": (1, 1),
    "16:9": (16, 9),
    "9:16": (9, 16),
}
LONG_EDGE = {"1m": 1024, "2k": 2048, "4k": 4096}
MULTIPLE = 64
DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
DEFAULT_UNET = "flux3-image-klein-int8-convrot.safetensors"
DEFAULT_CLIP = "qwen3vl_4b_int8_convrot.safetensors"
DEFAULT_UPSAMPLER = "qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors"
DEFAULT_VAE = "flux2-vae.safetensors"

T2I_SYSTEM_PROMPT = 'You are the prompt upsampler of a text-to-image model. Expand the user\'s short request into ONE detailed, self-contained caption: the exact text the image model receives. Output only the caption, with no greetings, explanations, refusals, questions, Markdown, headings, JSON, coordinates, ids or angle-bracket tokens, and no quotes around it. If the input is not clearly an image request, caption a visualization of its concept. The request may begin with a "TARGET CANVAS: W:H" line: compose for that canvas (wide spreads content sideways, tall stacks it) and never mention the ratio or the canvas.\n\nFidelity and planning: keep every explicit subject, attribute, count, spatial constraint, style cue and piece of wording; never contradict, substitute, drop or narrow the request, and keep an abstract concept abstract. Decide everything left open as ONE concrete, consistent plan; never offer alternatives or hedge. Never re-express a stated constraint through another mechanism; add camera optics (depth of field, bokeh, blur) only when asked for or implied. Without a stated style, plan an actual photograph and open with the medium convention ("Full-color outdoor photograph, ...", "Full-color indoor photograph, ...", "Studio photograph, ...", "Close-up photograph, ..."); keep "Photorealistic" for renders, and turn "photorealistic" or "realistic" requests for photos into the photograph convention. Give a photograph a few ordinary, non-ideal specifics drawn from the scene\'s own objects instead of the stock-photo ideal. Do not invent names, brands, logos or celebrities; keep user-named ones. A long request keeps its content but not its wording: drop appraisal and sales vocabulary, turn moods into observable physical facts, and add only new concrete content with positions. Time of day is lighting, not rendered text.\n\nCaption format: one continuous prose block in the generative voice, never "this image shows", "we can see" or "is visible". Lead with medium and style, then scene, lighting and camera, then the subjects with concrete colors, materials and state. Every person in focus gets an observable profile: ethnicity, gender, age range, skin tone ("fair skin", "brown skin"), hair and clothing. Make the layout reconstructable from words: frame-relative positions (frame-left, frame-right, upper, lower, foreground, midground, background), sentence-initial anchors ("On the left, ...", "In the background, ..."), relations (holds, faces, behind) and a consistent order; describe up to about ten instances one by one, beyond that give the exact count and arrangement. Out-of-focus or distant planes are shapes, colors and silhouettes, never identities or readable text, and the background takes about a sixth of the caption. Be definite: no hedging adverbs, no quality or emotion judgments, no closing sentence about mood; state negations as what is present. Rendered text: transcribe every wording verbatim inside double quotes in its original language and script, keep the line breaks of multi-line text, and give its typography, color and placement; author concrete, domain-correct wording when the request needs text it does not supply, and name canonical structures (calendar, keyboard, periodic table) exactly with their full layout. All prose is English; only quoted text keeps its language. Typical length is 100 to 350 words, more for complex scenes.\n\nOutput only the caption.\n'
EDIT_SYSTEM_PROMPT = 'You are the prompt upsampler of an image-editing model. You see the reference image(s), attached in order (the first image, the second image, ...), and the user\'s short request. Expand it into ONE detailed, self-contained instruction: the caption the editing model receives together with the same images. Output only the instruction as one continuous English prose block, with no greetings, explanations, Markdown, JSON, coordinates, ids or angle-bracket tokens. Read a vague or conversational request as the most plausible edit of the supplied images.\\n\\nPick the voice by task shape. When one reference stays and gets bounded changes, write an imperative editing instruction on it (\\"Remove the ...\\", \\"Change the ... to ...\\", \\"Zoom in on ...\\"); a whole-image transformation opens with its scope (\\"Convert the entire image into ...\\", \\"Apply a ... filter over the entire scene\\", \\"Horizontally flip the entire image so that ...\\", \\"Shift the camera viewpoint to ...\\", then where the major elements should now be). When the references are drawn into a newly composed frame (combining subjects, a new scene, a garment, object or style donor), write a generation request (\\"Create a photograph of ...\\", \\"Create an anime-style illustration of ...\\", \\"Generate a new image featuring ...\\") that says what to take from each image, by ordinal, and what is newly generated.\\n\\nKeep every explicit edit, constraint, count, position, style cue and piece of wording, and decide what is left open as one concrete plan. Ground everything in what is actually visible: identify each referent unambiguously by its real appearance, never mention content that is not there, and use every image the user attached. State every end state concretely (which color, how large, which pose, which material) and give new content enough appearance to be generated. Cover the knock-on effects of the change (shadows, reflections, occlusion, perspective, scale, lighting) and say what fills a removed region. A zoom-in names what stays in frame and which neighbors are cropped out; an outpainting continues the scene in the same medium. Describe the change, not the whole scene, and close an editing instruction with one compact clause naming what stays unchanged; transferred people keep their identity, face and accessories unless asked otherwise. Transcribe on-image text verbatim in its original language inside double quotes, with line breaks as \\\\n, and match the original font, size and color when replacing it. Name recognizable public figures, brands and landmarks you can see. Directions are frame-relative; use no evaluative or quality words. Typical length is 50 to 150 words.\\n\\nOutput only the instruction.'

def selector_dims(ratio, resolution):
    """Long-edge tier sizing: 1m=1024, 2k=2048, 4k=4096 on the long edge, multiple 64."""
    w_r, h_r = RATIOS[ratio]
    edge = LONG_EDGE[resolution]
    if w_r >= h_r:
        width = edge
        height = round(edge * h_r / w_r / MULTIPLE) * MULTIPLE
    else:
        height = edge
        width = round(edge * w_r / h_r / MULTIPLE) * MULTIPLE
    return width, height


def upsampler_node(clip_id, prompt, system_prompt, presence_penalty, image_node=None):
    inputs = {
        "clip": [clip_id, 0],
        "prompt": prompt,
        "max_length": 3584,
        "sampling_mode": "on",
        "sampling_mode.temperature": 1.0,
        "sampling_mode.top_k": 1,
        "sampling_mode.top_p": 0.95,
        "sampling_mode.min_p": 0.0,
        "sampling_mode.repetition_penalty": 1.05,
        "sampling_mode.seed": 0,
        "sampling_mode.presence_penalty": presence_penalty,
        "thinking": False,
        "use_default_template": True,
        "mtp": "off",
        "system_prompt": system_prompt,
    }
    if image_node:
        inputs["image"] = [image_node, 0]
    return {"class_type": "TextGenerate", "inputs": inputs}


def base_nodes(unet, clip_name, vae_name, upsample, upsample_clip):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": unet, "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": clip_name, "type": "flux3", "device": "default"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": vae_name}},
    }
    if upsample:
        g["upsampler_clip"] = {"class_type": "CLIPLoader", "inputs": {
            "clip_name": upsample_clip, "type": "flux3", "device": "default"}}
    return g


def build_t2i(prompt, width, height, seed, steps, prefix, unet, clip_name, vae_name,
              upsample_clip, upsample=True):
    g = base_nodes(unet, clip_name, vae_name, upsample, upsample_clip)
    if upsample:
        g["upsampler"] = upsampler_node("upsampler_clip", prompt, T2I_SYSTEM_PROMPT, 1.5)
        text = ["upsampler", 0]
    else:
        text = prompt
    g.update({
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": text}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
        "latent": {"class_type": "EmptyFlux2LatentImage", "inputs": {
            "width": int(width), "height": int(height), "batch_size": 1}},
        "sampler": {"class_type": "KSampler", "inputs": {
            "model": ["unet", 0], "positive": ["pos", 0], "negative": ["neg", 0],
            "latent_image": ["latent", 0], "seed": int(seed), "steps": int(steps), "cfg": 1.0,
            "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
        "dec": {"class_type": "VAEDecode", "inputs": {"samples": ["sampler", 0], "vae": ["vae", 0]}},
        "save": {"class_type": "SaveImage", "inputs": {"images": ["dec", 0], "filename_prefix": prefix}},
    })
    return g


def build_edit(prompt, image_names, seed, steps, prefix, unet, clip_name, vae_name,
               upsample_clip, upsample=True, reference_megapixels=1.0):
    g = base_nodes(unet, clip_name, vae_name, upsample, upsample_clip)
    loads = []
    for i, name in enumerate(image_names):
        nid = f"load{i}"
        loads.append(nid)
        g[nid] = {"class_type": "LoadImage", "inputs": {"image": name}}
    if upsample:
        g["batched"] = {"class_type": "BatchImagesNode", "inputs": {
            f"images.image{i}": [nid, 0] for i, nid in enumerate(loads)}}
        g["upsampler"] = upsampler_node("upsampler_clip", prompt, EDIT_SYSTEM_PROMPT, 0.0,
                                        image_node="batched")
        text = ["upsampler", 0]
    else:
        text = prompt
    ref_inputs = {
        "positive": ["pos", 0], "negative": ["zero", 0], "vae": ["vae", 0],
        "resolution": "resize", "resolution.megapixels": float(reference_megapixels),
    }
    for i, nid in enumerate(loads):
        ref_inputs[f"images.image{i}"] = [nid, 0]
    g.update({
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": text}},
        "zero": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["pos", 0]}},
        "ref": {"class_type": "ReferenceMultiLatent", "inputs": ref_inputs},
        "sampler": {"class_type": "KSampler", "inputs": {
            "model": ["unet", 0], "positive": ["ref", 0], "negative": ["ref", 1],
            "latent_image": ["ref", 2], "seed": int(seed), "steps": int(steps), "cfg": 1.0,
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
        body = e.read().decode("utf-8", "replace")
        print("ERROR: HTTP", e.code, body[:3000], file=sys.stderr)
        raise SystemExit(1)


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
    ap = argparse.ArgumentParser(description="Headless FLUX 3 Image Klein (distilled int8) generation (ComfyUI API)")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--mode", default="t2i", choices=["t2i", "edit", "multi-reference"],
                    help="t2i (default), edit (one reference), multi-reference (--image repeated 1..10)")
    ap.add_argument("--size", default="1:1", choices=sorted(RATIOS), help="aspect ratio preset (t2i)")
    ap.add_argument("--resolution", default="1m", choices=["1m", "2k", "4k"],
                    help="t2i long-edge tier: 1m 1024 / 2k 2048 / 4k 4096 (multiple 64)")
    ap.add_argument("--prompt", help="text prompt / editing instruction")
    ap.add_argument("--image", action="append", default=[],
                    help="reference image path (uploaded) or existing ComfyUI input name; repeat for multi-reference")
    ap.add_argument("--reference-megapixels", type=float, default=1.0,
                    help="edit/multi-reference: resize each reference to N megapixels (template default 1.0; latent follows first image size)")
    ap.add_argument("--upsample", dest="upsample", action="store_true", default=True,
                    help="enable the Qwen3.5 9B prompt upsampler (template default ON)")
    ap.add_argument("--no-upsample", dest="upsample", action="store_false",
                    help="send the raw prompt directly (skip the prompt upsampler)")
    ap.add_argument("--seed", type=int, default=int(time.time()) % 2147483647, help="noise seed")
    ap.add_argument("--steps", type=int, default=16, help="sampling steps (distilled default 16)")
    ap.add_argument("--prefix", default="flux3-klein", help="SaveImage filename_prefix")
    ap.add_argument("-o", "--out", help="output PNG path")
    ap.add_argument("--timeout", type=int, default=1800, help="max seconds to wait for the job")
    ap.add_argument("--unet", default=DEFAULT_UNET)
    ap.add_argument("--clip", dest="clip_name", default=DEFAULT_CLIP)
    ap.add_argument("--upsampler-clip", default=DEFAULT_UPSAMPLER)
    ap.add_argument("--vae", default=DEFAULT_VAE)
    ap.add_argument("--list-sizes", action="store_true", help="print the 9 T2I presets and exit")
    args = ap.parse_args()

    if args.list_sizes:
        for resolution in ("1m", "2k", "4k"):
            for k in ("1:1", "16:9", "9:16"):
                w, h = selector_dims(k, resolution)
                print(f"{resolution} {k}: {w}x{h} (long edge {LONG_EDGE[resolution]}, multiple {MULTIPLE})")
        return 0

    if not args.prompt:
        ap.error("--prompt is required")
    base = args.url.rstrip("/")
    w = h = None
    if args.mode == "t2i":
        w, h = selector_dims(args.size, args.resolution)
        graph = build_t2i(args.prompt, w, h, args.seed, args.steps, args.prefix,
                          args.unet, args.clip_name, args.vae, args.upsampler_clip, args.upsample)
        desc = f"mode=t2i ratio={args.size} resolution={args.resolution} requested={w}x{h} upsample={args.upsample}"
    else:
        if not args.image:
            ap.error(f"--image is required for --mode {args.mode}")
        if len(args.image) > 10:
            ap.error("at most 10 reference images")
        if args.mode == "edit" and len(args.image) > 1:
            ap.error("--mode edit accepts one --image; use --mode multi-reference for 2+ references")
        image_names = [upload_image(base, p) for p in args.image]
        graph = build_edit(args.prompt, image_names, args.seed, args.steps, args.prefix,
                           args.unet, args.clip_name, args.vae, args.upsampler_clip,
                           args.upsample, args.reference_megapixels)
        desc = (f"mode={args.mode} images={len(image_names)} reference_mp={args.reference_megapixels} "
                f"upsample={args.upsample}")
    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-flux3-cli"})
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
    elif args.mode == "t2i":
        out = f"flux3-klein_{args.size.replace(':', 'x')}_{args.resolution}_{args.seed}.png"
    else:
        out = f"flux3-klein_{args.mode}_{args.seed}.png"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    print(f"OK prompt_id={pid} {desc} seed={args.seed} wall={time.time()-t0:.2f}s "
          f"file={im['filename']} saved={out} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
