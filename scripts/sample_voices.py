#!/usr/bin/env python3
"""Buat contoh suara laki-laki agar bisa dibandingkan sebelum dipakai."""
from tts import ROOT, check_licence, load_model, render

TEXT = ("Welcome to Untold Earth, Stories Beyond History, by Abidin. "
        "Beneath the sand, some questions are still waiting for an answer.")

check_licence()
model = load_model()
(ROOT / "samples").mkdir(exist_ok=True)
for number in (2, 3, 4, 5):
    voice = f"expr-voice-{number}-m"
    render(model, TEXT, voice, 0.95, ROOT / "samples" / f"{voice}.mp3", label=f"{voice} ")
