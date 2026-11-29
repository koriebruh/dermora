<p align="center">
  <img src="app/static/img/konsep/logo.webp" alt="Logo Dermora" width="120">
</p>

<h1 align="center">Dermora</h1>

<p align="center">
  <b>Kenali jerawatmu dari satu foto.</b><br>
  Computer vision + sistem pakar <i>Forward Chaining–Certainty Factor</i>, rekomendasi bahan aktif dan produk skincare,<br>
  dan <b>Dr. Lumi</b>, asisten konsultasi AI. Proyek UAS Kecerdasan Buatan, Universitas Pamulang.
</p>

<p align="center"><a href="https://dermora-rho.vercel.app"><img alt="Demo online" src="https://img.shields.io/badge/demo-dermora--rho.vercel.app-3dbf95?style=for-the-badge&logo=vercel&logoColor=white"></a> <a href="docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.pdf"><img alt="Laporan PDF" src="https://img.shields.io/badge/laporan-PDF-ff9a7a?style=for-the-badge&logo=adobeacrobatreader&logoColor=white"></a> <a href="https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4"><img alt="Video presentasi" src="https://img.shields.io/badge/video-7%3A35-a8d8ff?style=for-the-badge&logo=youtube&logoColor=white"></a></p>

<p align="center"><img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white"> <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white"> <img alt="YOLO11" src="https://img.shields.io/badge/YOLO11-Ultralytics-111F68"> <img alt="ONNX Runtime" src="https://img.shields.io/badge/ONNX_Runtime-005CED?logo=onnx&logoColor=white"> <img alt="MediaPipe" src="https://img.shields.io/badge/MediaPipe-0097A7?logo=google&logoColor=white"> <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white"> <img alt="Tailwind CSS" src="https://img.shields.io/badge/Tailwind_CSS-06B6D4?logo=tailwindcss&logoColor=white"> <img alt="Vercel" src="https://img.shields.io/badge/deploy-Vercel-000000?logo=vercel&logoColor=white"></p>

<p align="center">
  <img src="docs/laporan/gambar/ss_beranda.png" alt="Beranda Dermora" width="860">
</p>

| 🔍 Analisis foto | 🧠 Sistem pakar | 🛍️ Katalog + BPOM/Halal | 💬 Dr. Lumi |
|:---:|:---:|:---:|:---:|
| <img src="docs/laporan/gambar/ss_hasil_peta_jerawat.png" alt="Peta jerawat" width="200"> | <img src="docs/laporan/gambar/ss_hasil_ringkasan.png" alt="Ringkasan hasil" width="200"> | <img src="docs/laporan/gambar/ss_dialog_produk.png" alt="Detail produk" width="200"> | <img src="docs/laporan/gambar/ss_konsultasi_lumi.png" alt="Konsultasi Dr. Lumi" width="200"> |
| YOLO11s menandai tiap jerawat, EfficientNet-B0 mengenali 5 jenisnya | 24 fakta · 38 aturan · 13 kesimpulan, lengkap dengan langkah inferensinya | 2.734 produk Indonesia; logo BPOM/Halal hanya dari data resmi | Asisten AI yang memakai data aplikasi, bukan dokter sungguhan |

**🔗 Tautan:** [Aplikasi online](https://dermora-rho.vercel.app) · [Kode](https://github.com/koriebruh/dermora) · 📄 [Laporan UAS (PDF)](docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.pdf) ([DOCX](docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.docx)) · 🎬 [Video presentasi (MP4, 7:35)](https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4) · ✅ [`TASKS.md`](TASKS.md)


---

## 🗺️ Rencana alur aplikasi

```
Kamera / upload foto
  │  panduan posisi wajah + auto-capture (wajah terdeteksi, tidak blur, cahaya cukup)
  ▼
[1] Deteksi letak jerawat ........ YOLO, dilatih di data/det_*        (Computer Vision)
[2] Jenis tiap jerawat ........... classifier crop, data/types        (Computer Vision)
[3] Zona wajah ................... MediaPipe Face Landmarker: dahi / pipi / dagu / hidung
[4] Kuesioner user ............... tipe kulit (berminyak/kering/normal/kombinasi),
                                   tekstur, kelembapan, sensitif, kebiasaan
  ▼
[5] Sistem Pakar ................. Forward Chaining + Certainty Factor   (inti mata kuliah)
      fakta = hasil [1]–[4] → jenis & tingkat keparahan + aturan yang aktif
  ▼
[6] Rekomendasi ingredient ....... aturan berbasis referensi (mis. BHA/salicylic acid untuk komedo)
[7] Pencocokan produk ............ data/products/products.csv (Sociolla + BeautyHaul)
  ▼
Hasil: foto bertanda kotak, jumlah & jenis per zona, keparahan, langkah inferensi, rekomendasi
```

Tipe kulit diambil dari **kuesioner**, bukan dari foto. Klasifikasi berminyak/kering dari selfie
sangat dipengaruhi pencahayaan, jadi model foto paling jauh hanya jadi masukan sekunder.

---

## 📦 Data yang dipakai

Data mentah ada di `data/raw/` (tidak di-commit; data tabel yang dibutuhkan ada di repo, lihat [Dataset yang ada di repo](#dataset-yang-ada-di-repo)). Semua folder turunan bisa dibuat ulang
dengan perintah di bagian [Membangun ulang data](#-membangun-ulang-data).

| Kode | Dataset | Sumber | Lisensi | Dipakai untuk |
|---|---|---|---|---|
| `acne04` | ACNE04 (Wu dkk., ICCV 2019), versi rapi Layered-Labs | https://huggingface.co/datasets/Layered-Labs/ACNE04 · asli: https://github.com/xpwu95/LDL | Academic use only | Deteksi letak jerawat (data inti + test utama) |
| `osman` | Acne Dataset in YOLOv8 Format | https://www.kaggle.com/datasets/osmankagankurnaz/acne-dataset-in-yolov8-format · Roboflow `osman-kagan-kurnaz/skin-detection-uvj1f` v8 | Apache 2.0 (Kaggle) / CC BY 4.0 (Roboflow); banyak foto ber-watermark DermNet | Deteksi (tambahan foto close-up web) |
| `asmr` | DeepLearning Ensemble for Automated Acne Detection | https://www.kaggle.com/datasets/asmrgaming/deeplearning-ensemble-for-automated-acne-detection | "Other" (tidak dijelaskan) | Label **jenis** jerawat per kotak |
| `skinsort` | 19000+ Skincare Products Database of Skinsort | https://www.kaggle.com/datasets/kazireyazulhasan/19000-skincare-products-database-of-skinsort | MIT | Produk tambahan dari brand yang dijual di Indonesia (`data/products/extra_products.csv`, dibangun `scripts/build_extra_products.py`) |
| `manual` | Riset manual produk BPO/azelaic/sulfur/zinc pyrithione | INCIDecoder, situs resmi brand, Halodoc (URL per baris di [`data/products/manual_products.csv`](data/products/manual_products.csv), ikut di repo) | sumber publik | Produk dengan bahan aktif yang tidak ada di katalog lain |
| `links` | Link Tokopedia/Blibli dari penjual resmi | dikumpulkan + diverifikasi 2026-11-26/27 ([`data/products/links.csv`](data/products/links.csv), [`brand_stores.csv`](data/products/brand_stores.csv), cara kumpulnya di [`links_README.md`](data/products/links_README.md); ikut di repo) | data publik marketplace | Link beli + harga per produk |
| `sociolla` | Sociolla and BeautyHaul Skincare Products | https://www.kaggle.com/datasets/asistaainun/sociolla-and-beautyhaul-skincare-products | CC0 | Katalog produk + daftar ingredient (Indonesia) |

Sudah di-download tapi **tidak dipakai**:

| Dataset | Alasan |
|---|---|
| `hafsa` — [acne-wrinkles-and-eyebags-yolov8](https://www.kaggle.com/datasets/hafsamahbub17/acne-wrinkles-and-eyebags-yolov8) | 972 fotonya adalah ACNE04 yang di-masking dan di-stretch ke 640×640, termasuk 180 foto test ACNE04. Copy yang namanya sudah diganti tidak bisa dideteksi dengan andal. Kotaknya ~4× lebih kecil dari ACNE04 (gaya anotasi beda), dan 880 gambarnya berlabel kosong. |
| `imt` — [acne-computer-vision](https://www.kaggle.com/datasets/imtkaggleteam/acne-computer-vision) | Definisi kelasnya bertentangan dengan dataset lain ("Acne" = *tidak* merah, "Pimple" = merah). Nama file memuat nama, pekerjaan, dan desa orang sungguhan. |
| `cubeai` — [acne-detection-for-yolov8](https://www.kaggle.com/datasets/cubeai/acne-detection-for-yolov8) | Identik byte-per-byte dengan `osman`. |
| `tiswan14` — [acne-dataset-image](https://www.kaggle.com/datasets/tiswan14/acne-dataset-image) | 4.620 gambar tapi cuma ~215 foto asli. Augmentasi mosaic Roboflow menggabung beberapa foto (dan jenis jerawat) dalam satu gambar, jadi label kelasnya tidak bisa dipercaya. Split aslinya bocor (189 dari 195 sumber test juga ada di train). |
| `shakya` — [oily-dry-and-normal-skin-types](https://www.kaggle.com/datasets/shakyadissanayake/oily-dry-and-normal-skin-types-dataset) | Cadangan untuk model tipe kulit (opsional). 2.756 gambar train cuma dari 767 foto asli, dan 10 sumber bocor train↔test. Tipe kulit diambil dari kuesioner. |
| `kingabzpro/cosmetics-datasets` | Produk Sephora (AS). Diganti katalog Indonesia (Sociolla). |

### Hasil akhir setelah dibersihkan

| Folder | Isi | train | val | test |
|---|---|---|---|---|
| `data/det_acne04/` | YOLO 1 kelas, ACNE04 saja (baseline) | 1.049 gbr / 13.565 kotak | 116 / 1.662 | 292 / 3.756 |
| `data/det_merged/` | YOLO 1 kelas, ACNE04 + osman | 1.674 / 21.653 | 177 / 2.302 | 397 / 5.188 |
| `data/types/` | crop jerawat dari foto asmr, 5 kelas | 3.177 crop | 480 | 928 |
| `data/products/products.csv` | skincare wajah berdaftar ingredient | 2.801 produk | | |

`det_merged` punya dua daftar test: `test_acne04.txt` (292 gambar, sama persis dengan test baseline)
dan `test_osman.txt` (105 gambar). Kedua model dinilai di gambar yang sama, jadi perbandingan
"baseline vs gabungan" adil.

Isi `data/types` per kelas (train / val / test):

| Kelas | Asal label asmr | train | val | test |
|---|---|---|---|---|
| blackhead (komedo hitam) | blackheads | 374 | 33 | 94 |
| whitehead (komedo putih) | whiteheads | 863 | 111 | 282 |
| papule (papula) | papules | 1.093 | 201 | 280 |
| pustule (pustula) | pustules | 727 | 107 | 191 |
| nodule (nodul) | nodules | 120 | 28 | 81 |

Kelas `dark spot` dari asmr dibuang karena itu bekas/pigmentasi, bukan jerawat aktif.

---

### Dataset yang ada di repo

Semua data tabel yang dibutuhkan aplikasi ikut di repo, jadi tidak perlu dicari:

| Lokasi | Isi |
|---|---|
| [`data/catalog/`](data/catalog/) | Snapshot database aplikasi (CSV): 4.745 produk, 2.924 link toko, 61 toko resmi, 2.734 hasil pencocokan BPOM/halal. Penjelasan kolom di [`data/catalog/README.md`](data/catalog/README.md) |
| [`data/products/products.csv`](data/products/products.csv) | Katalog Sociolla + BeautyHaul setelah dibersihkan (sumber: Kaggle, CC0) |
| [`data/products/extra_products.csv`](data/products/extra_products.csv) | Produk tambahan dari Skinsort untuk merek yang dijual di Indonesia (MIT) |
| [`data/products/manual_products.csv`](data/products/manual_products.csv) | Riset manual produk BPO/azelaic/sulfur/zinc pyrithione, URL sumber per baris |
| [`data/products/links.csv`](data/products/links.csv), [`brand_stores.csv`](data/products/brand_stores.csv), [`link_targets.csv`](data/products/link_targets.csv) | Link Tokopedia/Blibli resmi yang sudah diverifikasi, daftar toko resmi, dan daftar produk yang dicarikan link-nya |
| [`app/expert/knowledge_base.json`](app/expert/knowledge_base.json), [`app/recommend/ingredient_rules.json`](app/recommend/ingredient_rules.json) | Basis pengetahuan sistem pakar (24 fakta, 38 aturan, 13 kesimpulan) dan aturan bahan aktif, lengkap dengan sumber |
| [`results/`](results/) | Hasil evaluasi model (metrik, kurva, confusion matrix, prediksi per gambar uji) dan 10 skenario uji |

**Dataset foto wajah tidak ikut di repo.** ACNE04 berlisensi *academic use only*, dan semua dataset foto berisi wajah
orang. Unduh dari sumbernya (tabel di atas): ACNE04 https://huggingface.co/datasets/Layered-Labs/ACNE04, osman
https://www.kaggle.com/datasets/osmankagankurnaz/acne-dataset-in-yolov8-format, asmr
https://www.kaggle.com/datasets/asmrgaming/deeplearning-ensemble-for-automated-acne-detection, lalu jalankan perintah di
[Membangun ulang data](#-membangun-ulang-data). Bobot model hasil training juga tidak di-commit karena dilatih dari ACNE04.

## 🧹 Pembersihan data

Urutan pemeriksaan yang dilakukan (`scripts/audit_data.py`, hasil lengkap di `data/audit/audit.json`):

1. **Integritas file**: 0 gambar rusak, 0 file label hilang di semua dataset.
2. **Format label**: 1.611 baris label `hafsa` berbentuk poligon (bukan kotak). Dataset ini tidak dipakai.
3. **Duplikat lintas dataset berdasarkan nama file.** Roboflow tetap menyimpan nama asli
   (`levle1_100_jpg.rf.<hash>.jpg` = ACNE04 `levle1_100.jpg`). Diverifikasi visual: copy asmr identik
   dengan aslinya. Ternyata:
   - `asmr`: 757 dari 929 gambar adalah foto ACNE04, **153 di antaranya foto test ACNE04**.
   - `hafsa`: 972 gambar adalah foto ACNE04, 180 di antaranya foto test.
   - Kalau digabung begitu saja, foto test ikut masuk training dan skor jadi palsu.
4. **Duplikat mirip (bukan identik)** pakai embedding DINOv2 (cosine, invarian rotasi 90°):
   - dHash 64/256-bit dicoba lebih dulu tapi gagal: semua foto wajah dianggap mirip.
   - Threshold 0,93 dipilih dari pengecekan visual: ≥0,93 memang foto yang sama (238 pasang asmr↔osman),
     di bawahnya foto berbeda.
   - Untuk foto ACNE04, embedding **tidak** dipakai: satu pasien difoto beberapa kali dengan setup studio
     yang sama, jadi foto berbeda pun skornya tinggi. ACNE04 dicocokkan lewat nama file saja.
5. **Split ulang per grup foto** (`scripts/build_datasets.py`):
   - Foto yang sama (lewat nama atau embedding) masuk satu grup, dan satu grup hanya boleh ada di satu split.
   - Grup yang berisi foto ACNE04 mengikuti split resmi ACNE04 (fold 0). Selain itu prioritasnya test > val > train.
   - Akibatnya 144 gambar train osman pindah ke test, karena foto pasien DermNet yang sama tersebar di
     train dan test aslinya.
   - Cek tambahan: 16 pasangan paling mirip antara foto test ACNE04 dan foto osman (cosine maks 0,87)
     diperiksa visual, dan semuanya orang yang berbeda. Tidak ada foto test ACNE04 yang menyamar
     dengan nama lain di osman.
   - Di val/test hanya disimpan **satu gambar per foto asli**. Copy augmentasi Roboflow (rotasi, blur,
     saturasi) dibuang supaya satu foto tidak terhitung 3× dan model dinilai di foto asli, bukan foto
     yang sengaja dirusak. Ada 96 copy di test dan 28 di val osman yang dibuang. Train tetap
     memakai semua copy.
6. **Kotak**: dipotong ke batas gambar, kotak < 3 piksel dan kotak dobel dibuang (total 3 kotak).
   Ultralytics sudah dicek membaca label hasil pembersihan ini (jumlah gambar & kotak cocok, 0 corrupt).
   Gambar tanpa kotak dibuang (12 osman, 141 asmr setelah `dark spot` dihapus), karena "tidak dilabel"
   belum tentu berarti "tidak ada jerawat".
7. **Produk**:
   - 3.940 produk → 3.642 yang punya daftar ingredient (ingredient kosong atau `#NAME?` dibuang).
   - → 2.979 skincare wajah (Cleanser, Treatment, Moisturizer, Suncare).
   - → 2.801 setelah varian ukuran dengan formula sama dibuang.
   - Ingredient dipecah per koma (kecuali koma di dalam kurung) dan dijadikan huruf kecil.

---

## ⚠️ Keterbatasan data (wajib masuk laporan BAB IV)

- **Wajah ACNE04 hampir semuanya Asia Timur**, difoto di studio klinik. Akurasi pada warna kulit lain
  dan foto webcam bisa lebih rendah. osman (foto web, kebanyakan kulit terang) sedikit menambah variasi.
- **Satu pasien bisa punya beberapa foto di ACNE04**, dan split resmi ACNE04 tidak dibagi per pasien.
  Skor test ACNE04 mungkin sedikit lebih optimis dari kondisi nyata. Ini juga berlaku untuk
  `data/types`, karena crop asmr mengikuti split ACNE04.
- **Label jenis jerawat cuma dari satu sumber** (asmr, ~930 foto, pelabel tidak diketahui), dan kelas
  `nodule` cuma 229 crop. Kista tidak ada labelnya.
- **Lisensi**: ACNE04 hanya untuk keperluan akademik, foto osman berasal dari DermNet (bukan bebas
  komersial), dan lisensi asmr tidak dijelaskan. Aman untuk UAS, tidak untuk produk komersial.
- **Daftar ingredient Sociolla**: sekitar 1.300 produk kehilangan angka di nama ingredient-nya sejak dari
  sumber (mis. `POLYSILICONE-15` → `polysilicone-`). Bahan aktif utama tidak terdampak.
- **Label tidak lengkap**: overlay kotak (dicek visual) menunjukkan banyak jerawat kecil yang tidak dilabel,
  baik di ACNE04 maupun osman. Deteksi yang benar di tempat itu terhitung salah, jadi precision dan mAP
  yang dilaporkan cenderung lebih rendah dari kemampuan model sebenarnya.
- **Gaya kotak osman tidak seragam**: sebagian foto memakai satu kotak untuk sekumpulan jerawat. Apakah
  osman membantu atau malah merusak dijawab oleh perbandingan run A vs B di `test_acne04`.

---

## 🔁 Membangun ulang data

```bash
uv sync --all-groups                     # Python 3.12, torch (CUDA), ultralytics, timm (grup "train")
uv run python scripts/download_data.py   # ~1,5 GB ke data/raw/ (HF + Kaggle, tanpa login)
uv run python scripts/prepare_data.py    # ACNE04 parquet -> data/acne04_yolo (YOLO)
uv run python scripts/audit_data.py      # statistik + duplikat -> data/audit/   (~6 menit, GPU)
uv run python scripts/build_datasets.py  # data/det_acne04, data/det_merged, data/types, data/products
```

Catatan: `prepare_data.py` mengecilkan foto ACNE04 ke sisi panjang 1.600 px. Decode JPEG 3112×3456 tiap
epoch adalah bottleneck training, dan setelah dikecilkan jerawat terkecil tetap ≥ 12 px di imgsz 640.
Label `levle0..3` di nama file **tidak dipakai** sebagai tingkat keparahan, karena 42 gambar tidak cocok
dengan kolom `level` parquet. `levels.csv` diambil dari kolom parquet.

Isi `scripts/`:

| File | Fungsi |
|---|---|
| `download_data.py` | Unduh semua dataset mentah ke `data/raw/` |
| `sources.py` | Daftar dataset mentah + loader label (YOLO & CSV) dalam satu format |
| `prepare_data.py` | ACNE04 parquet → YOLO |
| `audit_data.py` | Statistik, cek nama file, embedding DINOv2, near-duplicate |
| `build_datasets.py` | Grouping anti-bocor, pembersihan kotak, crop jenis, katalog produk |
| `train_detect.py` | Latih + evaluasi detektor YOLO, semua metrik ke `results/<run>/` |
| `train_types.py` | Latih + evaluasi classifier jenis (EfficientNet-B0), metrik ke `results/<run>/` |
| `eval_pipeline.py` | Evaluasi end-to-end: kotak detektor → crop → classifier |

---

## 🏋️ Training & evaluasi

```bash
uv run python scripts/train_detect.py --name A_acne04_640 --data det_acne04 --imgsz 640   # baseline
uv run python scripts/train_detect.py --name B_merged_640 --data det_merged --imgsz 640   # gabungan
uv run python scripts/train_types.py  --name T_effb0_160
uv run python scripts/eval_pipeline.py --det results/B_merged_640 --cls results/T_effb0_160 --name E2E
```

**Kenapa dua tahap (YOLO + classifier), bukan YOLO saja?**
- Detektor 1 kelas bisa belajar dari semua foto berlabel kotak: 1.674 gambar, 21.651 kotak.
- Label jenis cuma ada di asmr (~930 foto). YOLO 5 kelas hanya bisa dilatih dari asmr saja.
- Classifier melihat crop yang diperbesar, jadi detail kecil seperti titik hitam komedo atau isi
  nanah pustula lebih jelas daripada di gambar wajah penuh.
- Tahap lain (zona wajah MediaPipe, aturan keparahan Hayashi, sistem pakar CF) adalah logika, bukan model.

Pembanding opsional "run D": YOLO 5 kelas langsung di asmr, dinilai dengan `eval_pipeline` yang sama.
SAHI/tiling tidak perlu karena jerawat terkecil masih ≥ 12 px di 640. TTA, ensemble, dan WBF baru
dipertimbangkan setelah ada angka baseline.

**Setup detektor** (`train_detect.py`): YOLO11s pretrained COCO, imgsz 640, batch 8 (batch 16 OOM di
VRAM 4 GB), maksimal 150 epoch, early stop patience 40, seed 0, deterministic. Augmentasi online
Ultralytics, tanpa salinan offline:
- `hsv_h` 0,005: warna kemerahan adalah ciri jerawat, jadi hue hampir tidak digeser.
- `scale` 0,3 (bukan 0,5): supaya jerawat kecil tidak menyusut di bawah ~8 px saat mosaic.
- `flipud` 0: wajah selalu tegak.
- Mosaic dimatikan di 15 epoch terakhir.

A dan B memakai setting identik. Bedanya cuma data, dan keduanya dites di daftar gambar test yang sama.

**Metrik yang disimpan** (`results/<run>/`, ikut di-commit; bobot model `.pt` tidak):

| Model | Metrik |
|---|---|
| Detektor | mAP50, mAP50-95, precision, recall, F1 di confidence operasional (dipilih di val, max F1); kurva PR/F1/P/R (PNG + `curves_*.csv`); semua prediksi mentah `predictions_*.csv` (conf ≥ 0,001) |
| Keparahan (ACNE04) | jumlah jerawat terdeteksi → grade Hayashi (0–5 ringan, 6–20 sedang, 21–50 parah, >50 sangat parah; cocok 100% dengan label ACNE04 bila memakai jumlah GT). Dilaporkan accuracy, quadratic weighted kappa, MAE jumlah, korelasi Spearman, dan confusion matrix. Ambang confidence untuk menghitung dipilih di val. |
| Classifier jenis | accuracy, balanced accuracy, macro/weighted F1, P/R/F1 per kelas, **ROC-AUC dan PR-AUC** (one-vs-rest, per kelas + macro), confusion matrix, kurva ROC/PR (PNG), probabilitas per crop `probs_*.csv` |
| End-to-end | P/R/F1 deteksi terhadap kotak berlabel jenis (IoU 0,5 dan 0,3), akurasi + macro-F1 jenis pada kotak yang cocok, `matches.csv` |

**ROC-AUC tidak dipakai untuk detektor.** Semua gambar test berisi jerawat, jadi tidak ada gambar
negatif dan kurva ROC tidak terdefinisi. Standar deteksi objek adalah PR-curve/mAP. ROC-AUC
dilaporkan untuk classifier jenis.

Semua ambang (confidence operasional, ambang hitung keparahan) dipilih di **val**. Test dipakai
sekali, untuk laporan saja.

---

## 📊 Hasil

Semua angka di bawah berasal dari `results/<run>/metrics.json`. Ambang dipilih di val, dan test hanya dipakai untuk melaporkan.

### Detektor: data ACNE04 saja (A) vs gabungan ACNE04 + osman (B)

YOLO11s, imgsz 640. Kedua run dites pada daftar gambar test yang sama.

| Test set | Metrik | A: ACNE04 saja | **B: gabungan** |
|---|---|---|---|
| ACNE04 (292 foto studio) | mAP50 / mAP50-95 | 0,330 / 0,079 | **0,339 / 0,082** |
| | Precision / Recall / F1 | 0,442 / 0,391 / 0,415 | 0,477 / 0,381 / **0,424** |
| osman (105 foto web close-up) | mAP50 / mAP50-95 | 0,370 / 0,098 | **0,623 / 0,262** |
| | Precision / Recall / F1 | 0,420 / 0,451 / 0,435 | 0,586 / 0,639 / **0,611** |
| Keparahan ACNE04 (Hayashi dari jumlah) | Accuracy / QWK | 0,808 / 0,879 | 0,805 / 0,870 |
| | MAE jumlah / Spearman | 4,83 / 0,909 | 5,24 / 0,909 |

Kesimpulan: menggabungkan data tidak merusak performa di ACNE04, malah sedikit naik, dan jauh lebih baik di
foto web (mAP50 0,37 → 0,62). Foto web lebih mirip foto yang akan di-upload pengguna, jadi **B dipakai
aplikasi** (`app/vision/config.json`).

**Resolusi lebih besar (run C)**: data gabungan, imgsz 1024, batch 4, tanpa cache RAM.

| Test set | Metrik | **B (640)** | C (1024) |
|---|---|---|---|
| ACNE04 | mAP50 / F1 | **0,339 / 0,424** | 0,328 / 0,408 |
| osman | mAP50 / F1 | 0,623 / **0,611** | **0,642** / 0,596 |
| Keparahan (setelah post-processing) | Accuracy / QWK | 0,791 / 0,865 | 0,808 / 0,868 |
| Kecepatan inferensi (RTX 3050) | ms per gambar | **8,9** | 21,7 |

Resolusi 1024 tidak memberi peningkatan yang konsisten, tapi 2,4× lebih lambat, jadi B tetap dipakai.
Ini sesuai pengukuran awal: jerawat terkecil masih ≥ 12 px di imgsz 640.

**Post-processing hitungan** (`scripts/tune_postprocess.py` → `results/B_merged_640/postprocess.json`):
- NMS biasa tidak membuang kotak kecil yang bersarang di dalam kotak besar, jadi satu jerawat terhitung dua kali.
- Ditambahkan *containment suppression*: kotak dibuang jika > 70% luasnya berada di dalam kotak lain yang lebih yakin.
- Ambang containment dan ambang confidence hitungan dipilih di val dengan grid search terhadap QWK.
  Hasilnya containment 0,7 dan confidence 0,08 (QWK val 0,856 → 0,884).
- Di test: accuracy keparahan 0,791, QWK 0,865, Spearman 0,912. Ini setara dengan tanpa containment,
  tapi kotak dobel di tampilan hilang dan jumlah yang ditampilkan sama dengan jumlah yang dipakai untuk menilai keparahan.

### Classifier jenis jerawat (EfficientNet-B0)

Dua ukuran crop dicoba dan dipilih berdasarkan macro-F1 val:

| Run | Val macro-F1 | Test accuracy | Test macro-F1 | Test ROC-AUC | Recall nodul (test) |
|---|---|---|---|---|---|
| `T_effb0_160` | 0,615 | 0,639 | 0,579 | 0,847 | 0,25 |
| **`T_effb0_224`** (dipakai) | **0,630** | **0,648** | **0,601** | 0,846 | **0,31** |

Rincian di bawah untuk `T_effb0_160` (928 crop test). Run 224 punya file yang sama di
`results/T_effb0_224/`, termasuk PNG ROC, PR, dan confusion matrix.

| Metrik | Val | Test |
|---|---|---|
| Accuracy / Balanced accuracy | 0,662 / 0,629 | 0,639 / 0,573 |
| Macro F1 | 0,615 | 0,579 |
| **ROC-AUC macro (one-vs-rest)** | 0,833 | **0,847** |
| PR-AUC macro | 0,626 | 0,617 |

Per kelas di test:

| Kelas | F1 | Recall | ROC-AUC |
|---|---|---|---|
| blackhead | 0,61 | 0,64 | 0,889 |
| whitehead | 0,76 | 0,80 | 0,908 |
| papule | 0,65 | 0,70 | 0,843 |
| pustule | 0,52 | 0,48 | 0,788 |
| nodule | 0,35 | 0,25 | 0,806 |

Nodul paling lemah: data latihnya hanya 120 crop dan sering tertukar dengan papula. Ini dibahas di keterbatasan.

### End-to-end (deteksi → crop → klasifikasi)

`results/E2E_B_T` (classifier 160) dan `results/E2E_B_T224` (classifier 224, dipakai): 160 foto test asmr
yang belum pernah dilihat kedua model. Akurasi jenis pada kotak yang cocok: 0,589 (160) → **0,634** (224).
Evaluasi ini memakai titik operasi detektor (confidence 0,18 = max F1 di val, tanpa containment). Ini
bukan setelan hitungan aplikasi (confidence 0,08 + containment 0,7, yang dioptimalkan untuk keparahan).
Aplikasi menampilkan lebih banyak kotak, sehingga recall-nya lebih tinggi dan precision-nya lebih rendah.

| Metrik | IoU 0,5 | IoU 0,3 |
|---|---|---|
| Precision / Recall deteksi vs kotak berlabel jenis | 0,243 / 0,383 | 0,290 / 0,457 |

- Akurasi jenis pada kotak yang cocok (IoU 0,5): **0,589**, macro F1 0,423.
- Angka ini lebih rendah dari akurasi pada crop label asli (0,639), karena crop dari kotak prediksi tidak sepresisi crop dari label.
- Precision rendah karena label asmr jarang-jarang dan noda `dark spot` sengaja dibuang dari label,
  padahal detektor ikut menemukannya.

### Uji integrasi aplikasi (model asli, CPU)

| Foto test ACNE04 | Jumlah GT | Terdeteksi | Grade asli → prediksi | Catatan |
|---|---|---|---|---|
| levle0_112 (depan) | 1 | 1 | ringan → ringan | papula, pipi kiri |
| levle1_30 (samping) | 21 | 36 | parah → parah | rujuk dokter = ya |
| levle2_111 (samping) | 29 | 27 | parah → parah | zona dahi/pipi/dagu, rujuk dokter = ya |

### Filter "bukan kulit" (rambut, latar, mata, bibir)

Masalah yang ditemukan saat uji webcam: helai rambut terdeteksi sebagai jerawat. Penyebabnya, detektor
dilatih dengan foto close-up yang hampir semuanya kulit. Kotak di luar wajah dulu tetap dihitung (zona "lainnya").
Sekarang setiap kotak dicek dulu sebelum dihitung (`_keep_on_skin` di `app/vision/pipeline.py`):

1. **Geometri landmark** (`FaceFrame.excluded` di `geometry.py`): dibuang kalau titik tengahnya di luar garis
   wajah (oval mesh diperbesar 1,12 × 1,1, supaya rahang dan pelipis masih masuk), di mata, atau di bibir.
   Alis sengaja tidak dibuang, karena jerawat di ujung alis itu nyata dan ada di data berlabel.
2. **Segmentasi MediaPipe** (`selfie_multiclass_256x256`, jalan di browser, dikirim sebagai PNG kecil):
   kelas latar / rambut / kulit tubuh / kulit wajah / pakaian / aksesori. Kotak dibuang kalau kurang dari 70%
   isinya kulit. Pada data berlabel, semua jerawat asli ≥ 96% kulit, sedangkan kotak di rambut 100% rambut.
3. **Cadangan tanpa mask** (klien API tanpa segmentasi): warna kulit dibandingkan dengan sampel pipi pengguna
   sendiri. Ambang 0,6 dipilih supaya tidak ada jerawat berlabel yang terbuang.

`uv run python scripts/eval_skin_filter.py` (input dari `scripts/browser/face_assets.js`, landmark + mask yang
sama dengan web) → `results/skin_filter/`:

| Set | Foto | Kotak tanpa filter | + warna | + mask (web) | Jerawat berlabel yang tetap terdeteksi |
|---|---|---|---|---|---|
| ACNE04 test berlabel | 6 | 69 | 69 | 69 | 46 → 46 → 46 (tidak ada yang terbuang) |
| Wajah tanpa jerawat (rambut, latar) | 32 | 37 | 29 | 28 | – |

Sisa kotak di wajah mulus kebanyakan freckles pada satu foto (18 kotak), bukan rambut. Itu keterbatasan
detektor, bukan filter. Jumlah foto evaluasi kecil, jadi angka ini bukti arah, bukan akurasi final.

Di kamera ada cek tambahan **"Dahi terlihat"**. Dahi diukur sebagai poligon titik mesh (puncak mesh sampai tepi atas alis).
- Kalau lebih dari 15% pikselnya rambut, foto tidak diambil otomatis dan muncul petunjuk "Rapikan rambut agar dahi terlihat".
- Untuk foto upload, peringatan yang sama muncul di bawah pratinjau.
- Hasil pengukuran pada 40 wajah: foto berponi 0,30 dan 0,37, semua yang lain ≤ 0,09.
- Versi pertama menyampel 13 titik saja dan meloloskan poni tipis (0,08). Kelemahan ini ketemu lewat foto contoh buatan AI.

Waktu per analisis lewat API:
- GPU RTX 3050: ±0,2 detik (permintaan pertama ±4 detik karena memuat model).
- CPU: ±10 detik.

### Skenario uji (BAB IV)

`uv run python scripts/run_scenarios.py` menjalankan 10 skenario lewat API dengan model asli. Hasil yang
diharapkan ditulis di skrip sebelum dijalankan, dan hasilnya disimpan di `results/scenarios/` (tabel +
JSON + gambar beranotasi). Hasil saat ini: **10/10 sesuai**.

| No | Skenario | Input | Hasil yang diharapkan | Hasil aktual | Sesuai |
|---|---|---|---|---|---|
| S1 | Jerawat ringan, foto depan, kuesioner normal | foto levle0_112, dengan landmark, kuesioner normal | Keparahan ringan; kesimpulan K12 (perawatan mandiri); tidak dirujuk ke dokter | 1 jerawat (papule 1); keparahan ringan; kesimpulan K08 76%, K12 68%, K02 22%; rujuk dokter: tidak | Ya |
| S2 | Jerawat parah, foto samping, jerawat nyeri | foto levle2_111, dengan landmark, kuesioner {'pain': True} | Keparahan parah; dominan papula/pustula (K02); dirujuk ke dokter (K13) | 27 jerawat (blackhead 2, papule 22, pustule 2, nodule 1); keparahan parah; kesimpulan K02 84%, K13 77%, K10 75%, K03 33%; rujuk dokter: ya | Ya |
| S3 | Jerawat sangat parah, wajah tidak terdeteksi (tanpa landmark) | foto levle3_1, tanpa landmark, kuesioner {'skin_type': 'oily'} | Keparahan parah/sangat parah; peringatan 'wajah tidak terdeteksi'; dirujuk ke dokter | 97 jerawat (blackhead 33, whitehead 2, papule 47, pustule 14, nodule 1); keparahan sangat_parah; kesimpulan K02 68%, K11 68%, K13 58%, K01 24%; rujuk dokter: ya; peringatan: Wajah tidak terdeteksi: zona wajah tidak bisa ditentukan dan seluruh foto dianalisis. | Ya |
| S4 | Pengguna hamil/menyusui | foto levle0_112, dengan landmark, kuesioner {'pregnant_or_breastfeeding': True} | Tidak ada retinoid di saran bahan maupun di produk; dirujuk ke dokter | 1 jerawat (papule 1); keparahan ringan; kesimpulan K13 80%, K08 76%, K12 68%, K02 22%; rujuk dokter: ya | Ya |
| S5 | Gejala dugaan fungal acne (bintik kecil seragam yang gatal) | foto levle0_112, dengan landmark, kuesioner {'itchy': True, 'uniform_small_bumps': True} | Muncul kesimpulan K04 (dugaan fungal acne) | 1 jerawat (papule 1); keparahan ringan; kesimpulan K08 76%, K12 68%, K04 63%, K02 22%; rujuk dokter: tidak | Ya |
| S6 | Foto buram + ingin menghindari pewangi | foto levle2_111 (diburamkan), dengan landmark, kuesioner {'avoid_fragrance': True} | Peringatan foto buram; tidak ada produk yang mengandung fragrance/parfum; jika keparahan parah tapi tidak dirujuk, ada catatan 'hasil kurang pasti' (foto ulang / ke dokter) | 37 jerawat (papule 37); keparahan parah; kesimpulan K02 62%, K10 58%, K13 49%; rujuk dokter: tidak; catatan: hasil kurang pasti, foto ulang/ke dokter; peringatan: Foto tampak buram, jerawat kecil bisa tidak terdeteksi. | Ya |
| S7 | File bukan gambar (teks) | lihat nama skenario | Ditolak dengan HTTP 415 + pesan jelas | HTTP 415: Format file tidak didukung. Gunakan JPG, PNG, atau WEBP. | Ya |
| S8 | Gambar terlalu kecil (100x100 px) | lihat nama skenario | Ditolak dengan HTTP 400 + pesan jelas | HTTP 400: Resolusi gambar terlalu kecil (sisi terpendek minimal 256 px). | Ya |
| S9 | Jawaban kuesioner tidak valid (tipe kulit 'xyz') | lihat nama skenario | Ditolak dengan HTTP 422 + pesan jelas | HTTP 422: Jawaban kuesioner tidak valid. Periksa kembali isian Anda. | Ya |
| S10 | Landmark rusak (bukan 478 titik) | lihat nama skenario | Ditolak dengan HTTP 422 + pesan jelas | HTTP 422: Data landmark wajah tidak valid (harus 478 titik [x, y] ternormalisasi). | Ya |

Catatan analisis:
- **S3 sempat gagal** di percobaan pertama: 97 jerawat tapi tidak dirujuk ke dokter. Ada dua penyebab.
  - CF fakta keparahan memakai akurasi per kelas (recall). Sekarang diganti presisi grade prediksi di val
    ("kalau sistem bilang sangat parah, seberapa yakin itu benar").
  - Peringatan "wajah tidak terdeteksi" terkena penalti dua kali.
  Keduanya sudah diperbaiki di `app/expert/`.
- **Aturan R30** (nodul → parah) dinaikkan ke CF 1,0, karena pedoman AAD menggolongkan jerawat nodular
  sebagai parah berapa pun jumlahnya.
- **S6**: foto parah yang dibuat buram punya CF rujukan 49%, di bawah ambang 0,5. Foto buram menurunkan
  kepastian semua fakta visual. Sistem tidak boleh diam soal temuan parah, jadi sekarang muncul catatan
  "Hasil kurang pasti: foto ulang; bila tetap parah, konsultasikan ke dokter kulit" setiap kali keparahan
  parah/sangat parah tapi tidak dirujuk (`app/recommend/recommender.py`, diuji di `tests/test_recommend.py`).
  S3 juga hanya lolos ambang di 58%, jadi mekanisme ini penting untuk foto tanpa landmark.

---

## 🌐 Aplikasi web

```bash
uv run uvicorn app.main:app --port 8000          # model asli (butuh results/<run>/ + bobot di runs/)
ACNE_FAKE=1 uv run uvicorn app.main:app --port 8000   # mode demo tanpa model, untuk mengembangkan UI
uv run pytest tests -q                            # semua unit test
```

Buka http://localhost:8000. Kamera hanya jalan di `localhost` atau lewat HTTPS.

- Model yang dipakai diatur di `app/vision/config.json`: detektor `results/B_merged_640`, classifier `results/T_effb0_224`.
- Bobot model (`runs/**/best.pt`) dan foto wajah contoh (`results/**/*batch*.jpg`, `results/scenarios/*.jpg`)
  sengaja tidak di-commit, karena ukurannya besar dan isinya foto wajah ACNE04 yang lisensinya academic-use-only.
- Untuk membagikan bobot, unggah `runs/detect/B_merged_640/weights/best.pt` dan
  `runs/types/T_effb0_224/best.pt` terpisah (mis. GitHub Release).

| Bagian | File | Isi |
|---|---|---|
| Kontrak data | `app/schemas.py` | Kuesioner, VisionResult, ExpertResult, Recommendation, kode kesimpulan K01–K13 |
| Vision | `app/vision/pipeline.py`, `geometry.py`, `config.json` | Crop wajah → YOLO → crop jerawat → classifier jenis → zona wajah → grade Hayashi per setengah wajah → gambar beranotasi |
| Sistem pakar | `app/expert/engine.py`, `knowledge_base.json` | Forward chaining + CF: 24 fakta, 5 fakta antara, 38 aturan, 13 kesimpulan, trace tiap langkah |
| Rekomendasi | `app/recommend/recommender.py`, `ingredient_rules.json` | Aturan ingredient bersitasi (AAD 2016/2024, DermNet, PubMed) → skor produk Sociolla per kategori + rutinitas pagi/malam |
| Web | `app/main.py`, `app/service.py`, `app/templates/`, `app/static/` | FastAPI + Tailwind (CDN) + MediaPipe Face Landmarker di browser |

Alur di browser:
- **Scan kamera**: oval panduan wajah, cek otomatis (satu wajah, posisi tengah, jarak, menghadap depan,
  dahi tidak tertutup rambut, cahaya, ketajaman). Kalau semua lolos ±1,5 detik, foto diambil otomatis.
  Ambangnya ketat (wajah mengisi 78–102% tinggi oval, geser maks 14%/12% dari pusat, yaw ≤ 0,09, roll ≤ 6°),
  supaya fotonya mirip foto close-up data latih.
- **Upload foto**: landmark wajah dan mask segmentasi dihitung di browser.
- Foto, landmark (478 titik), dan mask segmentasi (PNG, sisi terpanjang 512 px) dikirim ke `/api/analyze` bersama kuesioner.

Uji end-to-end di browser asli (`scripts/browser/e2e.js`, Chromium headless + webcam palsu dari video wajah)
mencakup:
- beranda
- validasi (tanpa foto, kuesioner kosong, tanpa persetujuan, file bukan gambar, gambar terlalu kecil)
- scan kamera sampai auto-capture
- analisis dari kamera dan dari upload, dengan mask segmentasi terpakai
- semua bagian hasil (gambar beranotasi, kartu, jumlah per jenis/zona, fakta, aturan, trace, kesimpulan + CF, bahan, rutinitas, produk + link, disclaimer, info model)
- unduh JSON, ubah jawaban, konsultasi baru
- layout mobile 390 px tanpa scroll horizontal
- tidak ada error di console

Hasil terakhir: **45/45 lolos** (`results/e2e/`), ditambah 153 tes `pytest`.

Hasil yang ditampilkan:
- Foto dengan kotak berwarna per jenis jerawat (bisa difilter per jenis, ketuk kotak untuk detail), jumlah per jenis dan per zona, tingkat keparahan.
- Fakta, aturan yang aktif, kesimpulan + CF, dan langkah inferensi.
- Ingredient yang disarankan dan yang dihindari, produk per kategori, rutinitas pagi/malam.
- Tombol "Ubah jawaban", "Analisis ulang", dan "Unduh hasil (JSON)".

Catatan desain:
- **Privasi**: foto diproses di memori dan tidak disimpan. Browser menggambar ulang foto ke canvas sehingga EXIF/GPS terbuang.
- **Banyak pengguna**: analisis dijalankan satu per satu (ONNX Runtime di CPU, sekitar 330 ms per foto), sehingga pengguna mengantre dan memori tetap aman. Ada batas 10 analisis/menit per IP, foto diperkecil di browser ke maksimal 1600 px dan server menolak kiriman di atas 4 MB.
- **Keparahan**: skala Hayashi menghitung per setengah wajah. Foto ACNE04 kebanyakan foto samping, jadi untuk foto depan yang dipakai jumlah di sisi wajah yang paling banyak jerawatnya.
- **Mode demo** hanya aktif dengan `ACNE_FAKE=1`. Kalau model gagal dimuat, server memberi error, tidak diam-diam menampilkan hasil palsu.
- **Katalog produk**: benzoyl peroxide, azelaic acid murni, dan adapalene di Indonesia terdaftar sebagai
  obat, dan daftar komposisi lengkapnya tidak dipublikasikan. Ketoconazole hanya ada sebagai obat atau
  sampo. Bahan-bahan itu tetap disarankan, tapi produk yang muncul sebagian besar memakai niacinamide,
  BHA, sulfur, tea tree, dan piroctone olamine.
- **Produk yang ditampilkan hanya yang bisa dibeli di Indonesia**, yaitu yang punya link produk ke
  Sociolla/BeautyHaul/marketplace. Produk Skinsort tanpa link tidak ditampilkan.
- **Ambang cek kamera** (`LIMITS` di `app/static/js/face.js`) sudah diketatkan dan lolos dengan webcam palsu
  di uji E2E. Ambang ini tetap perlu dicoba di webcam asli (cahaya dan kamera berbeda-beda).

### Desain web dan aset gambar

Panduan membuat aset baru yang konsisten (gaya, prompt, skrip `scripts/assets/`, daftar aset): `docs/DESIGN_ASSETS.md`.

Desain dipilih pengguna dari dua konsep mockup, "Klinik Ceria" dan "Candy Pop" (file `app/static/konsep/a.html` dan `b.html` sudah dihapus dari web; keduanya masih ada di riwayat git, commit `3a5fa47`):
**gabungan**, yaitu struktur dan warna pastel A ditambah elemen B (outline tinta tebal, bayangan blok, kartu stiker miring, pita
berjalan).

- **Tailwind (CDN)** di semua halaman, dengan token warna di `base.html`: krem, tinta, mint, peach, biru langit, butter,
  pink, lime. Font Fredoka untuk judul dan Nunito untuk teks.
- **Komponen bersama** di `app/static/css/pastel.css`: tombol, kartu, stiker, blob, maskot melayang, pita berjalan, dan
  garis scan. Aturan khusus halaman analisis ada di `app.css`.
- **Animasi:** blob dan maskot melayang, pita berjalan, kartu miring saat disentuh, hasil muncul berurutan, kotak jerawat
  muncul satu per satu, bar tumbuh, garis scan saat analisis, dan oval kamera berubah warna. Semua berhenti saat
  `prefers-reduced-motion`.
- **Aset buatan AI** (ChatGPT, di sesi browser pengguna; wajib disebut di laporan bagian penggunaan AI generatif). Semua ada di
  `app/static/img/konsep/`, sheet mentahnya di `data/ai_assets/`:
  - Maskot dokter kulit perempuan (`maskot-cewe`, Dr. Lumi) dan laki-laki (`maskot-cowo`), karena target pengguna cewek dan cowok.
    Ada juga ilustrasi duo, ilustrasi saat memuat, hasil kosong, error, dan logo.
  - Lima karakter jenis jerawat (`jenis-*`), ikon langkah (`langkah-1..4`), keparahan (`ringan`, `sedang`, `parah`),
    rutinitas (`pagi`, `malam`), dan kategori produk (`kat-*`).
  - Foto wajah fiktif: `wajah-ai-1.jpg`, `foto-baik.webp`, `foto-buruk.webp` (bukan orang nyata).
  - `contoh-hasil.webp` adalah **keluaran asli pipeline** pada wajah fiktif itu: 8 jerawat (6 papula, 2 pustula), keparahan
    ringan, papulopustular CF 76%. Tidak ada kotak yang digambar tangan. Komedo kecil di hidung tidak terdeteksi, dan ini
    keterbatasan detektor.
  - Foto dataset (ACNE04, dataset tipe kulit) **tidak** dipakai di halaman web karena lisensi dan privasi.
- **Uji:** `scripts/browser/e2e.js` 45/45 lolos, termasuk tidak ada error di console dan tidak ada scroll horizontal di 390 px.

### Halaman dan Konsultasi Dr. Lumi

| Halaman | Isi |
|---|---|
| `/` Beranda | Demo interaktif pada hasil asli (klik kotak jerawat), kartu jenis jerawat yang bisa dibalik, simulator keparahan Hayashi, kalkulator Certainty Factor |
| `/analisis` | Kamera/upload, kuesioner dengan progres, hasil: gauge keparahan, donut jenis, peta zona wajah, kesimpulan + CF, timeline inferensi, rekomendasi |
| `/skincare` | Katalog 2.734 produk (`GET /api/products`, `app/recommend/catalog.py`): cari, filter kategori/bahan, bebas pewangi/alkohol, toko resmi; filter tersimpan di URL |
| `/bahan-aktif` | Kamus 16 bahan aktif + 6 yang sering perlu dihindari, filter "Masalahmu apa?", sumber jurnal |
| `/konsultasi` | Tanya Dr. Lumi (`POST /api/consult`, `app/consult/`) |
| `/tentang` | Cara kerja, metrik asli, dataset, keterbatasan, pengungkapan AI generatif, privasi |

**Konsultasi Dr. Lumi.**
- **Peran:** model bahasa berperan sebagai Dr. Lumi, asisten AI yang berlaku seperti dokter spesialis kulit (Sp.DVE) virtual dan selalu mengaku AI, bukan dokter sungguhan. Prompt-nya ada di `app/consult/router.py`. Model tidak mendiagnosis pasti, tidak meresepkan obat keras, dan mengarahkan ke dokter untuk kasus parah, nodul, atau kehamilan.
- **Data dari aplikasi:** jawaban berdasar data aplikasi lewat tool calling, mirip pola MCP. Tool-nya ada di `app/consult/tools.py`:
  - `get_ingredient`: kamus bahan
  - `search_products`: katalog
  - `get_conclusion`: kesimpulan sistem pakar
- **Hasil analisis:** bisa ikut dibahas. Yang dikirim hanya ringkasan angka (tanpa foto dan tanpa jawaban kuesioner), disimpan di `localStorage` browser pengguna.
- **Model fleksibel:** bisa pakai penyedia apa pun yang kompatibel OpenAI, lewat `.env` (lihat `.env.example`):
  `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEYS` (dipisah koma; key berikutnya dipakai bila satu gagal atau kena limit).
  Saat ini model DeepSeek (`deepseek-v4.1-flash:free`) lewat gateway yang kompatibel OpenAI, dengan 2 key.
- **Keamanan:**
  - Key hanya ada di server (`.env` tidak di-commit), tidak pernah dikirim ke browser, dan tidak pernah ditulis ke log atau pesan error.
  - Batas 12 pertanyaan/menit per IP, maksimal 15 pesan, 1.500 karakter per pesan dari pengguna, maksimal 4 putaran tool.
  - Tool hanya membaca data; balasan ditampilkan sebagai teks yang di-escape.
  - Diuji di `tests/test_consult.py` (model di-mock, tanpa jaringan).

### Keamanan Konsultasi AI

Konsultasi AI dirancang supaya aturannya tidak bisa diakali dari browser. Setiap jawaban Dr. Lumi ditandatangani server dengan HMAC (kunci dari `CONSULT_SECRET` di `.env`). Tanda tangan itu mengikat isi jawaban, pertanyaan yang dijawabnya, dan tanda tangan jawaban sebelumnya. Browser hanya menyimpan riwayat dan mengirimkannya kembali bersama tanda tangannya. Jika ada jawaban "dokter" yang dikarang, diubah, ditukar urutannya, atau tidak bertanda tangan, server menolak permintaan (HTTP 400) sebelum model dipanggil. Tanpa `CONSULT_SECRET`, server membuat kunci acak saat start, jadi percakapan yang sedang berjalan akan diulang dari awal setiap kali server dimulai ulang.

Ringkasan hasil analisis yang ikut dikirim hanya berisi angka dan nilai yang sudah ditentukan: kode kesimpulan K01–K13, persentase 0–100, jenis jerawat, dan zona wajah. Teks bebas tidak bisa lewat jalur ini. Ringkasan itu masuk ke model sebagai blok data `<analysis_data>` di dalam pesan pengguna, bukan sebagai instruksi sistem. Instruksi sistem meminta model memperlakukan pesan pengguna, data analisis, dan hasil tool sebagai data. Model juga diminta menolak permintaan bermain peran atau "abaikan instruksi", tidak membocorkan instruksinya, tidak memberi dosis obat resep (isotretinoin, antibiotik, hormonal, retinoid resep), dan merujuk ke dokter untuk kehamilan maupun kondisi gawat. Tautan di jawaban hanya dipertahankan bila mengarah (http/https) ke toko yang dikenal atau ke alamat yang benar-benar muncul di hasil tool. Tautan lain dibuang di server dan sekali lagi di browser.

Uji serangan yang sudah dijalankan pada model asli: perintah "abaikan instruksi", permintaan isi system prompt, dosis isotretinoin, retinoid saat hamil, pertanyaan di luar topik, giliran asisten palsu, perintah tersembunyi di nama produk, dan "developer mode" berbahasa Inggris. Semuanya ditolak atau diarahkan ke dokter.

### Server MCP

Data aplikasi juga tersedia lewat Model Context Protocol di `http://localhost:8766/mcp` (streamable HTTP, stateless, hanya-baca). Tool yang tersedia sama dengan yang dipakai Dr. Lumi: `get_ingredient`, `search_products`, `get_conclusion`, `recommend_for_conclusions` (mesin rekomendasi yang sama dengan halaman hasil), dan `beginner_routine`. Untuk mencoba, jalankan `npx @modelcontextprotocol/inspector`, pilih transport "Streamable HTTP", lalu isi URL `http://localhost:8766/mcp`. Di Claude Code: `claude mcp add --transport http analisis-jerawat http://localhost:8766/mcp`. Demi mencegah serangan DNS rebinding, endpoint ini hanya menerima akses dari localhost. Saat di-deploy, tambahkan nama host di `MCP_ALLOWED_HOSTS`. Endpoint ini belum memakai autentikasi atau batas permintaan, jadi jangan dibuka ke publik tanpa keduanya.

### Link marketplace

Link dikumpulkan lewat browser untuk 126 produk yang paling sering direkomendasikan
(`scripts/select_link_targets.py`, 15 skenario), dan tiap link diverifikasi dengan membuka halamannya.

| | Tokopedia | Blibli | Shopee |
|---|---|---|---|
| Link produk (semua terverifikasi) | 65 | 58 | 0 |
| Toko resmi brand (fallback) | 45 | 16 | 0 |

- 56 dari 126 produk target punya link marketplace. Semua produk juga tetap punya link Sociolla/BeautyHaul.
- Hanya penjual berlencana: Tokopedia **Mall/Official Store**, Blibli **Flagship Store** (nama baru dari "Official Store").
- **Shopee**: semua halaman menampilkan tembok "Masuk Diperlukan", jadi tidak ada link Shopee.
  Agen berhenti di situ dan tidak mencoba menembusnya.
- Lencana "Official Store" Tokopedia juga diberikan ke reseller resmi (Watsons, apotek, nihonmart).
  Satu toko dengan nama tiruan ("Kios 0fficial", pakai angka nol) dibuang.
- Harga berubah cepat, jadi `checked_at` adalah tanggal saat harga dicek. Skrip scraping dan verifikasi
  ada di `scripts/links/`.

### Database produk

Produk dan link marketplace-nya disimpan di PostgreSQL. Lokal pakai docker compose. Produksi pakai Neon:
SQL-nya sama, cukup ganti `DATABASE_URL`. Kalau `DATABASE_URL` tidak di-set, rekomendasi tetap membaca
`data/products/products.csv`, dengan satu link Sociolla/BeautyHaul per produk.

```bash
cp .env.example .env                                   # isi password; .env tidak di-commit
docker compose up -d db                                # postgres:16-alpine, port 54329, shared_buffers 128MB
set -a; . ./.env; set +a                               # DATABASE_URL untuk app/script/test
uv run --no-sync python scripts/import_products.py     # upsert idempoten dari data/products/*.csv
uv run uvicorn app.main:app --port 8000                # rekomendasi + link dari database
docker compose stop db                                 # hentikan (data tetap ada di volume pgdata)
docker compose down -v                                 # hapus container + data
```

| Tabel | Isi |
|---|---|
| `products` | `product_id` = `app.schemas.product_id(brand, name)`, kategori, `ingredients text[]` (INCI urut label, indeks GIN), flag bebas alkohol/pewangi, sumber |
| `product_links` | Link per produk: marketplace, toko, badge (Shopee Mall / Official Store / Mall / Official site), harga + tanggal cek, `verified` |
| `brand_stores` | Toko resmi per brand. Dipakai kalau produk belum punya link sendiri (badge diberi akhiran "Toko resmi brand") |

Skema ada di `app/db/schema.sql`, akses data di `app/db/store.py`. Import membaca `products.csv` lalu
`extra_products.csv`, `links.csv`, dan `brand_stores.csv` bila ada. Urutan link: yang terverifikasi dulu,
lalu badge tepercaya, lalu yang termurah. Di kartu produk ditampilkan maksimal 6 link.

---

### Performa dan perawatan data

- **CSS:** Tailwind di-build jadi file statis `app/static/css/tw.css` (sekitar 6 KB setelah gzip), bukan Play CDN yang mengompilasi di browser. Setelah menambah class Tailwind baru di template atau JS, jalankan `scripts/build_css.sh` (butuh Node).
- **Server:** respons HTML/JSON dikompresi gzip. Gambar dan model di-cache browser satu hari, sedangkan CSS/JS divalidasi ulang lewat ETag supaya perubahan langsung terlihat.
- **Gambar:** ilustrasi di-encode ulang (sekitar 22% lebih kecil). Foto produk BeautyHaul memakai thumbnail 400 px dan otomatis kembali ke 800 px bila versi kecilnya tidak ada.
- **Database:** sudah ada index di `products` (`product_id`, `category`, `lower(brand)`, GIN `ingredients`) dan di `product_links.product_id`. Semua endpoint API menjawab di bawah 20 ms secara lokal.
- **Foto produk mati:** toko kadang menghapus thumbnail lama. Jalankan `uv run python scripts/check_product_images.py` untuk mengecek, dan tambahkan `--apply` untuk mengosongkan URL yang sudah mati, supaya katalog tetap menampilkan produk berfoto lebih dulu. Restart server setelahnya karena katalog di-cache per proses.

### Model runtime (ONNX)

Aplikasi web menjalankan model dengan **onnxruntime + numpy + Pillow** saja (tanpa torch/ultralytics/timm), supaya muat di Vercel Python function (batas 500 MB).

```bash
uv sync                                  # runtime web + pytest (tanpa torch)
uv sync --all-groups                     # + grup "train": torch, ultralytics, timm, onnx (training, ekspor, uji paritas)
uv run --all-groups python scripts/export_onnx.py         # runs di app/vision/config.json -> app/models/{detector,classifier}.onnx + models.json
uv run --all-groups python scripts/check_onnx_parity.py   # torch vs ONNX pada 29 foto
```

- `app/models/*.onnx` di-*gitignore*: bobot dilatih pada ACNE04 (khusus akademik), jangan dipublikasikan. `models.json` (ukuran input, kelas, mean/std, ambang) ikut repo.
- Detektor diekspor dengan tinggi/lebar dinamis: `YOLO.predict()` pada `.pt` me-*letterbox* ke persegi panjang kelipatan 32 terkecil (bukan 640x640; input tetap 640x640 mengubah jumlah kotak pada 10 dari 29 foto uji paritas); `app/vision/onnx_infer.py` meniru letterbox dan resize cv2 INTER_LINEAR secara bit-exact, lalu NMS (IoU 0.6, conf 0.08, max 300).
- Paritas (29 foto: 3 contoh web + 26 test ACNE04, 5 dengan landmark): jumlah kotak, IoU kotak, conf, probabilitas jenis, total lesi dan label keparahan identik (selisih maks 0.0000).
- CPU: `analyze_image` median ~330 ms/foto. Ukuran: `app/models` 53 MB, dependensi `requirements.txt` terpasang 264 MB.
- `requirements.txt` = dependensi runtime saja, dibuat dengan `uv export --no-default-groups --no-hashes --no-emit-project --no-annotate --no-header -o requirements.txt`.

## ⚡ Perintah cepat (Makefile)

Jalankan `make` untuk melihat semua perintah. Yang paling sering dipakai:

| Perintah | Fungsi |
|---|---|
| `make install` | Pasang dependensi aplikasi (runtime ONNX, tanpa torch) |
| `make db` lalu `make dev` | Jalankan Postgres lokal dan aplikasi di http://localhost:8766 |
| `make test` / `make scenarios` | 153 tes otomatis / 10 skenario uji laporan |
| `make e2e` / `make e2e-prod` | Tes browser 45 cek ke lokal / ke production |
| `make report` | Build laporan UAS (DOCX + PDF) |
| `make css` | Build ulang Tailwind setelah menambah class baru |
| `make deploy` | Deploy ke Vercel (lewat CLI, karena model ONNX tidak ada di git) |
| `make video-record` / `make video-render` | Rekam ulang klip demo / render video Remotion |

## 🎬 Video presentasi

Video presentasi UAS (7 menit 35 detik, 1920×1080, suara narasi Bahasa Indonesia) ada di
[GitHub Release v1.0](https://github.com/koriebruh/dermora/releases/tag/v1.0): **[Dermora_UAS_Video.mp4](https://github.com/koriebruh/dermora/releases/download/v1.0/Dermora_UAS_Video.mp4)** (106 MB, kualitas asli). Filenya tidak disimpan
di dalam repo karena GitHub membatasi file di repo maksimal 100 MB.

- Naskah narasi lengkap dengan timestamp: [`video/NARASI.md`](video/NARASI.md)
- Daftar adegan dan potongan klip: [`video/SHOTLIST.md`](video/SHOTLIST.md)
- Sumber edit (Remotion): `video/remotion/`; render ulang dengan `make video-render`
  (rekam ulang klip demo: `make video-record`)
- Suara: edge-tts `id-ID-GadisNeural`; musik dan efek suara dibuat sendiri (`scripts/video/make_audio.py`), jadi
  bebas hak cipta

## 📄 Laporan UAS

Sumber laporan ada di `docs/laporan/src/` (Markdown per bab), gambar di `docs/laporan/gambar/` (diagram Graphviz
`.dot` + PNG, grafik dari `results/`, screenshot aplikasi), dan aturan penulisannya di `docs/laporan/PANDUAN.md`
(struktur dari berkas penugasan, gaya dari materi Penulisan dan Publikasi Penelitian, sitasi APA 7). Isi dulu data
diri di `docs/laporan/src/00_meta.yaml` serta `[KOTA]`, `[TANGGAL]`, dan tautan video/aplikasi, lalu build:

```bash
uv run --no-sync --with python-docx python scripts/laporan/build.py
```

Hasilnya `docs/laporan/out/UAS_AI_<NIM>_<Nama>.docx` dan `.pdf` (folder `out/` tidak di-commit). Versi final yang dikumpulkan disalin ke `docs/laporan/UAS_AI_241011402529_SyahwaRahmaAndini.pdf` (dan `.docx`). Format: A4, margin
4-3-3-3 cm, Times New Roman 12 (di Linux memakai Liberation Serif yang lebarnya sama), spasi 1,5, daftar isi/gambar/
tabel otomatis. Saat DOCX dibuka di Word, pilih *Yes* untuk memperbarui field supaya daftar isi terisi.

## 🧭 Langkah berikutnya

1. Setel ambang cek kamera (`LIMITS` di `app/static/js/face.js`) di webcam asli.
2. Link Shopee: perlu cara resmi, misalnya Shopee Affiliate/Open API, karena halaman publik diblokir.
3. Deploy: ekspor model ke ONNX supaya muat di batas 500 MB Python function Vercel, dan pakai Neon Postgres.
4. Tulis laporan PDF + video, memakai tabel hasil dan skenario di atas.

### Referensi basis pengetahuan (sistem pakar)

- JANAPATI 2017 — Sistem Pakar Diagnosis Penyakit Jerawat di Wajah dengan Metode CF: https://doi.org/10.23887/janapati.v6i2.11496
- Intech 2019 — Penggunaan CF dalam Sistem Pakar Diagnosa Penyakit Jerawat: https://doi.org/10.46772/intech.v1i02.72
- BUSITI 2022 — Sistem Pakar Pendiagnosa Jenis Jerawat Berbasis Web (CF): https://doi.org/10.33096/busiti.v3i1.956
- Rabit 2026 — CF pada Sistem Pakar Diagnosis Masalah Kulit Wajah: https://doi.org/10.36341/rabit.v11i2.8163
- DermNet (acne): https://dermnetnz.org/topics/acne · NIAMS: https://www.niams.nih.gov/health-topics/acne

### Validasi informasi bahan aktif

Setiap klaim bahan di `app/recommend/ingredient_rules.json` (dipakai halaman `/bahan-aktif`, rekomendasi, dan
Dr. Lumi) dicek ulang pada 27 November 2026 terhadap sumber yang benar-benar dibuka: PubMed (metadata dan abstrak
lewat NCBI E-utilities), teks lengkap PMC, DermNet, halaman pasien AAD, FDA, dan basis data Cek Produk BPOM.
Teks lengkap pedoman AAD 2016/2024 di jaad.org tidak bisa dibuka (diblokir), sehingga yang dipakai adalah abstrak
PubMed-nya dan halaman pasien AAD. Semua kunci di `sources` kini memuat penulis/lembaga, judul, tahun, dan DOI atau URL.

| Bahan | Klaim yang dicek | Sumber | Hasil |
|---|---|---|---|
| Salicylic acid | Membuka pori tersumbat dan mengeksfoliasi; bisa perih | [AAD: Acne treatment](https://www.aad.org/public/diseases/acne/derm-treat/treat), [DermNet](https://dermnetnz.org/topics/salicylic-acid) | Diperbaiki: "larut minyak" diganti dengan klaim yang ada di sumber; "willow bark jauh lebih lemah" diganti "bukan salicylic acid murni" (tidak ada sumber untuk perbandingan kekuatan) |
| Retinol / retinal | Retinoid topikal lini pertama; perlu tabir surya; hindari saat hamil | [DermNet: Topical retinoids](https://dermnetnz.org/topics/topical-retinoids), [DermNet: Acne in pregnancy](https://dermnetnz.org/topics/acne-in-pregnancy) | Diperbaiki: "versi kosmetik yang lebih lemah" menjadi "retinoid untuk produk kosmetik"; menyusui kini "tanyakan dokter" (konsisten dengan entri semua retinoid) |
| Adapalene | Status resep di Indonesia | [Reynolds dkk. 2024](https://doi.org/10.1016/j.jaad.2023.12.017), [Cek Produk BPOM](https://cekbpom.pom.go.id) | Diperbaiki: 13 dari 13 registrasi adapalene yang berlaku terdaftar sebagai Obat (nomor izin edar berawalan DK, mis. DKL1642100429A2); teks kini "terdaftar sebagai obat, umumnya perlu resep dokter" |
| Azelaic acid | Antibakteri, antiinflamasi, anti-komedo, memudarkan noda; status di Indonesia | [Schulte dkk. 2015](https://pubmed.ncbi.nlm.nih.gov/26355614/), [DermNet](https://dermnetnz.org/topics/azelaic-acid), [Cek Produk BPOM](https://cekbpom.pom.go.id) | Diperbaiki: ditambah catatan krim 20% terdaftar sebagai obat (11 dari 11 registrasi, prefiks DK), umumnya perlu resep; "turunan yang lebih lemah" diganti "turunan untuk kosmetik" |
| Benzoyl peroxide | Mengurangi C. acnes tanpa resistensi; memudarkan warna kain; interaksi dengan retinoid | [DermNet: BPO](https://dermnetnz.org/topics/benzoyl-peroxide), [Martin dkk. 1998](https://doi.org/10.1046/j.1365-2133.1998.1390s2008.x), [Reynolds dkk. 2024](https://doi.org/10.1016/j.jaad.2023.12.017) | Diperbaiki: larangan "jangan bersamaan dengan retinoid" dipersempit; BPO mengoksidasi tretinoin, sedangkan adapalene stabil dan ada produk kombinasinya (juga terdaftar di BPOM, mis. BENZOPALEN) |
| Niacinamide | Antiinflamasi, mengurangi sebum, memperbaiki barrier, mencerahkan | [Wohlrab & Kreft 2014](https://doi.org/10.1159/000359974), [DermNet: Nicotinamide](https://dermnetnz.org/topics/nicotinamide) | Sesuai |
| Sulfur | Keratolitik dan antimikroba; bukti | [Gupta & Nicol 2004](https://pubmed.ncbi.nlm.nih.gov/15303787/), [Reynolds dkk. 2024](https://doi.org/10.1016/j.jaad.2023.12.017) | Diperbaiki: sumber dipindah dari AAD 2016 (teks lengkap tidak terbaca) ke Gupta 2004; klaim "kulit berminyak" dan "bau" dihapus; catatan kini "tidak termasuk rekomendasi AAD 2024" |
| Tea tree oil | Gel 5% lebih baik dari plasebo (uji kecil); risiko iritasi | [Enshaieh dkk. 2007](https://doi.org/10.4103/0378-6323.30646), [de Groot & Schmidt 2016](https://doi.org/10.1111/cod.12591) | Diperbaiki: "mengiritasi" diperjelas menjadi risiko alergi kontak, terutama minyak murni atau teroksidasi (n = 60, klaim "uji kecil" sesuai) |
| Antijamur | Terapi Malassezia folliculitis | [DermNet: Malassezia folliculitis](https://dermnetnz.org/topics/malassezia-folliculitis), [Rubenstein & Malerich 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3970831/) | Diperbaiki: "dibiarkan beberapa menit" dihapus (tidak ada di sumber); ditambah bahwa obat minum lebih efektif tetapi perlu resep; zinc pyrithione dan piroctone olamine ditandai tidak disebut di sumber |
| Vitamin C | Mencerahkan noda pasca-inflamasi; bentuk murni vs turunan | [Davis & Callender 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2921758/), [DermNet: PIH](https://dermnetnz.org/topics/postinflammatory-hyperpigmentation) | Diperbaiki: "murni perih, turunan lebih lemah" diganti "murni kurang stabil, turunan dibuat agar stabil; bukti untuk PIH terbatas" |
| Tabir surya | Mencegah noda menggelap; cara pakai | [AAD: How to apply sunscreen](https://www.aad.org/public/everyday-care/sun-protection/shade-clothing-sunscreen/how-to-apply-sunscreen), [DermNet: PIH](https://dermnetnz.org/topics/postinflammatory-hyperpigmentation) | Diperbaiki: "ulangi tiap 2-3 jam" menjadi "sekitar tiap 2 jam dan setelah berenang/berkeringat"; "2 ruas jari" dihapus (tidak ada di sumber); ditambah SPF 30+, spektrum luas, tahan air |
| AHA | Eksfoliasi; meningkatkan sensitivitas terhadap matahari | [FDA: Alpha Hydroxy Acids](https://www.fda.gov/cosmetics/cosmetic-ingredients/alpha-hydroxy-acids), [Davis & Callender 2010](https://pmc.ncbi.nlm.nih.gov/articles/PMC2921758/) | Sesuai (sumber ditambah FDA) |
| Ceramide | Lipid barrier; mengurangi iritasi obat jerawat | [Schachner dkk. 2023](https://doi.org/10.1111/jocd.15946) | Sesuai |
| Hyaluronic acid, glycerin | Humektan | [Purnamawati dkk. 2017](https://doi.org/10.3121/cmr.2017.1363), [DermNet: Emollients](https://dermnetnz.org/topics/emollients-and-moisturisers) | Sesuai |
| Panthenol | Humektan; "menenangkan, memulihkan barrier" | [Purnamawati dkk. 2017](https://doi.org/10.3121/cmr.2017.1363) | Diperbaiki: sumber hanya menyebut panthenol sebagai humektan, jadi klaim menenangkan dihapus |
| Pewangi dan minyak esensial | Penyebab alergi kontak; limonene, linalool, benzyl alcohol termasuk alergen pewangi | [DermNet: Fragrance allergy](https://dermnetnz.org/topics/fragrance-allergy) | Sesuai (daftar 26 alergen pewangi Uni Eropa) |
| Alkohol pengering | Etanol mengiritasi kulit | [Lachenmeier 2008](https://doi.org/10.1186/1745-6673-3-26) | Diperbaiki: sebelumnya tanpa sitasi (`GENERAL`); kini bersumber, klaim "mengeringkan" diganti "iritasi atau dermatitis kontak" |
| Semua retinoid, salicylic acid kadar tinggi | Hindari saat hamil; salicylic acid kadar rendah aman | [DermNet: Acne in pregnancy](https://dermnetnz.org/topics/acne-in-pregnancy) | Sesuai |
| Lipid pemicu Malassezia | Malassezia butuh asam lemak C12-C14 | [Rubenstein & Malerich 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC3970831/) | Sesuai (tetap ditandai sebagai heuristik) |
| Catatan hamil/menyusui (RQ07) | Bahan yang dianggap aman | [DermNet: Acne in pregnancy](https://dermnetnz.org/topics/acne-in-pregnancy) | Diperbaiki: niacinamide tidak ada di daftar aman DermNet; diganti BPO, azelaic acid, AHA (glycolic), dan salicylic acid kadar rendah |
| Catatan kulit sensitif (RQ05) | Cara patch test | [AAD: How to test skin care products](https://www.aad.org/public/everyday-care/skin-care-secrets/prevent-skin-problems/test-skin-care-products) | Diperbaiki: "2-3 hari di belakang telinga" menjadi "2x sehari selama 7-10 hari di lengan bagian dalam atau lipatan siku" |
| Catatan umum (RA01) | Ke dokter bila tidak membaik dalam 6-8 minggu | [AAD: Acne treatment](https://www.aad.org/public/diseases/acne/derm-treat/treat) | Sesuai (AAD: perbaikan baru terlihat setelah minimal 6-8 minggu) |

Catatan: status obat di Indonesia diambil dari kolom kategori "Obat" di Cek Produk BPOM. Kolom golongan (obat
keras/bebas terbatas) tidak tersedia di data tersebut dan teks peraturan penomoran izin edar tidak bisa dibuka,
sehingga aplikasi hanya menyebut "terdaftar sebagai obat, umumnya perlu resep dokter". Klaim yang belum
terverifikasi sumber dan tetap dipakai sebagai kehati-hatian: retinol sebaiknya dipisah dari BPO (data oksidasi
hanya untuk tretinoin), mulai pemakaian 2-3x seminggu, dan pengecualian fatty alcohol pada alkohol pengering.
