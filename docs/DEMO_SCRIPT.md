# Naskah Demo Lab 3 (10–12 Menit)

> Gunakan hanya setelah Lab 2.5 selesai dan `main` sudah memuat hasil merge PR rekan.

| Waktu | Demonstrasi | Hal yang dijelaskan |
|---|---|---|
| 0:00–1:00 | Perkenalkan struktur proyek dan tiga tabel | Fungsi DAO, service, domain, serta database SQLite |
| 1:00–2:30 | Jalankan `./run_app.sh` dan lakukan peminjaman di clean clone | Alur handler → service → DAO → SQLite; gunakan `LP-004 M-109 5` pada DB seed baru |
| 2:30–4:30 | Jalankan `./run_tests.sh` | Purity check, rebuild database, 29 test C++, 32 test Python |
| 4:30–6:30 | Buka `sample-data/exploit-inputs.txt` dan regression test | Sebelum perbaikan: 30 row; sesudah perbaikan: 0 row; tunjukkan placeholder dan binding |
| 6:30–8:30 | Buka `git log --graph --oneline --decorate --all` dan pull request | Branch point, merge base, komentar review, perubahan respons, conflict resolution |
| 8:30–10:00 | Bandingkan DAO C++ dan Python | RAII/finalize, parameter binding, transaction, perbedaan tipe statis/dinamis |
| 10:00–12:00 | Q&A | Jawab keterbatasan SQLite, fixture minirunner, skema, dan riwayat Git |

## Perintah yang disiapkan

```bash
./run_tests.sh
./run_app.sh
./run_app.sh cpp LP-004 M-109 5
PYTHONPATH=py python -m pytest py/tests/test_runner_compat.py -q
PYTHONPATH=py python tools/minirunner.py py/tests/test_runner_compat.py
git --no-pager log --graph --oneline --decorate --all
```

Lakukan demo dari clone bersih dan database contoh yang baru dibuat. Jangan memakai database pengujian yang sudah berubah akibat percobaan sebelumnya.
