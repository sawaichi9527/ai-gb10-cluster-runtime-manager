#!/usr/bin/env python3
"""bench-needle.py — simple needle-in-a-haystack probe for an OpenAI chat API.

Builds a long filler prompt from repeated "token " words (≈1 token/word on the
tested Qwen tokenizers), inserts a unique passphrase at a fractional depth, and
asks the model to return only that passphrase. Reports latency, prompt_tokens,
and exact match.

Usage:
  scripts/bench-needle.py --url http://127.0.0.1:1234/v1/chat/completions \
      --api-key-env VLLM_API_KEY --words 245000 --depth 0.5 --label 35b-cluster \
      [--needle ZEBRA-QUARTZ-4821] [--max-tokens 32] [--timeout 1800] [--out file.jsonl]
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:1234/v1/chat/completions")
    ap.add_argument("--model", default="aeon")
    ap.add_argument("--api-key-env", default="VLLM_API_KEY")
    ap.add_argument("--words", type=int, default=245000)
    ap.add_argument("--depth", type=float, default=0.5)
    ap.add_argument("--needle", default="ZEBRA-QUARTZ-4821")
    ap.add_argument("--max-tokens", type=int, default=32)
    ap.add_argument("--timeout", type=float, default=1800)
    ap.add_argument("--label", default="run")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if not (0.0 <= a.depth <= 1.0):
        print("depth must be 0..1", file=sys.stderr)
        return 2
    key = os.environ.get(a.api_key_env, "")
    cut = int(a.words * a.depth)
    filler1 = "token " * cut
    filler2 = "token " * max(0, a.words - cut)
    prompt = (
        "Passage:\n" + filler1 +
        f"\nIMPORTANT: The secret code is {a.needle}. Remember this code exactly.\n" +
        filler2 +
        "\n\nQuestion: What is the secret code mentioned in the passage? Reply with only the secret code."
    )
    body = {
        "model": a.model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": a.max_tokens,
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    data = json.dumps(body).encode()
    hdr = {"Content-Type": "application/json"}
    if key:
        hdr["Authorization"] = "Bearer " + key
    req = urllib.request.Request(a.url, data=data, headers=hdr, method="POST")
    t0 = time.time()
    rec = {"label": a.label, "words": a.words, "depth": a.depth, "needle": a.needle}
    err = ""
    try:
        with urllib.request.urlopen(req, timeout=a.timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
        raw = e.read().decode("utf-8", "replace")[:1000]
        err = f"http {code}"
    except Exception as e:
        code = 0
        raw = ""
        err = f"{type(e).__name__}: {e}"
    elapsed = round(time.time() - t0, 3)
    rec.update({"http": code, "elapsed_s": elapsed})
    if code == 200 and raw:
        try:
            resp = json.loads(raw)
            ch = (resp.get("choices") or [{}])[0]
            msg = ch.get("message") or {}
            content = (msg.get("content") or "")
            usage = resp.get("usage") or {}
            pt = usage.get("prompt_tokens") or 0
            rec.update({
                "prompt_tokens": pt,
                "completion_tokens": usage.get("completion_tokens") or 0,
                "finish_reason": ch.get("finish_reason"),
                "content_preview": content.strip()[:120],
                "exact_match": a.needle in content,
                "prefill_tok_s": round(pt / elapsed, 1) if elapsed > 0 and pt else None,
            })
        except Exception as e:
            rec["error"] = f"decode: {e}"
    else:
        rec["error"] = err or f"http {code}"
        rec["detail"] = raw[:500] if isinstance(raw, str) else ""
    if a.out:
        with open(a.out, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("NEEDLE " + json.dumps(rec, ensure_ascii=False), flush=True)
    return 0 if rec.get("exact_match") else 1


if __name__ == "__main__":
    sys.exit(main())
