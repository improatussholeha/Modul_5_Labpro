# Draf Tugas Analisis – Laporan Capstone PinjamLab

> Draf ini merangkum bukti yang sudah ada. Bagian kolaborasi dua arah dan graph final perlu diperbarui setelah pull request Lab 2.5 benar-benar selesai.

## Konteks dan persyaratan

PinjamLab menyimpan data anggota, peralatan, dan peminjaman dalam SQLite. Data dikelola melalui `LoanDao` pada C++20 dan Python. Persyaratan utamanya adalah query menggunakan parameter binding, `save()` berjalan di dalam transaksi, constraint database tetap aktif, serta aturan bisnis diuji dengan database terisolasi.

## Skema dan arsitektur

Skema terdiri atas tiga tabel. `members.member_id`, `equipment.tag`, dan `loans.loan_id` merupakan primary key. `loans.tag` mereferensikan `equipment.tag`, sedangkan `loans.member_id` mereferensikan `members.member_id`. Kolom `days` dibatasi harus lebih besar dari nol; `max_loans` harus positif; `daily_fine` tidak boleh negatif; dan `equipment.state` hanya menerima `AVAILABLE`, `LOANED`, atau `REPAIR`. Foreign key diaktifkan melalui `PRAGMA foreign_keys=ON` pada setiap koneksi.

Alur penyimpanan adalah handler aplikasi memanggil service, service memeriksa anggota dan kuota, lalu DAO melakukan `INSERT` berparameter di dalam transaksi. C++ menggunakan wrapper `Db` dan `Stmt` berbasis RAII. Python menggunakan `sqlite3` dan context manager koneksi pada `save()`.

## Implementasi kedua bahasa

Query orisinal `findByMemberAndMinDays()` menerima `memberId` dan `minDays`. SQL memfilter dengan `WHERE member_id = ? AND days >= ?` dan mengurutkan berdasarkan `days DESC, loan_id ASC`. C++ mengikat parameter dengan `bindText` dan `bindInt`; Python mengirim tuple `(member_id, min_days)`.

Berkas `cpp/include/pinjamlab/io/loan_dao.hpp` berisi sekitar 129 baris dan `py/pinjamlab/io/loan_dao.py` sekitar 62 baris pada versi ini. Perbedaan jumlah baris tidak berarti satu bahasa selalu lebih benar. C++ memerlukan wrapper eksplisit untuk membuka database, menyiapkan statement, mengikat nilai, membaca row, dan mengelola resource. Python menyediakan API `sqlite3` yang lebih ringkas.

Jika `sqlite3_finalize()` terlupakan pada C++, statement dapat tetap menahan resource dan menyebabkan database sulit ditutup atau operasi berikutnya terganggu. Destructor `Stmt` memanggil `sqlite3_finalize()` pada setiap jalur keluar. `Db` juga menutup handle melalui destructor. Python tidak meminta pemanggilan `finalize()` secara manual; objek koneksi dan cursor dikelola oleh API Python, tetapi koneksi yang dibiarkan terbuka terlalu lama tetap dapat menahan resource atau lock. Context manager `with self._db` pada `save()` mengatur commit/rollback transaksi, bukan menggantikan kebutuhan menutup koneksi.

Compiler C++ dapat mendeteksi sejumlah kesalahan sintaks dan ketidakcocokan tipe saat kompilasi, terutama dengan `-Wall -Wextra -Werror`. Python bersifat dinamis sehingga kesalahan tipe atau atribut tertentu baru tampak ketika baris terkait dijalankan. Keduanya tetap membutuhkan test karena compiler tidak membuktikan kebenaran logika bisnis.

## Keamanan

Pada kode historis sebelum perbaikan (`f73ba73`), input anggota digabungkan langsung ke SQL. Input `M-101' OR '1'='1` mengubah kondisi query dan menghasilkan 30 baris dari 12 anggota pada database contoh, baik pada C++ maupun Python. Setelah perbaikan (`d0b96c2`), method menggunakan placeholder dan parameter binding; input yang sama menghasilkan 0 baris, sementara `M-101` tetap menghasilkan 2 baris.

Regression test terbaru gagal ketika dijalankan terhadap kode historis dan lulus pada kode yang sudah diperbaiki. Pada kode lama, masing-masing bahasa menghasilkan 1 test gagal dan 3 lulus; pada kode baru, masing-masing menghasilkan 4 lulus.

Escaping bukan pengganti parameter binding. Pada prepared statement, struktur SQL diparse saat statement disiapkan; placeholder menjadi slot nilai. Binding memasukkan nilai setelah struktur query ditentukan, sehingga tanda kutip atau potongan SQL dari input tidak diparse ulang sebagai sintaks. Escaping berusaha mengubah teks sebelum parsing dan bergantung pada semua karakter serta konteks yang harus ditangani dengan benar. Satu konteks yang terlewat dapat membuka celah kembali.

## Pengujian

Suite C++ berisi 20 test DAO, 4 test injection, dan 5 test service, total 29 lulus. Suite Python berisi 32 test dan seluruhnya lulus pada pengujian WSL yang dicatat. Tiga test pada `test_runner_compat.py` tidak memerlukan fixture, sehingga minirunner dan pytest sama-sama melaporkan 3 lulus ketika file itu dijalankan sendiri.

Pada seluruh suite, pytest melaporkan 32 lulus. Minirunner hanya melaporkan 3 lulus dan 29 gagal karena fungsi lain memerlukan fixture `db`, sedangkan minirunner memanggil fungsi tanpa argumen. Ini merupakan batas implementasi minirunner, bukan kegagalan assertion pada DAO. Untuk tabel waktu yang adil, kedua runner harus dibandingkan pada file yang sama.

## Kolaborasi dan riwayat

Riwayat starter mempunyai merge commit `d0def95` dengan parent `3546aeb` dan `c83cdf7`. Merge base-nya adalah `7a21b48`. Satu sisi menambahkan batas hasil `LIMIT 100`; sisi lain menambahkan pengurutan `ORDER BY l.loan_id ASC`. Resolusi mempertahankan keduanya dengan urutan SQL yang benar: `ORDER BY` sebelum `LIMIT`.

Commit pengerjaan yang sudah tercatat setelah starter adalah `f440020` untuk prediksi Lab 1.5, `4e2acc4` untuk refleksi TalkTalk, dan `6223826` untuk query serta test tambahan. Cakupan `6223826` adalah empat file: DAO C++ dan Python beserta test DAO masing-masing. Satu fitur beserta test-nya berada dalam satu commit sehingga perubahan dapat ditinjau dan di-revert sebagai satu unit.

Graph yang sudah dapat direproduksi sebelum proses kolaborasi Lab 2.5 ditunjukkan di bawah. Commit `6223826`, `4e2acc4`, dan `f440020` merupakan tambahan pengerjaan di atas riwayat starter; branch `feature/dao-query` dan merge `d0def95` berasal dari riwayat starter.

```text
* 6223826 (feature/member-min-days) feat: add member loan duration query and tests
* 4e2acc4 docs: add TalkTalk incident reflection
* f440020 docs: complete Lab 1.5 predictions
* 1b47715 docs: correct SQL injection regression comment
* ee18af2 fix: generate loan IDs from database
* 3cba4de fix: improve clean clone setup and documentation
*   d0def95 merge: resolve DAO query conflict
|\
| * c83cdf7 (feature/dao-query) feat: order equipment state loan queries
* | 3546aeb feat: limit equipment state query results
|/
* 7a21b48 test: improve equipment state constraint tests
* de8f0a7 feat: build minimal Python test runner
* d0b96c2 fix: prevent SQL injection in loan DAO
* d00bd19 fix: handle transaction commit failures
* 27bb0b3 test: cover equipment state constraints
* 2f5ec4d feat: add equipment state filtering to loan DAO
* f73ba73 chore: add Module 5 project files
* acd5e82 docs: add Lab 1 predictions
```

Merge commit `d0def95` memiliki dua parent: `3546aeb` (jalur `main`) dan `c83cdf7` (jalur `feature/dao-query`). `git merge-base 3546aeb c83cdf7` menghasilkan `7a21b48`, sehingga itulah merge base-nya. Resolusi mempertahankan `ORDER BY l.loan_id ASC` dari satu sisi dan `LIMIT 100` dari sisi lain.

**Bagian yang belum boleh diklaim selesai:** pull request dari feature branch, dua komentar review dari rekan, commit respons, conflict yang benar-benar diselesaikan dalam proses kolaborasi, dan pertukaran peran review. Merge starter `d0def95` tidak menggantikan bukti ini. Setelah kolaborasi selesai, lampirkan graph final dari `git log --graph --oneline --decorate --all` dan URL pull request.

## Perbandingan runner

| File/lingkup | Pytest | Minirunner |
|---|---:|---:|
| `test_runner_compat.py` | 3 lulus, 0 gagal | 3 lulus, 0 gagal |
| Semua test Python | 32 lulus, 0 gagal | 3 lulus, 29 gagal karena tidak ada fixture injection |

Input pertama yang memisahkan perilaku kedua runner adalah test dengan parameter `db`, misalnya `test_check_constraint_rejects_a_non_positive_duration`. Pytest membuat fixture dari `conftest.py`, sedangkan minirunner memanggil `test_function()` tanpa argumen.

## Reproduktibilitas

README menyediakan dependensi, perintah pembuatan virtual environment, instalasi requirements, test suite, dan aplikasi. `run_tests.sh` membangun ulang database verifikasi, mengompilasi test C++20, menjalankan pytest, serta menampilkan perbandingan runner. Pengujian bersih final tetap harus dilakukan dengan clone baru dari `main` yang sudah selesai di-merge oleh rekan, bukan hanya pada folder kerja yang sudah dipakai sebelumnya.

## Keterbatasan

1. **Penulis konkuren:** SQLite membatasi penulisan bersamaan. Jika dua asisten laboratorium menyimpan peminjaman pada waktu yang berdekatan, transaksi penulis dapat saling menunggu atau gagal dengan `SQLITE_BUSY`. Proyek ini belum memiliki kebijakan retry/backoff dan pengujian beban multi-penulis.
2. **Migrasi skema:** `schema.sql` mendeskripsikan pembuatan struktur baru, bukan migrasi bertahap atas database produksi yang sudah berisi data. Perubahan kolom atau constraint membutuhkan skrip migrasi dan strategi backup; menjalankan ulang skema bukan pengganti migrasi.
3. **Ukuran data:** dataset contoh hanya berisi 30 peminjaman, 12 anggota, dan 18 peralatan. Test yang cepat pada dataset ini belum membuktikan performa query atau ketahanan aplikasi pada data besar.

## Pertahanan lisan – ringkasan jawaban

- **Commit graph:** merge starter `d0def95` menggabungkan parent `3546aeb` dan `c83cdf7`, dengan merge base `7a21b48`. Resolusi mempertahankan `ORDER BY l.loan_id ASC` dan `LIMIT 100`.
- **Baris binding:** C++ memakai `st.bindText(1, memberId)` dan Python memakai tuple `(member_id,)` untuk placeholder `?`. Pada query baru, nilai durasi diikat melalui `bindInt(2, minDays)` atau elemen tuple kedua.
- **Mengapa injeksi tertahan:** database menerima struktur SQL yang sudah ditentukan; nilai terikat tidak diurai sebagai sintaks SQL.
- **Conflict:** pada merge starter, kedua perubahan yang berbeda dipertahankan: pengurutan dan batas jumlah hasil. Jelaskan urutan `ORDER BY` sebelum `LIMIT`.
- **Hasil review rekan:** isi jawaban ini setelah komentar PR yang sungguh diterima; jangan mengarang perubahan review.
