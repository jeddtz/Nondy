# Nondy — Exact-Replica UI Component Extractor Skill

**Nondy** adalah **Agent Skill** untuk AI coding assistant (**Antigravity**, **Claude Code**, **Cursor**, **Codex**, **Windsurf**, **Gemini CLI**, dll.) yang memisahkan semua komponen UI dari satu gambar/canvas (`PNG` / `JPG` / `WebP`), membuat kode tiap komponen secara **1:1 persis seperti gambar aslinya** tanpa mengubah desain sedikit pun, memverifikasi kemiripan piksel secara otomatis (`SSIM` + `ΔE` heatmap), serta melaporkan **font** dan **palet warna** lengkap di setiap komponen.

---

## Quick Install (`npx`)

Install langsung dari GitHub menggunakan CLI [`skills`](https://github.com/vercel-labs/skills):

```bash
npx skills add jeddtz/Nondy
```

Atau install secara global (aktif di semua project di komputer Anda):

```bash
npx skills add jeddtz/Nondy -g
```

Atau pilih spesifik skill `nondy`:

```bash
npx skills add jeddtz/Nondy --skill nondy
```

---

## Fitur Utama

1. **Segmentasi Komponen Presisi (OpenCV + CIELAB Edge Gradient)**
   Mendeteksi setiap card, widget, toolbar, input, maupun toggle pada canvas secara otomatis, memangkas *halo* bayangan secara cerdas tanpa memotong border komponen, dan menyimpan potongan lossless `original.png`.
2. **Zero-Modification ("Copy-Paste" Mandate)**
   AI dilarang mengubah teks, bahasa/aksara, urutan elemen, proporsi, ikon, maupun menebak warna dari palet Tailwind. Semua angka posisi (`x, y, w, h`), radius sudut, dan warna diambil langsung dari piksel gambar.
3. **Forensic Pixel Measurement & Tracing (`measure.py`, `colors.py`, `trace.py`)**
   - Mengukur warna permukaan solid (bebas noise anti-aliasing) & warna tinta teks (`HEX`, `RGB`, `HSL`).
   - Menghasilkan gambar penggaris koordinat piksel (`ruler.png`) dan *zoom* 10× bergrid 1px (`trace.py --zoom`) agar ikon SVG & huruf kecil terukur presisi.
   - Membaca papan *dot-matrix* (`trace.py --grid`) dan menjiplak kurva grafik/sparkline ke `<svg><path>` (`trace.py --curve`) langsung dari piksel.
   - Mengekstrak foto, potret, avatar, dan logo secara lossless (`extract_asset.py`), termasuk fitur *stroke-aware inpainting* untuk memisahkan foto latar belakang dari teks HTML hidup di atasnya.
4. **Dual Code Output (`HTML/CSS` + `React TSX`)**
   Setiap komponen menghasilkan `index.html`, `styles.css` (terisolasi dengan CSS variables terukur), dan `Component.tsx` dengan struktur DOM yang 100% identik.
5. **Automated Visual Verification Loop (Playwright + SSIM + CIELAB ΔE)**
   Me-render setiap `index.html` di headless Chrome/Chromium pada ukuran piksel asli, menghitung skor **SSIM** & **mean ΔE**, serta menghasilkan `compare.png` (*original | render | diff heatmap*) hingga mencapai target kemiripan (`SSIM ≥ 0.95`).
6. **Laporan Font & Warna Lengkap (`REPORT.md`, `design-tokens.json`, Live Gallery)**
   Menyajikan daftar font (nama keluarga font terdekat, alternatif Google Fonts, ketebalan, ukuran `px`, warna, dan tingkat keyakinan) serta palet warna per komponen dan global.

---

## Cara Pakai

Setelah menjalankan `npx skills add jeddtz/Nondy`, cukup lampirkan gambar desain UI (`PNG`/`JPG`) ke AI agent Anda dan berikan prompt seperti:

> *"Pisahkan semua komponen UI dari gambar ini menggunakan skill nondy, buatkan kodenya persis tanpa ada yang berubah, dan beri tahu font serta warna apa saja yang dipakai di setiap komponen."*

Atau dalam Bahasa Inggris:

> *"Use nondy to extract every UI component from this image into exact-replica HTML/CSS and React code, and report all fonts and colors used."*

*(Saat pertama kali dijalankan, skill akan otomatis menyiapkan virtual environment Python lokal di `<SKILL_DIR>/.venv` melalui `scripts/setup_env.py` dan menggunakan Google Chrome/Chromium yang tersedia di sistem).*

---

## Struktur Output yang Dihasilkan

Untuk setiap gambar yang diekstrak, `nondy` menghasilkan struktur berikut di `./ui-extract/<nama-gambar>/`:

```text
ui-extract/<nama-gambar>/
├── REPORT.md                     # Laporan lengkap: daftar komponen, tabel font, tabel warna, skor SSIM
├── design-tokens.json            # Token warna & tipografi global (deduplicated)
├── index.html                    # Galeri interaktif: gambar asli vs live code berdampingan
├── components.json               # Manifest koordinat semua komponen di gambar sumber
├── segments_preview.png          # Preview kotak deteksi pada gambar sumber
└── components/
    ├── 01-next-flight-card/
    │   ├── original.png          # Crop asli lossless (ground truth)
    │   ├── index.html            # Komponen standalone terverifikasi
    │   ├── styles.css            # CSS presisi dengan custom properties warna & font
    │   ├── Component.tsx         # Komponen React TypeScript siap pakai
    │   ├── assets/               # Foto / avatar / logo asli (jika ada)
    │   ├── spec.json             # Spesifikasi font, warna, teks, radius, shadow
    │   ├── score.json            # Skor SSIM, mean ΔE, dan riwayat iterasi
    │   └── compare.png           # Bukti visual: Original | Render | Diff Heatmap
    └── ...
```

---

## Contoh Hasil (Showcase)

Lihat folder [`examples/widgets-showcase/`](./examples/widgets-showcase/) untuk contoh ekstraksi end-to-end dari 11 komponen UI sekaligus (Flight dot-matrix card, Analog clock, Spotify mini player, Creator profile card berbahasa Korea, Frosted glass weather card, Bitcoin sparkline card, Camera bars, Search input, dan Toggle switches).

---

## Struktur Repository

```text
Nondy/
├── skills/
│   └── nondy/
│       ├── SKILL.md                        # Instruksi utama & protokol Zero-Modification untuk AI
│       ├── references/
│       │   ├── fidelity-rules.md           # Aturan ketat replikasi piksel 1:1
│       │   ├── font-identification.md      # Panduan forensik identifikasi font dari piksel
│       │   └── code-templates.md           # Standar output HTML, CSS, React TSX, dan spec.json
│       └── scripts/
│           ├── setup_env.py                # Setup otomatis Python venv + OpenCV + Playwright
│           ├── segment.py                  # Deteksi & crop lossless komponen UI
│           ├── measure.py                  # Pengukuran geometri, radius, warna tinta, & ruler.png
│           ├── colors.py                   # Ekstraksi palet warna solid, titik, & gradien CIELAB
│           ├── trace.py                    # Zoom 1px grid, pembaca dot-matrix, & penjiplak kurva SVG
│           ├── extract_asset.py            # Crop aset foto/logo & stroke-aware clean-plate inpainting
│           ├── rename.py                   # Penamaan folder & manifest komponen
│           ├── render_compare.py           # Verifikasi render headless Chromium + SSIM & ΔE diff
│           └── report.py                   # Generator REPORT.md, design-tokens.json, & galeri HTML
└── examples/
    └── widgets-showcase/                   # Contoh input & output ekstraksi 11 komponen UI
```

## Persyaratan Sistem

- **Python ≥ 3.9** (otomatis membuat `.venv` lokal saat pertama kali dipakai)
- **Google Chrome / Edge / Brave / Chromium** (otomatis terdeteksi; jika belum ada, `setup_env.py` mengunduh Chromium via Playwright)
