# TASKS — UAS Kecerdasan Buatan: Proyek Aplikasi Cerdas

Sumber: `Penugasan_UAS_Kecerdasan_Buatan_Proyek_Aplikasi_Cerdas.pdf` (UNPAM, Fakultas Ilmu Komputer).
Individu, 100 poin. Tenggat & link pengumpulan: tunggu pengumuman dosen.

---

## 0. Ringkasan inti

Bikin **aplikasi yang jalan** dengan **proses AI nyata** (bukan cuma bungkus API ChatGPT/Gemini), yang menunjukkan alur
**input → proses/penalaran AI → output yang bisa dijelaskan**. Kumpulkan 4 hal:

1. Source code (GitHub, repo `uas-ai-nim-nama`) + README
2. Laporan PDF (`UAS_AI_NIM_NamaLengkap.pdf`)
3. Video YouTube 7–12 menit (Public/Unlisted)
4. Tabel ≥5 skenario uji (di dalam laporan)

---

## 1. Tentukan topik & kategori

Folder ini `acne-ml`, jadi asumsi topik = **jerawat / acne**. Dua opsi yang cocok:

| Opsi | Kategori | Isi | Catatan |
|---|---|---|---|
| **Rekomendasi** | **A. Sistem Pakar** | Diagnosis jenis jerawat dari gejala + rekomendasi perawatan, Forward Chaining + Certainty Factor | Kategori A–D **diprioritaskan** dosen. Lebih aman, tanpa dataset gambar. |
| Alternatif | E. Computer Vision | Klasifikasi/deteksi jerawat dari foto wajah | Boleh, tapi wajib evaluasi dengan data berlabel, izin data foto orang, dan risiko overlap dengan mata kuliah ML/PCD. |
| Kombinasi | A + E | CV deteksi jenis lesi → jadi fakta input sistem pakar | Paling kuat nilainya, paling berat kerjanya. |

- [x] Putuskan kategori → **A + E (kombinasi)**: computer vision mendeteksi lesi, hasilnya jadi fakta sistem pakar
- [x] Pastikan bukan tugas lama yang sama persis (proyek baru, dibangun dari nol)

---

## 2. Standar teknis minimum (pilih sesuai kategori)

### Kalau A. Sistem Pakar
- [x] ≥ **10 fakta/gejala** → 24 fakta (`app/expert/knowledge_base.json`) (contoh: komedo terbuka, komedo tertutup, benjolan merah, bernanah, nyeri saat disentuh, benjolan dalam/keras, kulit berminyak, gatal, muncul saat haid, area dahi/dagu/punggung, dll.)
- [x] ≥ **10 aturan** IF–THEN → 38 aturan
- [x] ≥ **5 kesimpulan** → 13 kesimpulan (K01–K13) (contoh: blackhead, whitehead, papula, pustula, nodul, kista, fungal acne)
- [x] **2 mekanisme penalaran** → Forward Chaining + Certainty Factor (`app/expert/engine.py`) yang saling melengkapi (mis. Forward Chaining + Certainty Factor), atau 1 metode dengan pengembangan substantif
- [x] Tampilkan: **aturan yang aktif**, **langkah inferensi**, dan **hasil** (halaman hasil, bagian "Detail teknis")
- [x] Kalau pakai CF: jelaskan **sumber bobot** (8 sumber: AAD 2016/2024, DermNet, Hayashi 2008; README "Referensi basis pengetahuan") (jurnal/pakar/dermatolog) dan **rumus kombinasi** CF

### Kalau E. Computer Vision
- [x] Minimal 1 tugas pengenalan/deteksi yang terdefinisi jelas → YOLO11s deteksi lesi + EfficientNet-B0 jenis jerawat
- [x] Alur: input → prapemrosesan → inferensi → hasil (`app/vision/pipeline.py`, runtime ONNX)
- [x] Evaluasi pakai **sampel berlabel** (mAP50 0,339 ACNE04 / 0,623 osman; QWK keparahan 0,865; README "Hasil") (akurasi/precision/recall/confusion matrix) atau skenario uji yang bisa direproduksi
- [x] Laporkan **batasan kualitas data** dan **kasus gagal** (README "Keterbatasan data")
- [x] Cantumkan sumber dataset + lisensi; izin penggunaan foto wajah (README "Data yang dipakai"; wajah contoh di web buatan AI)

---

## 3. Fitur minimum aplikasi (wajib semua)

- [x] **Beranda / petunjuk** singkat: fungsi aplikasi & cara pakai
- [x] **Form input / konsultasi** + **validasi input** (foto: tipe, ukuran, resolusi; kuesioner wajib; persetujuan) (mis. gejala kosong, nilai keyakinan di luar range, file bukan gambar)
- [x] **Modul inti AI** terpisah & jelas di kode (`app/vision`, `app/expert`, `app/recommend`) (bisa ditunjuk dan dijelaskan)
- [x] **Halaman hasil** + penjelasan: aturan aktif, perhitungan CF/skor, alasan, keterbatasan
- [x] **Tombol ulang / konsultasi baru** (Ubah jawaban, Analisis ulang) supaya banyak skenario bisa dites
- [x] **Disclaimer**: bukan diagnosis medis, bukan pengganti dokter kulit (di hasil, konsultasi, footer, FAQ; kredit UAS di halaman Tentang) (domain kesehatan = berisiko tinggi)

Ketentuan umum:
- Bahasa/platform bebas (Python/PHP/JS/Java; web/desktop)
- Boleh pakai framework/library, tapi alasan metode & tahapan AI wajib dijelaskan
- **Dilarang** cuma bungkus API AI tanpa logika sendiri
- Semua kode harus bisa kamu jelaskan sendiri (dosen bisa minta demo/verifikasi lisan)

---

## 4. Pengujian (wajib ≥ 5 skenario)

Tabel per skenario berisi:

| No | Input | Hasil yang diharapkan | Hasil aktual | Analisis kesesuaian |
|---|---|---|---|---|

- [x] ≥5 skenario, variasikan → 10 skenario, 10/10 sesuai (`scripts/run_scenarios.py`, `results/scenarios/scenarios.md`): kasus normal, kasus campuran gejala, gejala minim, input tidak valid, kasus ambigu/tidak ada aturan yang cocok
- [x] Analisis kesalahan & keterbatasan sistem (README + halaman Tentang "yang masih kurang")
- [x] Simpan data/berkas uji di repo (skenario, hasil evaluasi; foto wajah dataset tidak di-commit)

---

## 5. Rencana kerja 4 minggu

| Minggu | Kerjaan | Output |
|---|---|---|
| 1 | Topik, analisis masalah, pilih metode, desain sistem, susun basis pengetahuan (gejala, aturan, bobot CF + sumbernya) | Rancangan fitur, flowchart/arsitektur, knowledge base |
| 2 | Bikin modul inti AI + aplikasi | Versi aplikasi yang bisa dijalankan |
| 3 | Validasi, pengujian, rapikan UI & logika | Hasil uji ≥5 skenario |
| 4 | Dokumentasi, laporan, rekam video | Source final, PDF, video |

---

## 6. Repository GitHub

- [x] Nama repo → `dermora` (https://github.com/koriebruh/dermora). Kalau dosen wajib format `uas-ai-nim-nama`, rename lewat Settings GitHub
- [x] `README.md`: deskripsi, metode, cara install, cara jalanin, contoh input
- [x] File dependensi (`pyproject.toml` + `uv.lock`; `requirements.txt` untuk runtime/Vercel) (`requirements.txt` / `package.json` / dll.)
- [x] Basis pengetahuan / data / contoh input ikut di repo (bobot model tidak, karena lisensi ACNE04)
- [x] Repo **public** (atau ZIP yang bisa dibuka dosen)

---

## 7. Laporan PDF (Bahasa Indonesia akademik)

Nama file: `UAS_AI_NIM_NamaLengkap.pdf`. Pakai caption gambar/tabel + sitasi.

- [x] **Sampul**: judul, nama lengkap, NIM, kelas, prodi, mata kuliah, dosen, tahun akademik (data diri di `docs/laporan/src/00_meta.local.yaml`, tidak di-commit) + logo UNPAM
- [x] **BAB I Pendahuluan**: latar belakang, rumusan masalah, tujuan, manfaat, batasan
- [x] **BAB II Landasan Teori**: metode AI yang dipakai, alasan pemilihan, referensi sumber pengetahuan/data
- [x] **BAB III Analisis & Perancangan**: kebutuhan sistem, arsitektur/flowchart, rancangan proses AI, struktur knowledge base, desain UI
- [x] **BAB IV Implementasi & Pengujian**: lingkungan dev, modul penting + penjelasan, screenshot, tabel ≥5 skenario, hasil, analisis kesalahan/keterbatasan
- [x] **BAB V Penutup**: kesimpulan (sesuai hasil uji) + saran
- [x] **Daftar pustaka** + lampiran (aturan lengkap, data, contoh perhitungan CF, cara instalasi)
- [x] **Pernyataan penggunaan AI generatif**: alat apa, untuk apa, bagian mana yang dibantu

---

## 8. Video presentasi

- [x] Durasi **7–12 menit** → video 7:35 selesai ([Release v1.0](https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4))
- [ ] Upload YouTube **Public/Unlisted** (bisa dibuka tanpa minta izin) — *diurus Syahwa*
- [x] Isi saran: masalah & tujuan → metode & alasannya → knowledge base → walkthrough kode modul AI → demo aplikasi + beberapa skenario uji → hasil & keterbatasan (naskah: `video/NARASI.md`)

---

## 9. Integritas akademik

- [x] Cantumkan semua sumber: dataset, library, aturan/bobot CF, dokumentasi, karya orang lain
- [x] Nyatakan penggunaan AI generatif di laporan
- [x] Pastikan aplikasi **bisa dijalankan** (pytest 153 lulus; E2E 45/45 di lokal dan langsung di production https://dermora-rho.vercel.app) (yang tidak jalan dinilai sesuai kebijakan akademik)
- [x] Data pribadi / foto orang: foto diproses di memori dan tidak disimpan; wajah contoh buatan AI; foto dataset tidak ditampilkan

---

## 10. Checklist pengumpulan akhir

- [x] Link repo GitHub → https://github.com/koriebruh/dermora
- [x] PDF laporan → `docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.pdf` (106 halaman; build ulang dengan `make report` setelah ada link video)
- [ ] Link video YouTube
- [ ] Semua link dicek bisa diakses (mode incognito) dan tetap aktif sampai penilaian selesai
- [ ] Submit lewat Google Form / LMS Mentari sesuai link dosen

---

## 11. Status per 27 Nov 2026

Sudah jadi (web **Dermora**, AI konsultasi **Dr. Lumi**):
- Analisis foto: kamera dengan panduan oval + cek rambut di dahi, atau upload; deteksi YOLO11s + klasifikasi EfficientNet-B0 (ONNX), filter rambut/latar/mata/bibir
- Sistem pakar Forward Chaining + CF, rekomendasi bahan aktif dan produk, rutinitas pagi/malam
- Katalog 2.734 produk Indonesia, filter bahan/kategori, logo resmi BPOM (1.660 produk) dan Halal (848) hanya dari data resmi, detail produk
- Kamus bahan aktif (klaim divalidasi ke AAD/DermNet/BPOM, tabel di README), section pemula
- Konsultasi Dr. Lumi (DeepSeek via API kompatibel OpenAI) + tool dari data aplikasi + server MCP `/mcp`; riwayat chat ditandatangani HMAC
- Dua bahasa (ID/EN), desain pastel dengan ilustrasi buatan ChatGPT, versi HP
- Tes: pytest 133, skenario 10/10, E2E browser 45/45

Belum:
- [x] Deploy publik → https://dermora-rho.vercel.app (E2E 45/45 langsung ke production)
- [x] Tes dengan kamera asli: dicoba di HP lewat https://dermora-rho.vercel.app, aman
- [x] Laporan PDF (bagian 7): 106 halaman, BAB I–V + lampiran, sampul dan data diri sudah terisi (`docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.pdf`). Tinggal tambah link YouTube (bagian 15)
- [x] Video presentasi (bagian 8) → 7:35 dengan narasi, di [Release v1.0](https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4); tinggal upload ke YouTube — *diurus Syahwa*
- [ ] Pengumpulan (bagian 10)

---

## 12. Deploy ke Vercel (nanti malam)

Prasyarat: `api.vercel.com` harus bisa diakses (dari jaringan sekarang timeout; pakai VPN sistem atau jaringan lain).

- [x] Cek `curl -I https://api.vercel.com` bukan timeout, lalu `vercel whoami`
- [x] Buat Postgres Neon lewat Vercel Marketplace, ambil `DATABASE_URL`
- [x] Salin data: `products`, `product_links`, `brand_stores`, `product_registrations` dari Postgres lokal (`pg_dump --data-only` → `psql`)
- [x] Environment variable di Vercel: `DATABASE_URL`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEYS`, `CONSULT_SECRET` (jangan pakai nilai lokal yang sama untuk secret baru), opsional `MCP_ALLOWED_HOSTS`
- [x] `.vercelignore` (allowlist: hanya `app/`, dependensi, `vercel.json`; `.env` dan `data/` tidak ikut) + `vercel.json` (`maxDuration` 60, model ONNX/MediaPipe ikut lewat `includeFiles`). Deploy wajib lewat CLI, bukan dari Git, karena model di-gitignore
- [x] Memori fungsi 2 GB (1 vCPU): sudah default Vercel untuk semua paket (Hobby tidak bisa diubah), tidak perlu diatur
- [x] `vercel deploy` (preview) → cek semua halaman, analisis foto, chat, katalog, detail produk
- [x] `vercel deploy --prod`
- [x] Ganti domain/teks bila perlu, cek HTTPS (kamera butuh HTTPS)
- Catatan: rate limit di kode berlaku per instance; batas global lewat Vercel Firewall (bagian 13)

---

## 13. Keamanan (audit 27 Nov 2026)

Sudah dicek dan aman:
- [x] Tidak ada rahasia di git (`.env` tidak pernah ter-commit; hanya placeholder di `.env.example`)
- [x] SQL pakai parameter (tidak ada SQL injection); tidak ada server yang mengambil URL dari input (tidak ada SSRF)
- [x] Template auto-escape; data ditampilkan lewat `textContent`, bukan `innerHTML`
- [x] Foto tidak disimpan; foto dataset dan bobot model tidak ada di repo publik
- [x] Riwayat chat Dr. Lumi ditandatangani HMAC (tidak bisa dipalsukan), ringkasan analisis bertipe ketat
- [x] Resize gambar tidak lagi memakan memori sebesar foto masuk (36 MP: 51 MB)

Diperbaiki sebelum deploy (selesai, dites: pytest 151, E2E 45/45 dengan CSP aktif):
- [x] Allow-list link chat hanya dari URL produk asli (bukan teks hasil tool) — HIGH
- [x] `CONSULT_SECRET` wajib ada di Vercel (tanpa itu chat putus antar-instance) — HIGH
- [x] Rate limit berdasarkan IP asli (`x-forwarded-for`) + batas waktu dan percobaan kunci LLM — HIGH
- [x] Header keamanan: CSP, anti-clickjacking, nosniff, Referrer-Policy, Permissions-Policy (kamera hanya situs sendiri), HSTS — HIGH
- [x] Batas gambar 16 MP + decode di thread terpisah; foto diperkecil di browser ke 1600 px (batas body Vercel 4,5 MB)
- [x] Perbaikan kecil: cookie `Secure`/`HttpOnly`, Content-Length tidak valid → 400, cache API produk, timeout koneksi DB, cek protokol link

Saat deploy (pengaturan di Vercel, bukan kode):
- [x] Rate limit: memakai rate limit di kode (per instance); aturan Vercel Firewall tidak dipasang (diputuskan cukup)
- [x] Batas pengeluaran LLM: dilewati (diputuskan tidak perlu); panggilan LLM sudah dibatasi di kode (timeout 20 dtk, maks 2 kunci, 12 pertanyaan/menit per IP)
- [x] `MCP_ALLOWED_HOSTS` dibiarkan kosong: `/mcp` hanya untuk lokal (di production menjawab 421)
- [x] Jangan set `ACNE_FAKE` (mode demo developer)
- [x] Buka `/analisis` di browser setelah deploy: kamera dan model MediaPipe harus tetap jalan dengan CSP

---

## 14. Perkakas

- [x] `Makefile` di root: install, db, dev, test, scenarios, e2e/e2e-prod, css, report, check-images, bpom, deploy, video-record/video-render (`make` untuk daftar lengkap)

---

## 15. Serah terima — sisa yang diurus Syahwa

Semua bagian teknis sudah selesai: aplikasi online, kode di GitHub, laporan PDF, dan video. Sisanya administrasi:

1. **Upload video ke YouTube** (Public atau Unlisted): unduh dari [Release v1.0](https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4). Judul dan deskripsi bisa
   memakai paragraf pembuka README; isi naskah ada di `video/NARASI.md`.
2. **Masukkan link YouTube ke laporan**: isi `tautan_video` di `docs/laporan/src/00_meta.local.yaml`, jalankan
   `make report`, lalu salin `docs/laporan/out/UAS_AI_241011402529_SyahwaRahmaAndini.pdf` ke `docs/laporan/` (atau
   minta bantuan untuk langkah ini).
3. **ZIP (bila diminta dosen)**: unduh dari GitHub → *Code* → *Download ZIP*. ZIP itu tidak berisi `.env`, data
   wajah, maupun bobot model (sengaja, karena rahasia dan lisensi ACNE04).
4. **Cek semua link di mode incognito**: aplikasi https://dermora-rho.vercel.app, repo
   https://github.com/koriebruh/dermora, video YouTube, PDF laporan.
5. **Kumpulkan** lewat Google Form / LMS Mentari sesuai link dosen.

