#!/usr/bin/env python3
"""Ubah episodes/<slug>/script.txt menjadi docs/audio/<slug>.mp3 lewat API VoiceStudio."""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")
KEY = os.environ.get("OMNIVOICE_API_KEY", "")
MAX_CHARS = 1200


def call(path, payload=None):
    headers = {"Content-Type": "application/json"}
    if KEY:
        headers["Authorization"] = f"Bearer {KEY}"
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(BASE + path, data=data, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=900) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        sys.exit(f"VoiceStudio {path} gagal ({error.code}): {error.read().decode(errors='replace')[:800]}")


def check_licence():
    """Lisensi model hanya disetujui jika pemilik repo menuliskan nama modelnya sendiri."""
    repo = os.environ.get("MODEL_REPO", "")
    if not repo:
        return
    state = json.loads(call(f"/models/licenses/acceptance/{repo}"))
    if not state.get("required") or state.get("accepted"):
        return
    if os.environ.get("ACCEPT_MODEL_LICENSE", "") != repo:
        sys.exit(f"Lisensi model {repo} belum Anda setujui. Baca model card-nya, lalu buat "
                 f"repository variable ACCEPT_MODEL_LICENSE berisi {repo}. Lihat README.")
    call("/models/licenses/accept",
         {"repo_id": repo, "fingerprint": state["fingerprint"], "accepted": True})


def chunks(text):
    """Potong per paragraf, lalu per kalimat, lalu per kata bila masih terlalu panjang."""
    for paragraph in filter(None, (p.strip() for p in re.split(r"\n\s*\n", text))):
        current = ""
        for sentence in re.split(r"(?<=[.!?])\s+", " ".join(paragraph.split())):
            words = [sentence] if len(sentence) <= MAX_CHARS else sentence.split()
            for piece in words:
                if current and len(current) + len(piece) + 1 > MAX_CHARS:
                    yield current
                    current = ""
                current = f"{current} {piece}".strip()
        if current:
            yield current


def main(slug):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", slug):
        sys.exit("Nama episode hanya boleh huruf kecil, angka, dan tanda hubung.")
    folder = ROOT / "episodes" / slug
    config = json.loads((ROOT / "config.json").read_text())
    episode = json.loads((folder / "episode.json").read_text())
    if episode.get("approved") is not True:
        sys.exit(f"{slug} belum disetujui. Cek fakta, lalu set \"approved\": true.")
    if episode.get("episode_type", "full") == "full" and not episode.get("sources"):
        sys.exit(f"{slug} belum punya daftar sumber.")
    script = (folder / "script.txt").read_text().strip()
    if not script:
        sys.exit("script.txt kosong.")
    check_licence()

    parts = list(chunks(config["ai_disclosure"] + "\n\n" + script))
    output = ROOT / "docs" / "audio" / f"{slug}.mp3"
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        names = []
        for number, text in enumerate(parts):
            print(f"Suara {number + 1}/{len(parts)}", flush=True)
            audio = call("/v1/audio/speech", {**config["tts"], "input": text, "response_format": "wav"})
            path = Path(temp) / f"{number:04}.wav"
            path.write_bytes(audio)
            names.append(f"file '{path}'")
        listing = Path(temp) / "list.txt"
        listing.write_text("\n".join(names))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                        "-i", str(listing), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "44100", "-ac", "1", "-b:a", "96k", str(output)], check=True)
    print(f"Selesai: {output.relative_to(ROOT)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pakai: python scripts/tts.py <nama-folder-episode>")
    main(sys.argv[1])
