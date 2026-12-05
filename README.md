# Untold Earth – Stories Beyond History

Alur: riset AI → cek fakta manual → voice over (VoiceStudio) → RSS feed → GitHub Pages.

## Setup sekali saja

1. **Settings → Pages → Source: GitHub Actions.**
2. Baca model card suara: https://huggingface.co/KittenML/kitten-tts-mini-0.8
   Jika Anda setuju, buat **Settings → Secrets and variables → Actions → Variables**:
   `ACCEPT_MODEL_LICENSE` = `KittenML/kitten-tts-mini-0.8`
3. Isi `email` di `config.json` (akan terlihat publik di feed).
4. Ganti `docs/cover.jpg` bila punya cover sendiri (persegi, 1400–3000 px).

## Setiap episode

1. Buat naskah dengan `prompts/riset.md`, simpan di `episodes/001-judul/`
   (`script.txt` dan `episode.json`).
2. Cek fakta dan sumber, ubah `"approved": true`, commit.
3. **Actions → Buat dan terbitkan episode → Run workflow**, isi nama folder.
4. Dengarkan hasilnya di `https://06051gmbdg-prog.github.io/RSS-podcast-abidin/audio/<nama-folder>.mp3`.

Mulai dengan `000-trailer`.

## Distribusi

Alamat feed: `https://06051gmbdg-prog.github.io/RSS-podcast-abidin/feed.xml`

Daftarkan sekali di Spotify for Creators, Apple Podcasts Connect, dan Amazon Music
for Podcasters. Episode berikutnya terbaca otomatis dari feed.

## Suara dan lisensi

- Mesin: [VoiceStudio](https://github.com/debpalash/VoiceStudio) (AGPL-3.0), dijalankan
  dari image resminya tanpa modifikasi.
- Model: KittenTTS (hanya bahasa Inggris). Model card menyebut Apache-2.0, tetapi
  VoiceStudio menandai status komersialnya **belum ditinjau**. Periksa sendiri sebelum monetisasi.
- Model bawaan VoiceStudio (OmniVoice) berbobot **CC-BY-NC (non-komersial)**; jangan
  dipakai untuk podcast yang dimonetisasi.
- Suara pilihan ada di `config.json` (`expr-voice-2-m` s.d. `expr-voice-5-f`).

## Batasan

- GitHub Pages: situs maksimal sekitar 1 GB dan bandwidth lunak 100 GB per bulan.
  Dengan MP3 96 kbps (±7 MB per 10 menit), cukup untuk sekitar 140 episode.
  Jika audiens membesar, pindahkan audio ke hosting podcast atau object storage.
- Riset AI masih manual (tempel prompt); belum memakai API model bahasa.
