#!/usr/bin/env python3
"""Bangun docs/feed.xml dari semua episode yang disetujui dan sudah punya MP3."""
import json
import os
import subprocess
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
PODCAST = "https://podcastindex.org/namespace/1.0"
ATOM = "http://www.w3.org/2005/Atom"
for prefix, uri in (("itunes", ITUNES), ("podcast", PODCAST), ("atom", ATOM)):
    ET.register_namespace(prefix, uri)


def add(parent, tag, text=None, **attributes):
    element = ET.SubElement(parent, tag, attributes)
    if text is not None:
        element.text = text
    return element


def duration(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return str(round(float(result.stdout)))


def main():
    config = json.loads((ROOT / "config.json").read_text())
    site = (os.environ.get("SITE_URL") or config["site_url"]).rstrip("/")
    rss = ET.Element("rss", version="2.0")
    channel = add(rss, "channel")
    add(channel, "title", config["title"])
    add(channel, "link", site + "/")
    add(channel, "description", config["description"])
    add(channel, "language", config["language"])
    add(channel, f"{{{ATOM}}}link", href=f"{site}/feed.xml", rel="self", type="application/rss+xml")
    add(channel, f"{{{ITUNES}}}author", config["author"])
    add(channel, f"{{{ITUNES}}}explicit", str(config["explicit"]).lower())
    ET.SubElement(channel, f"{{{ITUNES}}}category", {"text": config["category"]})
    add(channel, f"{{{ITUNES}}}image", href=f"{site}/cover.jpg")
    add(channel, f"{{{PODCAST}}}guid", str(uuid.uuid5(uuid.NAMESPACE_URL, f"{site}/feed.xml".split("://")[1])))
    if config["email"]:
        owner = add(channel, f"{{{ITUNES}}}owner")
        add(owner, f"{{{ITUNES}}}name", config["author"])
        add(owner, f"{{{ITUNES}}}email", config["email"])
    else:
        print("Peringatan: isi \"email\" di config.json sebelum mendaftar ke Spotify/Apple.")

    episodes = []
    for meta in (ROOT / "episodes").glob("*/episode.json"):
        data = json.loads(meta.read_text())
        slug = meta.parent.name
        audio = ROOT / "docs" / "audio" / f"{slug}.mp3"
        if data.get("approved") is True and audio.exists():
            episodes.append((datetime.fromisoformat(data["date"]), slug, data, audio))

    for date, slug, data, audio in sorted(episodes, reverse=True, key=lambda e: e[:2]):
        item = add(channel, "item")
        url = f"{site}/audio/{slug}.mp3"
        text = f"{data['description']}\n\n{config['ai_disclosure']}"
        if data.get("sources"):
            text += "\n\nSources:\n" + "\n".join(data["sources"])
        add(item, "title", data["title"])
        add(item, "description", text)
        add(item, "guid", f"abidin-{slug}", isPermaLink="false")
        add(item, "pubDate", format_datetime(date))
        add(item, "enclosure", url=url, length=str(audio.stat().st_size), type="audio/mpeg")
        add(item, f"{{{ITUNES}}}duration", duration(audio))
        add(item, f"{{{ITUNES}}}episodeType", data.get("episode_type", "full"))

    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    ET.indent(rss)
    ET.ElementTree(rss).write(docs / "feed.xml", encoding="utf-8", xml_declaration=True)
    print(f"docs/feed.xml dibuat: {len(episodes)} episode.")


if __name__ == "__main__":
    main()
