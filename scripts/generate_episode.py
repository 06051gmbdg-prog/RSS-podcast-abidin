#!/usr/bin/env python3
"""Buat draf episode baru (naskah + metadata) dengan Claude API dan pencarian web.

Hasil: episodes/NNN-slug/{script.txt,episode.json} dengan "approved": false.
Perlu variabel lingkungan ANTHROPIC_API_KEY.
"""
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
MAX_SEARCHES = int(os.environ.get("MAX_SEARCHES", "10"))
MAX_PENDING = int(os.environ.get("MAX_PENDING", "3"))
MIN_WORDS, MAX_WORDS = 550, 1100
WIB = datetime.timezone(datetime.timedelta(hours=7))

PROMPT = """You are the researcher and scriptwriter of the podcast "{title}", by {author}.
The show investigates history, ancient civilizations and mysteries for an international English-speaking audience.
Its method: keep three things apart, what the evidence shows, what researchers propose, and what belongs to legend.

TOPIC: {topic}

Episodes already published or drafted (do NOT repeat these):
{existing}

TASK
1. Use web search to find at least four reliable sources (museums, universities, journals, UNESCO, major encyclopedias or news organizations). Prefer primary or scholarly sources.
2. Write the narration of one episode, {min_words} to {max_words} words.
3. Output exactly the two blocks below and nothing after them.

RULES FOR THE SCRIPT
- Every factual claim must be supported by the pages you found. Never invent quotes, numbers, names or dates. If sources disagree, say so.
- Attribute interpretations to researchers ("scholars propose", "the authors argue"). Label legends as legends.
- Structure: a 20 second hook with the question, then the line "This is {title}, by {author}. Today: <subject>.", then background, evidence, competing theories, a short section separating evidence, proposals and legend, an open question for the listener, and this closing line: "Thank you for listening to {title}. Follow the show, and join us for the next story beyond history."
- Plain spoken prose for a text-to-speech voice: no headings, no bullet points, no stage directions, no markdown, no citations or URLs inside the script.
- Write numbers and years as words, for example "fourteen twenty" or "two thousand four hundred and thirty meters". Spell out abbreviations. Avoid parentheses.
- Do not mention that the episode is AI generated; the disclosure is added separately.

OUTPUT FORMAT
<episode_json>
{{"slug": "short-lowercase-words-with-hyphens", "title": "Episode {number}: <short title>", "description": "<two sentences, no URLs>", "sources": ["<https url of a page you actually used>", "..."]}}
</episode_json>
<script>
<the full narration>
</script>"""


def post(payload):
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        sys.exit("ANTHROPIC_API_KEY belum diisi. Lihat README.")
    request = urllib.request.Request(
        API_URL, data=json.dumps(payload).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        sys.exit(f"Claude API gagal ({error.code}): {error.read().decode(errors='replace')[:800]}")


def ask(prompt):
    """Kirim prompt, lanjutkan bila server menjeda, kembalikan (teks, url yang ditemukan pencarian)."""
    messages = [{"role": "user", "content": prompt}]
    tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": MAX_SEARCHES}]
    text, urls = "", set()
    for _ in range(6):
        reply = post({"model": MODEL, "max_tokens": 16000, "messages": messages, "tools": tools})
        for block in reply.get("content", []):
            if block.get("type") == "text":
                text += block.get("text", "")
            elif block.get("type") == "web_search_tool_result" and isinstance(block.get("content"), list):
                urls.update(item["url"] for item in block["content"] if item.get("url"))
        if reply.get("stop_reason") != "pause_turn":
            return text, urls
        messages = [{"role": "user", "content": prompt}, {"role": "assistant", "content": reply["content"]}]
        text = ""
    sys.exit("Claude tidak selesai setelah beberapa lanjutan.")


def parse(text, found_urls):
    meta = re.search(r"<episode_json>\s*(\{.*?\})\s*</episode_json>", text, re.S)
    body = re.search(r"<script>\s*(.*?)\s*</script>", text, re.S)
    if not meta or not body:
        raise ValueError("format keluaran tidak lengkap")
    data = json.loads(meta.group(1))
    script = body.group(1).strip()
    words = len(script.split())
    if not MIN_WORDS <= words <= MAX_WORDS:
        raise ValueError(f"naskah {words} kata, harus {MIN_WORDS}-{MAX_WORDS}")
    if re.search(r"https?://|[#*_]{2,}|^\s*[-*] ", script, re.M):
        raise ValueError("naskah memuat URL atau markdown")
    sources = [u for u in data.get("sources", []) if u in found_urls]
    if len(sources) < 3:
        raise ValueError(f"hanya {len(sources)} sumber yang terbukti ditemukan lewat pencarian, minimal 3")
    slug = re.sub(r"[^a-z0-9]+", "-", str(data.get("slug", "")).lower()).strip("-")[:40].strip("-")
    if not slug or not data.get("title") or not data.get("description"):
        raise ValueError("slug, judul, atau deskripsi kosong")
    return {"slug": slug, "title": data["title"], "description": data["description"], "sources": sources}, script


def existing_episodes():
    rows = []
    for meta in sorted((ROOT / "episodes").glob("*/episode.json")):
        data = json.loads(meta.read_text())
        rows.append((meta.parent.name, data))
    return rows


def main():
    config = json.loads((ROOT / "config.json").read_text())
    rows = existing_episodes()
    pending = [s for s, d in rows if not d.get("approved") and not (ROOT / "docs" / "audio" / f"{s}.mp3").exists()]
    if len(pending) >= MAX_PENDING:
        print(f"Sudah ada {len(pending)} draf menunggu persetujuan ({', '.join(pending)}). Tidak membuat draf baru.")
        return
    used = {d.get("topic") for _, d in rows}
    queue = [t.strip() for t in (ROOT / "topics.txt").read_text().splitlines() if t.strip()]
    topic = next((t for t in queue if t not in used), None)
    queued = topic is not None
    if topic is None:
        topic = ("Choose a fresh topic yourself: a well-documented historical event, ancient civilization, "
                 "archaeological site or unsolved historical question that is not in the list below.")
    number = max([int(s.split("-")[0]) for s, _ in rows if s.split("-")[0].isdigit()] + [0]) + 1
    listing = "\n".join(f"- {d['title']}" for _, d in rows) or "- none"
    prompt = PROMPT.format(title=config["title"], author=config["author"], topic=topic, existing=listing,
                           number=number, min_words=MIN_WORDS, max_words=MAX_WORDS)
    last_error = ""
    for attempt in (1, 2):
        text, urls = ask(prompt + (f"\n\nYour previous attempt was rejected: {last_error}. Fix it." if last_error else ""))
        try:
            meta, script = parse(text, urls)
            break
        except (ValueError, json.JSONDecodeError) as error:
            last_error = str(error)
            print(f"Percobaan {attempt} ditolak: {last_error}", file=sys.stderr)
    else:
        sys.exit("Gagal membuat draf yang lolos pemeriksaan.")

    latest = max([datetime.datetime.fromisoformat(d["date"]) for _, d in rows] + [datetime.datetime.now(WIB)])
    release = (latest + datetime.timedelta(days=1)).astimezone(WIB).replace(hour=8, minute=0, second=0, microsecond=0)
    folder = ROOT / "episodes" / f"{number:03d}-{meta['slug']}"
    folder.mkdir(parents=True)
    (folder / "script.txt").write_text(script + "\n")
    episode = {"title": meta["title"], "description": meta["description"], "date": release.isoformat(),
               "episode_type": "full", "sources": meta["sources"], "approved": False}
    if queued:
        episode["topic"] = topic
    (folder / "episode.json").write_text(json.dumps(episode, indent=2, ensure_ascii=False) + "\n")
    print(f"Draf dibuat: {folder.name} ({len(script.split())} kata)")
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a") as handle:
            handle.write(f"slug={folder.name}\ntitle={meta['title']}\n")


if __name__ == "__main__":
    main()
