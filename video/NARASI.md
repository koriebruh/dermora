# Narasi video Dermora

Dibuat otomatis oleh `node scripts/video/render.mjs timeline` dari `video/remotion/src/narration.json`.
Suara: edge-tts `id-ID-GadisNeural`. Kolom *ucapan* adalah teks yang dibacakan (angka dieja), *teks layar* adalah caption.

Durasi total: 07:35.6

## 00:00.0 · 1. Pembuka

**00:00.0** · Pembuka

- `00:00.2` Halo!
- `00:01.2` Ini Dermora: analisis jerawat wajah, dengan computer vision dan sistem pakar.
- `00:07.5` Proyek UAS Kecerdasan Buatan.

## 00:10.0 · 2. Masalah & tujuan

**00:10.0** · Latar belakang

- `00:10.8` Jerawat sangat umum: sekitar 9,4% populasi dunia.  
  *ucapan:* Jerawat sangat umum: sekitar sembilan koma empat persen populasi dunia.
- `00:16.5` Banyak yang merawatnya sendiri, dengan saran daring yang belum tentu berbasis bukti.
- `00:22.1` Sistem pakar butuh pengguna mengenali jerawatnya, sedangkan deep learning sulit dijelaskan.
- `00:28.5` Dermora menggabungkan keduanya.

**00:31.0** · Tujuan

- `00:31.8` Tujuannya ada tiga.
- `00:33.7` Mengukur akurasi detektor YOLO11s.  
  *ucapan:* Mengukur akurasi detektor YOLO sebelas S.
- `00:37.4` Mengukur kinerja EfficientNet-B0 untuk lima jenis jerawat.  
  *ucapan:* Mengukur kinerja EfficientNet B nol, untuk lima jenis jerawat.
- `00:42.4` Dan menguji kesesuaian sistem pakar, pada skenario uji.

## 00:47.0 · 3. Metode & alasan

**00:47.0** · Metode · Arsitektur

- `00:47.8` Ini arsitekturnya.
- `00:49.8` Di browser, MediaPipe menghitung titik wajah dan segmentasi kulit, langsung di perangkat.
- `00:56.1` Di server, YOLO11s mendeteksi jerawat, karena deteksi satu tahapnya cepat.  
  *ucapan:* Di server, YOLO sebelas S mendeteksi jerawat, karena deteksi satu tahapnya cepat.
- `01:02.5` EfficientNet-B0 menentukan jenisnya: kecil, tapi akurat untuk data yang sedikit.  
  *ucapan:* EfficientNet B nol menentukan jenisnya; kecil, tapi akurat untuk data yang sedikit.
- `01:09.0` Hasilnya jadi fakta untuk forward chaining, dengan Certainty Factor untuk ketidakpastiannya.  
  *ucapan:* Hasilnya jadi fakta untuk forward chaining, dengan Certainty Factor untuk ketidakpastiannya.
- `01:15.6` Kesimpulannya dipetakan ke bahan aktif bersitasi, dan produk.
- `01:20.0` Lalu ada Dr. Lumi, asisten AI pelengkap yang membaca data aplikasi.  
  *ucapan:* Lalu ada Dokter Lumi, asisten AI pelengkap yang membaca data aplikasi.

**01:25.6** · Metode · Alur analisis

- `01:26.3` Kenapa dua tahap?
- `01:27.9` Data berlabel kotak jauh lebih banyak daripada label jenis.
- `01:32.4` 1.674 gambar latih, dibanding sekitar 930 foto berlabel jenis.  
  *ucapan:* Seribu enam ratus tujuh puluh empat gambar latih, dibanding sekitar sembilan ratus tiga puluh foto.

## 01:39.7 · 4. Basis pengetahuan & inferensi

**01:39.7** · Basis pengetahuan

- `01:40.5` Basis pengetahuan: 24 fakta, 38 aturan, dan 13 kesimpulan.  
  *ucapan:* Basis pengetahuannya: dua puluh empat fakta, tiga puluh delapan aturan, dan tiga belas kesimpulan.
- `01:49.0` Faktanya berasal dari computer vision dan kuesioner.

**01:53.0** · Inferensi · Certainty Factor

- `01:53.8` CF premis = nilai terkecil dari premisnya.  
  *ucapan:* CF premis diambil dari nilai terkecil.
- `01:57.2` Lalu dikali CF aturan.
- `01:59.9` Kalau kesimpulan sudah ada, CF digabung: CF1 + CF2 × (1 − CF1).  
  *ucapan:* Kalau kesimpulannya sudah ada, CF digabung dengan rumus MYCIN.
- `02:05.2` Skenario S2: CF H02 naik dari 0,855 ke 0,909, lalu 0,927.  
  *ucapan:* Contoh skenario S dua: CF H nol dua naik sampai nol koma sembilan dua tujuh.
- `02:12.3` Hasil: papulopustular 83,7%, rujuk ke dokter kulit 77,0%.  
  *ucapan:* Hasilnya, papulopustular delapan puluh tiga koma tujuh persen, dan rujuk ke dokter, tujuh puluh tujuh persen.

## 02:21.2 · 5. Walkthrough kode

**02:21.2** · Kode · Mesin inferensi

- `02:22.0` Ini fungsi forward_chain.  
  *ucapan:* Ini fungsi forward chain.
- `02:24.1` CF premis: minimum dari semua premis.
- `02:28.0` Dikali CF aturan, jadi CF hasil.
- `02:32.1` Kesimpulan baru, disimpan ke memori kerja.
- `02:35.7` Kalau sudah ada, digabung lewat combine.

**02:39.3** · Kode · Filter non-kulit

- `02:40.1` Ini filter non-kulit, dengan mask segmentasi MediaPipe.  
  *ucapan:* Ini filter non kulit, dengan mask MediaPipe.
- `02:43.9` Piksel tiap kategori di dalam kotak dihitung.
- `02:47.3` Kotak dipertahankan kalau minimal 70%-nya kulit.  
  *ucapan:* Kotak dipertahankan, kalau minimal tujuh puluh persennya kulit.
- `02:52.1` Kalau tidak, misalnya rambut, kotaknya dibuang.
- `02:56.3` Keparahan Hayashi memakai sisi wajah dengan jerawat terbanyak.

## 03:00.6 · 6. Demo

**03:00.6** · Demo · Beranda (`01_beranda.mp4` 0–3.2 s, 0.96×)

- `03:01.4` Sekarang, demonya.

**03:03.7** · Demo · Beranda (`01_beranda.mp4` 11.6–24 s, 1.33×)

- `03:04.1` Demo interaktif ini memakai hasil asli model.
- `03:07.8` Tiap kotak bisa diklik, untuk melihat jenis dan probabilitasnya.

**03:12.7** · Demo · Beranda (`01_beranda.mp4` 24–32.6 s, 2.10×)

- `03:13.2` Hasilnya juga bisa disaring per jenis.

**03:16.6** · Demo · Beranda (`01_beranda.mp4` 46.3–68.8 s, 2.66×)

- `03:17.0` Ada simulator keparahan, berdasarkan kriteria Hayashi.
- `03:21.7` Makin banyak jerawat, makin parah.

**03:24.8** · Demo · Beranda (`01_beranda.mp4` 68.8–83.5 s, 1.93×)

- `03:25.2` Dan kalkulator Certainty Factor, untuk melihat dua aturan digabung jadi satu keyakinan.

**03:31.8** · Demo · Analisis foto (`02_analisis_upload.mp4` 0–4.7 s, 1.04×)

- `03:32.6` Bisa lewat kamera, atau unggah foto.

**03:36.0** · Demo · Analisis foto (`02_analisis_upload.mp4` 4.7–9.7 s, 1.58×)

- `03:36.5` Foto diproses di browser.

**03:38.9** · Demo · Analisis foto (`02_analisis_upload.mp4` 16.7–22.4 s, 1.50×)

- `03:39.4` MediaPipe menemukan wajahnya.

**03:42.5** · Demo · Analisis foto (`02_analisis_upload.mp4` 22.4–48 s, 3.38×)

- `03:42.9` Lalu 14 pertanyaan singkat tentang kulit.  
  *ucapan:* Lalu empat belas pertanyaan singkat tentang kulit.
- `03:46.3` Jawabannya jadi fakta untuk sistem pakar.

**03:49.8** · Demo · Analisis foto (`02_analisis_upload.mp4` 48–58.4 s, 1.50×)

- `03:50.2` Fotonya tidak disimpan.
- `03:52.5` Dalam beberapa detik, hasilnya keluar.

**03:56.1** · Demo · Hasil analisis (`03_hasil.mp4` 0–7.6 s, 0.92×)

- `03:56.9` Ringkasannya: 8 jerawat, keparahan ringan.  
  *ucapan:* Ringkasannya: delapan jerawat, keparahan ringan.
- `04:01.2` Lengkap dengan kesimpulan utamanya.

**04:04.1** · Demo · Hasil analisis (`03_hasil.mp4` 7.6–20.9 s, 1.25×)

- `04:04.5` Di peta jerawat, setiap kotak bisa diklik.
- `04:08.0` Muncul jenisnya, probabilitas tiap kelas, dan keyakinan deteksinya.

**04:14.4** · Demo · Hasil analisis (`03_hasil.mp4` 20.9–36.9 s, 1.85×)

- `04:14.9` Ada jumlah per jenis dan per zona.
- `04:17.8` Lalu bahan aktif dari aturan bersitasi, lengkap dengan sumbernya.

**04:22.8** · Demo · Hasil analisis (`03_hasil.mp4` 36.9–44.6 s, 1.79×)

- `04:23.3` Produknya dari katalog yang dijual di Indonesia.

**04:26.8** · Demo · Hasil analisis (`03_hasil.mp4` 44.6–56.5 s, 1.48×)

- `04:27.3` Nah, ini penjelasan sistem pakarnya: empat kesimpulan, masing-masing dengan nilai CF.

**04:34.6** · Demo · Hasil analisis (`03_hasil.mp4` 56.5–65.6 s, 1.35×)

- `04:35.1` Fakta, aturan, dan langkah inferensinya bisa ditelusuri.

**04:40.8** · Demo · Scan kamera (`04_kamera.mp4` 0–4.4 s, 1.09×)

- `04:41.6` Analisis juga bisa lewat kamera.

**04:44.5** · Demo · Scan kamera (`04_kamera.mp4` 4.4–28.3 s, 2.69×)

- `04:45.0` Kamera memandu posisi wajah ke dalam oval, sambil memeriksa cahaya, ketajaman, dan rambut di dahi.

**04:53.2** · Demo · Scan kamera (`04_kamera.mp4` 28.3–31.6 s, 0.92×)

- `04:53.6` Lalu foto diambil otomatis.

**04:56.5** · Demo · Scan kamera (`04_kamera.mp4` 39.5–45.4 s, 1.02×)

- `04:57.0` Titik wajah dihitung di browser, dan fotonya tidak disimpan.

**05:01.7** · Demo · Rak Skincare (`05_skincare.mp4` 0–9.8 s, 1.87×)

- `05:02.5` Ada juga Rak Skincare, dengan panduan untuk pemula.

**05:06.6** · Demo · Rak Skincare (`05_skincare.mp4` 9.8–20.2 s, 1.41×)

- `05:07.1` Isinya 2.734 produk, dan bisa dicari berdasarkan bahan.  
  *ucapan:* Isinya dua ribu tujuh ratus tiga puluh empat produk, dan bisa dicari berdasarkan bahan.

**05:13.8** · Demo · Rak Skincare (`05_skincare.mp4` 20.2–24.5 s, 0.93×)

- `05:14.2` Logo BPOM dan halal, dari data resmi.

**05:18.1** · Demo · Rak Skincare (`05_skincare.mp4` 24.5–40.7 s, 1.47×)

- `05:18.6` Di detailnya, ada nomor notifikasi BPOM dan sertifikat halal.
- `05:23.8` Juga bahan aktif, komposisi, dan tautan toko.

**05:28.5** · Demo · Kamus Bahan (`06_kamus_bahan.mp4` 0–16 s, 1.71×)

- `05:29.3` Lalu Kamus Bahan, berisi 16 bahan aktif.  
  *ucapan:* Lalu Kamus Bahan, berisi enam belas bahan aktif.
- `05:33.7` Pilih masalahmu, bahan yang cocok akan menyala.

**05:37.6** · Demo · Kamus Bahan (`06_kamus_bahan.mp4` 25.2–33.8 s, 1.93×)

- `05:38.1` Ada juga enam bahan yang sering perlu dihindari.

**05:41.5** · Demo · Tanya Dr. Lumi (`07_konsultasi.mp4` 0–13.4 s, 1.62×)

- `05:42.3` Ini Dr. Lumi: asisten AI, bukan dokter sungguhan.  
  *ucapan:* Ini Dokter Lumi, asisten AI, bukan dokter sungguhan.
- `05:47.1` Kita tanya soal komedo.

**05:49.5** · Demo · Tanya Dr. Lumi (`07_konsultasi.mp4` 13.4–21.6 s, 6.00×)


**05:50.6** · Demo · Tanya Dr. Lumi (`07_konsultasi.mp4` 21.6–36 s, 1.50×)

- `05:51.0` Jawabannya memakai kamus bahan dan katalog aplikasi.
- `05:55.1` Ada rutinitas, bahan dengan sumber, dan contoh produk.

**05:59.9** · Demo · Tanya Dr. Lumi (`07_konsultasi.mp4` 42–55.4 s, 2.98×)

- `06:00.4` Pertanyaan lanjutan: sunscreen yang ringan.

**06:04.1** · Demo · Tanya Dr. Lumi (`07_konsultasi.mp4` 55.4–72 s, 2.22×)

- `06:04.6` Jawabannya berisi enam tautan produk sunscreen.
- `06:08.1` Tautannya hanya ke toko yang dikenal.

**06:11.0** · Demo · Tentang (`08_tentang.mp4` 3–19.1 s, 2.30×)

- `06:11.8` Halaman Tentang menjelaskan delapan langkah, dari foto sampai rekomendasi.

**06:17.4** · Demo · Dua bahasa (`09a_bahasa.mp4` 2.2–16.9 s, 2.51×)

- `06:18.2` Tersedia dalam dua bahasa, Indonesia dan Inggris.

**06:22.7** · Demo · Tampilan HP (`09b_mobile.mp4` 0–26 s, 5.00×)

- `06:23.5` Dan tampilannya pas di layar HP.

## 06:27.3 · 7. Hasil evaluasi

**06:27.3** · Hasil evaluasi · Detektor

- `06:28.1` Hasil evaluasinya.
- `06:30.0` Ini tiga run detektor.
- `06:32.1` Run B dipakai: mAP50 0,339 di ACNE04, dan 0,623 di foto web osman.  
  *ucapan:* Run B yang dipakai: mAP lima puluhnya nol koma tiga tiga sembilan di ACNE nol empat, dan nol koma enam dua tiga di foto web.
- `06:42.3` Keparahan Hayashi: QWK 0,865, akurasi grade 0,791.  
  *ucapan:* Keparahan Hayashi: kappa nol koma delapan enam lima.

**06:47.1** · Hasil evaluasi · Ringkasan

- `06:47.8` Classifier: macro-F1 0,601 dan ROC-AUC 0,846.  
  *ucapan:* Classifier-nya: makro F satu nol koma enam nol satu, ROC AUC nol koma delapan empat enam.
- `06:56.6` Sistem pakar: 10 dari 10 skenario sesuai.  
  *ucapan:* Sistem pakar: sepuluh dari sepuluh skenario sesuai.
- `07:01.3` 153 unit test dan 45 uji end-to-end, lolos semua.  
  *ucapan:* Seratus lima puluh tiga unit test, dan empat puluh lima uji end to end, semuanya lolos.

## 07:08.8 · 8. Keterbatasan & penutup

**07:08.8** · Keterbatasan

- `07:09.6` Recall nodul masih rendah: 0,309.  
  *ucapan:* Recall nodul masih rendah, nol koma tiga nol sembilan.
- `07:14.3` Data didominasi wajah Asia Timur, di studio klinik.
- `07:18.7` Dan Dermora bukan alat diagnosis medis.

**07:22.3** · Penutup

- `07:23.0` Silakan coba aplikasinya; kodenya juga terbuka.
- `07:27.4` Hasil Dermora panduan awal, bukan diagnosis medis.  
  *ucapan:* Hasil Dermora adalah panduan awal, bukan diagnosis medis.
- `07:32.7` Terima kasih!
