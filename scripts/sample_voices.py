#!/usr/bin/env python3
"""Buat contoh suara laki-laki agar bisa dibandingkan sebelum dipakai."""
from pathlib import Path

from tts import ROOT, call, check_licence

TEXT = ("Welcome to Untold Earth, Stories Beyond History, by Abidin. "
        "Beneath the sand, some questions are still waiting for an answer.")

check_licence()
folder = ROOT / "samples"
folder.mkdir(exist_ok=True)
for number in (2, 3, 4, 5):
    voice = f"expr-voice-{number}-m"
    audio = call("/v1/audio/speech", {"model": "kittentts", "voice": voice, "input": TEXT,
                                      "speed": 0.95, "response_format": "mp3"})
    (folder / f"{voice}.mp3").write_bytes(audio)
    print(voice)
