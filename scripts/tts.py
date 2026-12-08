#!/usr/bin/env python3
"""Ubah episodes/<slug>/script.txt menjadi docs/audio/<slug>.mp3 dengan KittenTTS (tanpa VoiceStudio)."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_REPO = os.environ.get("MODEL_REPO", "KittenML/kitten-tts-mini-0.8")
MAX_CHARS = 400
MAX_TOKENS = 512
SAMPLE_RATE = 24000


def check_licence():
    """Model dipakai hanya jika pemilik repo sudah menyetujui lisensinya (variabel ACCEPT_MODEL_LICENSE)."""
    if os.environ.get("ACCEPT_MODEL_LICENSE", "") != MODEL_REPO:
        sys.exit(f"Lisensi model {MODEL_REPO} belum Anda setujui. Baca model card-nya, lalu buat "
                 f"repository variable ACCEPT_MODEL_LICENSE berisi {MODEL_REPO}. Lihat README.")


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


def load_model():
    from kittentts import KittenTTS
    return KittenTTS(MODEL_REPO)


def synthesize(model, text, voice, speed):
    """Satu potongan teks menjadi array audio; potongan terlalu panjang dibelah dua."""
    onnx = getattr(model, "model", None)
    if onnx is None or not callable(getattr(onnx, "generate_single_chunk", None)):
        return [model.generate(text, voice=voice, speed=speed, clean_text=True)]
    try:
        tokens = onnx._prepare_inputs(text, voice, speed)["input_ids"].shape[1]
    except Exception:
        tokens = 0
    words = text.split()
    if tokens > MAX_TOKENS and len(words) > 1:
        half = len(words) // 2
        return (synthesize(model, " ".join(words[:half]), voice, speed)
                + synthesize(model, " ".join(words[half:]), voice, speed))
    return [onnx.generate_single_chunk(text, voice, speed)]


def render(model, text, voice, speed, output, label=""):
    import numpy as np
    import soundfile as sf
    cleaned = text
    onnx = getattr(model, "model", None)
    if callable(getattr(onnx, "preprocessor", None)):
        cleaned = onnx.preprocessor(text)
    parts = list(chunks(cleaned))
    if not parts:
        sys.exit("Tidak ada teks yang bisa diucapkan.")
    audio = []
    silence = np.zeros(int(SAMPLE_RATE * 0.35), dtype=np.float32)
    for number, part in enumerate(parts):
        print(f"{label}Suara {number + 1}/{len(parts)}", flush=True)
        for piece in synthesize(model, part, voice, speed):
            audio.append(np.asarray(piece, dtype=np.float32).reshape(-1))
        audio.append(silence)
    with tempfile.TemporaryDirectory() as temp:
        wav = Path(temp) / "narasi.wav"
        sf.write(wav, np.concatenate(audio), SAMPLE_RATE)
        output.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav),
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-ar", "44100", "-ac", "1", "-b:a", "96k", str(output)], check=True)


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
    output = ROOT / "docs" / "audio" / f"{slug}.mp3"
    render(load_model(), config["ai_disclosure"] + "\n\n" + script,
           config["tts"]["voice"], float(config["tts"].get("speed", 1.0)), output)
    print(f"Selesai: {output.relative_to(ROOT)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pakai: python scripts/tts.py <nama-folder-episode>")
    main(sys.argv[1])
