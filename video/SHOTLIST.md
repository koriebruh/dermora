# Shotlist: klip demo Dermora

These clips were recorded from production (https://dermora-rho.vercel.app, `?lang=id`) using `scripts/video/record.js`.
Each recording also tests that step: all 67 checks on the final recordings passed. The MP4 files live in `video/raw/`, which is gitignored. To re-record:
`cd scripts/video && node record.js [01_beranda ...]`.

**Technical**
- Capture uses a CDP screencast (JPEG q93). Each frame keeps its real timestamp, so timing is real. Frames are encoded through the ffmpeg concat demuxer to H.264 at CRF 18, preset slow, yuv420p, 60 fps CFR, with faststart.
- The software browser delivers about 30 unique frames per second while things move. Still moments repeat the same frame.
- The cursor is fake (dark arrow plus a mint click ripple). On the phone it is a mint dot.
- The only faces on screen are AI-generated: `wajah-ai-1.jpg`, plus the app's own AI example photos.
- **Phone:** the screencast only delivers CSS pixels, so a DSF-2 render is not possible. `09b_mobile.mp4` is a raw 430×932 (1:1) page. `09b_mobile_1080.mp4` is the same page centred on a cream 1920×1080 background with a 3 px ink outline, with no upscaling.
- Stills for each clip are in `video/raw/<klip>_still{1,2,3}.png`. Timeline marks are in `video/raw/<klip>.json`.

Times are given as mm:ss.s from the start of the clip.

---

## 01_beranda.mp4 (1920×1080, 60 fps, 99.4 s, 16 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Hero: judul "Kenali jerawatmu dari satu foto", maskot Dr. Lumi + teman | "Dermora mengenali jerawat dari satu foto wajah." |
| 00:03.2 | Kursor hover tombol "Cek wajah gratis" | "Cukup satu klik untuk mulai, gratis." |
| 00:08.6 | Pita berjalan 5 jenis jerawat | "Ada lima jenis yang dikenali: komedo hitam, komedo putih, papula, pustula, dan nodul." |
| 00:11.6 | Demo interaktif pada hasil asli (wajah buatan AI) | "Ini keluaran asli model pada wajah contoh buatan AI." |
| 00:14.3–00:23.9 | Klik kotak #2, #3, #5: detail jenis, zona, probabilitas | "YOLO11s menandai tiap jerawat, lalu EfficientNet-B0 menentukan jenisnya." |
| 00:23.9–00:32.6 | Chip filter Pustula (2) → Papula (6) → Semua | "Hasilnya bisa disaring per jenis." |
| 00:32.6 | Cara pakai, 4 langkah | "Alurnya empat langkah: foto, kuesioner, analisis, rekomendasi." |
| 00:36.7 | Geng jerawat: dua kartu dibalik | "Tiap jenis punya penjelasan singkat." |
| 00:46.3–01:08.8 | Simulator keparahan: slider 3 → 14 → 35 = Ringan → Sedang → Parah (Hayashi grade 0/1/2) | "Keparahan memakai kriteria Hayashi berdasarkan jumlah jerawat." |
| 01:08.8–01:23.5 | Kalkulator Certainty Factor: CF1 0,86, CF2 0,70 → 96% | "Sistem pakar menggabungkan keyakinan dengan rumus Certainty Factor." |
| 01:23.5 | "Yang kamu dapat" | "Hasilnya: peta jerawat, alasan, bahan aktif, dan produk." |
| 01:27.1 | FAQ, satu pertanyaan dibuka | — |
| 01:32.8–01:39.4 | CTA penutup, hover tombol gelap | "Yuk, cek wajahmu." |

## 02_analisis_upload.mp4 (1920×1080, 60 fps, 58.4 s, 7.6 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Halaman /analisis | "Analisis bisa lewat kamera atau unggah foto." |
| 00:02.2 | Klik tab "Upload foto" | — |
| 00:04.7 | Klik area unggah, foto wajah AI dipilih; "Mendeteksi wajah..." | "Foto diproses dulu di browser." |
| 00:17.7 | "Wajah terdeteksi. Foto siap dianalisis." (tunggu ~13 s; potong bila perlu) | "MediaPipe menemukan 478 titik wajah dan zona wajah langsung di perangkat." |
| 00:22.4 | Kuesioner: berminyak, halus, mengilap siang, tidak sensitif | "Lalu 14 pertanyaan singkat tentang kulit." |
| 00:31.1 | Keluhan: nyeri tidak, gatal tidak, bintik seragam tidak, noda gelap ya, bopeng tidak, haid "Tidak tahu", lama 1–6 bulan | "Jawaban ini menjadi fakta untuk sistem pakar." |
| 00:43.1 | Preferensi: hamil tidak, hindari pewangi ya, hindari alkohol tidak | — |
| 00:48.0 | Centang persetujuan (14/14 terjawab) | "Foto tidak disimpan." |
| 00:49.7 | Klik "Analisis sekarang", status "Mendeteksi jerawat (YOLO)...", kartu "Sebentar ya, dokter lagi memeriksa" | — |
| 00:55.3 | Hasil muncul (API 3,5 s) | "Dalam beberapa detik, hasil keluar." |

## 03_hasil.mp4 (1920×1080, 60 fps, 65.6 s, 22 MB)
Lanjutan sesi 02. Hasil: 8 jerawat, keparahan ringan, kesimpulan K06 Noda pasca-inflamasi 90%, K02 Jerawat papulopustular 77%, K08 Keparahan ringan 76%, K12 Perawatan mandiri 68%.

| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Ringkasan: total jerawat (angka berhitung naik), gauge keparahan, kesimpulan utama | "Ringkasannya: delapan jerawat, keparahan ringan." |
| 00:05.1 | Peta jerawat | — |
| 00:07.6 / 00:12.1 | Klik kotak #1 dan #4: kartu jenis + probabilitas + keyakinan | "Tiap kotak bisa diklik untuk melihat jenis dan tingkat keyakinannya." |
| 00:15.8 | Stiker legenda satu jenis dimatikan lalu dinyalakan | — |
| 00:20.9 | Jumlah per jenis (donut) & per zona wajah | "Jumlah per jenis dan per zona wajah." |
| 00:25.0 | Rekomendasi bahan aktif | "Bahan aktif disarankan berdasarkan aturan bersitasi, seperti pedoman AAD." |
| 00:28.1 | "Sumber" dibuka (sitasi) | "Setiap saran ada sumbernya." |
| 00:32.2 | Rutinitas pagi & malam | — |
| 00:36.9 | Produk yang cocok (12), hover kartu | "Produk dipilih dari katalog yang dijual di Indonesia." |
| 00:44.6 | "Kenapa begitu? Sistem pakar": 4 kesimpulan + CF | "Sistem pakar forward chaining dengan Certainty Factor: 24 fakta, 38 aturan, 13 kesimpulan." |
| 00:50.0 | Buka "Detail teknis" | — |
| 00:53.4 | Tabel fakta | — |
| 00:56.5 | Aturan yang aktif | — |
| 00:59.4–01:05.6 | Langkah inferensi (iterasi, CF digabung) | "Setiap langkah inferensi bisa ditelusuri, jadi hasilnya transparan." |

## 04_kamera.mp4 (1920×1080, 60 fps, 45.4 s, 3.6M)
Re-recorded after the preview fix (commit 084be11). The fake webcam shows the AI face `wajah-ai-1.jpg` gliding into the oval. The wait before the auto-capture is long because the headless browser uses software WebGL; on a phone it is a few seconds.

| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Tab "Scan kamera" | "Bisa juga lewat kamera." |
| 00:02.0 | Klik "Nyalakan kamera" | — |
| 00:04.4–~00:24 | Oval panduan; wajah mendekat; cek berubah ✓ (satu wajah, jarak, tengah oval, menghadap depan, cahaya, tajam, dahi terlihat) — **percepat 2–3×** | "Kamera memandu posisi wajah dan memeriksa cahaya, ketajaman, dan rambut di dahi." |
| ~00:25 | Hitung mundur di oval ("Tahan posisi…") | "Kalau semua lolos, foto diambil otomatis." |
| ~00:26–00:39 | Menunggu pengambilan otomatis — **potong** | — |
| ~00:39 | Foto langsung tampil + "Mendeteksi wajah…" | — |
| 00:40.6–00:45.4 | "Wajah terdeteksi. Foto siap dianalisis." | "Titik wajah dihitung di browser, fotonya tidak disimpan." |

## 05_skincare.mp4 (1920×1080, 60 fps, 45.2 s, 8.7 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Hero Rak Skincare | "Ada juga katalog skincare." |
| 00:03.0 | "Baru mulai skincare?": tips pemula | "Panduan singkat untuk pemula." |
| 00:09.8 | Katalog: "2.734 produk" | "Isinya 2.734 produk yang bisa dibeli di Indonesia." |
| 00:12.7 | Ketik "niacinamide" → 53 produk | "Cari berdasarkan bahan." |
| 00:17.9 | Chip kategori "Serum & perawatan" → 41 produk | — |
| 00:21.1 | Hover logo BPOM / Halal di kartu | "Logo BPOM dan halal hanya muncul jika cocok dengan data resmi." |
| 00:23.8 | Buka detail produk (Scarlett Niacinamide 5%) | — |
| 00:30.1 | Scroll dialog: nomor notifikasi BPOM, sertifikat halal BPJPH, bahan aktif, komposisi, toko | "Nomor BPOM dan sertifikat halal diambil dari data resmi." |
| 00:40.7 | Tutup dialog | — |

## 06_kamus_bahan.mp4 (1920×1080, 60 fps, 33.8 s, 10 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Hero Kamus Bahan | "Kamus 16 bahan aktif." |
| 00:03.0 | "Masalahmu apa?" | — |
| 00:05.5 | Pilih "Komedo" → 4 bahan cocok menyala (BHA, retinol, azelaic acid, adapalene), sisanya redup | "Pilih masalahmu, bahan yang cocok akan menyala." |
| 00:16.1 | Ketik "retinol" → 1 bahan; lalu pencarian dihapus | — |
| 00:25.2–00:33.8 | Bahan yang sering perlu dihindari (6 kartu) | "Ada juga enam bahan yang sering perlu dihindari." |

## 07_konsultasi.mp4 (1920×1080, 60 fps, 76.7 s, 6.7 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Kartu sambutan Dr. Lumi + contoh pertanyaan | "Dr. Lumi adalah asisten AI, bukan dokter sungguhan." |
| ~00:04 | Mengetik pertanyaan tentang kulit berminyak dan komedo | — |
| 00:13.4 | "Dr. Lumi sedang mengetik…" (indikator) | — |
| 00:21.6 | Jawaban (7,8 s): rutinitas, bahan + sumber, contoh produk dari katalog | "Jawabannya memakai data aplikasi: kamus bahan dan katalog produk." |
| 00:23–00:48 | Scroll jawaban | — |
| ~00:42 | Mengetik "Kalau sunscreen yang ringan ada?" | — |
| 00:49.2 | Indikator mengetik | — |
| 00:55.4 | Jawaban (5,8 s) dengan 6 link produk sunscreen | "Link hanya mengarah ke toko yang dikenal." |
| 01:12.5 | Hover link produk | — |

## 08_tentang.mp4 (1920×1080, 60 fps, 43.7 s, 9.8 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Hero Tentang | — |
| 00:03.0 | Cara kerja: stepper 8 langkah | "Dari satu foto sampai rekomendasi ada delapan langkah." |
| 00:05.7 / 09.3 / 12.6 / 15.9 | Langkah 2 MediaPipe → 3 YOLO11s → 4 EfficientNet-B0 → 5 Zona & Hayashi | "Deteksi YOLO11s, klasifikasi EfficientNet-B0, lalu zona wajah dan grade Hayashi." |
| 00:19.1 | Angka evaluasi (count-up): mAP50 0,339, akurasi keparahan 79,1%, akurasi jenis 0,648, 10/10 skenario; 24 fakta, 38 aturan, 13 kesimpulan | "Semua angka diukur pada data test yang hanya dipakai sekali." |
| 00:23.7 | Detektor A vs B vs C | "Data gabungan (B) jauh lebih baik di foto web, jadi itu yang dipakai." |
| 00:31.1 | Dataset | — |
| 00:35.1–00:43.7 | Keterbatasan, AI generatif, privasi | "Aset gambar dan wajah contoh dibuat dengan AI generatif, dan ini kami ungkapkan." |

## 09a_bahasa.mp4 (1920×1080, 60 fps, 22.5 s, 6.9 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Beranda ID, header | "Tersedia dalam dua bahasa." |
| 00:02.2 | Hover + klik ID/EN | — |
| 00:08.7 | Beranda English, scroll ke demo "Tap the spots" | — |
| 00:16.9 | Kembali ke ID | — |

## 09b_mobile.mp4 (430×932, 60 fps, 29.7 s, 5.6 MB) / 09b_mobile_1080.mp4 (1920×1080, 5.1 MB)
| Waktu | Yang terjadi | Narasi |
|---|---|---|
| 00:00.0 | Beranda di HP, scroll, demo, klik kotak | "Tampilannya juga pas di HP." |
| 00:12.0 | Buka menu hamburger | — |
| 00:15.5 | Ke Rak Skincare, scroll katalog (tanpa scroll horizontal) | — |
