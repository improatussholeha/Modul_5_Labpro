# PREDICTION.md

## 1. Prediksi SQL Injection

Method `findByMemberVulnerable()` diprediksi akan berhasil dieksploitasi karena input pengguna digabungkan langsung ke dalam query SQL.

Input yang digunakan:

```text
M-101' OR '1'='1
```

Prediksi: method rentan akan mengembalikan data peminjaman dari beberapa anggota karena kondisi SQL dapat dimanipulasi.

Sebaliknya, method `findByMember()` diprediksi tidak akan terkena SQL Injection karena menggunakan parameterized query. Input tersebut akan dianggap sebagai ID anggota biasa sehingga menghasilkan daftar kosong apabila ID tersebut tidak terdaftar.

## 2. Prediksi ID Anggota Rekayasa

ID anggota rekayasa yang digunakan adalah:

```text
M-101' OR '1'='1
```

Sebelum perbaikan, `findByMemberVulnerable()` diprediksi mengembalikan seluruh data peminjaman yang memenuhi kondisi manipulasi SQL.

Setelah perbaikan menggunakan bound parameter, input tersebut akan diperlakukan sebagai nilai ID anggota biasa. Hasilnya adalah daftar kosong karena ID tersebut tidak terdaftar.

## 3. Prediksi Kesesuaian Test Runner

Runner Python yang dibuat dari awal diprediksi dapat menghasilkan jumlah pengujian yang sama dengan pytest apabila keduanya menjalankan file dan skenario pengujian yang sama.

Perbedaan pertama yang mungkin terjadi adalah proses penemuan dan pengumpulan test. Pytest memiliki mekanisme otomatis untuk menemukan fungsi pengujian dan mengelola fixture, sedangkan runner sederhana harus menangani proses tersebut secara manual.

Oleh karena itu, runner perlu memastikan seluruh test yang relevan dijalankan dan hasil pass maupun fail dihitung secara konsisten.


## 4. Prediksi Bug Penghitungan Peminjaman Aktif

Pada contoh yang diberikan dalam modul, terdapat
kesalahan pada method active_loan_count() karena
method tersebut menghitung seluruh data peminjaman,
termasuk barang yang sudah dikembalikan.

Sebagai contoh, anggota M-101 memiliki dua transaksi,
yaitu L-001 dan L-002. Setelah L-001 dikembalikan,
jumlah peminjaman aktif seharusnya hanya satu.

Saya memprediksi pengujian akan gagal karena method
masih menghitung dua transaksi tanpa membedakan
status pengembalian barang.

Contoh method dan test ini tidak ditemukan dalam
starter code yang diberikan, sehingga prediksi ini
didasarkan pada contoh pembelajaran dalam modul.
