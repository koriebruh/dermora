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

- [ ] Putuskan kategori (default: **A. Sistem Pakar**)
- [ ] Pastikan bukan tugas lama yang sama persis (kalau lanjutan tugas lama, wajib ada peningkatan signifikan)

---

## 2. Standar teknis minimum (pilih sesuai kategori)

### Kalau A. Sistem Pakar
- [ ] ≥ **10 fakta/gejala** (contoh: komedo terbuka, komedo tertutup, benjolan merah, bernanah, nyeri saat disentuh, benjolan dalam/keras, kulit berminyak, gatal, muncul saat haid, area dahi/dagu/punggung, dll.)
- [ ] ≥ **10 aturan** IF–THEN
- [ ] ≥ **5 kesimpulan** (contoh: blackhead, whitehead, papula, pustula, nodul, kista, fungal acne)
- [ ] **2 mekanisme penalaran** yang saling melengkapi (mis. Forward Chaining + Certainty Factor), atau 1 metode dengan pengembangan substantif
- [ ] Tampilkan: **aturan yang aktif**, **langkah inferensi**, dan **hasil**
- [ ] Kalau pakai CF: jelaskan **sumber bobot** (jurnal/pakar/dermatolog) dan **rumus kombinasi** CF

### Kalau E. Computer Vision
- [ ] Minimal 1 tugas pengenalan/deteksi yang terdefinisi jelas
- [ ] Alur: input → prapemrosesan → inferensi → hasil
- [ ] Evaluasi pakai **sampel berlabel** (akurasi/precision/recall/confusion matrix) atau skenario uji yang bisa direproduksi
- [ ] Laporkan **batasan kualitas data** dan **kasus gagal**
- [ ] Cantumkan sumber dataset + lisensi; izin penggunaan foto wajah

---

## 3. Fitur minimum aplikasi (wajib semua)

- [ ] **Beranda / petunjuk** singkat: fungsi aplikasi & cara pakai
- [ ] **Form input / konsultasi** + **validasi input** (mis. gejala kosong, nilai keyakinan di luar range, file bukan gambar)
- [ ] **Modul inti AI** terpisah & jelas di kode (bisa ditunjuk dan dijelaskan)
- [ ] **Halaman hasil** + penjelasan: aturan aktif, perhitungan CF/skor, alasan, keterbatasan
- [ ] **Tombol ulang / konsultasi baru** supaya banyak skenario bisa dites
- [ ] **Disclaimer**: prototipe akademik, bukan pengganti diagnosis dokter (domain kesehatan = berisiko tinggi)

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

- [ ] ≥5 skenario, variasikan: kasus normal, kasus campuran gejala, gejala minim, input tidak valid, kasus ambigu/tidak ada aturan yang cocok
- [ ] Analisis kesalahan & keterbatasan sistem
- [ ] Simpan data/berkas uji di repo kalau perlu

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

- [ ] Nama repo: `uas-ai-nim-nama`
- [ ] `README.md`: deskripsi, metode, cara install, cara jalanin, contoh input
- [ ] File dependensi (`requirements.txt` / `package.json` / dll.)
- [ ] Basis pengetahuan / data / contoh input ikut di repo
- [ ] Repo **public** (atau ZIP yang bisa dibuka dosen)

---

## 7. Laporan PDF (Bahasa Indonesia akademik)

Nama file: `UAS_AI_NIM_NamaLengkap.pdf`. Pakai caption gambar/tabel + sitasi.

- [ ] **Sampul**: judul, nama lengkap, NIM, kelas, prodi, mata kuliah, dosen, tahun akademik
- [ ] **BAB I Pendahuluan**: latar belakang, rumusan masalah, tujuan, manfaat, batasan
- [ ] **BAB II Landasan Teori**: metode AI yang dipakai, alasan pemilihan, referensi sumber pengetahuan/data
- [ ] **BAB III Analisis & Perancangan**: kebutuhan sistem, arsitektur/flowchart, rancangan proses AI, struktur knowledge base, desain UI
- [ ] **BAB IV Implementasi & Pengujian**: lingkungan dev, modul penting + penjelasan, screenshot, tabel ≥5 skenario, hasil, analisis kesalahan/keterbatasan
- [ ] **BAB V Penutup**: kesimpulan (sesuai hasil uji) + saran
- [ ] **Daftar pustaka** + lampiran (aturan lengkap, data, contoh perhitungan CF, cara instalasi)
- [ ] **Pernyataan penggunaan AI generatif**: alat apa, untuk apa, bagian mana yang dibantu

---

## 8. Video presentasi

- [ ] Durasi **7–12 menit**, upload YouTube **Public/Unlisted** (bisa dibuka tanpa minta izin)
- [ ] Isi saran: masalah & tujuan → metode & alasannya → knowledge base → walkthrough kode modul AI → demo aplikasi + beberapa skenario uji → hasil & keterbatasan

---

## 9. Integritas akademik

- [ ] Cantumkan semua sumber: dataset, library, aturan/bobot CF, dokumentasi, karya orang lain
- [ ] Nyatakan penggunaan AI generatif di laporan
- [ ] Pastikan aplikasi **bisa dijalankan** (yang tidak jalan dinilai sesuai kebijakan akademik)
- [ ] Data pribadi / foto orang: ada izin + jelaskan batasan sebagai prototipe

---

## 10. Checklist pengumpulan akhir

- [ ] Link repo GitHub / ZIP
- [ ] PDF laporan
- [ ] Link video YouTube
- [ ] Semua link dicek bisa diakses (mode incognito) dan tetap aktif sampai penilaian selesai
- [ ] Submit lewat Google Form / LMS Mentari sesuai link dosen
