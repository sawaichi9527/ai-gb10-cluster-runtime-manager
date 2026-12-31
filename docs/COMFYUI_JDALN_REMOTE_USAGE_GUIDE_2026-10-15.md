# Remote usage guide — `comfyui-jdaln` (ComfyUI on node1, mirrored on node0)

**Audience:** any external client — an AI agent (hermes-agent, opencode/dsh, presenton) or a
human — that generates images or videos by calling this ComfyUI over the network.
**If you are an AI agent: read §0 first**, then the recipe section for your job.

> **Repo-tracked copy.** This is the source of truth for the deployment's *remote* API contract.
> Evidence in it was produced in-session on 2026-10-15 against the live `comfyui-jdaln` runtime
> on Node1; the artefacts were downloaded to the operator machine and sha256-verified against the
> node.
> Companion document: `docs/COMFYUI_JDALN_DEPLOYMENT_2026-10-14.md` (deployment, asset profiles,
> retirements).
> **Maintenance rule: if the ComfyUI image or the asset profiles change, re-verify
> §2/§4/§5/§5b against `/object_info` before trusting the file names below.**

> **2026-12-30 deploy note (jdaln v1.3.0 / ComfyUI 0.46.2):** the service is now behind the
> pinned nginx gateway (`comfyui-gateway`, default `COMFY_HOST_BIND=127.0.0.1`). LAN access uses
> `COMFY_HOST_BIND=0.0.0.0` and a Host allowlist (`COMFY_GATEWAY_HOSTS` includes
> `192.168.23.216`); requests with another Host header get HTTP **421**. Base URL and API payloads
> are unchanged; only the existing z-image-turbo smoke was re-executed after the upgrade — new
> models/workflows in v1.3.0 remain to be reviewed separately. See deployment doc §16.

**Version of this document:** 2026-10-15/16 (**rev 7**). Rev 2 added §5b Qwen-Image 2.1 and the
"output dimensions must be multiples of 16" rule; rev 3 added §0 (agent TL;DR) and §9 (node0
failover); rev 4 added §10 (presentation-deck workflow); rev 5 expanded §10.3 (Z-Image Turbo+Base)
and added §11 (model portfolio); rev 6 added §5c (FLUX.2 Klein) and §5d (Qwen-Image Layered) plus
§5.1–§5.3 (the MiniMax H3 capability ladder: turbo LoRAs, Easy segmented long video, ref2v);
**rev 7 adds §12 (the slide prompt template and `scripts/comfy-slide.py`)**. Everything marked ✅
was executed against the live service, with file sizes/hashes and wall times recorded below.

---

## 0. TL;DR — for an AI client (read this first)

**Base URL: `http://192.168.23.216:8188` (node1).** Failover: `http://192.168.23.215:8188`
(node0) — see §9. No auth. HTTP only.

### The minimal loop (any job)

```bash
BASE=http://192.168.23.216:8188

# 1) queue  (payload.json = {"prompt": {...}, "client_id": "my-agent"})
PID=$(curl -s -X POST -H 'Content-Type: application/json' --data @payload.json \
        "$BASE/prompt" | python3 -c 'import sys,json;print(json.load(sys.stdin)["prompt_id"])')

# 2) poll — use a LONG timeout (image ≈ 20–60 s, MiniMax H3 ≈ 13 min)
while :; do
  H=$(curl -s "$BASE/history/$PID"); [ "$H" != "{}" ] && break; sleep 5
done

# 3) verify + fetch the artefact named in history.outputs[*].images[*].filename
curl -s -o out.png "$BASE/view?type=output&filename=<filename>"
```

`node_errors: {}` on the POST only means **the graph was accepted**. Real failures arrive later
inside `history[<id>].status.messages` as `execution_error`, and success is
`status.status_str == "success"`.

### Choose the model by the job

| The job | Use | Wall time | Recipe |
|---|---|---|---|
| Image that must contain **legible text** (slides, labels, dense layouts) | **Qwen-Image 2.1** t2i | 50 s @1920×1088 | §5b.3 |
| Sharpest possible text / hero cover image | Qwen-Image 2.1, mode B or C | 90–111 s | §5b.2 |
| Fast image drafts; composition locked by a canny/depth/pose sketch | **Z-Image Turbo** (+ union ControlNet) | ~16–20 s | §4 |
| Edit an existing image (rewrite text, recolour, swap object, ≤10 refs) | **Qwen-Image 2.1** edit | 20–50 s | §5b.4 |
| Subject cutout with **real alpha** on a transparent background | **Qwen-Image 2.1** remove-background | 20 s | §5b.4 |
| Video **with audio** (~5 s, 24 fps), from text or from a first frame | **MiniMax H3** (20 steps) | **≈13 min** | §5 |
| **Video longer than ~15 s** (multi-minute, segmented) | **MiniMax H3 Easy** `context_segments` | **181 s for 10 s** @480P with the 4-step LoRA | §5.2 |
| Same video, faster draft | MiniMax H3 + turbo LoRA (8 or 4 steps) | **362 s / 201 s** (vs 755 s @20 steps) | §5.1 |
| Frame interpolation / video upscale / subtitles / speech | FILM / SeedVR2 / Whisper / Qwen3-TTS | seconds | §2 inventory |
| Split an image into **editable RGBA layers** | **Qwen-Image Layered** | 13.6 min @1920×1088/3 layers | §5d |
| Cheap multi-reference edit (no text focus) | **FLUX.2 Klein 4B** | 10–20 s | §5c |
| Extra variation / negative-prompt control on Z-Image | **Z-Image Base** (40 steps, CFG 4.5) | 60–141 s | §10.3 |

**Video presets + headless CLI (2026-12-31):** 24 fixed video presets (Wan 2.2 T2V/I2V、MiniMax H3 T2V/I2V/I2V-Turbo/
Ref2V/Easy、Wan Animate 2；480p 級 × 1:1／16:9／9:16) 與 `scripts/comfyui-video.py`（`--list`、`--preset`、`--prompt`、
`--image`、`--video`、`--seed`、`--dry-run`，直接走 HTTP gateway 與 `/view` 下載）見 **§23**；任何能跑 Python 的
agent/opencode session 都可 headless 調用，不需 UI 或 SSH。LTX-2.5 另見 §21。

**SCAIL-2 character replacement (2026-12-31):** 影片中人物替換（保留原場景/動作/背景）用 `SCAIL-2-CharReplace-NVFP4`
（唯一部署版本；INT8 已移除省空間）與 `scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 --image ... --video ...`，詳見 **§24**。

**Building a slide deck?** Go straight to **§10** — it splits this into two independent
workflows (Qwen-Image 2.1 for graphic/text slides, Z-Image Turbo for pure imagery), plus the
1080p 16:9 crop contract, batching rules and a QA checklist. **§12 has the fill-in-the-blank
slide prompt template and `scripts/comfy-slide.py`, which renders one slide per command** (builds
the payload, crops to exactly 1920×1080, prints a JSON summary).

### Four rules that break naive clients

1. **Never `CheckpointLoaderSimple`** — `models/checkpoints/` does not exist here, and its combo
   list is legitimately empty (§2).
2. **Output width and height must be multiples of 16** — ask for 1920×1080 and you receive
   1920×1088, which letterboxes in a 16:9 deck. Render 1088 and crop 8 rows (§5b.1).
3. **Set generous client timeouts** — a MiniMax H3 clip needs ~13 min even when warm; a cold
   first run stages ~40 GB of weights.
4. **Fetch files with `/view`** — the model directories are not exposed over HTTP, and outputs
   are written on the *node*, not to your machine.

---

## 1. Service endpoint

| Item | Value |
|---|---|
| Base URL | `http://192.168.23.216:8188` (Node1, LAN) |
| Server | ComfyUI **0.38.0**, frontend 1.53.10, templates 0.11.76, Linux, GPU *NVIDIA GB10* |
| Auth | **none** on `:8188` (do not send an API key) |
| Health check | `GET http://192.168.23.216:8188/system_stats` → JSON with `system.comfyui_version` |
| Registered node types | 2811 (`ComfyUI-SAM3-DGX-Spark` is deliberately blacklisted; not a missing install) |
| GPU concurrency | **one GPU, serialized.** Image jobs ~15 s; MiniMax H3 video jobs **~13 min**. ComfyUI queues jobs; long client timeouts are mandatory |

---

## 2. GOLDEN RULE — never use `CheckpointLoaderSimple` here

`models/checkpoints/` **does not exist** in this deployment, so
`CheckpointLoaderSimple.ckpt_name` is an **empty list**. That is by design, not a broken install.

> If a tool reports *"CheckpointLoaderSimple is empty — install the main model into
> models/checkpoints/"*, the tool is using a **checkpoint-shaped template**, which is wrong for
> every model served here. Z-Image Turbo and MiniMax H3 are published as **separate
> UNET / text-encoder / VAE files**, not as all-in-one checkpoints.

**Do not** copy any `diffusion_models/*.safetensors` into `models/checkpoints/` — a
`CheckpointLoaderSimple` load would fail (those files contain no CLIP/VAE weights). Use the
graphs in §4 / §5 instead.

### How to discover what is actually available (always do this first)

```bash
curl -s http://192.168.23.216:8188/object_info/UNETLoader   # -> models/diffusion_models/*
curl -s http://192.168.23.216:8188/object_info/CLIPLoader   # -> models/text_encoders/*
curl -s http://192.168.23.216:8188/object_info/VAELoader    # -> models/vae/*
```

The filename strings inside those combo lists are the **only** valid values for the
corresponding inputs. Verified on 2026-10-15:

- `UNETLoader.unet_name`: `hyvideo/hunyuan_video_720_fp8_e4m3fn.safetensors`, `lotus-depth-d-v1-1.safetensors`, `minimax_h3_fl2va_int8_convrot.safetensors` (symlink to the pruned file), `minimax_h3_fl2va_pruned_int8_convrot.safetensors`, **`qwen_image_2.1_int8_convrot.safetensors`**, `seedvr2_3b_int8_convrot.safetensors`, `z_image_turbo_bf16.safetensors`
- `CLIPLoader.clip_name`: `clip_l.safetensors`, `llava_llama3_fp16.safetensors`, **`qwen3.5_9b_qwen_image_2.1_pe_i2i.int8_convrot.safetensors`**, **`qwen3.5_9b_qwen_image_2.1_pe_t2i.int8_convrot.safetensors`**, `qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`, **`qwen3vl_8b_int8_convrot.safetensors`** (symlink to the `w4a8` file), **`qwen3vl_8b_w4a8.safetensors`**, `qwen_3_4b.safetensors`, `umt5-xxl-enc-bf16.safetensors`
- `VAELoader.vae_name`: `Wan2_1_VAE_bf16.safetensors`, `ae.safetensors`, `hyvid/hunyuan_video_vae_bf16.safetensors`, `ltx-2.5-video-vae-bf16.safetensors`, `minimax_h3_audio_vae_fp32.safetensors`, `minimax_h3_video_vae_fp16.safetensors`, **`qwen_image_2.1_vae_bf16.safetensors`**, `seedvr2_ema_vae_fp16.safetensors`, `vae-ft-mse-840000-ema-pruned.safetensors`, `pixel_space`
- `CheckpointLoaderSimple.ckpt_name` (**for contrast**): `[]` — still empty; see §2.

### Second golden rule — output dimensions must be multiples of 16

**Width and height must both be multiples of 16.** Anything else is silently padded by the model
and the padding is **not** cropped back, so the delivered image is larger than requested:
ask for **1920×1080** and you get **1920×1088** (1080 = 67.5×16). Since 1920×1088 = 1.7647 and
16:9 = 1.7778, a presentation tool will letterbox it (~7 px black bars each side at 1920 wide).
For 1080p slide work: render **1920×1088** and crop 8 rows, or render the native 2K 16:9 bucket
**2752×1536** and downscale. Full evidence and timings in §5b.1.

---

## 3. API contract (ComfyUI native)

| Call | Purpose |
|---|---|
| `POST /prompt` | Queue a job. Body `{"prompt": {<node_id>: {"class_type": …, "inputs": {…}}}, "client_id": "<any>"}`. Returns `{"prompt_id", "number", "node_errors"}` |
| `GET /history/<prompt_id>` | `{}` while queued/running; when finished → `{<id>: {"status": {"status_str": "success"\|"error", "completed": bool, "messages": […]}, "outputs": {…}}}` |
| `GET /queue` | `queue_running` / `queue_pending` |
| `GET /view?filename=<f>&subfolder=<s>&type=output` | **Download a produced file** (works over the LAN; raw bytes) |
| `POST /upload/image` | multipart field `image=` → upload a first frame; returns `{"name": …, "subfolder": …, "type": "input"}` (then use `name` in `LoadImage.image`) |
| `POST /interrupt` | Cancel the running job |
| `GET /object_info[/<NodeType>]` | Node specs + combo file lists |

**Reading the result correctly**

- `"node_errors": {}` in the `POST /prompt` reply only means **the graph was accepted**. Real
  failures arrive later, inside `history[<id>].status.messages` as `execution_error`.
- Always poll `GET /history/<prompt_id>` until it is non-empty, then check
  `status.status_str == "success"`. Timings: z-image ≈ 15 s, MiniMax H3 ≈ **13 min**.
- Produced files appear under `status/outputs[<node_id>]` (`images` / `videos` keys carry
  `filename`, `subfolder`, `type`). Fetch with `/view`.

---

## 4. Image generation — Z-Image Turbo ✅

**Files used (three separate loaders — no checkpoint):**

| Role | Node | File |
|---|---|---|
| UNET / main model | `UNETLoader` | `diffusion_models/z_image_turbo_bf16.safetensors` |
| Text encoder | `CLIPLoader` with `type="lumina2"` | `text_encoders/qwen_3_4b.safetensors` |
| VAE | `VAELoader` | `vae/ae.safetensors` |

Pipeline: `UNETLoader → ModelSamplingAuraFlow(shift 3) → KSamplerSelect(res_multistep)` +
`EmptySD3LatentImage` → `SamplerCustomAdvanced`-style sampling is **not** required; the
template uses a plain `KSampler` with **4 steps, cfg 1, res_multistep / simple**, then
`VAEDecode → SaveImage`.

**Verified payload** (POST to `/prompt`; produced `z-image_check_00001_.png`, 709,638 bytes,
`sha256 70150063…b8e5`, ~16 s):

```json
{"prompt": {
 "1": {"class_type":"UNETLoader","inputs":{"unet_name":"z_image_turbo_bf16.safetensors","weight_dtype":"default"}},
 "2": {"class_type":"CLIPLoader","inputs":{"clip_name":"qwen_3_4b.safetensors","type":"lumina2"}},
 "3": {"class_type":"VAELoader","inputs":{"vae_name":"ae.safetensors"}},
 "4": {"class_type":"ModelSamplingAuraFlow","inputs":{"model":["1",0],"shift":3}},
 "5": {"class_type":"EmptySD3LatentImage","inputs":{"width":1024,"height":576,"batch_size":1}},
 "6": {"class_type":"CLIPTextEncode","inputs":{"clip":["2",0],"text":"a room with neon light, a teddybear"}},
 "7": {"class_type":"CLIPTextEncode","inputs":{"clip":["2",0],"text":""}},
 "8": {"class_type":"KSampler","inputs":{"model":["4",0],"positive":["6",0],"negative":["7",0],"latent_image":["5",0],"seed":42,"steps":4,"cfg":1,"sampler_name":"res_multistep","scheduler":"simple","denoise":1}},
 "9": {"class_type":"VAEDecode","inputs":{"samples":["8",0],"vae":["3",0]}},
 "10":{"class_type":"SaveImage","inputs":{"images":["9",0],"filename_prefix":"z-image"}}
}}
```

Notes: keep `steps=4` and `cfg=1` (turbo distill). Reference UI graph (on the server):
`custom_nodes/ComfyUI-Simple-Prompt-Batcher/examples/z-image_simple_prompt_batcher.json`.

---

## 5. Video generation — MiniMax H3 ✅ (image→video and text→video)

**Files used:**

| Role | Node | File |
|---|---|---|
| UNET / main model | `UNETLoader` | `diffusion_models/minimax_h3_fl2va_pruned_int8_convrot.safetensors` |
| Text encoder | `CLIPLoader` with `type="minimax"` | `text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` |
| Video VAE | `VAELoader` | `vae/minimax_h3_video_vae_fp16.safetensors` |
| Audio VAE | `VAELoader` | `vae/minimax_h3_audio_vae_fp32.safetensors` |
| *(optional)* LoRA | `LoraLoaderModelOnly` | `loras/minimax_h3_fl2v_turbo_8step_v1.0_comfyui_bf16.safetensors` (then `steps=8`); also `…_v1.2_…`, `…_4step_…` |

**Graph (native blueprint wiring — this is the verified shape):**

```
UNETLoader(1) ─┬─> BasicScheduler(model)                     [scheduler=simple, steps=20, denoise=1]
               └─> BasicGuider(model)
CLIPLoader(2) ──> MiniMaxH3ImageToVideo(clip)
VAELoader(vid,3) ─> MiniMaxH3ImageToVideo(vae)   ─┬─> BasicGuider(conditioning)   "positive"
                                                  └─> SamplerCustomAdvanced(latent_image)  slot 1 = LATENT
LoadImage(4)    ──> MiniMaxH3ImageToVideo(first_frame)      [omit for text→video]
KSamplerSelect(sampler=res_multistep) ──> SamplerCustomAdvanced(sampler)
RandomNoise(noise_seed)               ──> SamplerCustomAdvanced(noise)
BasicScheduler ──> SamplerCustomAdvanced(sigmas)
SamplerCustomAdvanced ─┬─> VAEDecode(vae=3)      ─┐
                       └─> VAEDecodeAudio(vae=4) ─┴─> CreateVideo(fps=24) ──> SaveVideo(format="mp4")
```

- **Do not** add `MiniMaxH3SigmaShift`, `MiniMaxH3AddGuide` or `EmptyMiniMaxH3LatentAV` — the
  native blueprint does not use them: `MiniMaxH3ImageToVideo` itself outputs `CONDITIONING`
  *and* `LATENT`, and anchoring is done through the optional `first_frame` input.
- `length` must land on the **17k+5 grid**; `124` ≈ 5.2 s at 24 fps (trained range ~124–362).
- **Text→video = the same graph with `first_frame` omitted** ✅ (verified).

**Verified payload, image→video** (input `figurine_knight.jpg`; it is already on the server — to
use your own image, upload it first with `POST /upload/image` (see §6) and put the returned
`name` into `LoadImage.image`):

```json
{"prompt": {
 "1": {"class_type":"UNETLoader","inputs":{"unet_name":"minimax_h3_fl2va_pruned_int8_convrot.safetensors","weight_dtype":"default"}},
 "2": {"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors","type":"minimax"}},
 "3": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3_video_vae_fp16.safetensors"}},
 "4": {"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3_audio_vae_fp32.safetensors"}},
 "5": {"class_type":"LoadImage","inputs":{"image":"figurine_knight.jpg"}},
 "6": {"class_type":"MiniMaxH3ImageToVideo","inputs":{"clip":["2",0],"vae":["3",0],"prompt":"The knight slowly raises his sword as sparks drift upward, cinematic camera push-in","width":1344,"height":768,"length":124,"first_frame":["5",0]}},
 "7": {"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
 "8": {"class_type":"BasicScheduler","inputs":{"model":["1",0],"scheduler":"simple","steps":20,"denoise":1}},
 "9": {"class_type":"RandomNoise","inputs":{"noise_seed":42}},
 "10":{"class_type":"BasicGuider","inputs":{"model":["1",0],"conditioning":["6",0]}},
 "11":{"class_type":"SamplerCustomAdvanced","inputs":{"noise":["9",0],"guider":["10",0],"sampler":["7",0],"sigmas":["8",0],"latent_image":["6",1]}},
 "12":{"class_type":"VAEDecode","inputs":{"samples":["11",0],"vae":["3",0]}},
 "13":{"class_type":"VAEDecodeAudio","inputs":{"samples":["11",0],"vae":["4",0]}},
 "14":{"class_type":"CreateVideo","inputs":{"images":["12",0],"audio":["13",0],"fps":24}},
 "15":{"class_type":"SaveVideo","inputs":{"video":["14",0],"filename_prefix":"MiniMax_H3_i2v","format":"mp4"}}
}}
```

**Text→video:** delete node `5` and the `"first_frame":["5",0]` entry from node `6`.
Everything else is identical. ✅ verified.

**Measured results (2026-10-15, live service):**

| Job | Result | Wall time | File |
|---|---|---|---|
| image→video | `status: success, completed: true` | **834 s** | `MiniMax_H3_i2v_guide_00001_.mp4`, 2,248,032 B, `sha256 5025954c…7a12` |
| text→video | `status: success, completed: true` | **755 s** | `MiniMax_H3_t2v_guide_00001_.mp4`, 4,627,422 B, `sha256 af32cc38…5d4a` |

Both files are real MP4s (magic `ftyp isom`); both carry a **24 fps, 124-frame (~5 s) video plus
a generated audio track**. Budget **~13 minutes per clip** even when the models are already warm —
do not use short HTTP/timeout settings.

**Known limitations**

- **Reference to Video is NOT available** (`MiniMaxH3ReferenceToVideo`): its weights
  (`minimax_h3_ref2va…`) were never downloaded. `Image to Video` / `Text to Video` (above) work.
- 12 of the 51 `MiniMax*` node types are **cloud API** nodes (`ComfyCloudMiniMaxH3*`,
  `MinimaxHailuo*`) that call paid remote services — ignore them for local generation.
- A simpler alternative pack exists (`MiniMaxH3EasyLoader → MiniMaxH3Easy →
  MiniMaxH3EasySampler → MiniMaxH3EasySegmentDecode`); it is **not** what was verified here.
  Prefer the graph in this section.

### 5.1 Extending this family — what each option buys, measured

Same prompt, 1344×768, 124 frames (~5.2 s at 24 fps), warm, seed 7:

| Configuration | Wall time | vs 20 steps |
|---|---|---|
| 20 steps, no LoRA (this section's baseline) | **755 s** | 1.0× |
| **+ `minimax_h3_fl2v_turbo_8step_v1.0` LoRA, `steps=8`** | **362 s** | **2.1× faster** |
| **+ `minimax_h3_fl2v_turbo_4step_v1.2_768p` LoRA, `steps=4`** | **201 s** | **3.8× faster** |

The turbo LoRAs are **already on disk (0 GB to add)** — apply `LoraLoaderModelOnly` on the UNET and
lower `steps` (8 or 4); everything else in the graph is unchanged. Fitting the two points gives
≈**40 s per sampling step plus ~40 s of fixed overhead** (model load, VAE decode, video encode),
so the ladder is predictable. They are distillation adapters: expect some loss of motion/detail —
use them for drafts and iteration, then re-render the keeper at 20 steps.

Beyond speed, two further H3 capabilities exist but are **not installed**:

| Capability | What it adds | Cost | Ready when |
|---|---|---|---|
| **`minimax-h3-easy` segmentation** (nodes installed; **3D latent upscaler installed ✅**) | **multi-minute video** by rendering in segments (`MiniMaxH3EasySegment*`), cross-segment context (`ContextSegments`, `SelectedVideoContext`), a **second refinement pass** (`SegmentRefine`), 3D latent upscaling, and `MiniMaxH3Easy`'s `mode` (image / reference / **digital_human**), resolution/aspect/**seconds**/fps/keyframe presets | **0 GB** (install complete) | **working ✅ — §5.2** |
| **`minimax-h3-ref2v`** ✅ installed 2026-10-15 | a *different* UNET (`minimax_h3_ref2va_pruned_int8_convrot`, 20.97 GB) driven by **multiple references** — `ref_images` / `ref_videos` / `ref_video_audios` / `ref_audios` + `ref_image_size` — i.e. **character/identity consistency across shots, motion or style from a reference clip, audio-driven video** | **20.97 GB** (installed) | **working ✅ — §5.3; measured 768 s** for 124 frames at 20 steps |
| **H3 VDN 8-step** | linear-attention branch + DMD adapters for very fast long sequences | +5.5 GB **and a missing node pack** (`ApplyVDNH3` is not registered) | **not recommended** |

So the three options are complementary, not alternatives: **turbo LoRA = speed**, **Easy =
length/refine/inputs**, **ref2v = reference conditioning**. Today's `t2v`/`i2v` send exactly one
first frame (plus an optional last frame) and cap at the model's trained 124–362 frames.

### 5.2 Long video — `MiniMaxH3Easy` segmented rendering ✅ (installed, verified)

**Measured: a 10-second video (2 segments × 5 s) at 1344×768 took 181 s** — far cheaper per second
than a single 20-step 5 s clip (755 s), because the official Easy recipe pairs the **4-step LoRA
with a `beta` scheduler, a 480P preset and INT8 attention**.

Verified graph (all node types are already installed):

```
MiniMaxH3EasyLoader(fl2va_model, ref2va_model="none", text_encoder, video_vae, audio_vae)
   └─> MiniMaxH3EasyContextSegments ──MODEL──> ModelAttentionBackend(attention="comfy kitchen attention")
                    │                                   └─> LoraLoaderModelOnly(…turbo_4step_v1.0_768p…, 1)
                    │                                            └─> BasicScheduler("beta", steps=4, denoise=1)
                    └─MINIMAX_H3_CONTEXT──> MiniMaxH3EasySegmentRender(h3_context, model, sampler, sigmas, seed, segment_seeds="default")
                                                                 └─> MiniMaxH3EasySegmentDecode ─> SaveVideo
```

`MiniMaxH3EasyContextSegments` is where long video is configured:

| Input | Value used | Notes |
|---|---|---|
| `mode` | `context_segments` | the only option on this node |
| `audio_mode` | `generated` or `digital_human` | |
| `prompt` | one text per segment, separated by a line containing `---` | reference media with `<Picture 1>` / `index` naming (`reference_mention_mode`) |
| `seconds` | **total** length (e.g. 10) | up to 900 |
| `segment_seconds` | **per-segment list** e.g. `"5,5"` | must match the number of segments |
| `context_length` | 22 (5–141, step 17) | how much context carries between segments |
| `continuity_mode` | `latent_guide` / `guide` / `soft_av` / `hard_av` | cross-segment consistency |
| `resolution` / `aspect_ratio` / `width` / `height` | `480P`, `16:9`, 1344×768 | presets plus explicit size (multiple of 32) |
| `context_prompt_optimizer_mode` | `whole_sequence` or `per_segment` | |

⚠️ **API-mode traps learned here**
- **`ModelAttentionBackend.attention` must be passed explicitly** (`"attention": "comfy kitchen
  attention"` — the alternative is `"pytorch attention"`). It is a UI *widget*, so a payload that
  wires only `model` fails validation with
  `validate_inputs() missing 1 required positional argument: 'attention'`.
- `MiniMaxH3EasySegmentRefine` (the two-pass quality mode) additionally takes
  `latent_upscale_model` — that is the **3D latent upscaler**, now installed.
- The pack's manifest URL for the 3D upscaler is **wrong** (it 404s and returns a 15-byte error
  page). The real file lives in `LBH-123-AI/Minimax_h3_latent_Upscaler` at
  `minimax_h3_latent_upscaler_3d_conv_v1/minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors`
  (690,592,672 B); it is installed under the manifest's expected name
  `latent_upscale_models/minimax_h3_latent_upscaler_3d_fp16.safetensors`, so the boot-time
  bootstrap skips it.

### 5.3 Reference-driven video — `MiniMaxH3ReferenceToVideo` ✅ (installed, verified)

Same graph as §5 but node 6 becomes `MiniMaxH3ReferenceToVideo` and the UNET is
`minimax_h3_ref2va_pruned_int8_convrot.safetensors`. **Measured: 768 s** for 1344×768 / 124
frames at **20 steps** (same tier as the plain t2v baseline of 755 s).

```json
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":"minimax_h3_ref2va_pruned_int8_convrot.safetensors","weight_dtype":"default"}},
 "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors","type":"minimax"}},
 "3":{"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3_video_vae_fp16.safetensors"}},
 "4":{"class_type":"VAELoader","inputs":{"vae_name":"minimax_h3_audio_vae_fp32.safetensors"}},
 "5":{"class_type":"LoadImage","inputs":{"image":"<REFERENCE IMAGE>"}},
 "6":{"class_type":"MiniMaxH3ReferenceToVideo","inputs":{
        "clip":["2",0],"prompt":"<WHAT SHOULD HAPPEN>","width":1344,"height":768,"length":124,
        "ref_image_size":"max","vae":["3",0],"audio_vae":["4",0],
        "ref_images":{"ref_image_0":["5",0]}}},
 "7":{"class_type":"KSamplerSelect","inputs":{"sampler_name":"res_multistep"}},
 "8":{"class_type":"BasicScheduler","inputs":{"model":["1",0],"scheduler":"simple","steps":20,"denoise":1}},
 "9":{"class_type":"RandomNoise","inputs":{"noise_seed":4242}},
 "10":{"class_type":"BasicGuider","inputs":{"model":["1",0],"conditioning":["6",0]}},
 "11":{"class_type":"SamplerCustomAdvanced","inputs":{"noise":["9",0],"guider":["10",0],"sampler":["7",0],"sigmas":["8",0],"latent_image":["6",1]}},
 "12":{"class_type":"VAEDecode","inputs":{"samples":["11",0],"vae":["3",0]}},
 "13":{"class_type":"VAEDecodeAudio","inputs":{"samples":["11",0],"vae":["4",0]}},
 "14":{"class_type":"CreateVideo","inputs":{"images":["12",0],"audio":["13",0],"fps":24}},
 "15":{"class_type":"SaveVideo","inputs":{"video":["14",0],"filename_prefix":"h3_ref2v","format":"mp4"}}
```

Reference inputs are **autogrow** inputs, and (like §5b.4) they take a **nested object** in the
API format with **prefix-generated names**: `ref_images` → `ref_image_0…8`, `ref_videos` →
`ref_video_0…2`, `ref_video_audios` → `ref_video_audio_0…2`, `ref_audios` → `ref_audio_0…2`.
A single flat key (`"ref_image_0": […]`) fails validation.

⚠️ **`ref_image_size` accepts only `"match"` or `"max"`** — *not* the 1k/1.5k/2k list the Easy
nodes use. `"max"` uses the reference pipeline's 2048 px short edge and gives the best identity
fidelity; `"match"` scales each reference down (aspect preserved) to the generation's pixel area.
An unsupported value fails with `value_not_in_list`.

Inputs and outputs are otherwise identical to §5 (same VAEs, same `MiniMaxH3ImageToVideo`-style
`length` grid of 17k+5 frames, same `CreateVideo`/`SaveVideo` tail). Note the same turbo LoRAs from
§5.1 apply here as well if you want the reference-driven path to run faster.

---

## 5b. Qwen-Image 2.1 — slide graphics with real text, editing and cutouts ✅

**Recommended whenever the image must carry legible text** (headlines, labels, charts-style
graphics). One set of weights serves generation *and* editing. Three profiles are enabled
(~33 GB total, mostly shared):

| Job | Profile | Official template id | Measured |
|---|---|---|---|
| Text to image up to 2K, dense text, native alpha | `qwen-image-2.1-t2i` | `image_qwen_image_2_1_t2i` | 50 s @1920×1088 |
| Instruction edit, up to 10 reference images | `qwen-image-2.1-edit` | `image_qwen_image_2_1_image_edit` | 20–50 s |
| Instruction background removal → **real alpha** | `qwen-image-2.1-remove-background` | `image_qwen_image_2_1_background_removal` | 20 s |

Loaders: `UNETLoader qwen_image_2.1_int8_convrot.safetensors` →
`QwenImage21Cache` (device `auto`, dtype `default`) → `KSampler`; `CLIPLoader`
`qwen3vl_8b_int8_convrot.safetensors` with `type="qwen_image"` → `TextEncodeQwenImage21`;
`VAELoader qwen_image_2.1_vae_bf16.safetensors`; `KSampler` **25 steps, cfg 1, euler / simple**.
The BFL-style prompt-rewriter (`qwen3.5_9b_..._pe_t2i` via `TextGenerate`) is **optional** — the
verified payloads below skip it.

### 5b.1 Resolution — multiples of 16, and the 1080p crop

Measured on node1 (25 steps, cfg 1, euler/simple, same seed and prompt):

| requested | delivered | wall time |
|---|---|---|
| 1280×720 (both /16) | 1280×720 | 20 s |
| 1920×1080 (1080 not /16) | **1920×1088** | 60 s (cold load) |
| 1920×1088 | 1920×1088 | **50 s** |
| 2752×1536 (native 2K 16:9 bucket) | 2752×1536 | **111 s** |
| 1920×1088 + cfg 2.5 + quality negative prompt | 1920×1088 | 90 s |

- Native buckets published for this model: **2048×2048 (1:1), 2400×1792 (4:3), 2528×1696 (3:2),
  2752×1536 (16:9)** — note that even the "native 16:9" is 1.7917, not exactly 16:9.
- `resolution` on `TextEncodeQwenImage21` is **only** the resize target for reference images
  (multiples of 32; `0` = keep each reference's own size). It does not size a text-to-image job.
- **For exactly 1920×1080 (no letterboxing in a slide deck):** render **1920×1088**, then crop
  8 rows (4 top / 4 bottom) in post. Verified: the resulting 1920×1080 fills a 16:9 display.

### 5b.2 Three quality modes for slide art

| Mode | Recipe | Wall | Use for |
|---|---|---|---|
| **A (default)** | render 1920×1088 → crop 8 rows → 1920×1080 | **50 s** | every slide |
| **B (hero)** | render 2752×1536 (native) → downscale to 1935×1080 → crop to 1920×1080 | **111 s** | cover/hero image; supersampled text |
| **C (sharpest text)** | A or B **+ `cfg` 2.5 + a quality-oriented `negative_prompt`** | 90 s | small print, dense labels |

Mode C follows the published guidance ("CFG below 1 is not usable; a small CFG with a
quality-focused negative prompt is what people reach for when text in the image needs to be
sharper"). Example negative prompt: `blurry, low quality, distorted text, misspelled letters,
garbled typography, watermark, jpeg artifacts, cluttered layout`.

### 5b.3 Verified text-to-image payload (mode A: 1920×1088)

```json
{"prompt":{
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":"qwen_image_2.1_int8_convrot.safetensors","weight_dtype":"default"}},
 "2":{"class_type":"QwenImage21Cache","inputs":{"model":["1",0],"device":"auto","dtype":"default"}},
 "3":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen3vl_8b_int8_convrot.safetensors","type":"qwen_image"}},
 "4":{"class_type":"TextEncodeQwenImage21","inputs":{"clip":["3",0],"prompt":"<YOUR PROMPT>","negative_prompt":"","resolution":1024}},
 "5":{"class_type":"VAELoader","inputs":{"vae_name":"qwen_image_2.1_vae_bf16.safetensors"}},
 "6":{"class_type":"EmptyLatentImage","inputs":{"width":1920,"height":1088,"batch_size":1}},
 "7":{"class_type":"KSampler","inputs":{"model":["2",0],"positive":["4",0],"negative":["4",1],"latent_image":["6",0],"seed":20261015,"steps":25,"cfg":1,"sampler_name":"euler","scheduler":"simple","denoise":1}},
 "8":{"class_type":"VAEDecode","inputs":{"samples":["7",0],"vae":["5",0]}},
 "9":{"class_type":"SaveImage","inputs":{"images":["8",0],"filename_prefix":"slide"}}
}}
```

### 5b.4 Editing / background removal — two traps

Reference images go into the node's **autogrow** input. In the **API format that is a nested
object**, never flat keys:

```json
"4":{"class_type":"TextEncodeQwenImage21","inputs":{
  "clip":["3",0],
  "prompt":"<EDIT INSTRUCTION>",
  "negative_prompt":"",
  "resolution":1440,
  "vae":["5",0],
  "images":{"image_1":["6",0],"image_2":["7",0]}
}}
```

1. **Names are `image_1` … `image_16` inside `images`.** Passing `"image_1": [...]` as a
   top-level input fails with
   `TextEncodeQwenImage21.execute() got an unexpected keyword argument 'image_1'`.
2. **`vae` is required for edits** (the reference latents are spliced into the sequence).
3. ⚠️ **The node's `latent` output is always SQUARE** (`resolution × resolution`) despite its
   tooltip saying "on the first reference image's size". For a 16:9 edit you must ignore that
   output and feed your own `EmptyLatentImage`; keep `resolution` at a value whose reference
   resize matches your canvas (16:9 reference + `resolution=1440` resizes it to exactly
   1920×1088).

Verified: costume replacement (2 refs, 1024×1024, 20 s), 16:9 slide re-edit
(`EmptyLatentImage 1920×1088` + `resolution=1440`, **1920×1088, 50 s**), background removal on
the bundled sample `angry_broccoli.png` (**RGBA `alpha_minmax = (0, 255)` — genuinely
transparent**, 20 s). Ordinary text-to-image output is also RGBA but effectively opaque
(measured `(244,255)`), so do not treat an alpha channel as proof of a cutout.



## 5c. Image editing — FLUX.2 Klein 4B (distilled) ✅

Installed 2026-10-15. A cheap, fast, **multi-reference** editor: 3 files, and its text encoder is
shared with Z-Image.

| Role | Node | File |
|---|---|---|
| UNET | `UNETLoader` | `flux-2-klein-4b-nvfp4.safetensors` (2.46 GB; an alias `flux-2-klein-4b-fp8.safetensors` points at it) |
| Text encoder | `CLIPLoader` **`type="flux2"`** | `qwen_3_4b.safetensors` |
| VAE | `VAELoader` | `flux2-vae.safetensors` (0.34 GB) |

**Recipe (distilled variant): 4 steps, CFGGuider `cfg=1`, `euler`, `Flux2Scheduler(steps=4, w, h)`** —
reference images are injected as conditioning with **`VAEEncode → ReferenceLatent`**, and the
negative branch is `CLIPTextEncode → ConditioningZeroOut → ReferenceLatent`. Verified payload:

```json
{"prompt":{
 "1":{"class_type":"UNETLoader","inputs":{"unet_name":"flux-2-klein-4b-nvfp4.safetensors","weight_dtype":"default"}},
 "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen_3_4b.safetensors","type":"flux2"}},
 "3":{"class_type":"VAELoader","inputs":{"vae_name":"flux2-vae.safetensors"}},
 "4":{"class_type":"CLIPTextEncode","inputs":{"clip":["2",0],"text":"<EDIT INSTRUCTION>"}},
 "5":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["4",0]}},
 "6":{"class_type":"LoadImage","inputs":{"image":"<REFERENCE>"}},
 "7":{"class_type":"ImageScaleToTotalPixels","inputs":{"image":["6",0],"upscale_method":"nearest-exact","megapixels":1.0,"resolution_steps":1}},
 "8":{"class_type":"VAEEncode","inputs":{"pixels":["7",0],"vae":["3",0]}},
 "9":{"class_type":"ReferenceLatent","inputs":{"conditioning":["4",0],"latent":["8",0]}},
 "10":{"class_type":"ReferenceLatent","inputs":{"conditioning":["5",0],"latent":["8",0]}},
 "11":{"class_type":"CFGGuider","inputs":{"model":["1",0],"positive":["9",0],"negative":["10",0],"cfg":1}},
 "12":{"class_type":"GetImageSize","inputs":{"image":["7",0]}},
 "13":{"class_type":"Flux2Scheduler","inputs":{"steps":4,"width":["12",0],"height":["12",1]}},
 "14":{"class_type":"EmptyFlux2LatentImage","inputs":{"width":["12",0],"height":["12",1],"batch_size":1}},
 "15":{"class_type":"KSamplerSelect","inputs":{"sampler_name":"euler"}},
 "16":{"class_type":"RandomNoise","inputs":{"noise_seed":1234}},
 "17":{"class_type":"SamplerCustomAdvanced","inputs":{"noise":["16",0],"guider":["11",0],"sampler":["15",0],"sigmas":["13",0],"latent_image":["14",0]}},
 "18":{"class_type":"VAEDecode","inputs":{"samples":["17",0],"vae":["3",0]}},
 "19":{"class_type":"SaveImage","inputs":{"images":["18",0],"filename_prefix":"klein_edit"}}
}}
```

Measured: **20 s (cold, 1 MP) / 10 s (warm)**. Output resolution follows the **scaled reference**
(`ImageScaleToTotalPixels` → `GetImageSize` → `EmptyFlux2LatentImage`), so 2.09 MP gave
1952×1104. For an exact 1920×1088 target either feed a reference already at 1920×1088 and skip the
scaler, or crop afterwards.

The pack's own note: Klein ranks low on public edit leaderboards — use it for cheap/fast
multi-reference edits, and **Qwen-Image 2.1 edit** when text fidelity matters.

## 5d. Image → layers — Qwen-Image Layered ✅

Splits one image into N RGBA layers (background / subject / text …) — useful for taking a
rendered slide apart into editable pieces.

| Role | Node | File |
|---|---|---|
| UNET | `UNETLoader` | `qwen_image_layered_fp8mixed.safetensors` (20.53 GB — see the substitution note) |
| Text encoder | `CLIPLoader` **`type="qwen_image"`** | `qwen_2.5_vl_7b_fp8_scaled.safetensors` (9.38 GB) |
| VAE | `VAELoader` | `qwen_image_layered_vae.safetensors` (0.25 GB) |

**Recipe:** `ModelSamplingAuraFlow shift = 1` (not 3); `KSampler` **20 steps, cfg 2.5, euler /
simple**; the latent comes from **`EmptyQwenImageLayeredLatentImage(width, height, layers, batch)`**
itself, not the usual empty-latent node; the input image is injected with
`VAEEncode → ReferenceLatent` into both branches; the sampler output passes through
**`LatentCut(dim="t", index=1, amount=16384)` → `LatentCutToBatch(dim="t", slice_size=1)`** →
`VAEDecode` → `SaveImage`, producing **one PNG per layer**.

Measured: **1920×1088 with 3 layers = 814 s (13.6 min)**; the three outputs were 1920×1088 RGBA,
and layers 2–3 carried **`alpha (0,255)` — genuinely transparent**. Cost scales with
pixels × layers, and the blueprint's own default is much smaller (640×640, 2 layers) — size
accordingly.

⚠️ **Substitution (size):** the pack's profile names the **bf16** checkpoint (40.86 GB). Upstream
(`Comfy-Org/Qwen-Image-Layered_ComfyUI`) also publishes **`qwen_image_layered_fp8mixed` (20.53 GB)**
and there is **no nvfp4** for this model (community GGUF Q2–Q8 exists and `ComfyUI-GGUF` is
installed, so `UnetLoaderGGUF` is a fallback). We installed fp8mixed and left a **symlink**
`qwen_image_layered_bf16.safetensors → qwen_image_layered_fp8mixed.safetensors`, which satisfies the
boot-time bootstrap (its existence check follows symlinks) so the 40 GB bf16 is never fetched.



## 6. Outputs, inputs and file transfer

| Direction | Location |
|---|---|
| **Outputs** (what you fetch) | Node1 `~/Downloads/output/` — mounted as the container's `/workspace/ComfyUI/output`. Fetch with `GET /view?...&type=output` |
| **Inputs** (first frames etc.) | Node1 `…/ComfyData/input/` → container `/workspace/ComfyUI/input`. Upload via `POST /upload/image` |
| Already-present inputs | `angry_broccoli.png` (background-removal sample), `portrait_model_denim.png` + `clothing_light_blue_denim_shirt.png` (Qwen-Image 2.1 edit samples), `figurine_knight.jpg` (MiniMax H3 i2v sample), `Mona-Lisa-oil-wood-panel-Leonardo-da.webp`, `image_lotus_depth_v1_1_input_image.png`, `infinitetalk_speaker1_mask.png`, `infinitetalk_speaker2_mask.png` |

`filename_prefix` in `SaveImage` / `SaveVideo` controls the file name (ComfyUI appends
`_00001_`). Outputs are **not** mirrored elsewhere; always download from `/view`.

---

## 7. Worked end-to-end example (bash)

```bash
BASE=http://192.168.23.216:8188

# 1) queue
PID=$(curl -s -X POST -H 'Content-Type: application/json' \
        --data @z-image.json "$BASE/prompt" | python3 -c 'import sys,json;print(json.load(sys.stdin)["prompt_id"])')

# 2) poll until history is non-empty (use generous timeouts: H3 needs ~13 min)
while :; do
  H=$(curl -s "$BASE/history/$PID")
  [ "$H" != "{}" ] && break
  sleep 10
done
echo "$H" | python3 -c 'import sys,json;d=json.load(sys.stdin);[print(v["status"]) for v in d.values()]'

# 3) fetch the artefact
curl -s -o out.png "$BASE/view?type=output&filename=z-image_00001_.png"
```

---

## 8. Troubleshooting quick table

| Symptom | Cause | Action |
|---|---|---|
| `CheckpointLoaderSimple.ckpt_name == []` | correct behaviour here | use `UNETLoader` + `CLIPLoader` + `VAELoader` (§4/§5) |
| Agent asks to "install the model into models/checkpoints/" | wrong template shape | reject; the model is already installed in `diffusion_models/` |
| `node_errors: {}` but nothing ever finishes | job queued behind another (single GPU) | check `GET /queue`; raise the timeout to >15 min for H3 |
| Job "hangs" far longer than expected | MiniMax H3 first run after boot stages ~40 GB of weights | budget ~13 min; poll instead of restarting |
| `status_str: "error"` | read `status.messages[].execution_error` | usually a wrong combo value (file name) |
| Need a node type that seems missing | 2811 types registered; SAM3 pack blacklisted on purpose | check `GET /object_info/<NodeType>` before assuming |
| `find .` style inspection of models | — | use `/object_info` instead; the filesystem is not exposed over HTTP |

---

## 9. Node0 — the same service on the other machine (failover)

Node1 is the **primary**. Node0 keeps a **byte-identical passive mirror** of the whole lane
(weights, `.env`, the same container image), refreshed **manually** by rsync over the CX7 network.
It is **not** started automatically and there is **no automatic switch**.

| | node1 (primary) | node0 (failover) |
|---|---|---|
| API / UI | `http://192.168.23.216:8188` | `http://192.168.23.215:8188` |
| Host | `spark-8095` | `spark-25d5` |
| Lane state | running | mirror present, **service stopped** |
| Contains | everything below | the same weights and `.env` (173 GB, verified byte-identical 2026-10-15) |

### Bringing it up (on node0)

```bash
gb10 stop                                   # TP2 (27B/35B cluster) owns the same GB10 GPU
gb10-single use comfyui-jdaln node0         # node0 runs the same compose locally
```

- The node is an **argument**, not a config field (`runtimes.d/comfyui-jdaln.conf` has no `NODE`),
  and it must be **typed explicitly** — hence "no automatic switch".
- **TP2 must be down first**: the 27B/35B cluster and ComfyUI contend for the same GPU.
- Same endpoint and same API contract as §1–§5b: once it is up, every payload in this document
  works unchanged against `http://192.168.23.215:8188`.

### Before trusting the mirror (do this, it has silently fallen behind twice)

Compare on **both** machines: file/dir/symlink counts, the `.env` md5, and one >2 GB weight's
sha256. Reference values as of 2026-10-15: `114,396 / 16,317 / 7` entries,
`.env` md5 `53328eebbb8a9c8b445cbe5a2c51a4ab`, stack 173 GB,
`qwen_image_2.1_int8_convrot.safetensors` sha256 `cb74113cb03faecd79611b01fd7fd642f0aa60d6f0b95086abee214d75eaa57d`.
The mirror is updated with a single rsync over CX7 (see `AGENTS.md`, "failover mirror") — never
through the Windows host or the 192.168.23.x LAN.

### For an agent that does not know which node it is on

Probe both URLs with `GET /system_stats`; whichever answers `200` with
`system.comfyui_version = 0.38.0` is the node to use. Ask the operator before failing over —
it is a manual, GPU-exclusive operation.

---

## 10. Presentation-deck workflow (16:9, 1080p)

Everything in this section is about producing **slide art**. It is split into **two independent
workflows** — one per model — because that is what the two families are good at.
**Workflow A (Qwen-Image 2.1 t2i + edit) is a complete pipeline on its own**; Workflow B
(Z-Image Turbo) is a separate, equally complete pipeline for pure imagery. The hybrid in §10.4 is
**optional** and explicitly not a community standard.

### 10.1 Which model for which slide

| The slide needs | Model | Reasoning (see sources below) | Measured here |
|---|---|---|---|
| Headlines, labels, numbers, dense or long text **inside the image** | **Qwen-Image 2.1** | the open-source text-rendering champion (EN+CN); built for posters/labels/UI/graphics | 20–111 s |
| Photoreal or concept imagery, no in-image text (text goes in the deck tool) | **Z-Image Turbo** | photorealism, portraits, product shots, 4-step speed; "realism better, diversity narrower" | 10–20 s |
| 1–5 words of in-image text on a photo-like image | Z-Image Turbo (acceptable) or Qwen 2.1 (safer) | reviewer consensus: Z-Image "will do the basics but do not expect longer text to work" | — |
| Cutout with real alpha | **Qwen-Image 2.1** remove-background | Z-Image outputs **RGB (no alpha)** | 20 s |

**What the community says** (checked 2026-10-15):

- "Qwen-Image is the answer when text accuracy is critical: posters, banners, UI mockups, product
  labels, and social graphics with overlaid copy… Z-Image Turbo is the faster alternative when
  throughput matters more than maximum text precision." (model round-up)
- "Nothing local renders text better" than Qwen-Image for readable text / posters / logos.
- Z-Image Turbo is described as a 6B **speed-first** distilled model: ~2–3 s on data-centre GPUs,
  8-step distillation, strong photorealism, bilingual short text, occasionally weak anatomy; one
  careful reviewer: *"Text rendering is not as strong as Qwen Image or Flux.2. It will do the
  basics but do not expect longer text to work."*
- **Beware of comparison pages**: at least one marketing comparison asserts "Z-Image Turbo lacks
  text rendering support entirely", which is **false** — we rendered legible in-image headlines
  with it locally (§10.3). Treat vendor/marketing comparisons as low-trust; prefer your own A/B.
- Mixed pipelines (draft on one model, finish on the other) are only mentioned anecdotally; the
  mainstream advice is **"use the right model for the job"**.

**Local A/B you can look at**: `E_草稿_zimage_1920x1080.png` (Z-Image Turbo, same prompt) vs
`F_定稿_qwen21_1920x1080.png` (Qwen-Image 2.1, refined). Compare the headline/subheading
legibility before deciding per slide type.

### 10.2 Workflow A — graphic / text slides: **Qwen-Image 2.1 is a complete workflow by itself**

`qwen-image-2.1-t2i` **generates**, `qwen-image-2.1-edit` **corrects and re-composes**, and
`qwen-image-2.1-remove-background` **cuts out** — all three run on the **same weights** (one
checkpoint, one text encoder, one VAE). Nothing else has to be installed, and no second model has
to be loaded: a whole deck can be produced, fixed and post-processed inside this one family.
(That is also why 2.1 was chosen: text accuracy where you need it, plus editing, without a
cross-model detour.)

| Stage | What to do | Cost | Typical |
|---|---|---|---|
| **A1 draft** | same payload as §5b.3 with `EmptyLatentImage 1280×720`, 2–4 seeds → pick the composition. *(All Qwen-Image 2.1 — the cheap knob is resolution, not another model.)* | 20 s per image | 3 drafts = 1 min |
| **A2 final** | §5b.2 modes: **A** 1920×1088 = 50 s · **B** hero 2752×1536 = 111 s · **C** cfg 2.5 + quality negative prompt = 90–100 s | 50–111 s | one final per slide |
| **A3 fix** | text wrong, or an element misplaced? **Do not re-roll — edit it**: `images{"image_1": <final>}`, e.g. "the headline must read exactly: …" / "move the accent line to the bottom", keeping `resolution` matched to the canvas (§5b.4) | 20–100 s | only when needed |
| **A4 post** | crop 1920×1088 → **1920×1080** (§10.5); place body copy in the deck tool | instant | always |

Everything in A1–A3 is the same two profiles, so there is no model-switch cost anywhere in this
workflow.

*Optional accelerator (not required)*: the sibling checkpoint
`qwen-image-2512-t2i-lightning-4step` (4 assets, **+31.8 GB**) is a 4-step Qwen-class model for
draft-grade output, and `qwen-image-t2i-lightning-8step` is its 8-step sibling. They are separate
downloads and a *different* checkpoint — 1280×720 on 2.1 at 20 s is normally cheap enough.

### 10.3 Workflow B — pure imagery / photoreal slides: the **Z-Image family pairing**

Z-Image ships as **two checkpoints of the same 6B architecture that share one text encoder
(`qwen_3_4b`, `lumina2`) and one VAE (`ae.safetensors`)** — only the UNET file differs:

| | **Z-Image Turbo** (installed ✅) | **Z-Image Base** (installed ✅ 2026-10-15) |
|---|---|---|
| UNET file | `z_image_turbo_bf16.safetensors` (12.31 GB) | `z_image_bf16.safetensors` (12.31 GB, sha256 `996a67d3…`) |
| Steps / CFG | **4–8 steps, CFG 1** (official `guidance_scale 0.0`) | **30–50 steps, CFG 3–5** (4–5 optimal) |
| Negative prompts | effectively **ignored** at CFG 1 (ComfyUI only re-introduces negative subtraction above CFG 1, with Turbo side effects) | **highly responsive** |
| Character | speed + photorealism | richer detail, higher artistic ceiling, more variation |
| Measured here | **1280×720 = 10 s** | **1280×720 (40 steps, cfg 4.5) = 60 s**; **1920×1088 = 141 s** |

So Workflow B is itself a **complete two-stage pairing inside one family** — same idea as
Qwen-Image 2.1's t2i+edit, and the official/community framing is explicitly
*"Z-Image Base: A Partner for Z-Image Turbo"*:

| Stage | What to do | Cost |
|---|---|---|
| **B1 draft** | **Turbo**, 4–8 steps, CFG 1, 1280×720–1920×1088 → pick the look | **10 s** (1280×720) |
| **B2 final** | **Base**, 40 steps, CFG 4.5, same prompt/seed, same resolution → detail + negative-prompt control | **60 s** (1280×720), **141 s** (1920×1088) |
| **B3 post** | same 1080p crop contract as §10.5 — **Z-Image outputs RGB, so no alpha** | instant |

⚠️ **Seed-variation caveat, measured**: the common claim that Turbo barely changes between seeds
**did not reproduce strongly here** — same prompt, seed 111 vs 222, mean-absolute pixel difference
(0–255) was **55.75 for Turbo vs 67.53 for Base**. Base does vary more (and responds to negative
prompts), but Turbo is *not* static; both changed substantially. Vary the prompt when exploring,
and prefer Base for genuine variation plus negative-prompt control.

**Install note**: there is **no `z-image-base` profile** in the pack manifest, although the
blueprint `Text to Image (Z-Image-Base)` ships and expects `z_image_bf16.safetensors`. Base was
therefore added as a **manual file** (2026-10-15) sharing Turbo's encoder and VAE; because no
profile covers it, it is also **not** part of the pack's asset bookkeeping — it lives in the lane
directory and travels to node0 with the mirror rsync.

Also usable in this family: `z-image-turbo-union-control` (canny/depth/pose ControlNet Union) to
lock a layout — blueprints `Canny/Depth/Pose to Image (Z-Image-Turbo)`, `ControlNet
(Z-Image-Turbo)`, `Image Upscale(Z-image-Turbo)`.

### 10.4 Optional hybrid — Z-Image draft refined by Qwen-Image 2.1 (verified, not standard)

Verified end-to-end: Z-Image Turbo draft at 1920×1088 (**20 s**) → Qwen-Image 2.1 **edit** with
`images{"image_1": <draft>}`, `resolution 1440`, `EmptyLatentImage 1920×1088`, cfg 2.5
(**100 s**) → the layout is preserved while the typography is redrawn cleanly.

Use it **only** when you must keep an exact composition that Z-Image produced. Otherwise
Workflow A is cheaper and simpler, and the community does not treat cross-model refinement as a
normal practice — it costs an extra model load and does not make Qwen's typography better than
Qwen's own output.

### 10.5 The 1080p 16:9 contract (the details people get wrong)

1. **Render 1920×1088** — both dimensions are multiples of 16, so nothing is padded (§5b.1).
2. **Crop exactly 8 rows** (4 top / 4 bottom) → **1920×1080**. Do not resize; a resize blurs type.
3. Never request 1920×1080 directly: the model pads to 1088 and a 16:9 deck letterboxes 1.7647.

```bash
# ImageMagick
magick in_1920x1088.png -crop 1920x1080+0+4 +repage out_1920x1080.png

# Python (Pillow)
python3 -c "from PIL import Image; im=Image.open('in_1920x1088.png'); im.crop((0,4,1920,1084)).save('out_1920x1080.png')"

# Windows PowerShell (.NET)
Add-Type -AssemblyName System.Drawing
$s=[System.Drawing.Image]::FromFile('in_1920x1088.png'); $b=New-Object System.Drawing.Bitmap 1920,1080
$g=[System.Drawing.Graphics]::FromImage($b)
$g.DrawImage($s,(New-Object System.Drawing.Rectangle 0,0,1920,1080),(New-Object System.Drawing.Rectangle 0,4,1920,1080),[System.Drawing.GraphicsUnit]::Pixel)
$b.Save('out_1920x1080.png',[System.Drawing.Imaging.ImageFormat]::Png)
```

- **Hero mode B** instead renders 2752×1536 → scale to **1935×1080** → crop 8 px per side → 1920×1080.
- **Safe area**: keep in-image text at least ~5 % from every edge (≈96 px at 1920 wide) so the
  deck tool never clips it; reserve the area your body copy will occupy as *calm empty space* in
  the prompt (say it explicitly: "the right two thirds is calm empty space").
- If the image will sit behind text, ask for high contrast and a flat area behind the text zone.

### 10.6 Batch and scheduling rules

- **One GPU, serialized.** Jobs queue; check `GET /queue`. Do not fire parallel requests hoping
  for speed — they run one after another.
- **Group jobs by model.** Switching between Z-Image (~20 GB of weights) and Qwen-Image 2.1
  (~23 GB incl. text encoder) evicts and reloads weights. Batched drafts then batched finals are
  materially faster than alternating.
- Budgets measured here: 10-slide deck ≈ 10 drafts @10 s + 10 finals @50 s ≈ **10 min** of GPU
  time (plus fixes), using Workflow A at 1280×720 drafts / 1920×1088 finals.

Reusable helper (queue → poll → crop → save), drop-in for an agent:

```python
import json, time, urllib.request
BASE = "http://192.168.23.216:8188"

def run(payload, out_path, timeout=1200, crop1080=True):
    req = urllib.request.Request(BASE + "/prompt", data=json.dumps({"prompt": payload}).encode(),
                                 headers={"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req))["prompt_id"]
    deadline = time.time() + timeout
    while time.time() < deadline:
        h = json.load(urllib.request.urlopen(f"{BASE}/history/{pid}"))
        if h:
            status = h[pid]["status"]
            assert status["status_str"] == "success", status.get("messages")
            name = h[pid]["outputs"][list(h[pid]["outputs"])[0]]["images"][0]["filename"]
            blob = urllib.request.urlopen(f"{BASE}/view?type=output&filename={name}").read()
            open(out_path, "wb").write(blob)
            if crop1080:
                from PIL import Image
                im = Image.open(out_path)                      # 1920x1088 -> 1920x1080
                if im.size == (1920, 1088):
                    im.crop((0, 4, 1920, 1084)).save(out_path)
            return out_path
        time.sleep(5)
    raise TimeoutError(pid)
```

### 10.7 Consistency and reproducibility across a deck

- Record, per slide: the **full prompt**, the **seed**, the payload's model mode (A/B/C) and the
  crop step. Any of those missing makes the slide unreproducible.
- Append a **fixed style block** to every prompt in one deck (palette, style, "flat vector, high
  contrast, calm empty space on the right"), and keep the **negative prompt** identical. That is
  what makes a deck look like one deck.
- Keep the same **seed family** (e.g. one base seed + slide index) so re-rolls stay close.
- Prefer fixing a near-miss with **edit** (§10.2 A3) over re-rolling the whole slide.

### 10.8 Post-flight QA checklist

| Check | How |
|---|---|
| Exact text | read the words; any error → fix with an edit, never accept a near-miss |
| Size is exactly 1920×1080 | file properties / `PIL.Image.size` |
| Nothing important in the outer 5 % | visual — the deck tool may crop/scale |
| Text area still usable | is the promised empty space actually empty? |
| Consistency | same palette/style/typography as the rest of the deck |
| Alpha only where wanted | a cutout should show `alpha_minmax (0,255)`; t2i output is effectively opaque |
| Provenance | prompt + seed + mode recorded |

---

## 11. Model portfolio — what exists, what to add, and how to mix

This service is expected to grow beyond z-image and Qwen-Image (FLUX.2, Krea 2, Ideogram …), often
for purposes other than slides. This section is the **selection framework** and the **repeatable
procedure** for adding a family; §10 stays the slide-specific workflow.

### 11.1 The rule that keeps this manageable

**Every family should be a complete workflow inside itself**: `<family> t2i` +
`<family> edit` + `<family> draft/turbo/Lightning variant`, all sharing one core. Then "which
model?" becomes a family choice, and inside the family you only change resolution, steps and mode
— exactly like Qwen-Image 2.1 (t2i + edit, one checkpoint) and the Z-Image pairing
(Turbo draft + Base final, one encoder, one VAE).

**Mixing across families is allowed, but only with a stated reason** — e.g. lock a composition
(§10.4), super-resolve, cut out, or transfer a style. It is *not* the default and is not a
published practice; treat every cross-family hop as a cost (model reload + extra wall time) that
must earn its place.

### 11.2 Installed today

| Family | Profiles / files | Strength | Measured |
|---|---|---|---|
| **Qwen-Image 2.1** | `qwen-image-2.1-t2i`, `-edit`, `-remove-background` | text-in-image champion; generate + edit + cutouts on one checkpoint | 20–111 s |
| **Z-Image Turbo** | `z-image-turbo-core`, `z-image-turbo-union-control` | speed + photorealism; ControlNet Union for layout | 10 s (1280×720) |
| **Z-Image Base** | manual file, no profile (`z_image_bf16.safetensors`) | Z-Image quality pass: 40 steps, CFG 4.5, working negative prompts | 60 s / 141 s (1080p-class) |
| **FLUX.2 Klein 4B** | `flux2-klein-4b-edit` | cheap fast multi-reference edit; reuses Z-Image's text encoder | 10–20 s |
| **Qwen-Image Layered** | `qwen-image-layered-core` (installed as fp8mixed 20.53 GB + bf16 symlink) | image → N RGBA layers, real transparency | 814 s @1920×1088, 3 layers |
| Tools (same lane) | `seedvr2-video-upscale`, `frame-interpolation-film`, `whisper-subtitles`, `qwen3-tts-voice-design`, `lotus-depth-support`, `lucida-background-removal`, `ltx-2.5-latent-upscale` | video upscale / interpolation / subtitles / speech / depth / matting | seconds–minutes |
| **MiniMax H3** | i2v/t2v weights, 3 turbo LoRAs, **ref2v UNET**, **Easy segmentation nodes** | video with audio: ~5 s clips (t2v/i2v), **reference-driven** (identity/motion/audio), **multi-minute segmented**, drafts via the turbo LoRAs | 201–768 s per clip |

### 11.3 Candidates — what each would buy, and what it costs

"Sizes" are the real per-file numbers the pack's planner fetched from Hugging Face; "incremental"
accounts for assets already on disk.

| Family / profile | Purpose it would cover | Size | Status |
|---|---|---|---|
| ~~**Z-Image Base**~~ | Z-Image quality/diversity pass; negative-prompt control | 12.31 GB | **INSTALLED ✅ 2026-10-15** (manual file) — §10.3 |
| ~~**FLUX.2 Klein 4B**~~ | cheap photoreal + multi-reference **editing** | 2.8 GB incremental | **INSTALLED ✅ 2026-10-15** — §5c |
| ~~**Qwen-Image Layered**~~ | image → editable RGBA layers | 30.2 GB as fp8mixed (bf16 would be 50.5 GB) | **INSTALLED ✅ 2026-10-15** — §5d |
| **FLUX.2 Dev** (`Text to Image (Flux.2 Dev)`, `Image Edit (Flux.2 Dev)`) | strongest prompt adherence / photorealism tier | large (not measured) | **blueprint-only**: no pack profile → manual add |
| **Krea 2 Turbo / RAW** (`krea-2-turbo-nvfp4`, `krea-2-raw`, style LoRAs) | aesthetics/hero imagery, style-reference workflows | 13.16 / 18.63 GB (shared encoder+VAE) | profile-backed |
| **Ideogram v4** (`ideogram-4`, `ideogram-4-nvfp4`) | typography/graphic-design look (logos, poster type) | 21.91 GB | profile-backed |
| **Qwen-Image 2512 Lightning** (`qwen-image-2512-t2i-lightning-4step`, `-8step`) | 4/8-step Qwen-class *drafts* (same family as 2.1) | 31.76 GB | profile-backed |
| **Mage-Flow Edit Turbo** (`mage-flow-edit-turbo`) | instruction editing (pack's own "use for quality edits" pick) | 17.46 GB | profile-backed |
| **Qwen-Image tooling** (`qwen-image-inpaint-lightning-4step`, `qwen-image-edit-2511-core`) | inpainting; the 2511 edit line | 5–6 assets each | profile-backed |
| **Others in the manifest** | Wan 2.2 (video), LTX-2.5 (video, **gated → needs a one-time licence click**), 3D (pixal3d/Hunyuan3D), audio (ACE-Step, YuE2, VibeVoice, MiniMax Music 3, HeartMuLa) | 10–60 GB each | 82 profiles not yet installed |

Full list on the node: `asset-profiles.json` (91 profiles) and the pack's own
`docs/workflows.md` (per-profile disk + expected run time), plus the bundled ComfyUI templates.

### 11.4 How to add a family (procedure that has worked three times)

> **⚠️ Execute every lane change ON NODE1.** A launcher script that uses `$HOME` operates on
> whichever machine it runs on — when the command is issued through the node0 wrapper, `$HOME`
> is **node0's mirror**, so a `.env` edit or a download silently lands on the wrong machine.
> Both mistakes happened here on 2026-10-15: one `.env` edit and one 12 GB download went to
> node0. Nothing errors; the change simply has no effect on the running service. Always wrap the
> work in `ssh eye@10.0.101.102 'bash -s' <<'REMOTE' … REMOTE` and verify on node1.

1. **Dry-run the planner on the host** (read-only, asks Hugging Face for real sizes, exits
   non-zero on any 401/403):
   `python3 scripts/smoke/plan_downloads.py <profiles…>` — run it in the pack directory.
2. **Add the profile to `.env`** (`COMFY_ASSET_PROFILES=`, comma-separated, one line) **on node1**;
   back the file up first. *(Blueprint-only items skip this step: the file is placed by hand.)*
3. **Pre-fetch the assets while the service stays up** (recommended for anything large):

   ```bash
   # on node1: read dest→url from asset-profiles.json, curl each missing file to its
   # ComfyData path. Use resume + the failure-proof flags:
   curl -L --fail --retry 8 --retry-delay 5 --retry-all-errors \
        --speed-time 60 --speed-limit 1024 -C - -o "$dest.part" "$url" && mv -f "$dest.part" "$dest"
   ```
   The bootstrap's own downloader is fine but runs **inside the restart**, so `:8188` is down for
   the whole transfer; pre-fetching keeps ComfyUI serving and makes the next restart ~30 s.
   ⚠️ **`--retry-all-errors` matters**: a transient `curl: (92) HTTP/2 stream error` is *not*
   covered by `--retry` alone, and it leaves a silently stalled `.part` behind (this happened
   during the ref2v install: the transfer stopped at 3.15 GB of 20.97 GB with no error visible
   except in the log). `--speed-time/--speed-limit` additionally aborts a hung connection so the
   retry loop can resume it.
3b. *(alternative)* **Restart and let the bootstrap download**: `gb10-single restart node1
   comfyui-jdaln` — the entrypoint downloads new assets **before** starting ComfyUI. Budget
   **≈8–10 MB/s** (2.8 GB ≈ 5 min, 33 GB ≈ 1 h, 50 GB ≈ 1.5 h) and expect `:8188` to be down the
   whole time. `docker ps` health is a **false positive** during the download — use a real
   `:8188/system_stats` probe.
4. **Verify**: `stat` the expected file sizes in `ComfyData/models`, then confirm
   `GET /object_info/<Loader>` lists the new file names.
5. **Smoke-render one image** and measure the wall time (that is what goes into §11.3/§10).
6. **Mirror to node0** over CX7 (`rsync`, ~620 MB/s) and verify both ends — node1 is the source of
   truth; node0 is a passive mirror (§9). Do this **after** the new assets are on node1, or the
   mirror's `--delete` will remove node0's copies.

### 11.5 Selection cheat-sheet (extends §0/§10.1)

| You need… | Reach for |
|---|---|
| Text/numbers legible in the image | **Qwen-Image 2.1** (any variant) |
| A design/typography *look* (travel-poster, logo-ish) | Ideogram v4 (to add) |
| Aesthetic hero image, style consistency | Krea 2 Turbo/RAW (to add), style-reference templates |
| Photoreal product/person, prompt adherence | FLUX.2 Dev (to add) / **Z-Image Base ✅** / Z-Image Turbo (tier below) |
| Fast, cheap, good-enough imagery | **Z-Image Turbo** (10 s) — or a Lightning/Turbo variant of the chosen family |
| Edit an existing image | **Qwen-Image 2.1 edit** (best text fidelity) / **FLUX.2 Klein edit ✅** (cheap, fast, multi-ref) / Mage-Flow (quality, to add) |
| Cutout with alpha | **Qwen-Image 2.1 remove-background** (Z-Image cannot — RGB only) |
| Editable layers for a deck | **Qwen-Image Layered ✅** (§5d) |
| Video with audio | **MiniMax H3** |

When a new family lands, extend §0's decision table and this cheat-sheet in the same commit —
that is what keeps this document usable as the portfolio grows.

---

## 12. Slide prompt template + the `comfy-slide.py` helper

§10 says *what* to do; this section is the **fill-in-the-blank form** and the **one command per
slide** so a deck comes out consistent without re-deriving anything.

### 12.1 The prompt template

Every slide prompt is three blocks. Keep the first and third **identical across the whole deck** —
that is what makes a deck look like a deck.

```text
[LAYOUT BLOCK — paste unchanged for every slide in the deck]
A clean modern business presentation slide background, 16:9 widescreen, flat vector infographic
style. Minimalist corporate design in deep navy blue and white with one thin warm-gold accent
line. Generous calm empty space on the right two thirds reserved for body copy. Subtle abstract
geometric shapes in the lower right corner. No photographic elements, high contrast,
presentation-grade, crisp edges.

[CONTENT BLOCK — per slide: the visual metaphor, 1–2 sentences, no text mentioned]

[TEXT BLOCK — per slide, only if the text must be rendered IN the image]
Bold sans-serif headline text reading "EXACT HEADLINE", directly below it a smaller subheading
reading "EXACT SUBHEADING". The typography must be perfectly legible and spelled exactly as
written. Do not add any other words.
```

Rules that come from the measured behaviour (§5b, §10.5):

- **Quote the text exactly** and say "must read exactly". Text is the model's weakest area;
  quoting plus a QA read is how you catch errors — then fix them with `--model edit`, never by
  re-rolling.
- **At most ~3 text elements per image.** Dense paragraphs and long lists inside an image are
  not reliable at any size; put those in the deck tool.
- **Text belongs in the deck tool for anything editable** (titles, bullets, numbers). Use the
  image for the *visual*, and machine-generated text in-image only for a cover/hero word or two,
  or when the text *is* the graphic (a poster-style panel).
- **Reserve the copy area explicitly** ("calm empty space on the right two thirds") and keep
  in-image text ≥5 % from the edges (≈96 px at 1920 wide) — the deck tool may crop or scale.
- **Prefer `qwen21` when text is in the image; `z-image` when it is not** (§10.1).

### 12.2 Deck consistency

| Keep constant | How |
|---|---|
| the layout + style wording | put it in `deck-style.txt` and pass `--style deck-style.txt` on every render |
| the negative prompt | `--mode c` uses the built-in quality negative; otherwise pass `--negative` explicitly |
| the mode | mode A (`1920x1088` → cropped `1920x1080`) for every slide; mode B only for the cover |
| the seed family | one base seed + the slide index (e.g. `20261015`, `20261016`, …) so a re-roll stays close |
| the record | save the exact prompt, seed, mode and the resulting file per slide — see §10.7 |

### 12.3 Worked example (verified end to end)

```bash
# deck-style.txt holds the LAYOUT BLOCK once
./scripts/comfy-slide.py --model qwen21 --mode a --style deck-style.txt --seed 20261007 \
    --out slides/07.png \
    --prompt 'A single ascending bar chart rendered as abstract extruded gold shapes. \
              Bold sans-serif headline text reading "Q3 Revenue Growth", directly below it a \
              smaller subheading reading "Regional performance and outlook". Typography must be \
              perfectly legible and spelled exactly as written.'
```

Measured with the helper on 2026-10-15/16 (node1, warm):

| Command | Wall | Result on disk |
|---|---|---|
| `--model qwen21 --mode a` | **56 s** | 1920×1088 → auto-cropped **1920×1080** |
| `--model qwen21 --mode b` (hero) | **116 s** | 2752×1536 → scaled 1935×1080 → **1920×1080** |
| `--model qwen21 --mode c` | ~90 s | 1920×1080 (cfg 2.5 + quality negative) |
| `--model z-image --mode a` | **20 s** | 1280×720 (draft) |
| `--model edit --reference X --prompt '…'` | **51 s** | 1920×1080 |
| `--model layers --reference X --layers 2 --size 640x640` | 261 s | **one PNG per layer** (`out-1.png`, `out-2.png`); the size follows the *reference* |

### 12.4 Using the helper

`scripts/comfy-slide.py` — stdlib only (PIL is used for the crop if importable, otherwise
ImageMagick, otherwise the crop is reported as skipped). It builds the verified payload, queues,
polls `/history`, downloads via `/view`, crops/scales to the exact slide size, and prints a JSON
summary so an agent can parse it.

```bash
scripts/comfy-slide.py --check                 # service version + queue depth
scripts/comfy-slide.py --models                # available UNet/CLIP/VAE/input filenames
scripts/comfy-slide.py --dry-run …             # show the payload without sending
COMFY_URL=http://192.168.23.215:8188 scripts/comfy-slide.py …   # target the node0 failover
```

- Exit status is non-zero on a rejected prompt, an `execution_error`, or a timeout; the JSON
  output carries `status`, `wall_s`, `prompt_id` and per-file `{file, bytes, post, source}`.
- `COMFY_URL` (default node1), `COMFY_TIMEOUT`, `COMFY_WAIT` (raise it for H3-length jobs).
- **What it does not do**: no batching/queueing of a whole deck in one call (call it per slide or
  script the loop), no text-accuracy checking (read the QA list in §10.8), and no video — for
  MiniMax H3 use the payloads in §5/§5.1/§5.2/§5.3.

### 12.5 Deck QA before delivery

Run the §10.8 checklist on every exported image — in particular: read every word, confirm
1920×1080, confirm nothing important sits in the outer 5 %, and confirm the promised empty space
is actually empty. Then place the deck's own text in the deck tool on top of the artwork.

---

## 13. Z-Image Turbo NVFP4 — 三比例 headless 生圖（2026-12-30 新增）

依照部署共識，Z-Image Turbo 以 **NVFP4 diffusion + `qwen_3_4b_fp8_mixed` encoder** 提供三個
16 對齊、2× upscale 友善的 preset：

| Preset | T2I 輸出 | 接 upscale 後（淨 2×） | 備註 |
|---|---:|---:|---|
| 1:1 | **1024×1024** | 2048×2048 | 方形基準 |
| 16:9 | **1024×576** | **2048×1152** | 橫式/簡報 |
| 9:16 | **576×1024** | **1152×2048** | 手機直式 |

- 模型：`diffusion_models/z_image_turbo_nvfp4.safetensors`（4.51 GB）、
  `text_encoders/qwen_3_4b_fp8_mixed.safetensors`（5.63 GB）、`vae/ae.safetensors`（335 MB）；
  steps 8、cfg 1、`res_multistep` / `simple`、negative 用 `ConditioningZeroOut`（同官方模板；
  `steps=4` 可做較快草稿）。已部署於 Node1 `comfyui-jdaln` v1.3.0（ComfyUI 0.46.2）。
- Node1 ComfyUI 使用者工作流（UI 內 Workflows 可見）：
  - `Z-Image-Turbo-NVFP4-1024x1024-1x1.json`
  - `Z-Image-Turbo-NVFP4-1024x576-16x9.json`
  - `Z-Image-Turbo-NVFP4-576x1024-9x16.json`
  - 2K 放大 redraw：`Z-Image-Turbo-NVFP4-2K-Upscale-4xUltraSharp.json`（見部署文件 §18）
- **Headless CLI**（repo 內，stdlib only；任何能連 Node1 的主機或 dsh/opencode/hermes-agent shell）：
  ```bash
  python scripts/comfyui-zimage.py --size 1:1  --prompt "a red fox in snow" --seed 42 -o fox_1x1.png
  python scripts/comfyui-zimage.py --size 16:9 --prompt "a red fox in snow" --seed 42 -o fox_16x9.png
  python scripts/comfyui-zimage.py --size 9:16 --prompt "a red fox in snow" --seed 42 -o fox_9x16.png
  ```
  - `--size` 支援 `1:1`、`16:9`、`9:16`；`--steps 8`（預設）或 `4`；`--url` 或環境變數
    `COMFYUI_URL` 預設 `http://192.168.23.216:8188`（經 `comfyui-gateway`；Host 需在
    `COMFY_GATEWAY_HOSTS` allowlist，其他 Host 會 421）。
  - 腳本會 POST `/prompt` → 輪詢 `/history/<id>` → 抓 `/view?...` 存成 PNG，並印出
    `prompt_id`、尺寸、耗時與檔案大小。
- 直接打 API 的等價 payload（除了尺寸/seed/prompt 外與 `scripts/comfyui-zimage.py` 相同）：
  ```json
  {"prompt":{
   "1":{"class_type":"UNETLoader","inputs":{"unet_name":"z_image_turbo_nvfp4.safetensors","weight_dtype":"default"}},
   "2":{"class_type":"CLIPLoader","inputs":{"clip_name":"qwen_3_4b_fp8_mixed.safetensors","type":"lumina2"}},
   "3":{"class_type":"VAELoader","inputs":{"vae_name":"ae.safetensors"}},
   "4":{"class_type":"ModelSamplingAuraFlow","inputs":{"model":["1",0],"shift":3}},
   "5":{"class_type":"EmptySD3LatentImage","inputs":{"width":1024,"height":576,"batch_size":1}},
   "6":{"class_type":"CLIPTextEncode","inputs":{"clip":["2",0],"text":"a red fox in snow"}},
   "7":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["6",0]}},
   "8":{"class_type":"KSampler","inputs":{"model":["4",0],"positive":["6",0],"negative":["7",0],"latent_image":["5",0],"seed":42,"steps":8,"cfg":1,"sampler_name":"res_multistep","scheduler":"simple","denoise":1}},
   "9":{"class_type":"VAEDecode","inputs":{"samples":["8",0],"vae":["3",0]}},
   "10":{"class_type":"SaveImage","inputs":{"images":["9",0],"filename_prefix":"z-image-nvfp4"}}
  }}
  ```
  尺寸替換：1:1 `1024×1024`、16:9 `1024×576`、9:16 `576×1024`。
- 實測（2026-12-30，Node1 GB10）：script 從 Windows 呼叫三比例皆 success，wall 約
  5.39 s（1:1）／2.68 s（16:9）／3.15 s（9:16），輸出 PNG 尺寸正確（1024×1024／1024×576／576×1024）。

---

## 14. Qwen-Image 2.1 Turbo — 三比例 headless 生圖（2026-12-30 新增）

- 模型（jdaln v1.3.0 配方，**INT8 ConvRot**，非 NVFP4/FP8）：
  `diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors`（7.26 GB）＋
  `text_encoders/qwen3vl_8b_int8_convrot.safetensors`（symlink → `qwen3vl_8b_w4a8.safetensors`，
  Qwen3-VL 8B **W4A8** 6.31 GB）＋ `vae/qwen_image_2.1_vae_bf16.safetensors`（675 MB）；
  prompt enhancer（`qwen3.5_9b_qwen_image_2.1_pe_t2i.int8_convrot`）預設關閉。流程同官方
  `image_qwen_image_2_1_turbo_t2i`（ManualSigmas 8-step、euler、CFG 1、QwenImage21Cache）。
- 三比例 preset（與 Z-Image 相同，16 對齊）：
  - 1:1 = **1024×1024**（→ 2× upscale 2048×2048）
  - 16:9 = **1024×576**（→ 2048×1152）
  - 9:16 = **576×1024**（→ 1152×2048）
  - Node1 工作流（UI Workflows 可見）：`Qwen-Image-2.1-Turbo-1024x1024-1x1.json`、
    `Qwen-Image-2.1-Turbo-1024x576-16x9.json`、`Qwen-Image-2.1-Turbo-576x1024-9x16.json`；
    repo 備份在 `docs/comfyui-workflows/`。
- **Headless CLI**：`scripts/comfyui-qwen21.py`（stdlib only，介面同 `comfyui-zimage.py`）：
  ```bash
  python scripts/comfyui-qwen21.py --size 1:1  --prompt "a red fox in snow" --seed 42 -o qwen_1x1.png
  python scripts/comfyui-qwen21.py --size 16:9 --prompt "a red fox in snow" --seed 42 -o qwen_16x9.png
  python scripts/comfyui-qwen21.py --size 9:16 --prompt "a red fox in snow" --seed 42 -o qwen_9x16.png
  ```
  - `--url`/`COMFYUI_URL` 預設 `http://192.168.23.216:8188`（gateway Host allowlist 同 §13）。
  - 實測（jdaln INT8+W4A8，從 Windows）：1:1 12.61 s（首次含載入、1,705,925 B）／16:9 3.70 s
    （900,087 B）／9:16 3.66 s（1,050,570 B）。
  - A/B 參考：同 1024×1024 Turbo 8-sigma 下 jdaln INT8+W4A8 約 8.1 s；社群 NVFP4 BdB_SR＋NVFP4
    encoder 約 7.4 s（快約 9% 但 weights 15.02 GB，比 jdaln 13.57 GB 大 1.45 GB；詳部署文件 §19）。
- **Native 2K（比例驅動，ResolutionSelector 公式 multiple 64）**：`--resolution 2k`（4.0 MP）：
  - 1:1 → **2048×2048**（實測 40.18 s、6,439,403 B）
  - 16:9 → **2752×1536**（實測 38.54 s、6,112,842 B；Qwen 官方表值）
  - 9:16 → **1536×2752**（實測 38.12 s、6,944,069 B；Qwen 官方表值）
  - 對應 UI 工作流：`Qwen-Image-2.1-Turbo-2K-1x1.json`、`-2K-16x9.json`、`-2K-9x16.json`。
  - 尺寸不是硬編：沿用官方模板 `ResolutionSelector(aspect_ratio, megapixels=4.0, multiple=64)`；
    multiple 64 仍為 32 倍數，且精確重現官方表 2048×2048／2752×1536／1536×2752（multiple 32 會因
    取整得 2720×1536）。1MP base 的 `--size 16:9|9:16` 用 0.5625 MP 維持 1024×576／576×1024。
  - CLI 範例：`python scripts/comfyui-qwen21.py --size 16:9 --resolution 2k --prompt "poster" --seed 42 -o poster_2k.png`。
- **Edit／去背（2026-12-30 新增，Turbo）**：`scripts/comfyui-qwen21.py` 支援：
  ```bash
  # 去背（RGBA 透明 PNG；保留輸入尺寸，rounded 32）
  python scripts/comfyui-qwen21.py --mode bgremove --image angry_broccoli.png --seed 42 -o cutout.png
  # 一般指令編輯（Turbo edit、8-sigma）
  python scripts/comfyui-qwen21.py --mode edit --image in.png --prompt "把背景改成夜景" --seed 42 -o edited.png
  ```
  - `--image` 接受本機檔案（自動 POST `/upload/image`）或已存在的 ComfyUI input 名稱；
    `--reference-resolution 0` 為預設（保持原尺寸 rounded 32；可設 1024 等）。
  - UI 工作流：`Qwen-Image-2.1-Turbo-RemoveBackground.json`（Turbo 去背）＋官方
    `Image Edit (Qwen Image 2.1 Turbo)` 模板；實測 Turbo 去背與原生 Base 模板 alpha mask IoU 0.9953、
    約 8.6 s vs 25.5 s（詳部署文件 §21）。


## 15. FLUX 3 Image Klein（distilled int8，2026-12-30 部署）

- 模型：`flux3-image-klein-int8-convrot.safetensors`、`qwen3vl_4b_int8_convrot.safetensors`、`qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors`、`flux2-vae.safetensors`；jdaln profiles `flux-3-klein-{t2i,edit,multi-reference}`（只 distilled）。
- 三種模式：T2I、單圖 Edit、Multi-Reference（最多 10 張參考圖，prompt 用 `<ref_image_0>` 等引用）。
- Presets（`python scripts/comfyui-flux3.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - native 2K：2048×2048／2048×1152／1152×2048
  - native 4K：4096×4096／4096×2304／2304×4096
- CLI 範例：
  ```bash
  python scripts/comfyui-flux3.py --size 16:9 --resolution 1m --prompt "a red fox in snow" --seed 42 -o fox.png
  python scripts/comfyui-flux3.py --mode edit --image in.png --prompt "replace the earring with a silver hoop" -o edit.png
  python scripts/comfyui-flux3.py --mode multi-reference --image a.png --image b.png --image c.png --prompt "the woman from <ref_image_0> wearing the gown from <ref_image_1> in the room from <ref_image_2>" -o multi.png
  ```
- 預設開 Qwen3.5 9B prompt upsampler（`--no-upsample` 關閉）；輸出尺寸由 `--size/--resolution` 決定，edit/multi-reference 輸出跟隨第一張參考圖（resize 1.0 MP）。
- 實測：1M 16:9 17.23 s、2K 16:9 32.31 s、4K 16:9 133.38 s、edit 24.99 s、multi-ref 53.98 s（seed 42，Node1 gateway）。
- UI 工作流：`FLUX3-Klein-Distilled-{1M,2K,4K}-*-*.json` 9 個＋`FLUX3-Klein-Distilled-Edit.json`＋`FLUX3-Klein-Distilled-MultiReference.json`（repo `docs/comfyui-workflows/`、Node1 `user/default/workflows/`）。

## 16. Ideogram 4.0 NVFP4（2026-12-30 部署）

- 模型：`ideogram4_nvfp4_mixed.safetensors`＋`ideogram4_unconditional_nvfp4_mixed.safetensors`（各 5.49 GB）；VAE `flux2-vae.safetensors`；text encoder 共用 `qwen3vl_8b_w4a8.safetensors`（以 symlink `qwen3vl_8b_fp8_scaled.safetensors` 相容 jdaln 預設名稱，type `ideogram4`）。
- Presets（`python scripts/comfyui-ideogram4.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - FHD（16 對齊，裁 8px 成精確 1080 級）：1088×1088→1080×1080／1920×1088→1920×1080／1088×1920→1080×1920
  - native 2K：2048×2048／2048×1152／1152×2048
- **必須使用結構化 JSON caption**（否則容易觸發 safety filter 或亂排版）：
  - 頂層：`high_level_description`、`style_description`、`compositional_deconstruction`（皆建議；後者必填 background + elements）。
  - `style_description`：非照片用 `aesthetics, lighting, medium, art_style, color_palette` 順序；照片用 `aesthetics, lighting, photo, medium, color_palette`。
  - elements：`obj` = `type, bbox, desc, color_palette`；`text` = `type, bbox, text, desc, color_palette`。
  - `bbox` = `[y_min, x_min, y_max, x_max]`，正規化 0–1000、原點左上；色碼用大寫 `#RRGGBB`。
  - 範例：`docs/comfyui-workflows/ideogram4-caption-zh-en-slide.json`（繁中＋英文簡報封面）。
- CLI 範例：
  ```bash
  python scripts/comfyui-ideogram4.py --size 16:9 --resolution 1m --prompt @slide_caption.json --seed 42 -o slide.png
  python scripts/comfyui-ideogram4.py --size 16:9 --resolution fhd --prompt @slide_caption.json --seed 42 -o slide_fhd.png
  python scripts/comfyui-ideogram4.py --size 1:1 --resolution 2k --prompt @slide_caption.json --seed 42 -o slide_2k.png
  ```
- 實測耗時（seed 42、28 steps）：1M 16:9 ~29–31 s；1M 1:1 52 s；1M 9:16 27 s；FHD 16:9 105 s；FHD 1:1 63 s；FHD 9:16 106 s；2K 16:9 124 s；2K 9:16 124 s（2K 1:1 2048×2048 成功）。模型較大且是雙模型（cond＋uncond），比 Qwen/FLUX 慢是正常；FHD/2K 約 1–2 分鐘。
- UI 工作流：`Ideogram-4.0-NVFP4-{1M,FHD,2K}-*-*.json` 共 9 個（含 PromptBuilderKJ，可直接在 UI 視覺填寫欄位）。
- 授權：Ideogram 4 Non-Commercial，商用前需確認。


## 17. Krea 2 Turbo NVFP4 + Style LoRAs（2026-12-30 部署）

- 模型：`krea2_turbo_nvfp4.safetensors`（7.67 GB）；VAE `qwen_image_vae.safetensors`；text encoder 共用 FLUX3 `qwen3vl_4b_int8_convrot.safetensors`（以 symlink `qwen3vl_4b_fp8_scaled.safetensors` 相容 jdaln 預設名）；9 個官方 style LoRA 位於 `models/loras/krea2_*.safetensors`。
- Presets（9 組，`python scripts/comfyui-krea2.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - FHD（16 對齊；裁 8px → 1080 級）：1088×1088／1920×1088／1088×1920
  - native 2K（長邊 2048）：2048×2048／2048×1152／1152×2048
- 官方 style LoRA（trigger word；建議 strength 1.0，jdaln template default 0.8）：
  - `darkbrush` → `monochrome ink wash style`
  - `dotmatrix` → `monochrome stippling style`
  - `kidsdrawing` → `naive expressive sketch style`
  - `neondrip` → `textured abstract style`
  - `rainywindow` → `rainy window style`
  - `retroanime` → `purple retro anime style`
  - `softwatercolor` → `art deco watercolor style`
  - `sunsetblur` → `ethereal motion blur style`
  - `vintagetarot` → `vintage tarot style`
- CLI 範例：
  ```bash
  python scripts/comfyui-krea2.py --size 16:9 --resolution 1m --style retroanime \
      --prompt "an anime girl with silver hair on a neon-lit city street at night" --seed 42 -o krea2.png
  python scripts/comfyui-krea2.py --size 16:9 --resolution fhd --style softwatercolor \
      --prompt "a quiet stone garden with red maple beside a pond" --seed 42 -o krea2_fhd.png
  python scripts/comfyui-krea2.py --size 1:1 --resolution 2k --style darkbrush \
      --prompt "..." --seed 42 -o krea2_2k.png
  ```
- 選項：`--no-refine-prompt` 關閉 Qwen3-VL-4B prompt enhancer；`--lora-strength` 調 strength；`--lora krea2_*.safetensors` 直接指定；`--trigger` 覆寫 trigger word。
- 實測（seed 42、8 steps）：1M 16:9 retroanime（raw）19.81 s（首次含載入）；1M 16:9 softwatercolor（refine ON）21.43 s；FHD 16:9 36.57 s（1920×1088）；native 2K 16:9 35.55 s（2048×1152）。
- UI 工作流：`Krea-2-Turbo-{1M,FHD,2K}-*-*.json` 共 9 個（預設 NVFP4 + darkbrush 0.8 + trigger `monochrome ink wash style`，可在子圖修改 style）。


## 18. NoobAI-XL 1.1 Epsilon（自訂 SDXL，2026-12-30 部署）

- 模型：`checkpoints/NoobAI-XL-v1.1.safetensors`（7.105 GB 單檔，SDXL 架構；Fair AI Public License 1.0-SD＋NoobAI 條款，禁止商業化成成品）。
- Presets（`python scripts/comfyui-noobai.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - SDXL 原生 buckets：1024×1024／1344×768（≈16:9）／768×1344（≈9:16）／1216×832（3:2）／832×1216（2:3）／1152×896（4:3）／896×1152（3:4）
  - FHD 輸出：1080×1080／1920×1080／1080×1920（base 1024×1024／1344×768／768×1344 → 4x-UltraSharp 4x → lanczos center crop）
- CLI 範例：
  ```bash
  python scripts/comfyui-noobai.py --resolution 1m --size 1:1 --prompt "1girl, silver hair, ..." --seed 42 -o out.png
  python scripts/comfyui-noobai.py --resolution sdxl --size 2:3 --prompt "..." --seed 42 -o card.png
  python scripts/comfyui-noobai.py --resolution fhd --size 16:9 --prompt "..." --seed 42 -o fhd.png
  python scripts/comfyui-noobai.py --resolution sdxl --size 2:3 --lora my_style.safetensors:0.8 --prompt "..." -o lora.png
  ```
- 預設官方品質詞前置＋官方負面詞；`--no-quality-prefix`、`--negative` 可覆寫；取樣 Euler a/normal、28 steps、CFG 5.5。
- 實測耗時（seed 42）：1m 1:1 15.52 s（首次載入）、1m 16:9 6.91 s、1m 9:16 6.88 s、sdxl 2:3 11.57 s、sdxl 16:9 11.56 s、fhd 1:1 20.47 s、fhd 16:9 19.82 s（base 1344×768）、fhd 9:16 19.91 s（base 768×1344）。
- UI 工作流：`NoobAI-XL-1.1-{1M,SDXLNative,FHD}-*-*.json` 共 12 個（內建 bypassed LoraLoader，Ctrl+B 啟用）。
- 尚未測試實際 Illustrious／NoobAI 社群 LoRA。


## 19. MOSS-Image SFT int8（自訂部署，2026-12-30）

- 模型（Comfy-Org/MOSS-Image，Apache-2.0）：`diffusion_models/moss_image_sft_int8_convrot.safetensors`（5.41 GB）＋`text_encoders/qwen3.5_9b_w4a8_gptq.safetensors`（7.34 GB，同時供 prompt enhancer）＋`vae/flux2-vae_small.safetensors`（0.25 GB）。
- Presets（`python scripts/comfyui-moss.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - FHD（16 對齊；裁 8px → 1080 級）：1088×1088／1920×1088／1088×1920
  - native 2K（長邊 2048）：2048×2048／2048×1152／1152×2048
- 特色：5B DiT、4K token prompt、長篇中英文文字渲染、JSON layout/bbox 原生支援；官方推薦英文 prompt 控制較佳（中文畫面文字仍可 verbatim 渲染）。
- CLI 範例：
  ```bash
  # 短中文 prompt 經 enhancer 擴寫（template 預設 enhancer ON）
  python scripts/comfyui-moss.py --size 16:9 --resolution 1m --prompt "年度技術回顧 簡報封面，深藍底白色粗體繁體中文標題與英文副標" --seed 42 -o moss.png
  # 精確控制文字/版面時關閉 enhancer
  python scripts/comfyui-moss.py --size 16:9 --resolution fhd --no-enhancer --prompt "A clean slide with exact title \"年度技術回顧\" ..." --seed 42 -o moss_fhd.png
  python scripts/comfyui-moss.py --size 1:1 --resolution 2k --slg --prompt "..." --seed 42 -o moss_2k.png
  ```
- 進階：`--negative` 預設官方 `nsfw, worst quality, bad anatomy, watermark, jpeg artifact`；`--steps 25 --cfg 2.5 --sampler er_sde --scheduler simple` 為 template 快速設定（官方 50 steps／CFG 3／Euler）；`--slg` 開 SkipLayerGuidanceDiTSimple（single layer 22、0–0.5）；JSON layout 使用時關閉 enhancer（`--no-enhancer`）以免重寫。
- 實測耗時（seed 42）：1M 16:9 raw 17.28 s／enhancer ON 19.74 s；1M 1:1 24.68 s；1M 9:16 13.09 s；FHD 16:9 66.18 s；FHD 1:1 28.06 s；FHD 9:16 67.10 s；2K 16:9 79.40 s；2K 1:1 173.31 s；2K 9:16 80.52 s。繁體中文「年度技術回顧」與英文副標在 raw 與 enhancer ON 下均正確渲染。
- UI 工作流：`MOSS-Image-SFT-{1M,FHD,2K}-*-*.json` 共 9 個。


## 20. MiniMax H3 Image（自訂部署，2026-12-30）

- 模型：**預設 `diffusion_models/minimax_h3_image_pruned_nvfp4.safetensors`（12.54 GB，GB10 約快 w4a8 20–23%）**；`minimax_h3_image_pruned_w4a8.safetensors`（12.55 GB，jdaln Ours build）保留作 fallback（`--unet ...w4a8`）；`vae/minimax_h3_image_vae_fp16.safetensors`；共用 Qwen3-VL-32B（`qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors`，type=minimax）與 Qwen3.5 9B prompt expander（`qwen3.5_9b_w4a8_gptq.safetensors`）。
- Presets（15 組，`python scripts/comfyui-h3image.py --list-sizes`）：
  - 1M：1024×1024／1024×576／576×1024
  - FHD：1088×1088／1920×1088／1088×1920（16 對齊；裁 8px → 1080 級）
  - native 2K（長邊 2048）：2048×2048／2048×1152／1152×2048
  - native 4K（長邊 4096）：4096×4096／4096×2304／2304×4096
  - native 16MP（官方推薦）：4096×4096／5472×3072／3072×5472
- 固定取樣：6 steps、CFG 1、euler/simple（CFG 蒸餾，無 negative 作用；不要改 steps/CFG）。固定 prompt expander ON（約多 ~50 s thinking）；需要精確文字／layout 或快速出圖用 `--no-enhancer`。
- CLI 範例：
  ```bash
  python scripts/comfyui-h3image.py --size 16:9 --resolution 2k --no-enhancer --prompt "..." --seed 42 -o out_2k.png
  python scripts/comfyui-h3image.py --size 1:1 --resolution 16mp --unet minimax_h3_image_pruned_nvfp4.safetensors --prompt "..." -o out_16mp.png
  python scripts/comfyui-h3image.py --size 16:9 --resolution fhd --prompt "年度技術回顧 簡報封面..." --seed 42 -o out_fhd.png
  ```
- 實測（w4a8、seed 42）：1M 16:9 raw 19.9 s（首載）／暖機 3.7–4.8 s；FHD 5.3–7.9 s；2K 8.4–15.2 s；4K 32–63 s；16MP 62 s；enhancer ON FHD 16:9 60.3 s。NVFP4 同條件約快 20–23%（FHD 16:9 6.28 s、4K 16:9 25.0 s、16MP 16:9 47.96 s）。
- 視覺：繁中「年度技術回顧」＋英文副標在 raw 與 enhancer ON、w4a8/NVFP4 下皆正確渲染；1M/FHD 低於官方 4–20MP 有效範圍，真正威力在 2K/4K/16MP。
- UI 工作流：`MiniMax-H3-Image-{1M,FHD,2K,4K,16MP}-*-*.json` 共 15 個＋`MiniMax-H3-Image-Edit.json`（jdaln edit 模板，尚未 API smoke）。
- 授權：MiniMax H3-Image Community License（地域限制需確認）。


## 21. LTX-2.5 NVFP4（主力快速影片模型，2026-12-31 部署）

- 模型：`ltx-2.5-22b-distilled-transformer-nvfp4.safetensors`（17.4 GB）、`gemma4-12b-with-proj-ltx-2.5-comfy-int8-convrot.safetensors`、`gemma4_e2b_it_int8_convrot.safetensors`（optional prompt enhancer）、`ltx-2.5-video-vae-bf16`、`ltx-2.5-audio-vae-bf16`、`ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0`。
- Preset 工作流（repo `docs/comfyui-workflows/`＋Node1 `user/default/workflows/`）：`LTX-2.5-T2V-NVFP4.json`、`LTX-2.5-I2V-NVFP4.json`、`LTX-2.5-FLF2V-NVFP4.json`（後兩者由 core I2V/FLF2V 改 NVFP4 transformer）。
- 預設：16:9 約 1280×736（ResolutionSelector 0.9MP multiple 32；I2V/FLF2V 同）、24 fps、約 4–5 秒、同步立體音訊；16 GB 以上 VRAM/SM 皆可（GB10 OK）。
- Smoke 實測：T2V 105 s、I2V 95 s、FLF2V 105 s（jdaln `wf_smoke.py`，含模型載入）。
- 2× 影片放大：`ltx-2.5-latent-upscale`（2.3 GB，video VAE＋spatial upscaler）可放大任何影片（如 MiniMax H3 864×480 → ~1728×960）並保留音軌；工作流 `Video Upscale (LTX-2.5 Latent 2x).json`。


## 22. 影片模型 smoke 實測總表（2026-12-31，Node1 GB10）

| 模型／lane | 用途 | 結果 | 耗時 |
|---|---|---|---:|
| LTX-2.5 NVFP4 T2V／I2V／FLF2V | 主力快速出片、同步音訊 | PASS ×3 | 105／95／105 s |
| LTX-2.5 latent upscale 2× | 放大任何影片並保留音軌 | PASS | 145 s |
| Wan 2.2 T2V bundled | 文生影片＋風格 LoRA | PASS | 558 s |
| Wan 2.2 I2V bundled | 圖生影片＋風格 LoRA | PASS | 567 s |
| MiniMax H3 T2V | 文生影片＋音訊 | PASS | 280 s |
| MiniMax H3 I2V | 圖生影片＋音訊 | PASS | 276 s |
| MiniMax H3 Ref2V | 複雜參考（圖／影片／音訊） | PASS | 305 s |
| MiniMax H3 I2V Turbo | 8-step 快速 I2V | PASS | 135 s |
| MiniMax H3 Easy | 多段長影片拼接 | PASS | 245 s |
| Wan Animate 2 distilled | 角色動作轉移 | PASS | 396 s |
| wananimate-preprocess example | 舊 Wan 2.2 Animate 14B 範例 | FAIL（缺 Wan2.2 Animate 14B 模型／Windows 路徑；detection 模型已齊，不影響 Wan Animate 2） | — |

所有測試一次只跑一個 lane（jdaln run_lanes free_models；最低可用記憶體 65.6–92.7 GiB）。

## 23. 影片自訂 preset 工作流（2026-12-31，左側 Workflows 面板）

固定命名的影片 preset 共 **24 個**，已安裝在 Node1 `ComfyData/user/default/workflows/`（左側 **Workflows** 面板直接開啟；repo 權威副本 `docs/comfyui-workflows/`）。它們由 jdaln/core 影片模板複製、只固定比例與解析度；jdaln 原生 Ours/core 模板（含 Wan 2.2 風格 LoRA、H3 VDN/pi-H3 等其他變體）仍在 **Template Browser**。

共同設定：480p 級（約 0.4 MP）× 三比例；影片長度維持模板預設（Wan 2.2／MiniMax H3 5 s；H3 Easy 10 s＝5+5 s 兩段；Wan Animate 2 81 frames）。MiniMax H3 系列 24 fps＋立體音訊；Wan 2.2 與 Wan Animate 2 無音訊。

| 用途 | 16:9（832×480 或 H3 864×480） | 9:16（480×832 或 H3 480×864） | 1:1（640×640） |
|---|---|---|---|
| Wan 2.2 T2V（文生影片） | `Wan2.2-T2V-480p-832x480-16x9.json` | `Wan2.2-T2V-480p-480x832-9x16.json` | `Wan2.2-T2V-480p-640x640-1x1.json` |
| Wan 2.2 I2V（圖生影片；先換 LoadImage） | `Wan2.2-I2V-480p-832x480-16x9.json` | `Wan2.2-I2V-480p-480x832-9x16.json` | `Wan2.2-I2V-480p-640x640-1x1.json` |
| MiniMax H3 T2V（文生影片＋音訊） | `MiniMax-H3-T2V-480p-864x480-16x9.json` | `MiniMax-H3-T2V-480p-480x864-9x16.json` | `MiniMax-H3-T2V-480p-640x640-1x1.json` |
| MiniMax H3 I2V（圖生影片＋音訊） | `MiniMax-H3-I2V-480p-864x480-16x9.json` | `MiniMax-H3-I2V-480p-480x864-9x16.json` | `MiniMax-H3-I2V-480p-640x640-1x1.json` |
| MiniMax H3 I2V Turbo（8-step 快速） | `MiniMax-H3-I2V-Turbo-480p-864x480-16x9.json` | `MiniMax-H3-I2V-Turbo-480p-480x864-9x16.json` | `MiniMax-H3-I2V-Turbo-480p-640x640-1x1.json` |
| MiniMax H3 Ref2V（圖／影片／音訊參考） | `MiniMax-H3-Ref2V-480p-864x480-16x9.json` | `MiniMax-H3-Ref2V-480p-480x864-9x16.json` | `MiniMax-H3-Ref2V-480p-640x640-1x1.json` |
| MiniMax H3 Easy（10 s 兩段長影片） | `MiniMax-H3-Easy-480p-864x480-16x9.json` | `MiniMax-H3-Easy-480p-480x864-9x16.json` | `MiniMax-H3-Easy-480p-640x640-1x1.json` |
| Wan Animate 2（參考圖＋驅動影片） | `Wan-Animate-2-480p-832x480-16x9.json` | `Wan-Animate-2-480p-480x832-9x16.json` | `Wan-Animate-2-480p-640x640-1x1.json` |

使用提示：
- **比例 preset 不是限制**：可自行在 UI 複製後修改 `ResolutionSelector`（H3）或 width/height（Wan）存成新工作流；Wan Animate 2 的輸出尺寸由外層 subgraph 的 width/height 決定（同時縮放參考圖與驅動影片）。
- **MiniMax H3 Easy**：在 `MiniMaxH3EasyContextSegments` 的 prompt 欄以獨立一行的 `---` 分隔各段提示詞；`seconds=10`、`segment_seconds=5,5` 預設為兩段各 5 秒。改比例時 `aspect_ratio` 用 `16:9`／`9:16`／`1:1`（沒有 `(Widescreen)` 後綴）。
- **Wan Animate 2**：先在 `Load Image (Reference Image)` 與 `Load Video (Pose Video)` 換成自己的圖／驅動影片；若要加長，依模板註解啟用 bypassed 的第二個 Motion Transfer subgraph 並串接 `continue_motion` 與 `video_frame_offset`。
- 模型載入量大，測試時仍遵守「一次一個影片工作流」原則（見 §22 與部署文件 §30）。

### Headless 調用（opencode／agent／Shell）

`scripts/comfyui-video.py`（stdlib only）讓任何能執行 Python 的工具（opencode、dsh、hermes-agent、一般 shell）直接透過
LAN gateway HTTP 呼叫這 24 個影片 preset，不需要 UI 或 SSH；流程是讀 `docs/comfyui-workflows/<preset>.json` 展開子圖為
API prompt → 套用覆寫參數 → `POST /prompt` → poll `/history/<id>` → `GET /view` 下載 mp4。

```bash
# 列出 24 個 preset
python scripts/comfyui-video.py --list

# 文生影片：MiniMax H3 T2V 16:9（覆寫 prompt/seed、輸出 prefix、下載）
python scripts/comfyui-video.py --preset MiniMax-H3-T2V-480p-864x480-16x9 \
    --prompt "a rain-soaked neon city with distant thunder" --seed 42 --prefix video/demo -o h3.mp4

# 圖生影片：Wan 2.2 I2V 9:16（--image 本機路徑會自動上傳；也接受 server input 既有檔名）
python scripts/comfyui-video.py --preset Wan2.2-I2V-480p-480x832-9x16 \
    --image ./input.png --prompt "the camera slowly pushes in" -o wan.mp4

# MiniMax H3 Ref2V：--image 可重複 1~2 張（對應模板的 ref_image_0/1）
python scripts/comfyui-video.py --preset MiniMax-H3-Ref2V-480p-864x480-16x9 \
    --image ref1.png --image ref2.png --prompt "Use <Picture 1> as the character and <Picture 2> as the style" -o ref.mp4

# MiniMax H3 Easy：prompt 以獨立一行的 --- 分段（10 s = 5+5 s）
python scripts/comfyui-video.py --preset MiniMax-H3-Easy-480p-864x480-16x9 \
    --prompt "Segment 1: the subject walks along the pier.
---
Segment 2: the camera rises over the harbour." -o easy.mp4

# Wan Animate 2：參考圖＋驅動影片；--prompt 是角色/背景描述，--pose-prompt 是動作描述
python scripts/comfyui-video.py --preset Wan-Animate-2-480p-832x480-16x9 \
    --image ref.png --video drive.mp4 \
    --prompt "Character appearance description: ... Background description: ..." \
    --pose-prompt "a person dancing" -o animate.mp4
```

- 選項：`--url` 或環境變數 `COMFYUI_URL` 改 endpoint（預設 `http://192.168.23.216:8188`）；`--seed`（預設保留模板 seed）；
  `--prefix` 改 SaveVideo prefix；`--width/--height` 覆寫輸出尺寸（Wan 需 16 倍數，H3 需 32 倍數；例：`--width 848 --height 480`）；`--timeout`；`--dry-run [--print-graph]` 只轉換並印出 API payload 摘要，不送出。
- 轉換器已對全部 24 個 preset 與 jdaln `wf_smoke.ui_to_api` 逐一比對，展開後的 API prompt 完全相同（0 mismatch）。
- **Headless 實測（2026-12-31，腳本從 opencode 所在的本機 Windows 直接打 `http://192.168.23.216:8188`，未經 UI／SSH）**：
  由 opencode 所在的本機 Windows 直接執行 `python scripts/comfyui-video.py --preset MiniMax-H3-I2V-Turbo-480p-640x640-1x1 --image <local png> --prompt "..." --seed 20261231 --prefix video/headless-cli-check -o headless_check.mp4`（未經 UI／SSH，直接打 `http://192.168.23.216:8188`）：成功上傳 PNG、排隊 `/prompt`、132.95 s 完成、下載 592,751 B MP4（`headless-cli-check_00001_.mp4`）；`--list`、`--dry-run`（含 24 個 preset 轉換比對）亦通過。
- 使用限制：Wan Animate 2 會同時輸出主影片與右側並排比較（SaveVideo 246／292；CLI 預設下載主影片）；Wan 2.2 與
  Wan Animate 2 無音訊，MiniMax H3 系列為 24 fps＋立體音訊。H3 Ref2V 的參考影片／音訊與 H3 Easy 的影片／音訊 media
  輸入目前模板未接，需在 UI 或直接改 API prompt；CLI 的 `--image` 只涵蓋圖片。

## 24. SCAIL-2 人物替換（NVFP4，2026-12-31 部署；INT8 已移除）

SCAIL-2 是 end-to-end character replacement：輸入一張參考人物圖＋一段 driving video，**保留 driving video 的場景、燈光、動作與背景**，把被 SAM3 追蹤的原本人物替換成參考人物。與 Wan Animate 2 不同（Wan Animate 2 依參考圖/prompt 重生成背景），SCAIL-2 適合「原影片換人」。

- **工作流**：`SCAIL-2-CharReplace-NVFP4.json`（唯一），在 Node1 左側 Workflows 面板與 repo `docs/comfyui-workflows/`；結構為 core 模板 Base + Extend（單次約 121–157 frames，視輸入長度）。INT8 workflow 與 16.65 GB 模型已於 2026-12-31 依使用者指示移除；需要時可由 git 歷史取回 workflow 並用 jdaln `scail-2-int8` profile 重新下載（inactive 保留）。
- **模型**：僅保留 NVFP4 `wan2.1_14B_SCAIL_2_nvfp4_mxpf8_mix.safetensors`（11.0 GB；A/B 比 INT8 快 11.5%）＋ DPO LoRA＋Lightx2v I2V LoRA＋SAM3.1；共用 UMT5/Wan2.1 VAE/CLIP Vision H。`.env` active profile 為自訂 `scail-2-nvfp4`。A/B 歷史細節見部署文件 §33。
- **關鍵參數／語意**：
  - `replace_mode=true`（預設）：替換被追蹤人物；`false`=動畫模式（參考人物直接做 driving 動作）。
  - `sam3_video_object`（SAM3 追蹤 driving video 中的替換目標）與 `sam3_image_object`（參考圖中的人物）是**分開**的 open-vocabulary 文字；人多的影片（例如 Uptown Funk 街景舞群）務必把 driving 目標寫得夠特定（例：`man in pink suit and white hat`），否則 SAM3 可能追蹤錯人。
  - `width/height` 必須是 **32 的倍數**（模板 math node 會 floor 到 32 倍數；例 848 需用 832 或 864，之後再 ffmpeg 縮放）。
  - 長影片需複製 Extend subgraph 並串接 `previous_frames`／遞增 `segment_index`（模板只有一個 Extend，最多 Base+Extend）。
- **Headless CLI（opencode 等工具）**：
  ```bash
  # 預設 NVFP4 替換：ref.png=參考人物，drive.mp4=要被替換的影片
  python scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 \
      --width 864 --height 480 \
      --image ref.png --video drive.mp4 \
      --prompt "A cheerful young woman ... dancing on a 1970s New York street ..." \
      --sam3-video-object "man in pink suit and white hat" \
      --sam3-image-object "woman in red striped shirt" \
      --seed 20261231 --prefix video/my_scail2 -o replaced.mp4 --timeout 1200

  ```
  - 其他選項：`--url`／`COMFYUI_URL`、`--list`（共 25 個影片 preset）、`--dry-run [--print-graph]`；`--image`／`--video` 本機路徑會自動 `/upload/image`（影片亦可），也接受既有 server input 檔名。
  - 輸出：模板會同時輸出 First Segment 與 Final output；CLI 預設下載 **Final output**（`--prefix` 時 Final 用該 prefix、First 用 `<prefix>_first`）。
- **Headless CLI 實測（NVFP4）**：由本機 Windows／opencode 直接經 `http://192.168.23.216:8188` 執行 `python scripts/comfyui-video.py --preset SCAIL-2-CharReplace-NVFP4 --width 896 --height 512 --image asian_model_in_white_clothes.png --video girl_eats_apple.mp4 --seed 1 --prompt "..." --sam3-video-object "girl, handkerchief" --sam3-image-object human -o scail_cli_check.mp4`：315.15 s 完成，下載 Final output `scail_cli_check_00001_.mp4`（1,665,705 B），First Segment 另存為 `scail_cli_check_first_00001_.mp4`；`--list`（26 個 preset）與 `--dry-run` 正常。
- **注意**：SAM3 追蹤不穩會直接導致換錯人或遮罩錯位；更換素材時先用 `--dry-run` 檢查 prompt／SAM3 文字，必要時先用低解析度短片測試。SCAIL-2 權重（HF MIT）與 SAM3.1（other 授權）商用前請確認授權。
