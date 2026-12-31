#!/usr/bin/env python3
"""Headless video generation via the ComfyUI HTTP API using the 24 video preset workflows.

The UI-format presets live in docs/comfyui-workflows/ (Wan 2.2 T2V/I2V, MiniMax H3
T2V/I2V/I2V-Turbo/Ref2V/Easy, Wan Animate 2; 1:1 / 16:9 / 9:16 at 480p class).
This CLI converts a preset's UI graph (subgraphs expanded, nodes mapped through
/object_info) to the API prompt format, optionally overrides prompt/seed/input
media, submits it to /prompt, waits for history, and downloads the output video.

Examples:
  python scripts/comfyui-video.py --list
  python scripts/comfyui-video.py --preset MiniMax-H3-T2V-480p-864x480-16x9 --prompt "..." --seed 42 -o song.mp4
  python scripts/comfyui-video.py --preset Wan2.2-I2V-480p-480x832-9x16 --image input.png --prompt "..." -o out.mp4
  python scripts/comfyui-video.py --preset MiniMax-H3-Ref2V-480p-864x480-16x9 --image ref.png --prompt "Use <Picture 1> ..." -o out.mp4
  python scripts/comfyui-video.py --preset Wan-Animate-2-480p-832x480-16x9 --image ref.png --video drive.mp4 \
      --prompt "Character appearance description: ... Background description: ..." \
      --pose-prompt "a person dancing" -o out.mp4
  python scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 --width 864 --height 480 \
      --image ref.png --video drive.mp4 --prompt "..." --sam3-video-object "man in pink suit" \
      --sam3-image-object "woman in red striped shirt" -o replaced.mp4
"""
import argparse
import contextlib
import copy
import io
import itertools
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

DEFAULT_URL = os.environ.get("COMFYUI_URL", "http://192.168.23.216:8188").rstrip("/")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOW_DIR = os.path.join(REPO_ROOT, "docs", "comfyui-workflows")
PRESET_PREFIXES = (
    "Wan2.2-T2V-480p-", "Wan2.2-I2V-480p-",
    "MiniMax-H3-T2V-480p-", "MiniMax-H3-I2V-480p-", "MiniMax-H3-I2V-Turbo-480p-",
    "MiniMax-H3-Ref2V-480p-", "MiniMax-H3-Easy-480p-", "Wan-Animate-2-480p-",
    "SCAIL-2-CharReplace-",
)
SKIP_TYPES = {"Note", "MarkdownNote", "Reroute", "PrimitiveNode", "SetNode", "GetNode"}
WIDGET_SCALARS = ("INT", "FLOAT", "STRING", "BOOLEAN", "COMBO")


def list_presets():
    if not os.path.isdir(WORKFLOW_DIR):
        return []
    return sorted(
        os.path.splitext(f)[0] for f in os.listdir(WORKFLOW_DIR)
        if f.endswith(".json") and f.startswith(PRESET_PREFIXES)
    )


def preset_path(name):
    stem = name[:-5] if name.endswith(".json") else name
    path = os.path.join(WORKFLOW_DIR, stem + ".json")
    if not os.path.isfile(path):
        raise SystemExit(f"ERROR: unknown video preset {name!r}; try --list")
    return path, stem


def family_of(stem):
    if stem.startswith("Wan2.2-T2V-"):
        return "wan_t2v"
    if stem.startswith("Wan2.2-I2V-"):
        return "wan_i2v"
    if stem.startswith("Wan-Animate-2-"):
        return "wan_animate2"
    if stem.startswith("SCAIL-2-CharReplace-"):
        return "scail2"
    if stem.startswith("MiniMax-H3-I2V-Turbo-"):
        return "h3_i2v"
    if stem.startswith("MiniMax-H3-I2V-"):
        return "h3_i2v"
    if stem.startswith("MiniMax-H3-T2V-"):
        return "h3_t2v"
    if stem.startswith("MiniMax-H3-Ref2V-"):
        return "h3_ref2v"
    if stem.startswith("MiniMax-H3-Easy-"):
        return "h3_easy"
    raise SystemExit(f"ERROR: not a supported video preset: {stem}")


def _widget_type(sg_input):
    return sg_input.get("type") in WIDGET_SCALARS + ("COMFY_DYNAMICCOMBO_V3",)


def expand_subgraphs(wf):
    """Inline-expand subgraphs (matching the UI frontend's widget/value semantics)."""
    sgs = {s["id"]: s for s in (wf.get("definitions") or {}).get("subgraphs") or []}
    nodes = {str(n["id"]): copy.deepcopy(n) for n in wf["nodes"]}
    links = [list(l) for l in wf.get("links", [])]
    forced = {}
    shared = []
    counter = itertools.count(10_000_000)

    def next_link():
        return next(counter)

    while True:
        oid = next((nid for nid, n in nodes.items() if n.get("type") in sgs), None)
        if oid is None:
            break
        o = nodes.pop(oid)
        sg = sgs[o["type"]]
        pre = oid + "_"
        for inner in sg.get("nodes", []):
            n = copy.deepcopy(inner)
            n["id"] = pre + str(n["id"])
            nodes[n["id"]] = n
        in_links, out_links = {}, {}
        for l in sg.get("links", []):
            og, tg = l["origin_id"], l["target_id"]
            if og == -10:
                in_links.setdefault(l["origin_slot"], []).append((pre + str(tg), l["target_slot"]))
            elif tg == -20:
                out_links[l["target_slot"]] = (pre + str(og), l["origin_slot"])
            else:
                links.append([next_link(), pre + str(og), l["origin_slot"],
                              pre + str(tg), l["target_slot"], l.get("type", "*")])
        wv = list(o.get("widgets_values") or [])
        widget_inputs = [i for i in o.get("inputs", []) if i.get("widget")]
        align = len(wv) == len(widget_inputs)
        promoted = {}
        if wv and not align:
            proxy = (o.get("properties") or {}).get("proxyWidgets")
            if isinstance(proxy, list) and len(proxy) == len(wv):
                slot_by_name = {inp.get("name"): k for k, inp in enumerate(sg.get("inputs", []))}
                ok = True
                for entry, v in zip(proxy, wv):
                    if not (isinstance(entry, list) and len(entry) == 2):
                        ok = False
                        break
                    owner, name = str(entry[0]), entry[1]
                    if v is None or name == "control_after_generate":
                        continue
                    if owner == "-1":
                        k = slot_by_name.get(name)
                        if k is None:
                            ok = False
                            break
                        promoted[k] = v
                    elif pre + owner in nodes:
                        forced[(pre + owner, name)] = v
                    else:
                        ok = False
                        break
                if not ok:
                    promoted = {}
            else:
                wi, vals, ok = 0, {}, True
                for k, sin in enumerate(sg.get("inputs", [])):
                    if not _widget_type(sin):
                        continue
                    if wi >= len(wv):
                        ok = False
                        break
                    vals[k] = wv[wi]
                    wi += 1
                    if sin.get("type") == "INT" and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                        wi += 1
                if wi != len(wv):
                    ok = False
                if ok:
                    promoted = vals
        linked = set()
        wi = 0
        sg_slot_by_name = {inp.get("name"): k for k, inp in enumerate(sg.get("inputs", []))}
        for idx, inp in enumerate(o.get("inputs", [])):
            sg_slot = sg_slot_by_name.get(inp.get("name"), idx)
            targets = in_links.get(sg_slot, [])
            ext = [l for l in links if str(l[3]) == oid and l[4] == idx]
            if ext:
                l = ext[0]
                links.remove(l)
                linked.add(inp.get("name"))
                for tid, tslot in targets:
                    links.append([next_link(), l[1], l[2], tid, tslot, l[5]])
                if inp.get("widget") and wi < len(wv):
                    wi += 1
                    if inp.get("name") in ("seed", "noise_seed") and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                        wi += 1
            elif inp.get("widget") and wi < len(wv):
                v = wv[wi]
                wi += 1
                if inp.get("name") in ("seed", "noise_seed") and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                    wi += 1
                if align:
                    for tid, tslot in targets:
                        tin = nodes[tid].get("inputs", [])
                        if tslot < len(tin):
                            forced[(tid, tin[tslot]["name"])] = v
        for k, v in promoted.items():
            if k >= len(sg.get("inputs", [])) or sg["inputs"][k].get("name") in linked:
                continue
            for tid, tslot in in_links.get(k, []):
                tin = nodes[tid].get("inputs", [])
                if tslot < len(tin):
                    forced[(tid, tin[tslot]["name"])] = v
        for k, targets in in_links.items():
            if len(targets) < 2 or k >= len(sg.get("inputs", [])) or sg["inputs"][k].get("name") in linked:
                continue
            shared.append([(tid, nodes[tid]["inputs"][tslot]["name"]) for tid, tslot in targets
                           if tslot < len(nodes[tid].get("inputs", []))])
        for l in links[:]:
            if str(l[1]) == oid:
                src = out_links.get(l[2])
                links.remove(l)
                if src:
                    links.append([next_link(), src[0], src[1], l[3], l[4], l[5]])
    return nodes, links, forced, shared


def ui_to_api(wf, object_info):
    nodes, linklist, forced, shared = expand_subgraphs(wf)
    links = {l[0]: (str(l[1]), l[2], l[5] if len(l) > 5 else "*") for l in linklist}
    by_dst = {}
    for l in linklist:
        by_dst.setdefault(str(l[3]), {})[l[4]] = l[0]

    def resolve(link_id):
        src, slot, ltype = links[link_id]
        for _ in range(100):
            n = nodes.get(src)
            if n is None:
                return None
            if n["type"] == "Reroute" or n.get("mode") == 4:
                lid = by_dst.get(src, {}).get(0)
                if lid is None:
                    return None
                src, slot, _ = links[lid]
                continue
            return [src, slot]
        return None

    prompt = {}
    for nid, n in nodes.items():
        t = n["type"]
        if t in SKIP_TYPES or n.get("mode") in (2, 4):
            continue
        info = object_info.get(t)
        if info is None:
            raise SystemExit(f"ERROR: unknown node type {t!r} in workflow (server missing custom node?)")
        inputs = {}
        for slot, inp in enumerate(n.get("inputs", [])):
            lid = by_dst.get(nid, {}).get(slot)
            if lid is None:
                continue
            r = resolve(lid)
            if r and nodes[r[0]]["type"] == "PrimitiveNode":
                inputs[inp["name"]] = (nodes[r[0]].get("widgets_values") or [None])[0]
            elif r:
                inputs[inp["name"]] = r
        wv = n.get("widgets_values")
        if isinstance(wv, dict):
            for k, v in wv.items():
                if k not in inputs:
                    inputs[k] = v
        else:
            wv = list(wv or [])
            decl = info["input"]
            order = list((decl.get("required") or {}).items()) + list((decl.get("optional") or {}).items())
            wi = 0
            for name, spec in order:
                typ = spec[0]
                cfg = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
                if typ == "COMFY_DYNAMICCOMBO_V3":
                    key = inputs.get(name)
                    if key is None and wi < len(wv):
                        key = wv[wi]
                        wi += 1
                        inputs[name] = key
                    sel = next((o for o in (cfg.get("options") or []) if o.get("key") == key), None)
                    if sel:
                        nested = list((sel.get("inputs", {}).get("required") or {}).items()) + \
                                 list((sel.get("inputs", {}).get("optional") or {}).items())
                        for cname, cspec in nested:
                            ctyp = cspec[0]
                            ccfg = cspec[1] if len(cspec) > 1 and isinstance(cspec[1], dict) else {}
                            is_widget = (isinstance(ctyp, list) or ctyp in WIDGET_SCALARS + ("COMFY_DYNAMICCOMBO_V3",)
                                         or ccfg.get("widget") or "default" in ccfg)
                            if not is_widget or ccfg.get("forceInput"):
                                continue
                            if wi >= len(wv):
                                break
                            if f"{name}.{cname}" not in inputs:
                                inputs[f"{name}.{cname}"] = wv[wi]
                            wi += 1
                            if cname in ("seed", "noise_seed") and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                                wi += 1
                    continue
                is_widget = (isinstance(typ, list) or typ in WIDGET_SCALARS
                             or cfg.get("widget") or "default" in cfg)
                if not is_widget or cfg.get("forceInput"):
                    continue
                if name in inputs:
                    if wi < len(wv):
                        wi += 1
                    if name in ("seed", "noise_seed") and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                        wi += 1
                    continue
                if wi < len(wv):
                    inputs[name] = wv[wi]
                    wi += 1
                    if name in ("seed", "noise_seed") and wi < len(wv) and wv[wi] in ("fixed", "increment", "decrement", "randomize"):
                        wi += 1
        for (fnid, fname), v in forced.items():
            if fnid == nid:
                inputs[fname] = v
        # drop links whose source was skipped/muted
        for k, v in list(inputs.items()):
            if isinstance(v, (list, tuple)) and len(v) == 2 and isinstance(v[0], str) and v[0] not in nodes:
                del inputs[k]
        prompt[nid] = {"class_type": t, "inputs": inputs}

    for group in shared:
        held = [prompt[t]["inputs"][n] for t, n in group if t in prompt and n in prompt[t]["inputs"]]
        values = [v for v in held if not (isinstance(v, list) and len(v) == 2 and isinstance(v[0], str))]
        if not values:
            continue
        for t, n in group:
            if t in prompt and n not in prompt[t]["inputs"]:
                prompt[t]["inputs"][n] = values[0]

    # prune everything not reachable from an output node
    reachable = set()
    todo = [nid for nid, p in prompt.items()
            if (object_info.get(p["class_type"]) or {}).get("output_node")]
    while todo:
        nid = todo.pop()
        if nid in reachable or nid not in prompt:
            continue
        reachable.add(nid)
        for v in prompt[nid]["inputs"].values():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                todo.append(v[0])
    prompt = {nid: p for nid, p in prompt.items() if nid in reachable}
    # remove links to pruned nodes and fill missing required scalar/combo inputs
    for nid, p in prompt.items():
        for k, v in list(p["inputs"].items()):
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and v[0] not in prompt:
                del p["inputs"][k]
        info = object_info.get(p["class_type"]) or {}
        for name, spec in (info.get("input", {}).get("required") or {}).items():
            if name in p["inputs"]:
                continue
            typ = spec[0]
            cfg = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
            if isinstance(typ, list):
                p["inputs"][name] = cfg.get("default", typ[0] if typ else "")
            elif typ == "COMBO":
                p["inputs"][name] = cfg.get("default", (cfg.get("options") or [""])[0])
            elif typ in ("INT", "FLOAT", "BOOLEAN", "STRING"):
                p["inputs"][name] = cfg.get("default", {"INT": 0, "FLOAT": 0.0, "BOOLEAN": False, "STRING": ""}[typ])
    return prompt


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


def upload_file(base, path):
    if not os.path.isfile(path):
        return path
    boundary = "----comfyui" + uuid.uuid4().hex
    with open(path, "rb") as f:
        data = f.read()
    name = os.path.basename(path)
    ext = os.path.splitext(name)[1].lower()
    ctype = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime",
             ".wav": "audio/wav", ".mp3": "audio/mpeg"}.get(ext, "image/png")
    parts = []

    def field(k, v, filename=None, ctype_=None):
        h = f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"'
        if filename:
            h += f'; filename="{filename}"\r\nContent-Type: {ctype_ or "application/octet-stream"}'
        h += "\r\n\r\n"
        parts.append(h.encode() + v + b"\r\n")

    field("overwrite", b"true")
    field("type", b"input")
    field("image", data, filename=name, ctype_=ctype)
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(base + "/upload/image", data=body, headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        j = json.load(r)
    sub = (j.get("subfolder") or "").strip("/")
    return f"{sub}/{j['name']}" if sub else j["name"]


def _first(graph, class_type):
    return next(((nid, n) for nid, n in graph.items() if n["class_type"] == class_type), (None, None))


def _node_of_ref(graph, ref, expected=None):
    if not (isinstance(ref, list) and len(ref) == 2):
        raise SystemExit(f"ERROR: expected linked input, got {ref!r}")
    node = graph.get(str(ref[0]))
    if not node or (expected and node["class_type"] != expected):
        raise SystemExit(f"ERROR: linked node {ref[0]} is not {expected or 'present'}")
    return str(ref[0]), node


def patch_workflow(graph, family, stem, args, upload):
    def set_prompt(text):
        if text is None:
            return
        if family == "wan_t2v":
            _, ks = next((nid, n) for nid, n in graph.items()
                         if n["class_type"] == "KSamplerAdvanced" and n["inputs"].get("add_noise") == "enable")
            _, enc = _node_of_ref(graph, ks["inputs"]["positive"], "CLIPTextEncode")
            enc["inputs"]["text"] = text
        elif family == "wan_i2v":
            _, wnode = _first(graph, "WanImageToVideo")
            _, enc = _node_of_ref(graph, wnode["inputs"]["positive"], "CLIPTextEncode")
            enc["inputs"]["text"] = text
        elif family in ("h3_t2v", "h3_i2v"):
            _, node = _first(graph, "MiniMaxH3ImageToVideo")
            node["inputs"]["prompt"] = text
        elif family == "h3_ref2v":
            _, node = _first(graph, "MiniMaxH3ReferenceToVideo")
            if isinstance(node["inputs"].get("prompt"), list):
                _, prim = _node_of_ref(graph, node["inputs"]["prompt"])
                prim["inputs"]["value"] = text
            else:
                node["inputs"]["prompt"] = text
        elif family == "h3_easy":
            _, node = _first(graph, "MiniMaxH3EasyContextSegments")
            node["inputs"]["prompt"] = text
        elif family == "scail2":
            for node in graph.values():
                if node["class_type"] != "WanSCAILToVideo":
                    continue
                _, enc = _node_of_ref(graph, node["inputs"]["positive"], "CLIPTextEncode")
                enc["inputs"]["text"] = text
        elif family == "wan_animate2":
            _, node = _first(graph, "WanAnimate2ToVideo")
            _, enc = _node_of_ref(graph, node["inputs"]["positive"], "CLIPTextEncode")
            _, prim = _node_of_ref(graph, enc["inputs"]["text"])
            prim["inputs"]["value"] = text

    set_prompt(args.prompt)
    if family == "wan_animate2" and args.pose_prompt is not None:
        _, node = _first(graph, "WanAnimate2ToVideo")
        _, enc = _node_of_ref(graph, node["inputs"]["positive_pose"], "CLIPTextEncode")
        _, prim = _node_of_ref(graph, enc["inputs"]["text"])
        prim["inputs"]["value"] = args.pose_prompt

    if args.seed is not None:
        seed = int(args.seed)
        if family in ("wan_t2v", "wan_i2v"):
            _, ks = next((nid, n) for nid, n in graph.items()
                         if n["class_type"] == "KSamplerAdvanced" and n["inputs"].get("add_noise") == "enable")
            ks["inputs"]["noise_seed"] = seed
        elif family in ("h3_t2v", "h3_i2v", "h3_ref2v"):
            _, node = _first(graph, "RandomNoise")
            node["inputs"]["noise_seed"] = seed
        elif family == "h3_easy":
            _, node = _first(graph, "MiniMaxH3EasySegmentRender")
            node["inputs"]["seed"] = seed
        elif family == "scail2":
            for node in graph.values():
                if node["class_type"] == "SamplerCustom":
                    node["inputs"]["noise_seed"] = seed
        elif family == "wan_animate2":
            _, node = _first(graph, "SamplerCustom")
            node["inputs"]["noise_seed"] = seed

    images = [upload(p) for p in (args.image or [])]
    videos = [upload(p) for p in (args.video or [])]
    if family == "wan_i2v":
        if images:
            if len(images) > 1:
                raise SystemExit("ERROR: this preset takes one --image")
            _, wnode = _first(graph, "WanImageToVideo")
            iid, _ = _node_of_ref(graph, wnode["inputs"]["start_image"], "LoadImage")
            graph[iid]["inputs"]["image"] = images[0]
    elif family == "h3_i2v":
        if images:
            if len(images) > 1:
                raise SystemExit("ERROR: this preset takes one --image")
            _, node = _first(graph, "MiniMaxH3ImageToVideo")
            iid, _ = _node_of_ref(graph, node["inputs"]["first_frame"], "LoadImage")
            graph[iid]["inputs"]["image"] = images[0]
    elif family == "h3_ref2v":
        if images:
            if len(images) > 2:
                raise SystemExit("ERROR: the 24-preset template wires 2 reference image slots (use the UI/API for more)")
            _, node = _first(graph, "MiniMaxH3ReferenceToVideo")
            for idx, name in enumerate(images):
                key = f"ref_images.ref_image_{idx}"
                iid, _ = _node_of_ref(graph, node["inputs"].get(key), "LoadImage")
                graph[iid]["inputs"]["image"] = name
            for idx in range(len(images), 2):
                key = f"ref_images.ref_image_{idx}"
                ref = node["inputs"].pop(key, None)
                if isinstance(ref, list):
                    iid = str(ref[0])
                    if iid in graph:
                        graph.pop(iid, None)
    elif family == "h3_easy":
        if images:
            _, node = _first(graph, "MiniMaxH3EasyMediaLoader")
            state = json.loads(node["inputs"].get("media_state") or "{}")
            state["images"] = [{"filename": name} for name in images]
            node["inputs"]["media_state"] = json.dumps(state, separators=(",", ":"))
    elif family == "scail2":
        if images:
            if len(images) > 1:
                raise SystemExit("ERROR: this preset takes one --image")
            nid, node = _first(graph, "LoadImage")
            if node is None:
                raise SystemExit("ERROR: LoadImage node not found")
            node["inputs"]["image"] = images[0]
        if videos:
            if len(videos) > 1:
                raise SystemExit("ERROR: this preset takes one --video")
            nid, node = _first(graph, "LoadVideo")
            if node is None:
                raise SystemExit("ERROR: LoadVideo node not found")
            node["inputs"]["file"] = videos[0]
        if args.sam3_video_object is not None or args.sam3_image_object is not None:
            for node in graph.values():
                if node["class_type"] != "SAM3_VideoTrack":
                    continue
                images_ref = node["inputs"].get("images")
                src = graph.get(str(images_ref[0])) if isinstance(images_ref, list) and len(images_ref) == 2 else None
                is_ref_track = bool(src and src["class_type"] == "LoadImage")
                text = args.sam3_image_object if is_ref_track else args.sam3_video_object
                if text is None:
                    continue
                _, enc = _node_of_ref(graph, node["inputs"]["conditioning"], "CLIPTextEncode")
                enc["inputs"]["text"] = text
    elif family == "wan_animate2":
        if images:
            if len(images) > 1:
                raise SystemExit("ERROR: this preset takes one --image")
            nid, node = _first(graph, "LoadImage")
            if node is None:
                raise SystemExit("ERROR: LoadImage node not found")
            node["inputs"]["image"] = images[0]
        if videos:
            if len(videos) > 1:
                raise SystemExit("ERROR: this preset takes one --video")
            nid, node = _first(graph, "LoadVideo")
            if node is None:
                raise SystemExit("ERROR: LoadVideo node not found")
            node["inputs"]["file"] = videos[0]
    elif images or videos:
        raise SystemExit(f"ERROR: this preset takes no input media ({stem})")

    if args.prefix:
        for nid, node in graph.items():
            if node["class_type"] != "SaveVideo":
                continue
            pref = args.prefix
            if family == "scail2":
                vref = node["inputs"].get("video")
                src = graph.get(str(vref[0])) if isinstance(vref, list) and len(vref) == 2 else None
                is_final = False
                if src and src["class_type"] == "CreateVideo":
                    iref = src["inputs"].get("images")
                    img = graph.get(str(iref[0])) if isinstance(iref, list) and len(iref) == 2 else None
                    is_final = bool(img and img["class_type"] == "BatchImagesNode")
                if not is_final:
                    pref = args.prefix + "_first"
            node["inputs"]["filename_prefix"] = pref


def set_output_size(graph, family, width, height):
    if width is None and height is None:
        return
    if width is None or height is None:
        raise SystemExit("ERROR: --width and --height must be given together")
    w, h = int(width), int(height)
    mult = 32 if (family.startswith("h3_") or family == "scail2") else 16
    if w <= 0 or h <= 0 or w % mult or h % mult:
        raise SystemExit(f"ERROR: this model family needs positive --width/--height multiples of {mult}")
    if family == "wan_t2v":
        _, node = _first(graph, "EmptyHunyuanLatentVideo")
        node["inputs"]["width"], node["inputs"]["height"] = w, h
    elif family == "wan_i2v":
        _, node = _first(graph, "WanImageToVideo")
        node["inputs"]["width"], node["inputs"]["height"] = w, h
    elif family == "wan_animate2":
        target = None
        for nid, node in graph.items():
            if node["class_type"] != "ResizeImageMaskNode":
                continue
            ref = node["inputs"].get("input")
            if isinstance(ref, list) and ref[0] in graph and graph[ref[0]]["class_type"] == "GetVideoComponents":
                target = node
                break
        if target is None:
            raise SystemExit("ERROR: pose-video ResizeImageMaskNode not found")
        target["inputs"]["resize_type.width"], target["inputs"]["resize_type.height"] = w, h
    elif family in ("h3_t2v", "h3_i2v"):
        _, node = _first(graph, "MiniMaxH3ImageToVideo")
        node["inputs"]["width"], node["inputs"]["height"] = w, h
    elif family == "h3_ref2v":
        _, node = _first(graph, "MiniMaxH3ReferenceToVideo")
        node["inputs"]["width"], node["inputs"]["height"] = w, h
    elif family == "h3_easy":
        _, node = _first(graph, "MiniMaxH3EasyContextSegments")
        node["inputs"]["resolution"] = "custom"
        node["inputs"]["width"], node["inputs"]["height"] = w, h
    elif family == "scail2":
        for node in graph.values():
            if node["class_type"] != "ResizeImageMaskNode":
                continue
            for key, val in (("resize_type.width", w), ("resize_type.height", h)):
                ref = node["inputs"].get(key)
                src = graph.get(str(ref[0])) if isinstance(ref, list) and len(ref) == 2 else None
                if not (src and src["class_type"] == "ComfyMathExpression"):
                    continue
                aref = src["inputs"].get("values.a")
                prim = graph.get(str(aref[0])) if isinstance(aref, list) and len(aref) == 2 else None
                if prim and prim["class_type"] == "PrimitiveInt":
                    prim["inputs"]["value"] = val


def pick_output(graph, history_outputs):
    files = []
    for node_id, out in (history_outputs or {}).items():
        for v in out.values():
            if isinstance(v, list):
                for item in v:
                    if isinstance(item, dict) and item.get("filename"):
                        files.append((node_id, item))
    if not files:
        return None, []
    save_ids = {nid for nid, n in graph.items() if n["class_type"] == "SaveVideo"}
    save_entries = [(nid, f) for nid, f in files if nid in save_ids] or files

    def preferred(entry):
        nid, _ = entry
        node = graph.get(nid)
        if not node:
            return 0
        ref = node["inputs"].get("video")
        if isinstance(ref, list) and isinstance(ref[0], str):
            return 1 if "_" not in ref[0] else 0  # direct outer CreateVideo beats subgraph stitched copy
        return 0

    save_entries.sort(key=lambda e: (preferred(e), int(e[0]) if str(e[0]).isdigit() else 0), reverse=True)
    return save_entries[0], files


def main():
    ap = argparse.ArgumentParser(description="Headless video generation on ComfyUI using docs/comfyui-workflows video presets")
    ap.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default %(default)s)")
    ap.add_argument("--preset", help="preset stem or filename (e.g. MiniMax-H3-T2V-480p-864x480-16x9)")
    ap.add_argument("--prompt", help="override the main text prompt (Wan Animate 2: character/background prompt)")
    ap.add_argument("--pose-prompt", help="Wan Animate 2 only: override the pose/motion prompt")
    ap.add_argument("--sam3-video-object", help="SCAIL-2 only: SAM3 open-vocabulary text for the tracked subject in the driving video")
    ap.add_argument("--sam3-image-object", help="SCAIL-2 only: SAM3 open-vocabulary text for the subject in the reference image")
    ap.add_argument("--image", action="append", default=[], help="input image path (uploaded) or existing ComfyUI input name (repeat for Ref2V up to 2)")
    ap.add_argument("--video", action="append", default=[], help="Wan Animate 2 only: driving video path (uploaded) or existing ComfyUI input name")
    ap.add_argument("--seed", type=int, default=None, help="noise seed override (default: template seed)")
    ap.add_argument("--prefix", help="override SaveVideo filename_prefix")
    ap.add_argument("--width", type=int, help="override output width (with --height; Wan multiple of 16, H3 multiple of 32)")
    ap.add_argument("--height", type=int, help="override output height (with --width)")
    ap.add_argument("-o", "--out", help="output video path")
    ap.add_argument("--timeout", type=int, default=3600, help="max seconds to wait for the job")
    ap.add_argument("--dry-run", action="store_true", help="convert and print API prompt summary without submitting")
    ap.add_argument("--print-graph", action="store_true", help="with --dry-run: print the full API prompt JSON")
    ap.add_argument("--list", action="store_true", help="list the 24 video presets and exit")
    args = ap.parse_args()

    if args.list:
        preset_names = list_presets()
        for name in preset_names:
            print(name)
        return 0
    if not args.preset:
        ap.error("--preset is required (or use --list)")

    path, stem = preset_path(args.preset)
    base = args.url.rstrip("/")
    with open(path, encoding="utf-8") as f:
        wf = json.load(f)
    try:
        with urllib.request.urlopen(base + "/object_info", timeout=60) as r:
            object_info = json.load(r)
    except Exception as e:
        print(f"ERROR: cannot read {base}/object_info: {e}", file=sys.stderr)
        return 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        graph = ui_to_api(wf, object_info)
    family = family_of(stem)
    uploader = (lambda p: os.path.basename(p) if os.path.isfile(p) else p) if args.dry_run else (lambda p: upload_file(base, p))
    patch_workflow(graph, family, stem, args, uploader)
    set_output_size(graph, family, args.width, args.height)
    if args.dry_run:
        save = [(nid, n["inputs"]) for nid, n in graph.items() if n["class_type"] == "SaveVideo"]
        print(f"DRY-RUN preset={stem} family={family} nodes={len(graph)} saves={len(save)}")
        for nid, inputs in save:
            print(f"  SaveVideo {nid}: prefix={inputs.get('filename_prefix')!r} video={inputs.get('video')}")
        if args.print_graph:
            print(json.dumps(graph, ensure_ascii=False, indent=2))
        return 0

    t0 = time.time()
    res = post_json(base + "/prompt", {"prompt": graph, "client_id": "comfyui-video-cli"})
    pid = res.get("prompt_id")
    if not pid or res.get("node_errors"):
        print("ERROR: submit failed:", json.dumps(res)[:2000], file=sys.stderr)
        return 1
    print(f"queued preset={stem} prompt_id={pid}", flush=True)
    deadline = time.time() + args.timeout
    entry = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{base}/history/{pid}", timeout=15) as r:
                hist = json.load(r) or {}
        except Exception:
            hist = {}
        if pid in hist:
            entry = hist[pid]
            break
        time.sleep(2)
    if entry is None:
        print(f"ERROR: timeout waiting for prompt_id {pid}", file=sys.stderr)
        return 1
    status = entry.get("status", {})
    if status.get("status_str") != "success":
        print("ERROR: job failed:", json.dumps(status)[:3000], file=sys.stderr)
        return 1
    chosen, all_files = pick_output(graph, entry.get("outputs") or {})
    if chosen is None:
        print("ERROR: no output video in history", file=sys.stderr)
        return 1
    node_id, item = chosen
    q = urllib.parse.urlencode({"filename": item["filename"], "subfolder": item.get("subfolder", ""),
                                "type": item.get("type", "output")})
    with urllib.request.urlopen(f"{base}/view?{q}", timeout=300) as r:
        data = r.read()
    out = args.out or f"{stem}_{args.seed if args.seed is not None else 'default'}{os.path.splitext(item['filename'])[1] or '.mp4'}"
    if os.path.dirname(os.path.abspath(out)):
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(data)
    extra = [f"{f['filename']}" for nid, f in all_files]
    print(f"OK prompt_id={pid} preset={stem} seed={args.seed} wall={time.time()-t0:.2f}s "
          f"file={item['filename']} saved={out} bytes={len(data)} outputs={extra}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
