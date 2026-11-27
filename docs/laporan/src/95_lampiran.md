# LAMPIRAN

## L.1 Daftar Lengkap Fakta

[[tabel:lamp_fakta]] mencantumkan 24 fakta dan 5 fakta antara pada basis pengetahuan `app/expert/knowledge_base.json`. Fakta F01–F14 berasal dari analisis foto, sedangkan F15–F24 berasal dari kuesioner. Simbol *q* menyatakan faktor kualitas gambar yang dijelaskan pada subbab 3.4.6.

Tabel: Daftar lengkap fakta basis pengetahuan {#lamp_fakta}
| Kode | Fakta | Asal | Cara memperoleh CF |
|---|---|---|---|
| F01 | Terdapat komedo hitam (blackhead) | Foto | Noisy-OR det_conf × type_conf lesi komedo hitam, maks. 0,95, × q |
| F02 | Terdapat komedo putih (whitehead) | Foto | Seperti F01 untuk komedo putih |
| F03 | Terdapat papula (benjolan merah tanpa nanah) | Foto | Seperti F01 untuk papula |
| F04 | Terdapat pustula (benjolan bernanah) | Foto | Seperti F01 untuk pustula |
| F05 | Terdapat nodul (benjolan besar dan dalam) | Foto | Seperti F01 untuk nodul |
| F06 | Jumlah lesi 0-5 (grade Hayashi ringan) | Foto | Presisi grade ringan 0,756 × q |
| F07 | Jumlah lesi 6-20 (grade Hayashi sedang) | Foto | Presisi grade sedang 0,833 × q |
| F08 | Jumlah lesi 21-50 (grade Hayashi parah) | Foto | Presisi grade parah 0,682 × q |
| F09 | Jumlah lesi lebih dari 50 (grade Hayashi sangat parah) | Foto | Presisi grade sangat parah 0,846 × q |
| F10 | Lesi terkonsentrasi di dagu | Foto | Proporsi lesi di dagu × q (bila ≥ 3 lesi) |
| F11 | Lesi terkonsentrasi di dahi | Foto | Proporsi lesi di dahi × q (bila ≥ 3 lesi) |
| F12 | Sebagian besar lesi berupa komedo | Foto | Proporsi komedo × q |
| F13 | Sebagian besar lesi berupa lesi meradang | Foto | Proporsi papula + pustula + nodul × q |
| F14 | Tidak terdeteksi nodul | Foto | (1 − CF nodul sebelum q) × q |
| F15 | Kulit berminyak | Kuesioner | 1,0 berminyak; 0,6 kombinasi |
| F16 | Jerawat terasa nyeri saat disentuh | Kuesioner | 1,0 bila dijawab "ya" |
| F17 | Kulit terasa gatal | Kuesioner | 1,0 bila dijawab "ya" |
| F18 | Bintik kecil seragam di dahi | Kuesioner | 1,0 bila dijawab "ya" |
| F19 | Meninggalkan noda gelap/kecokelatan | Kuesioner | 1,0 bila dijawab "ya" |
| F20 | Terdapat bekas bopeng | Kuesioner | 1,0 bila dijawab "ya" |
| F21 | Memburuk menjelang haid | Kuesioner | 1,0 bila dijawab "ya" |
| F22 | Jerawat berlangsung lebih dari 6 bulan | Kuesioner | 1,0 bila dijawab "ya" |
| F23 | Sedang hamil atau menyusui | Kuesioner | 1,0 bila dijawab "ya" |
| F24 | Tekstur kulit kasar/bergelombang | Kuesioner | 1,0 bila dijawab "ya" |
| H01 | Ada lesi komedonal (non-inflamasi) | Fakta antara | Hasil aturan |
| H02 | Ada lesi inflamasi | Fakta antara | Hasil aturan |
| H03 | Ada inflamasi dalam | Fakta antara | Hasil aturan |
| H04 | Keparahan tinggi | Fakta antara | Hasil aturan |
| H05 | Pola folikulitis Malassezia | Fakta antara | Hasil aturan |

---pagebreak---

## L.2 Daftar Lengkap Aturan

[[tabel:lamp_aturan]] mencantumkan 38 aturan sistem pakar beserta bobot CF dan sumbernya. Tabel ini dibuat langsung dari berkas basis pengetahuan dengan skrip Python sehingga isinya sama persis dengan yang dijalankan aplikasi. Kode premis merujuk pada [[tabel:lamp_fakta]], dan beberapa premis pada satu aturan digabung dengan operator DAN.

Tabel: Daftar lengkap aturan basis pengetahuan {#lamp_aturan}
| Kode | JIKA | MAKA | CF | Sumber |
|---|---|---|---|---|
| R01 | F01 | H01 Ada lesi komedonal (non-inflamasi) | 0,90 | Zaenglein et al. (2016) |
| R02 | F02 | H01 Ada lesi komedonal (non-inflamasi) | 0,90 | Zaenglein et al. (2016) |
| R03 | F03 | H02 Ada lesi inflamasi | 0,90 | Zaenglein et al. (2016) |
| R04 | F04 | H02 Ada lesi inflamasi | 0,95 | Zaenglein et al. (2016) |
| R05 | F05 | H02 Ada lesi inflamasi | 0,90 | Zaenglein et al. (2016) |
| R06 | F05 | H03 Ada inflamasi dalam | 0,90 | Zaenglein et al. (2016) |
| R07 | F16 DAN H02 | H03 Ada inflamasi dalam | 0,50 | Oakley (2014) |
| R08 | F08 | H04 Keparahan tinggi | 1,00 | Hayashi et al. (2008) |
| R09 | F09 | H04 Keparahan tinggi | 1,00 | Hayashi et al. (2008) |
| R10 | F18 DAN F17 | H05 Pola folikulitis Malassezia | 0,90 | Oakley & Stewart (2017) |
| R11 | H01 DAN F12 | K01 Jerawat komedonal (non-inflamasi) | 0,85 | Zaenglein et al. (2016) |
| R12 | H01 DAN F24 | K01 Jerawat komedonal (non-inflamasi) | 0,50 | Oakley (2014) |
| R13 | H02 DAN F13 | K02 Jerawat papulopustular (inflamasi) | 0,85 | Zaenglein et al. (2016) |
| R14 | F03 DAN F04 | K02 Jerawat papulopustular (inflamasi) | 0,60 | Zaenglein et al. (2016) |
| R15 | F05 | K03 Jerawat nodular | 0,80 | Zaenglein et al. (2016) |
| R16 | F05 DAN F16 | K03 Jerawat nodular | 0,90 | Oakley (2014) |
| R17 | H05 | K04 Dugaan fungal acne (Malassezia folliculitis) | 0,70 | Oakley & Stewart (2017) |
| R18 | H05 DAN F11 | K04 Dugaan fungal acne (Malassezia folliculitis) | 0,85 | Oakley & Stewart (2017) |
| R19 | H05 DAN F15 | K04 Dugaan fungal acne (Malassezia folliculitis) | 0,50 | Oakley & Stewart (2017) |
| R20 | F10 DAN F21 | K05 Pola jerawat hormonal | 0,80 | Oakley (2014) |
| R21 | F21 DAN H02 | K05 Pola jerawat hormonal | 0,50 | Zaenglein et al. (2016) |
| R22 | F19 | K06 Noda pasca-inflamasi (PIH) | 0,70 | Oakley (2014) |
| R23 | F19 DAN H02 | K06 Noda pasca-inflamasi (PIH) | 0,85 | Zaenglein et al. (2016) |
| R24 | F20 | K07 Bekas jerawat (scar) | 0,90 | Oakley (2014) |
| R25 | F20 DAN F24 | K07 Bekas jerawat (scar) | 0,60 | Oakley (2014) |
| R26 | F06 | K08 Keparahan ringan | 1,00 | Hayashi et al. (2008) |
| R27 | F07 | K09 Keparahan sedang | 1,00 | Hayashi et al. (2008) |
| R28 | F08 | K10 Keparahan parah | 1,00 | Hayashi et al. (2008) |
| R29 | F09 | K11 Keparahan sangat parah | 1,00 | Hayashi et al. (2008) |
| R30 | F05 | K10 Keparahan parah | 1,00 | Zaenglein et al. (2016) |
| R31 | F20 DAN H02 | K10 Keparahan parah | 0,40 | Zaenglein et al. (2016) |
| R32 | F06 DAN F14 | K12 Perawatan mandiri dengan produk bebas | 0,90 | Zaenglein et al. (2016) |
| R33 | F07 DAN F14 | K12 Perawatan mandiri dengan produk bebas | 0,70 | Zaenglein et al. (2016) |
| R34 | H04 | K13 Disarankan konsultasi dokter kulit | 0,85 | Zaenglein et al. (2016) |
| R35 | H03 | K13 Disarankan konsultasi dokter kulit | 0,80 | Zaenglein et al. (2016) |
| R36 | F20 | K13 Disarankan konsultasi dokter kulit | 0,70 | Zaenglein et al. (2016) |
| R37 | F22 DAN H02 | K13 Disarankan konsultasi dokter kulit | 0,60 | Zaenglein et al. (2016) |
| R38 | F23 | K13 Disarankan konsultasi dokter kulit | 0,80 | Zaenglein et al. (2016) |

## L.3 Contoh Perhitungan CF Manual

Perhitungan berikut mengulang secara manual inferensi skenario S2 yang dibahas pada subbab 4.5. Seluruh nilai CF dibulatkan tiga angka desimal seperti pada jejak inferensi aplikasi.

**Langkah 1, fakta awal.** Faktor kualitas gambar *q* = 0,85⁰ × 1 = 1,000 karena tidak ada peringatan kualitas dan wajah terdeteksi. CF fakta pustula dihitung dari dua pustula dengan rumus *noisy-OR* di bawah ini.

```
F04 = 1 − (1 − 0,3806 × 0,6815) × (1 − 0,3447 × 0,5265)
    = 1 − (1 − 0,2594) × (1 − 0,1815)
    = 1 − 0,7406 × 0,8185
    = 0,394
```

CF fakta nodul adalah 0,2333 × 0,9082 = 0,212, dan CF fakta "tidak terdeteksi nodul" adalah 1 − 0,212 = 0,788. CF fakta dominasi lesi meradang adalah 25/27 = 0,926, sedangkan CF fakta dominasi komedo adalah 2/27 = 0,074. Karena 0,074 < 0,2, fakta F12 tidak dapat menjadi premis dan aturan R11 gugur.

**Langkah 2, fakta antara H02 (iterasi 1).** Tiga aturan menghasilkan H02, sehingga hasilnya digabung secara berurutan.

```
R03: CF = 0,950 × 0,90 = 0,855       → H02 = 0,855
R04: CF = 0,394 × 0,95 = 0,374       → H02 = 0,855 + 0,374 × (1 − 0,855) = 0,909
R05: CF = 0,212 × 0,90 = 0,191       → H02 = 0,909 + 0,191 × (1 − 0,909) = 0,927
```

**Langkah 3, kesimpulan K02.** Aturan R14 aktif pada iterasi 1 dan R13 aktif pada iterasi 2 setelah H02 final.

```
R14: CF premis = min(0,950 ; 0,394) = 0,394
     CF = 0,394 × 0,60 = 0,236        → K02 = 0,236
R13: CF premis = min(0,927 ; 0,926) = 0,926
     CF = 0,926 × 0,85 = 0,787        → K02 = 0,236 + 0,787 × (1 − 0,236)
                                            = 0,837 (83,7%)
```

**Langkah 4, kesimpulan K13.** Rujukan ke dokter berasal dari keparahan tinggi (H04) dan inflamasi dalam (H03).

```
R06: H03 = 0,212 × 0,90 = 0,191
R07: CF premis = min(1,000 ; 0,927) = 0,927
     CF = 0,927 × 0,50 = 0,463        → H03 = 0,191 + 0,463 × (1 − 0,191) = 0,566
R08: H04 = 0,682 × 1,00 = 0,682
R34: CF = 0,682 × 0,85 = 0,580        → K13 = 0,580
R35: CF = 0,566 × 0,80 = 0,452        → K13 = 0,580 + 0,452 × (1 − 0,580)
                                            = 0,770 (77,0%)
```

Karena CF K13 = 0,770 ≥ 0,5, pengguna dirujuk ke dokter kulit. Hasil manual ini sama dengan hasil aplikasi pada [[tabel:trace_aturan]].

**Langkah 5, pengaruh faktor kualitas (skenario S6).** Pada foto yang diburamkan terdapat satu peringatan kualitas, sehingga *q* = 0,85¹ × 1 = 0,85. CF fakta parah menjadi 0,682 × 0,85 = 0,580, lalu aturan R08 dan R34 menghasilkan CF K13 = 0,580 × 1,0 × 0,85 = 0,493. Nilai ini di bawah ambang 0,5, sehingga pengguna tidak dirujuk otomatis, tetapi modul rekomendasi menampilkan catatan "hasil kurang pasti".

## L.4 Cara Instalasi dan Menjalankan Aplikasi

Aplikasi memerlukan Python 3.12 dan pengelola paket uv. Basis data PostgreSQL bersifat opsional, karena tanpa basis data rekomendasi membaca katalog dari berkas CSV. Bobot model dan berkas ONNX tidak disertakan di repositori karena dilatih pada ACNE04 yang lisensinya hanya untuk keperluan akademik.

**Menjalankan aplikasi web.** Perintah di bawah ini memasang dependensi *runtime*, menjalankan server, dan menjalankan *unit test*. Aplikasi kemudian dapat dibuka di `http://localhost:8000`. Kamera hanya berjalan di `localhost` atau melalui HTTPS.

```bash
uv sync
uv run uvicorn app.main:app --port 8000
uv run pytest tests -q
```

**Mode demo tanpa model.** Mode ini hanya untuk mengembangkan antarmuka dan harus diaktifkan secara eksplisit.

```bash
ACNE_FAKE=1 uv run uvicorn app.main:app --port 8000
```

**Basis data produk (opsional).** Perintah di bawah ini menyalin berkas konfigurasi, menjalankan PostgreSQL dengan Docker, memuat variabel lingkungan, dan mengimpor katalog produk.

```bash
cp .env.example .env
docker compose up -d db
set -a; . ./.env; set +a
uv run --no-sync python scripts/import_products.py
uv run uvicorn app.main:app --port 8000
```

**Membangun ulang data dan melatih model.** Perintah di bawah ini memasang dependensi pelatihan, mengunduh dan membersihkan data, melatih model, mengevaluasi *pipeline*, lalu mengekspor model ke ONNX dan menguji paritasnya.

```bash
uv sync --all-groups
uv run python scripts/download_data.py
uv run python scripts/prepare_data.py
uv run python scripts/audit_data.py
uv run python scripts/build_datasets.py
uv run python scripts/train_detect.py --name A_acne04_640 \
    --data det_acne04 --imgsz 640
uv run python scripts/train_detect.py --name B_merged_640 \
    --data det_merged --imgsz 640
uv run python scripts/tune_postprocess.py results/B_merged_640
uv run python scripts/train_types.py --name T_effb0_224 \
    --imgsz 224 --batch 48
uv run python scripts/eval_pipeline.py --det results/B_merged_640 \
    --cls results/T_effb0_224 --name E2E_B_T224
uv run --all-groups python scripts/export_onnx.py
uv run --all-groups python scripts/check_onnx_parity.py
```

**Menjalankan skenario uji.** Skrip di bawah ini menjalankan sepuluh skenario uji melalui API dengan model asli dan menyimpan hasilnya di `results/scenarios/`.

```bash
uv run python scripts/run_scenarios.py
```

## L.5 Tautan

[[tabel:tautan]] mencantumkan tautan kode sumber, video demonstrasi, dan aplikasi yang telah di-*deploy*.

Tabel: Tautan proyek {#tautan}
| Keterangan | Tautan |
|---|---|
| Repositori kode sumber | https://github.com/koriebruh/dermora |
| Video demonstrasi (YouTube) | [TAUTAN VIDEO YOUTUBE] |
| Aplikasi yang di-*deploy* | [TAUTAN APLIKASI] |
