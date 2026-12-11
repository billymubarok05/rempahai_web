# Rempah AI — Website Resep

Website multi-halaman untuk konsep **pencarian resep berdasarkan bahan yang tersedia**, dibuat dengan Python Flask, HTML, CSS, dan JavaScript. Layout mengikuti referensi: header merah, latar krem, aksen merah tua, kartu resep, katalog bahan, detail resep, artikel, halaman tentang, autentikasi, dan profil.

## Fitur demo
- Beranda dengan hero dan pencarian resep.
- Katalog bahan dan filter pencarian.
- Katalog resep, filter kategori, halaman detail, bahan dan langkah memasak.
- Simpan/batal simpan resep favorit berbasis session.
- Artikel dan tips dapur.
- Halaman tentang.
- Layout responsif untuk desktop dan mobile.

## Akun & konten pengguna
- Daftar, masuk, dan keluar (`/register`, `/login`, `/logout`). Password disimpan dengan hash PBKDF2-SHA256.
- Setelah masuk, tiap user dapat menambah, mengubah, dan menghapus resep (`/resep/baru`) serta artikel (`/artikel/baru`) miliknya sendiri.
- Halaman profil (`/profil`) berisi info akun, daftar resep & artikel milik user, dan resep favorit.
- Foto profil dapat diunggah/diganti/dihapus dari halaman profil (JPG/PNG/GIF/WEBP, maks. 4 MB). Foto tampil di header, profil, dan kartu penulis pada detail resep/artikel. File disimpan di `static/uploads/avatars/`.
- Data akun serta resep/artikel buatan user disimpan di SQLite (`rempah.db`, dibuat otomatis saat pertama dijalankan). Data demo tetap berada di `app.py`.

## Menjalankan di Windows
1. Pastikan Python 3.10+ terpasang.
2. Ekstrak folder ini, lalu buka terminal pada folder `rempah_ai`.
3. Buat virtual environment (opsional tetapi disarankan):
   ```bash
   python -m venv venv
   venv\\Scripts\\activate
   ```
4. Pasang dependensi:
   ```bash
   pip install -r requirements.txt
   ```
5. Jalankan:
   ```bash
   python app.py
   ```
6. Buka `http://127.0.0.1:5000`.

## Catatan penting
- Data resep dan bahan saat ini disimpan sebagai data demo di `app.py`; belum memakai database.
- Foto memakai URL gambar eksternal, sehingga browser membutuhkan koneksi internet. Ganti URL pada `app.py` atau template bila ingin memakai aset lokal.
- Emoji koki digunakan sebagai placeholder maskot. Ganti dengan logo/ilustrasi Rempah AI asli agar kemiripan merek makin tinggi.
