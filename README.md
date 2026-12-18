# E-Commerce Performance Dashboard (2017-2018)

Dashboard interaktif berbasis Streamlit untuk memantau kinerja kategori produk, tren pesanan bulanan, serta dampak ketepatan pengiriman terhadap skor ulasan pelanggan.

## Struktur Folder
- `dashboard/dashboard.py`: Aplikasi utama Streamlit.
- `data/main_data.csv`: Dataset bersih hasil agregasi pesanan `delivered` periode 2017-2018.
- `requirements.txt`: Daftar dependensi Python.

## Cara Menjalankan Lokal
1. Instal dependensi:
   pip install -r requirements.txt
2. Jalankan aplikasi dari folder root proyek:
   streamlit run dashboard/dashboard.py
