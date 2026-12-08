# Untold Earth – Stories Beyond History

Alur: riset AI → cek fakta manual → voice over (KittenTTS) → RSS feed → GitHub Pages.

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

## Episode harian otomatis (draf dulu, Anda setujui)

Workflow *Draf episode harian (riset AI)* berjalan tiap hari pukul 05:00 WIB. Ia memakai Claude API dengan pencarian web untuk meriset satu topik (urutan dari `topics.txt`, lalu topik baru pilihan AI), menulis `script.txt` dan `episode.json` dengan `"approved": false`, lalu membuka sebuah issue sebagai pemberitahuan.

Setup sekali saja:
1. Buat API key di console.anthropic.com (akun API berbayar terpisah dari paket Claude gratis), lalu simpan di Settings > Secrets and variables > Actions > Secret baru bernama `ANTHROPIC_API_KEY`.
2. Pastikan Settings > Actions > General > Workflow permissions diset ke Read and write.

Alur harian: baca draf dan sumbernya, ubah `approved` menjadi true, jalankan workflow *Buat dan terbitkan episode*, unduh MP3, unggah ke RSS.com.

Biaya perkiraan (belum terukur): sekitar 0,3 USD per episode dengan Claude Sonnet 5.5 dan 10 pencarian web. Pantau di console.anthropic.com. Maksimal 3 draf menunggu; setelah itu pembuatan draf berhenti sampai Anda menyetujui atau menghapusnya. Naskah AI tetap bisa keliru, jadi cek tiap klaim terhadap sumbernya sebelum menyetujui.

## Distribusi

Alamat feed: `https://06051gmbdg-prog.github.io/RSS-podcast-abidin/feed.xml`

Daftarkan sekali di Spotify for Creators, Apple Podcasts Connect, dan Amazon Music
for Podcasters. Episode berikutnya terbaca otomatis dari feed.

## Suara dan lisensi

- Mesin: [KittenTTS](https://github.com/KittenML/KittenTTS), dijalankan langsung di
  GitHub Actions (hanya bahasa Inggris). VoiceStudio tidak lagi dipakai karena image
  Docker publiknya menolak unduhan (403) pada 7 Desember 2026.
- Model card menyebut Apache-2.0. Periksa sendiri sebelum monetisasi.
- Suara dipilih di `config.json` (`expr-voice-2-m` sampai `expr-voice-5-m`).

## Batasan

- GitHub Pages: situs maksimal sekitar 1 GB dan bandwidth lunak 100 GB per bulan.
  Dengan MP3 96 kbps (±7 MB per 10 menit), cukup untuk sekitar 140 episode.
  Jika audiens membesar, pindahkan audio ke hosting podcast atau object storage.
- Riset AI masih manual (tempel prompt); belum memakai API model bahasa.
