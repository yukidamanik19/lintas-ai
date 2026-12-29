# Privasi dan penggunaan lokal

Gunakan profil fiktif, termasuk saat mengetik pesan bebas. Siapa pun yang dapat mengakses antarmuka lokal dapat berpindah profil demo. Pemisahan konteks aplikasi tidak menyediakan kontrol akses untuk pengguna produksi.

## Opsi model jarak jauh

Aplikasi ini berjalan lokal secara default. Untuk pengujian opsional, salin `.env.example` ke `.env` di direktori utama. Isi `OPENAI_MODEL` dengan ID model yang tersedia pada akun dan mendukung Responses API beserta pemanggilan fungsi terstruktur. Gunakan kunci khusus proyek melalui `OPENAI_API_KEY`, atur `AI_MODE=openai`, lalu mulai ulang. Variabel lingkungan proses juga dapat mengatur nilai ini. Permintaan dapat dikenai biaya.

Saat aktif, model dapat menerima teks percakapan, konteks, riwayat sesi dan referensi terkait. Anggap seluruh isi percakapan dapat terkirim ke penyedia. Jangan gunakan data pribadi, dokumen internal, nomor kendaraan nyata atau kredensial. Kembalikan `AI_MODE=offline` dan mulai ulang untuk mematikan akses model.

## Sebelum membagikan perubahan

Periksa `git status --short`, `git diff --cached` dan daftar file terlacak. Jika tersedia, jalankan `gitleaks git . --redact`. Aturan pengabaian Git tidak melindungi isi file yang sudah dilacak. Jangan menyertakan file rahasia dalam laporan masalah. Jika kunci terpapar, cabut dan ganti segera.
