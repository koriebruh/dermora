# Panduan Penulisan Laporan UAS — Kecerdasan Buatan

Sumber:
- **[P]** = `Penugasan_UAS_Kecerdasan_Buatan_Proyek_Aplikasi_Cerdas.pdf` (UNPAM, FIK) — **wajib**.
- **[M]** = `4-6 Penulisan dan Publikasi Penelitian.pdf` (berbasis materi romisatriawahono.net/rm) — **aturan penulisan**.
- **(konvensi)** = kebiasaan umum kampus Indonesia, **tidak tertulis** di kedua PDF.

Catatan sumber: PDF penugasan melompat dari Bagian 9 ke Bagian 12 — **Bagian 10 dan 11 tidak ada di berkas**
(isinya tidak diketahui). Jadi **bobot rubrik penilaian tidak diketahui**; yang ada hanya "Penilaian 100 Poin".
Format huruf, spasi, margin, dan jumlah halaman **tidak diatur** [P]: "utamakan keterlacakan metode dan hasil, bukan jumlah halaman".

---

## Bagian A — Struktur wajib laporan (dari penugasan)

Berkas: **satu PDF**, nama `UAS_AI_NIM_NamaLengkap.pdf` [P §8]. Bahasa Indonesia akademik, caption gambar/tabel, sitasi [P §9].
Struktur di bawah mengikuti **[P §9]**; penomoran subbab `x.y` adalah usulan (konvensi), isi tiap butir wajib.

### Halaman awal
- **Sampul** — wajib memuat: judul, nama lengkap, NIM, kelas, program studi, mata kuliah, dosen, tahun akademik [P §9].
- (konvensi) Daftar isi, daftar gambar, daftar tabel.
- **Pernyataan penggunaan AI generatif** — wajib, ringkas: *alat, tujuan penggunaan, bagian yang dibantu* [P §12, §4 butir 8].
  Letak tidak ditentukan; usulan: halaman tersendiri setelah sampul (atau sebelum Daftar Pustaka).

### BAB I — Pendahuluan [P §9]
- 1.1 Latar Belakang
- 1.2 Rumusan Masalah
- 1.3 Tujuan
- 1.4 Manfaat
- 1.5 Batasan Proyek
- (opsional, [M]) 1.6 Sistematika Penulisan

### BAB II — Landasan Teori [P §9]
- 2.1 Ringkasan metode AI yang digunakan (untuk proyek ini: Forward Chaining, Certainty Factor, deteksi objek YOLO, klasifikasi CNN/EfficientNet)
- 2.2 Alasan pemilihan metode (wajib — [P §4 butir 4] "alasan pemilihan metode serta tahapan proses AI wajib dijelaskan")
- 2.3 Referensi sumber data/pengetahuan (dataset + lisensi, sumber aturan & bobot CF)
- (disarankan [M]) Tinjauan studi ≥3 penelitian terkait + tabel *state of the art*, dan kerangka pemikiran

### BAB III — Analisis dan Perancangan [P §9]
- 3.1 Kebutuhan sistem (fungsional & nonfungsional)
- 3.2 Arsitektur / flowchart
- 3.3 Rancangan proses AI (alur input → prapemrosesan → inferensi → hasil; langkah inferensi; rumus kombinasi CF)
- 3.4 Struktur data / knowledge base (fakta, aturan, kesimpulan, bobot)
- 3.5 Desain antarmuka

### BAB IV — Implementasi dan Pengujian [P §9]
- 4.1 Lingkungan pengembangan
- 4.2 Modul penting beserta penjelasan (modul inti AI harus bisa ditunjukkan di kode [P §6])
- 4.3 Tangkapan layar (beranda/petunjuk, form input + validasi, hasil + penjelasan, jalankan ulang [P §6])
- 4.4 Tabel skenario uji — **minimal 5 skenario** [P §4 butir 7, §8-D]. Kolom wajib:

  | No | Input | Hasil yang diharapkan | Hasil aktual | Analisis kesesuaian |
  |---|---|---|---|---|

- 4.5 Hasil (termasuk evaluasi berlabel untuk bagian CV [P §5-E])
- 4.6 Analisis kesalahan / keterbatasan (batasan kualitas data dan kegagalan sistem [P §5-E])

### BAB V — Penutup [P §9]
- 5.1 Kesimpulan — **sesuai hasil pengujian**
- 5.2 Saran pengembangan

### Bagian akhir [P §9]
- Daftar Pustaka
- Lampiran bila perlu: contoh aturan, data, perhitungan (mis. perhitungan CF), konfigurasi instalasi

### Bukti teknis yang harus tampak di laporan (kategori A + E) [P §5]
- A: ≥10 fakta, ≥10 aturan, ≥5 kesimpulan; dua mekanisme penalaran yang saling melengkapi *atau* satu metode dengan pengembangan substantif; tampilkan aturan aktif, langkah inferensi, hasil; jelaskan sumber bobot CF dan rumus kombinasinya.
- E: satu tugas deteksi/pengenalan terdefinisi; alur input–prapemrosesan–inferensi–hasil; evaluasi dengan sampel berlabel *atau* skenario uji yang dapat direproduksi; batasan data dan kegagalan.
- Integritas [P §12]: cantumkan sumber dataset, pustaka, aturan, dokumentasi teknis; data/gambar orang → jelaskan izin data dan batasan sebagai **prototipe akademik**.

### Di luar laporan (untuk kelengkapan) [P §8]
- Source code: repo GitHub (disarankan nama `uas-ai-nim-nama`) atau ZIP; berisi README, dependensi, data/contoh input/basis pengetahuan, instruksi menjalankan.
- Video: YouTube **7–12 menit**, Publik atau Unlisted, bisa dibuka dosen tanpa minta izin. Isi video **tidak dirinci** di PDF
  (urutan di TASKS.md §8 adalah usulan sendiri).
- Semua tautan harus tetap bisa diakses sampai penilaian selesai.

Cross-check TASKS.md §7: isinya sama dengan [P §9] + pernyataan AI generatif [P §12]. Tidak ada yang kurang.

---

## Bagian B — Aturan penulisan (dari materi Penulisan dan Publikasi Penelitian)

Catatan: [M] membahas struktur skripsi (BAB III Metode Penelitian, BAB IV Hasil dan Pembahasan). Struktur bab **tetap mengikuti [P]**;
aturan di bawah diterapkan pada bab yang sesuai.

### Judul
- [ ] Singkat, padat, mewakili isi; **tanpa singkatan**; tanpa kata redundan ("studi tentang", "penelitian tentang").
- [ ] Memuat **metode + tujuan + objek**. Contoh [M]: "Penerapan Algoritma A* yang Diperbaiki untuk Pencarian Tempat Parkir Kosong di Mal dan Supermarket".
- [ ] Hindari kata "berbasis" yang kabur. [M]: (X) "Prediksi Produksi Padi dengan Menggunakan SVM berbasis PSO" → (O) "Pemilihan Parameter pada SVM dengan menggunakan PSO untuk Prediksi Produksi Padi".
- [ ] Nama penulis tanpa gelar akademik.

### Latar belakang (BAB I)
- [ ] Menjawab semua **"mengapa"** dari judul (mengapa objek ini? mengapa masalah ini? mengapa metode X? mengapa metode Y?).
- [ ] Alur paragraf **OMKKMasaSolTu**: (1) Objek penelitian → (2) Metode-metode yang ada → (3) Kelebihan & Kelemahan metode → (4) Masalah pada metode terpilih → (5) Solusi → (6) rangkuman Tujuan.
- [ ] Untuk tingkat S1 [M]: langkah 4–5 boleh diganti dengan **perbandingan dua metode/lebih** atau **memilih metode terbaik dengan alasan ilmiah dari referensi**.
- [ ] Tujuannya meyakinkan bahwa masalah yang diangkat **valid**; dilandasi publikasi yang kuat (utamakan jurnal).
- [ ] Satu paragraf = **satu pokok pikiran**; antarparagraf runtut dan kohesif.
- [ ] Sitasi diletakkan langsung setelah pernyataan yang didukungnya, **bukan ditumpuk di akhir paragraf**. Satu pernyataan yang mengutip banyak referensi harus hati-hati.
- [ ] **Tidak memakai "peneliti" / "penulis" / "saya"** — gunakan kalimat pasif. [M]: (X) "Peneliti akan mencoba memecahkan masalah tersebut dengan metode A" → (O) "Pada penelitian ini, metode A akan diterapkan untuk memecahkan masalah tersebut."

### Rumusan masalah, tujuan, manfaat
- [ ] Masalah (*research problem*) merangkum uraian latar belakang, dalam "bahasa masalah".
- [ ] Rumusan masalah berupa **kalimat tanya**: *bagaimana*, *seberapa akurat/efisien/cepat* — bukan "bagaimana cara membuat…". Contoh [M]: "Seberapa tinggi akurasi metode SVM apabila PSO diterapkan pada proses pemilihan parameter yang optimal?"
- [ ] Tiap pertanyaan dijawab oleh eksperimen; jumlah eksperimen/hasil di BAB IV mengikuti jumlah pertanyaan.
- [ ] Tujuan = judul yang dirinci; memuat **metode, tujuan, dan ukurannya**; menjawab rumusan masalah.
- [ ] **Jumlah rumusan masalah = jumlah tujuan** (RP–RQ–RO harus berkorelasi satu-satu).
- [ ] Manfaat = hal baik setelah tujuan tercapai (teoretis/praktis); **bukan mengulang tujuan**.
- [ ] Lebih dari satu butir → tulis dalam bentuk poin.

### Landasan teori (BAB II)
- [ ] Tinjauan studi: penelitian yang benar-benar terkait, format **masalah–metode–hasil**, minimal 3, dirangkum dalam **tabel state of the art** (peneliti, tahun, masalah, dataset, metode, hasil), ditutup dengan **perbedaan/kelebihan proyek ini**.
- [ ] Tinjauan pustaka memuat semua yang ada di judul (objek + setiap metode), lengkap, dirangkum dari banyak sumber — bukan memindahkan isi satu buku.
- [ ] Algoritma ditulis dengan **tahapan, formula, dan contoh penerapan**.
- [ ] Kerangka pemikiran: bagan alur yang menghubungkan masalah dan pendekatan, beserta penjelasannya.

### Perancangan (BAB III)
- [ ] Berisi **rancangan dan tahapan** saja (data, prapemrosesan, metode, skema pengujian, evaluasi) — **bukan hasil, apalagi pembahasan**.
- [ ] Metode/usulan dijelaskan dengan **diagram skema dan formula**.

### Hasil dan pembahasan (BAB IV)
- [ ] Pisahkan **hasil** (sajian data eksperimen/pengujian) dan **pembahasan** (analisis lengkap hasil, evaluasi, validasi).
- [ ] Metode harus **divalidasi dan diukur efektivitasnya**.

### Kesimpulan dan saran (BAB V)
- [ ] Kesimpulan **menjawab rumusan masalah** dan sinkron dengan tujuan; ringkasan temuan, bukan ringkasan isi laporan. Contoh [M]: "Dari hasil eksperimen dan evaluasi penelitian dapat disimpulkan bahwa akurasi metode fuzzy c-means pada pemetaan pemilihan peminatan mahasiswa mencapai 83%."
- [ ] Saran = langkah berikutnya (*future works*): teori, implementasi praktis, atau penelitian lanjutan; boleh dari temuan eksperimen.

### Gambar dan tabel
- [ ] Caption **gambar di bawah**, caption **tabel di atas**.
- [ ] Jangan menulis "gambar sebagai berikut…"; tulis "**Gambar 1 menjelaskan tentang …**".
- [ ] **Semua** gambar dan tabel harus dinarasikan dan dijelaskan maksudnya.
- [ ] Rujukan di kalimat memakai huruf kapital: "Gambar 1", "Tabel 4", sama dengan caption.
- [ ] Menyalin grafik/bagan dari artikel lain memerlukan izin pembuatnya.

### Sitasi dan referensi
- [ ] Jenis kutipan: kutipan langsung (dalam tanda kutip, tanpa perubahan), parafrasa, ringkasan, evaluasi.
- [ ] Kutipan langsung maksimal **250 kata** dari buku, maksimal **5%** panjang tulisan dari artikel jurnal.
- [ ] Selalu sebut sumber kutipan **dan** parafrasa. Copy-paste satu paragraf tetap **plagiarisme** walau sumbernya disebut.
- [ ] Kutip hanya hal penting: hasil penelitian, teori, data, model, definisi. Kalimat tanpa sitasi = dianggap tulisan sendiri.
- [ ] Daftar pustaka = **daftar rujukan yang benar-benar dikutip dan dibaca langsung**, bukan daftar bacaan.
- [ ] Hindari mengutip kutipan orang lain ("Zadeh dalam Suyanto, 2009") kecuali sumber asli tidak bisa diakses atau berbahasa sulit.
- [ ] Utamakan jurnal bereputasi (Scopus/ISI); sumber berkualitas rendah menurunkan kualitas tulisan.
- [ ] Entri referensi lengkap: penulis (bedakan nama keluarga dan nama depan), judul, publikasi, tahun, volume, nomor, DOI. Rapikan data yang tidak rapi (judul huruf kapital semua, data kurang). Gunakan Mendeley/fitur *references* pengolah kata.

### Abstrak (opsional — tidak diminta [P])
- Satu paragraf; memuat masalah, metode, hasil; kata kunci 3–5 kata konseptual.

### Kesalahan umum yang harus dihindari [M]
- Memakai "peneliti/penulis/saya"; menumpuk sitasi di akhir paragraf; caption terbalik; gambar/tabel tanpa narasi;
  manfaat yang mengulang tujuan; rumusan dan tujuan tidak sama jumlahnya; hasil/pembahasan masuk BAB III;
  kesimpulan yang tidak menjawab rumusan masalah; daftar pustaka berisi bacaan yang tidak dikutip.

---

## Bagian C — Format

### Gaya sitasi: **APA 7 (author–date)**
- Alasan: [M] menyebut lima gaya (APA, Harvard, Vancouver, IEEE, ISO) tanpa mewajibkan satu, tetapi **contoh sitasinya memakai APA**.
  [P] hanya meminta "sitasi untuk bahan pihak lain" tanpa gaya tertentu. APA 7 juga lazim di kampus Indonesia.
- Dalam teks: (Wahono, 2007); (Wahono & Far, 2003); naratif: "Wahono (2007) menunjukkan …".
- **Beda dengan contoh di [M]**: [M] memakai "et al." untuk >6 penulis (aturan APA 6). Di **APA 7**, "et al." dipakai untuk **3 penulis atau lebih** sejak sitasi pertama.
  Dalam laporan berbahasa Indonesia boleh "dkk." — pilih satu dan konsisten.
- Daftar pustaka (APA 7), urut abjad nama keluarga, *hanging indent*:
  - Jurnal: `Nama, A. A., & Nama, B. B. (Tahun). Judul artikel. *Nama Jurnal*, *Vol*(No), hlm–hlm. https://doi.org/xxx`
  - Buku: `Nama, A. A. (Tahun). *Judul buku* (ed. ke-x). Penerbit.`
  - Web/dataset: `Organisasi. (Tahun). *Judul* [Dataset]. Situs. URL`

### Caption gambar dan tabel [M + P]
- Gambar: caption **di bawah**, mis. "Gambar 4.1 Halaman hasil diagnosis".
- Tabel: caption **di atas**, mis. "Tabel 4.1 Hasil skenario pengujian".
- Penomoran per bab `bab.urutan` (4.1, 4.2, …) — **konvensi**; [M] hanya mencontohkan "Gambar 1", "Tabel 4".
- Sumber gambar/tabel dari pihak lain dicantumkan di bawah caption/tabel, mis. "Sumber: Wahono (2007)" — **konvensi**.

### Tata letak — **konvensi, bukan syarat** ([P] tidak mengatur)
- Kertas A4; huruf Times New Roman 12 pt; spasi 1,5; rata kiri-kanan.
- Margin kiri 4 cm, atas 3 cm, kanan 3 cm, bawah 3 cm.
- Judul bab huruf kapital, tebal, rata tengah (BAB I / PENDAHULUAN); subbab bernomor 1.1, 1.1.1.
- Nomor halaman: romawi kecil untuk halaman awal, angka Arab mulai BAB I.
- Istilah asing dicetak miring (*forward chaining*, *certainty factor*, *dataset*); ejaan mengikuti EYD V/PUEBI.
  ([M] tidak membahas EYD/kalimat efektif secara eksplisit; [P] hanya meminta "bahasa Indonesia akademik".)
- Kode program di laporan: potongan pendek modul penting saja, huruf monospace, diberi caption sebagai Gambar atau Tabel.
