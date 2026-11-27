# Panduan desain dan aset (generate di ChatGPT)

Panduan ini supaya setiap aset baru terlihat satu keluarga dengan yang sudah ada, siapa pun yang membuatnya dan
dengan akun ChatGPT mana pun. Urutannya: baca **1. Gaya**, salin **2. Prompt dasar**, pakai template di **3**, proses
hasilnya dengan **4**, lalu catat di **5. Daftar aset**.

---

## 1. Gaya (style bible)

**Kesan:** pastel, playful, ramah, rapi, cocok untuk remaja dan dewasa muda (cewek dan cowok).

| Unsur | Aturan |
|---|---|
| Teknik | Stiker chibi 2D flat, outline gelap lembut dan tebal, sedikit kilau putih, tanpa tekstur kasar atau 3D |
| Palet | mint `#a8e6cf`, peach `#ffc4ad`, biru langit `#a8d8ff`, kuning butter `#ffe38a`, pink `#ffb3cb`, lime `#c9f27b`, krem latar `#fff8f1`, tinta `#2d2a32` |
| Latar | **transparan** (PNG). Pola latar (tekstur) memakai warna pucat di atas krem atau biru muda |
| Teks | **tidak boleh ada teks, huruf, label, atau watermark** di gambar; semua teks ada di HTML |
| Wajah | ikon UI **tanpa wajah** (supaya rapi); karakter, produk lucu, dan ilustrasi **boleh** berwajah |
| Komposisi | satu subjek jelas; sheet ikon = **satu baris**, jarak lebar, ukuran sama |

**Karakter tetap (jangan diubah bentuknya):**
- **Maskot cewek (`maskot-cewe`) = Dr. Lumi:** dokter kulit perempuan muda, rambut bob pendek hitam (tanpa hijab), mata besar cokelat, pipi merona, jas putih, scrub mint, sepatu putih, memegang kaca pembesar dan clipboard pink.
- **Maskot cowok (`maskot-cowo`):** dokter kulit laki-laki muda, rambut hitam pendek rapi, jas putih, scrub mint, stetoskop, memegang tablet.
- **Geng jerawat (`jenis-*`):** bulatan lucu berwajah.
  - komedo hitam: krem dengan titik hitam, malu
  - komedo putih: putih kecil, polos
  - papula: merah muda, kesal
  - pustula: merah dengan puncak kuning, kaget
  - nodul: merah tua besar, kesakitan

**Web (untuk konteks, bukan di gambar):** font Fredoka (judul), Nunito (isi), Gochi Hand (catatan tangan);
outline 2px tinta, bayangan blok `5px 5px 0 #2d2a32`, sudut 28px. Token ada di `app/templates/base.html` dan
`app/static/css/pastel.css`.

---

## 2. Prompt dasar (selalu ditempel di depan prompt)

```
Gaya stiker chibi 2D flat dengan outline lembut gelap yang tebal dan warna pastel (mint #a8e6cf, peach #ffc4ad,
biru langit #a8d8ff, kuning butter #ffe38a, pink #ffb3cb), sedikit kilau putih, sama seperti maskot dokter kulit
aplikasi: Dr. Lumi, dokter kulit perempuan muda berambut bob pendek hitam (tanpa hijab), mata besar cokelat, pipi
merona, jas putih, scrub mint, sepatu putih; dan laki-laki muda berambut hitam pendek berjas putih dengan scrub mint. Latar transparan (PNG), tanpa teks, tanpa label, tanpa watermark.
```

Selalu akhiri prompt dengan: **"Langsung buat satu gambar sekarang, jangan bertanya."** Kalau tidak, ChatGPT kadang
membalas dengan pertanyaan, bukan gambar. `gen_chatgpt.py` menambahkannya otomatis.

**Tips akun baru:** `gen_chatgpt.py` bisa meng-upload referensi otomatis: awali prompt job pertama dengan
`[[ref:data/ai_assets/ref-lumi.png,data/ai_assets/ref-cowo.png]]`. Contoh lengkap: `data/ai_assets/jobs-lumi3.txt`.

- Kirim dulu gambar `app/static/img/konsep/maskot-cewe.webp` dan `maskot-cowo.webp` sebagai referensi, dengan pesan
  "Ini maskot aplikasiku, pertahankan gaya dan desain karakternya persis untuk semua gambar berikutnya."
- Hasilnya jauh lebih konsisten daripada prompt teks saja.

---

## 3. Template prompt per jenis aset

**Ilustrasi karakter atau hero halaman** (simpan ke `data/ai_assets/raw-hero-<nama>.png`):
```
<prompt dasar> Ilustrasi <maskot cewek / maskot cowok / kedua maskot> sedang <aksi>, dengan <properti>.
Untuk ilustrasi utama halaman <nama halaman>.
```

**Sheet ikon UI** (simpan ke `data/ai_assets/raw-ikon-<n>.png`, maks 7 ikon per sheet):
```
Set ikon UI website gaya stiker 2D flat yang konsisten: outline gelap tebal yang sama, bentuk membulat lucu,
warna pastel (mint #a8e6cf, peach #ffc4ad, biru langit #a8d8ff, kuning butter #ffe38a, pink #ffb3cb), sedikit
kilau putih, TANPA wajah agar tetap rapi sebagai ikon. Susun berjajar dalam SATU BARIS horizontal dengan jarak
lebar dan ukuran sama, latar transparan, tanpa teks, tanpa label. N ikon: 1) ..., 2) ..., ...
```

**Sheet benda berwajah** (kategori, rutinitas, keparahan):
```
<prompt dasar> Buat N ikon benda lucu berwajah berjajar dalam satu baris dengan jarak lebar: 1) ..., 2) ...
```

**Pola latar seamless** (simpan ke `data/ai_assets/raw-pola-<nama>.png`):
```
Buat pola seamless (bisa diulang tanpa sambungan) berupa <doodle/gelembung> garis tipis lucu bertema skincare,
warna <mint dan peach> sangat pucat di atas latar <#fff8f1>, sangat halus dan tidak ramai, untuk tekstur latar
website. Persegi 1:1, tanpa teks.
```

---

## 4. Membuat dan memproses aset

1. **Antrekan job.** Tulis file job di `data/ai_assets/jobs.txt`, satu blok `path|||prompt` per gambar, dipisah baris
   `;;;`:
   ```
   data/ai_assets/raw-ikon-2.png|||Set ikon UI ... 7 ikon: 1) clipboard dengan centang, ...
   ;;;
   data/ai_assets/raw-ikon-3.png|||Set ikon UI ... 7 ikon: 1) matahari, ...
   ```
2. **Jalankan** dari Chrome yang sudah login ChatGPT (remote debugging port 9333, tab chatgpt.com terbuka):
   ```bash
   BU_CDP_URL=http://127.0.0.1:9333 ASSET_JOBS=data/ai_assets/jobs.txt browser-harness < scripts/assets/gen_chatgpt.py
   ```
   Setiap job memulai chat baru dan hanya menyimpan gambar yang benar-benar baru. Keluarannya baris `saved <path>`
   atau `FAILED <path>`. Job yang FAILED biasanya kena batas akun: ganti akun atau tunggu, lalu jalankan ulang job
   itu saja.
3. **Proses.**
   - Ilustrasi tunggal:
     ```bash
     uv run python scripts/assets/clean.py data/ai_assets/raw-hero-x.png app/static/img/konsep/hero-x.webp 720 720
     ```
   - Sheet satu baris:
     ```bash
     uv run python scripts/assets/split_row.py data/ai_assets/raw-ikon-2.png app/static/img/ikon clipboard,gembok,hadiah,otak,kilau,hati,perisai --square 128
     uv run python scripts/assets/split_row.py data/ai_assets/raw-kategori.png app/static/img/konsep kat-cleanser,kat-treatment,kat-moisturizer,kat-suncare --box 320
     ```
   - `clean.py` membuang halo gelap yang sering ditambahkan ChatGPT di tepi transparan, memangkas, lalu menyimpan
     webp. Ia juga menulis `*_preview.jpg` di atas warna krem untuk dicek mata.
   - Kalau ikon saling menempel, `split_row.py` memotong di kolom paling tipis dekat batas bagi rata dan mencetak
     `note: items touch`. Selalu cek preview-nya; kalau ada ikon yang terpotong, generate ulang dengan "jarak lebih
     lebar".
4. **Ukuran standar:**

   | Jenis | Ukuran |
   |---|---|
   | Ilustrasi atau hero | sisi terpanjang 720 px |
   | Karakter atau ikon benda | kotak 320 px |
   | Ikon UI | 128 × 128, transparan, persegi |
   | Logo | 256 |
   | Pola latar | 640 sampai 720 px, tanpa transparansi |

   Format webp, kualitas sekitar 85-90.
5. **Penyimpanan:**
   - File mentah di `data/ai_assets/` (tidak di-commit).
   - File web di `app/static/img/konsep/` (ilustrasi) dan `app/static/img/ikon/` (ikon UI).
   - Di HTML selalu beri `width`, `height`, `alt` (atau `alt=""` bila dekoratif), dan `onerror` bila aset baru belum
     pasti ada.

---

## 5. Daftar aset

Semua dibuat dengan ChatGPT (gambar AI, bukan orang nyata). Wajib disebut di laporan, bagian penggunaan AI generatif.

| File | Isi | Status |
|---|---|---|
| `konsep/maskot-cewe` (Dr. Lumi), `maskot-cowo` | dua maskot dokter, seluruh badan. Dr. Lumi dibuat ulang 27 Nov 2026 tanpa hijab (mentah: `data/ai_assets/raw-lumi.png`, juga dipakai sebagai referensi `ref-lumi.png`) | ✅ |
| `konsep/duo`, `duo-sm` | Dr. Lumi dan dokter cowok dengan cermin oval | ✅ (versi Dr. Lumi) |
| `konsep/loading`, `kosong`, `error`, `404` | memuat, hasil bersih, error, tidak ditemukan | ✅ (loading, kosong, 404 versi Dr. Lumi; error tetap maskot cowok) |
| `konsep/logo` (+ `favicon.png`, `apple-touch-icon.png`) | logo Dermora: wajah Dr. Lumi dalam lingkaran mint | ✅ |
| `konsep/jenis-*` (5) | geng jerawat | ✅ |
| `konsep/langkah-1..4` | kamera, clipboard, kaca pembesar, botol skincare | ✅ |
| `konsep/ringan`, `sedang`, `parah` | wajah tingkat keparahan | ✅ |
| `konsep/pagi`, `malam` | matahari dan bulan | ✅ |
| `konsep/kat-*` (4) | kategori produk | ✅ |
| `konsep/bahan-*` (6) | kategori bahan aktif | ✅ |
| `konsep/hero-skincare`, `hero-bahan`, `hero-konsultasi`, `hero-tentang` | ilustrasi utama halaman, semuanya versi Dr. Lumi (hero-skincare berlatar penuh, bukan transparan) | ✅ |
| `konsep/wajah-zona` | wajah depan dengan zona berwarna | ✅ |
| `konsep/produk-kosong` | botol cadangan untuk produk tanpa foto | ✅ |
| `konsep/pola-doodle`, `pola-gelembung` | tekstur latar | ✅ |
| `img/wajah-ai-1.jpg`, `foto-baik`, `foto-buruk`, `demo-wajah` | wajah fiktif fotorealistik (bukan chibi) | ✅ |
| `ikon/rumah, kaca-pembesar, botol, labu, chat, topi-wisuda, kamera` | ikon UI set 1 | ✅ |
| `ikon/clipboard, gembok, hadiah, otak, kilau, hati, perisai` | ikon UI set 2 | ✅ |
| `ikon/matahari, bulan, stetoskop, daun, peringatan, dunia, filter` | ikon UI set 3 | ✅ |

| `toko/tokopedia`, `blibli`, `sociolla`, `beautyhaul` | logo toko di tombol beli, 64 × 64 | ✅ bukan buatan AI, lihat bawah |

**Logo toko** bukan aset buatan sendiri. Diambil dari situs masing-masing, lalu dipangkas jadi persegi 64 px, dan
dipakai hanya untuk menandai tautan (keterangan ada di footer):
- Tokopedia: Google favicon service `google.com/s2/favicons?domain=tokopedia.com&sz=128`
- Blibli: `static-src.com/siva/asset/10_2023/icon-144px.png` (ikon resmi di `<head>` blibli.com)
- BeautyHaul: `cdn.beautyhaul.com/static/assets/beautyhaul.ico` (ukuran 48 px)
- Sociolla: huruf "s" dari `sociolla.com/assets/img/preload/main-logo.jpg`, karena favicon-nya hanya 16 px

Shopee tidak dipasang karena katalog belum punya satu pun tautan Shopee. Untuk tautan afiliasi nanti, cukup ubah URL
di server sebelum dikirim (satu tempat: `db.sort_links` / `catalog.py`), tampilan tidak perlu diubah.

Catatan: `contoh-hasil.webp` adalah keluaran asli pipeline pada `wajah-ai-1.jpg`, bukan gambar buatan AI.
