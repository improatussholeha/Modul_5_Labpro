# Bukti Pengerjaan Lab 2 – PinjamLab

Dokumen ini mencatat implementasi dan pengujian setelah penambahan query orisinal `findByMemberAndMinDays()` / `find_by_member_and_min_days()`.

## 2.1 DAO pada C++ dan Python

Query orisinal yang ditambahkan mengambil peminjaman milik satu anggota dengan durasi minimal tertentu.

**Signature C++**

```cpp
std::vector<domain::Loan> findByMemberAndMinDays(
    const std::string& memberId, int minDays
);
```

**Signature Python**

```python
def find_by_member_and_min_days(
    self, member_id: str, min_days: int
) -> list[Loan]:
```

**SQL yang digunakan kedua bahasa**

```sql
SELECT loan_id, tag, member_id, days
FROM loans
WHERE member_id = ? AND days >= ?
ORDER BY days DESC, loan_id ASC;
```

Parameter C++ diikat melalui `bindText(1, memberId)` dan `bindInt(2, minDays)`. Python menggunakan tuple `(member_id, min_days)`. Nilai pengguna tidak digabungkan ke dalam teks SQL.

Tiga contoh hasil yang dihitung manual dan diuji pada kedua bahasa:

| Input `member_id` | `min_days` | Expected result |
|---|---:|---|
| `M-101` | 10 | `L-024` dengan 13 hari (1 baris) |
| `M-101` | 7 | `L-024` (13 hari), lalu `L-012` (7 hari) (2 baris) |
| `M-101` | 14 | Kosong (0 baris) |

## 2.2 Diagnose-and-fix SQL Injection

Method rentan pada riwayat awal proyek menggabungkan `member_id` langsung ke teks SQL. Implementasi tersebut terlihat pada revisi historis `f73ba73`. Perbaikannya tercatat pada commit `d0b96c2`, yang mengganti konkatenasi dengan placeholder dan binding parameter.

Input pengujian:

```text
M-101' OR '1'='1
```

Output yang direproduksi pada database contoh yang sama:

| Bahasa | Kode historis sebelum perbaikan | Kode setelah perbaikan |
|---|---:|---:|
| C++ | 30 baris, mencakup 12 anggota | 0 baris |
| Python | 30 baris, mencakup 12 anggota | 0 baris |

Input normal `M-101` tetap menghasilkan 2 baris. Jadi, perbaikan tidak menghilangkan perilaku pencarian normal; hanya input rekayasa yang tidak lagi mengubah struktur query.

Regression test terbaru juga diuji terhadap dua versi kode. Saat test terbaru dijalankan terhadap DAO historis yang masih rentan, C++ menghasilkan 1 gagal dan 3 lulus; Python juga menghasilkan 1 gagal dan 3 lulus. Saat dijalankan terhadap kode yang sudah diperbaiki, seluruh 4 test lulus pada masing-masing bahasa. Pengujian kode historis dilakukan pada worktree sementara, bukan dengan mengembalikan kerentanan pada branch utama.

Output ringkas sebelum dan sesudah perbaikan disimpan di `sample-data/exploit-inputs.txt`.

## 2.3 Minirunner dan pytest

File bersama yang tidak memerlukan fixture adalah `py/tests/test_runner_compat.py`. Pada file yang sama, kedua runner menjalankan 3 test dan menghasilkan 3 lulus serta 0 gagal.

Perbedaan mulai terlihat ketika file yang membutuhkan fixture `db` dijalankan. Pytest membaca `conftest.py` dan membuat database in-memory baru untuk setiap test. `tools/minirunner.py` memanggil setiap fungsi `test_*` tanpa argumen, sehingga test yang membutuhkan `db` menghasilkan `TypeError`.

| Lingkup | Pytest | Minirunner |
|---|---:|---:|
| File bersama `test_runner_compat.py` | 3 lulus, 0 gagal | 3 lulus, 0 gagal |
| Seluruh file test | 32 lulus, 0 gagal | 3 lulus, 29 gagal karena fixture tidak tersedia |

Dua paragraf temuan:

Minirunner Python dapat dibuat ringkas karena Python mendukung introspeksi saat runtime. Program dapat mengimpor modul, membaca nama fungsi melalui `dir()`, memilih fungsi dengan awalan `test_`, lalu memanggilnya secara langsung. Pendekatan ini cukup untuk test sederhana yang tidak membutuhkan fitur tambahan dari framework.

Padanan C++ tidak dapat mengandalkan pola introspeksi yang sama. Fungsi test perlu didaftarkan secara eksplisit atau melalui macro/registry, kemudian runner harus mengelola pemanggilan, fixture, exception, hasil pass/fail, dan pelaporan. Dalam proyek ini, `mini_catch.hpp` menyediakan mekanisme registrasi tersebut. Keterbatasan minirunner Python yang pertama terlihat adalah pemanggilan fungsi berparameter `db` tanpa mekanisme fixture injection.

**Catatan waktu:** output `run_tests.sh` di WSL pada 24 Desember 2026 melaporkan pytest full suite 32 test sekitar 1,05 detik; pengukuran ulang pytest pada langkah pembanding 0,98 detik; dan minirunner 0,26 detik untuk file yang bebas fixture. Karena lingkup pytest dan minirunner pada langkah itu tidak sama, angka waktunya tidak boleh dibandingkan sebagai pengukuran setara. Untuk tabel final, jalankan kedua perintah pada file yang sama dan catat waktunya dari mesin WSL:

```bash
PYTHONPATH=py python -m pytest py/tests/test_runner_compat.py -q
PYTHONPATH=py python tools/minirunner.py py/tests/test_runner_compat.py
```

## 2.4 Lima aturan tetap dan tiga aturan tambahan

Lima aturan service yang diuji pada C++ dan Python:

1. Peminjaman yang berhasil disimpan melalui DAO.
2. Anggota yang tidak dikenal ditolak sebelum DAO digunakan.
3. Kuota ditentukan dari jumlah baris aktual di database.
4. Pemanggilan dari instance service baru membaca kembali jumlah dari database.
5. `QuotaExceeded` membawa angka jumlah aktif dan batas kuota.

Tiga test tambahan Lab 1.4 menguji aturan pembentukan ID berikutnya:

| Kondisi database | Expected `nextLoanId` |
|---|---:|
| Tidak ada peminjaman | 1 |
| ID yang ada `L-001`, `L-002`, `L-003` | 4 |
| ID tertinggi `L-100` (juga ada `L-009`) | 101 |

Hasil suite setelah query dan test tambahan dipasang:

| Suite | Hasil |
|---|---:|
| C++ `test_dao` | 20 lulus |
| C++ `test_injection` | 4 lulus |
| C++ `test_service_rules` | 5 lulus |
| **Total C++** | **29 lulus, 0 gagal** |
| Python pytest | **32 lulus, 0 gagal** |

Pemeriksaan mutation dilakukan satu per satu dalam salinan sementara untuk kelima aturan service dan aturan ID tambahan. Perubahan sengaja mencakup melewatkan penyimpanan, mengganti jenis error anggota tidak dikenal, melonggarkan pembanding kuota, mengabaikan jumlah database terkini, serta mengubah angka yang dibawa `QuotaExceeded`. Test terkait mendeteksi perubahan itu pada C++ dan Python. Untuk aturan ID, mutation menghilangkan operasi `+1`; ketiga test `nextLoanId` gagal di C++ dan ketiga test terkait gagal di Python. Semua mutation hanya dilakukan di salinan sementara dan tidak disimpan pada branch proyek.

## 2.5 Kolaborasi Git – status yang harus dilengkapi

Riwayat starter sudah memiliki merge commit `d0def95`, tetapi itu merupakan riwayat yang disertakan dalam paket proyek. Merge tersebut bukan bukti pull request dan review yang dilakukan oleh anggota tim pada pengerjaan sekarang.

Commit query Lab 2.1 saat ini dibuat sebagai `6223826` pada `main`. Agar tugas kolaborasi dapat diperagakan sebagai pull request, commit itu perlu ditempatkan pada feature branch dan direview oleh rekan sungguhan. Bukti yang harus ditambahkan setelah proses kolaborasi adalah URL pull request, dua komentar review substantif, commit respons, commit dari rekan pada `main`, hasil resolusi conflict, dan bukti pertukaran peran. Jangan menyatakan bagian ini selesai sebelum bukti tersebut benar-benar ada.
