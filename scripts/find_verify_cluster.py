"""Find, then verify, on the cluster (docs/progress/M39, M41, M42, M43). Nothing of this repository is imported.

    python find_verify_cluster.py find   <pack> <out>                      # needs torch and transformers
    python find_verify_cluster.py verify <pack> <out> --base-url URL       # asks a served vision model

``<pack>`` holds tasks.json ({tiles: [{id, file, set}], queries: [{id, what, set}], asks: [{id, tile, what, legend}]}) and
the pictures. ``find`` scores every tile of a query's set with the visual search model and writes scores.json. ``verify`` asks
the vision model about the first 10 tiles of each query, and about every listed ask (``legend``: the picture of a legend symbol
shown before the tile, or null), and writes one line per answer to answers.jsonl with the model's probability of "yes"; a
stopped run goes on where it was. The checking model's name is written to verify_model.json. No answer key is read here.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SEARCH_MODEL = "vidore/colqwen2-v1.0-hf"
VERIFY_MODEL = os.environ.get("RP_VERIFY_MODEL", "Qwen/Qwen3-VL-32B-Instruct")      # another only for docs/progress/M45
TOP = 10                                                    # tiles the verifier is asked about
SYSTEM = ("You look at one piece of an architectural drawing. You are asked whether one kind of thing is visible in this piece: "
          "drawn as an object or symbol, or, when the question is about a written value or note, written. A name or a word alone "
          "does not count for an object that should be drawn unless the thing itself is drawn there too. If you cannot see it, "
          "answer no. Reply with JSON only.")
QUESTION = 'Is this visible in the picture: {what}? If yes, give one box around one instance as [x1, y1, x2, y2] from 0 to 1000.'
LEGEND_QUESTION = ("The first picture is the symbol that this drawing set's own legend gives for: {what}. The second picture is "
                   "a piece of a drawing of the same set. Is that symbol drawn anywhere in the second picture, other than in a "
                   "legend? If yes, give one box around one instance in the second picture as [x1, y1, x2, y2] from 0 to 1000.")
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["visible", "box"],
          "properties": {"visible": {"type": "string", "enum": ["yes", "no"]},
                         "box": {"type": "array", "items": {"type": "integer"}, "maxItems": 4}}}


def load(pack: Path) -> tuple[list[dict], list[dict]]:
    work = json.loads((pack / "tasks.json").read_text(encoding="utf-8"))
    return work["tiles"], work["queries"]


def order(scores: dict[str, float]) -> list[str]:
    return sorted(scores, key=lambda i: (-scores[i], i))


def find(pack: Path, out: Path) -> None:
    import torch
    from PIL import Image
    from transformers import ColQwen2ForRetrieval, ColQwen2Processor

    tiles, queries = load(pack)
    processor = ColQwen2Processor.from_pretrained(SEARCH_MODEL)
    model = ColQwen2ForRetrieval.from_pretrained(SEARCH_MODEL, torch_dtype=torch.bfloat16).to("cuda").eval()
    started = time.time()

    def embed(make, items, size):
        got = []
        for i in range(0, len(items), size):
            inputs = make(items[i:i + size]).to(model.device)
            with torch.no_grad():
                emb = model(**inputs).embeddings
            mask = inputs["attention_mask"].bool()
            got += [e[m].float().cpu() for e, m in zip(emb, mask)]
        return got

    pictures = embed(lambda b: processor(images=[Image.open(pack / t["file"]).convert("RGB") for t in b], return_tensors="pt"),
                     tiles, 4)
    print(f"{len(pictures)} tiles embedded in {time.time() - started:.0f} s", flush=True)
    words = sorted({q["what"] for q in queries})
    texts = embed(lambda b: processor(text=b, return_tensors="pt"), words, 8)
    scores = {}
    for q in queries:
        pool = [k for k, t in enumerate(tiles) if t["set"] == q["set"]]
        got = processor.score_retrieval([texts[words.index(q["what"])]], [pictures[k] for k in pool])[0]
        scores[q["id"]] = {tiles[k]["id"]: float(s) for k, s in zip(pool, got)}
    out.mkdir(parents=True, exist_ok=True)
    (out / "scores.json").write_text(json.dumps({"model": SEARCH_MODEL, "scores": scores}), encoding="utf-8")
    print(f"{len(scores)} queries scored; done in {time.time() - started:.0f} s")


def p_yes(logprobs: list[dict]) -> float | None:
    """The probability of "yes" against "no" at the token where the answer was chosen; None when it cannot be read."""
    for step in logprobs or []:
        if step.get("token", "").strip().strip('"').lower() not in ("yes", "no"):
            continue
        got: dict[str, float] = {}
        for other in [step, *step.get("top_logprobs", [])]:
            word = other.get("token", "").strip().strip('"').lower()
            if word in ("yes", "no"):
                got[word] = max(got.get(word, 0.0), math.exp(other["logprob"]))
        total = sum(got.values())
        return round(got.get("yes", 0.0) / total, 6) if total else None
    return None


def image(path: Path) -> dict:
    return {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()}}


def ask(base_url: str, tile: Path, what: str, legend: Path | None = None) -> dict:
    content = ([image(legend)] if legend else []) + [
        image(tile), {"type": "text", "text": (LEGEND_QUESTION if legend else QUESTION).format(what=what)}]
    body = {"model": VERIFY_MODEL, "temperature": 0, "seed": 0, "max_tokens": 80, "logprobs": True, "top_logprobs": 10,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}],
            "response_format": {"type": "json_schema", "json_schema": {"name": "seen", "schema": SCHEMA}}}
    request = urllib.request.Request(base_url + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:  # noqa: S310 - the server this job started
        choice = json.loads(response.read())["choices"][0]
    got = json.loads(choice["message"]["content"])
    return {"visible": got["visible"], "box": got.get("box", []),
            "p_yes": p_yes((choice.get("logprobs") or {}).get("content"))}


def verify(pack: Path, out: Path, base_url: str) -> None:
    work = json.loads((pack / "tasks.json").read_text(encoding="utf-8"))
    where = {t["id"]: pack / t["file"] for t in work["tiles"] + work.get("other_tiles", [])}
    scores = json.loads((out / "scores.json").read_text(encoding="utf-8"))["scores"]
    asks = [{"id": q["id"], "tile": tile, "what": q["what"], "legend": None} for q in work["queries"]
            for tile in order(scores[q["id"]])[:TOP]] + work.get("asks", [])
    (out / "verify_model.json").write_text(json.dumps({"model": VERIFY_MODEL}), encoding="utf-8")
    kept = out / "answers.jsonl"
    done = set()
    if kept.exists():
        done = {(r["query"], r["tile"]) for r in map(json.loads, kept.read_text(encoding="utf-8").splitlines()) if "error" not in r}
    todo = [a for a in asks if (a["id"], a["tile"]) not in done]
    print(f"{len(todo)} questions to ask ({len(done)} already answered)", flush=True)

    def one(a):
        try:
            got = ask(base_url, where[a["tile"]], a["what"], pack / a["legend"] if a["legend"] else None)
            return {"query": a["id"], "tile": a["tile"], **got}
        except Exception as e:  # noqa: BLE001 - one failed question is recorded and asked again by a rerun
            return {"query": a["id"], "tile": a["tile"], "error": f"{type(e).__name__}: {e}"[:200]}

    failed, unread, started = 0, 0, time.time()
    with ThreadPoolExecutor(max_workers=16) as pool, kept.open("a", encoding="utf-8") as f:
        for n, r in enumerate(pool.map(one, todo), 1):
            failed += "error" in r
            unread += "error" not in r and r["p_yes"] is None
            f.write(json.dumps(r) + "\n")
            f.flush()
            if n == 20 or n % 500 == 0:
                print(f"{n} of {len(todo)} answered, {failed} failed, {unread} without a probability, "
                      f"{time.time() - started:.0f} s", flush=True)
                if n == 20 and failed == 20:
                    raise SystemExit(f"the first 20 all failed: {r['error']}")
    print(f"{len(todo)} asked, {failed} failed, {unread} without a probability, {time.time() - started:.0f} s")
    if failed:
        raise SystemExit(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("find", "verify"))
    ap.add_argument("pack", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--base-url", default="")
    args = ap.parse_args()
    if args.stage == "find":
        find(args.pack, args.out)
    else:
        verify(args.pack, args.out, args.base_url)


if __name__ == "__main__":
    main()
