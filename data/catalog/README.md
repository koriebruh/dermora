# Snapshot database katalog (CSV)

Isi database PostgreSQL yang dipakai aplikasi Dermora (lokal dan Neon di Vercel), diekspor apa adanya pada
28 November 2026. Bisa dibuka dengan Excel/Google Sheets/pandas, atau diimpor ulang ke Postgres.

| File | Baris | Isi |
|---|---|---|
| `products.csv` | 4.745 | Produk skincare: merek, nama, kategori, daftar ingredient (array Postgres `{…}`), bebas alkohol/pewangi, foto, sumber |
| `product_links.csv` | 2.924 | Link beli per produk: marketplace, nama toko, badge toko, harga (Rp), tanggal cek, terverifikasi |
| `brand_stores.csv` | 61 | Toko resmi per merek di Tokopedia/Blibli |
| `product_registrations.csv` | 2.734 | Hasil pencocokan ke data resmi: nomor notifikasi BPOM, nama terdaftar, pendaftar, masa berlaku, skor kecocokan; sertifikat halal BPJPH |

Asal data:
- Produk: Kaggle *Sociolla and BeautyHaul Skincare Products* (CC0), *19000+ Skincare Products Database of Skinsort*
  (MIT), dan riset manual (`data/products/manual_products.csv`, sumber per baris).
- Link toko: dikumpulkan dan diverifikasi dari halaman publik Tokopedia/Blibli (`data/products/links_README.md`).
- BPOM/halal: halaman publik https://cekbpom.pom.go.id dan https://bpjph.halal.go.id, dicocokkan oleh
  `scripts/match_bpom.py` (1 permintaan/detik). Status `matched` saja yang ditampilkan di aplikasi.

Harga dan status registrasi bisa berubah setelah tanggal cek.

Ekspor ulang (Postgres lokal dari `make db`):

```bash
set -a; . ./.env; set +a
for t in products product_links brand_stores product_registrations; do
  docker exec acne-ml-db-1 psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
    -c "\copy (select * from $t order by 1) to stdout with csv header" > data/catalog/$t.csv
done
```
