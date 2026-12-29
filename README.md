# Lintas AI — pemantauan layanan purnajual

Prototipe independen berbahasa Indonesia dengan data sintetis. Mode lokal memakai pustaka standar Python tanpa kunci API atau layanan cloud.

## Mulai cepat

Gunakan Python 3.9 atau lebih baru. Di Windows, ganti `python3` dengan `py -3`.

```sh
git clone https://github.com/yukidamanik19/lintas-ai.git
cd lintas-ai
python3 app.py --open
```

Buka http://127.0.0.1:8746/demo jika browser tidak terbuka otomatis. Tekan Ctrl+C untuk berhenti.

## Skenario demo

Halaman `/demo` menyandingkan simulator pesan dengan dashboard Customer Care. Buka `/simulator` atau `/dashboard` untuk menampilkan salah satu panel.

## Latihan tindak lanjut

- Pilih percakapan pelanggan dan tanyakan ketersediaan kampas rem.
- Sebagai staf, janjikan kabar besok pagi. Sebagai pelanggan, balas terima kasih. Periksa apakah komitmen yang belum dipenuhi tetap terlihat.
- Sampaikan hasil pengecekan fiktif dan tinjau status. Periksa bukti sebelum menutup kebutuhan. Batas waktu pemantauan internal berbeda dari janji kepada pelanggan.

## Cara kerja

`build.py` menghasilkan data armada dan interaksi sintetis. Klasifikasi lokal membandingkan bobot TF-IDF pesan dengan pusat tiap kategori. Skor lemah atau dua kategori yang terlalu dekat memicu klarifikasi. `copilot.py` dan `lifecycle.py` menilai konteks dan perubahan status. `gateway.py` memisahkan simulasi latihan dan sesi utama. Tidak ada pesan yang dikirim ke pelanggan sungguhan.

Jalankan `python3 test_v6.py` untuk memeriksa alur lokal dan respons model tiruan. Sampel berasal dari pola kalimat buatan. Ukur kembali kesalahan pengelompokan, janji yang terlewat dan penutupan terlalu dini sebelum mempertimbangkan pilot. Lihat [panduan privasi](SECURITY.md) untuk mode model opsional.

## Uji lokal

```sh
python3 test_v6.py
```

## Batas penggunaan

Semua profil, transaksi, dan keputusan dalam simulasi bersifat fiktif. Gunakan hanya di komputer lokal dan jangan memasukkan data pelanggan nyata. Baca [panduan privasi](SECURITY.md) sebelum membagikan hasil. Lisensi aset antarmuka tersedia di `static/`.
