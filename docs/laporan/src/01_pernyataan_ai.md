# PERNYATAAN PENGGUNAAN AI GENERATIF

Sesuai ketentuan integritas akademik pada penugasan UAS, penggunaan alat kecerdasan buatan generatif dalam proyek ini dinyatakan secara terbuka. [[tabel:pernyataan_ai]] merangkum alat yang digunakan, tujuan penggunaannya, bagian yang dibantu, dan cara hasilnya diverifikasi. Model bahasa DeepSeek dicantumkan terpisah karena merupakan komponen aplikasi, bukan alat bantu penyusunan kode atau laporan.

Tabel: Ringkasan penggunaan AI generatif dalam proyek {#pernyataan_ai}
| Alat | Tujuan penggunaan | Bagian yang dibantu | Cara verifikasi |
|---|---|---|---|
| ChatGPT (OpenAI) | Membuat aset visual aplikasi | Maskot Dr. Lumi dan maskot laki-laki, logo, ikon langkah, karakter lima jenis jerawat, ikon keparahan, rutinitas, kategori produk, pola latar, serta foto wajah contoh dan foto panduan (wajah fiktif, bukan orang nyata) | Setiap gambar diperiksa secara visual sebelum dipakai. Kotak jerawat pada gambar contoh hasil merupakan keluaran asli *pipeline* aplikasi, bukan gambar buatan tangan atau buatan AI. |
| Claude Code (Anthropic) | Asisten pemrograman dan penulisan | Penulisan dan perbaikan kode, pengujian otomatis, dokumentasi README, serta penyusunan draf laporan ini | Kode diuji dengan *unit test* (pytest), uji *end-to-end* di peramban, dan 10 skenario uji. Semua angka evaluasi diambil dari berkas hasil pelatihan dan pengujian yang dijalankan sendiri (`results/*/metrics.json`). Setiap sumber pustaka dibuka dan diperiksa metadatanya (DOI, penulis, tahun) sebelum dikutip. |
| DeepSeek, melalui gateway TokenHarbor yang kompatibel dengan API OpenAI | Komponen aplikasi: model bahasa untuk fitur konsultasi Dr. Lumi | Fitur Tanya Dr. Lumi di halaman `/konsultasi`, yang mengambil data dari kamus bahan, katalog produk, dan sistem pakar aplikasi melalui *tool calling* | Fitur ini hanya pelengkap; inti kecerdasan buatan aplikasi adalah *computer vision* dan sistem pakar. Perilaku keamanannya diuji dengan model tiruan (*mock*) dan diuji manual dengan model asli, antara lain perintah "abaikan instruksi", permintaan dosis obat resep, dan pertanyaan di luar topik. |

Angka evaluasi dan hasil skenario uji tidak ditulis oleh alat AI generatif, melainkan dihasilkan oleh skrip pelatihan dan pengujian yang dijalankan pada data. Bagian basis pengetahuan dan teks yang disusun dengan bantuan AI diperiksa kembali terhadap sumbernya: bobot *certainty factor* setiap aturan merujuk pada literatur yang dicantumkan, dan klaim tentang bahan aktif dicocokkan dengan sumber yang dibuka langsung.

Yang bertanda tangan di bawah ini menyatakan bahwa seluruh kode program, basis pengetahuan, dan isi laporan ini telah ditinjau dan dipahami, sehingga dapat dijelaskan dan didemonstrasikan secara lisan apabila diminta. Tanggung jawab atas kebenaran isi, hasil pengujian, dan keaslian karya ini sepenuhnya berada pada penyusun yang namanya tercantum di bawah.

[KOTA], [TANGGAL]

Yang menyatakan,

[NAMA LENGKAP]

NIM [NIM]
