# 08. Test Plan and Execution Evidence (D08)

## Contents

- [08. Test Plan and Execution Evidence (D08)](#08-test-plan-and-execution-evidence-d08)
  - [Contents](#contents)
  - [1. Test Case Matrix](#1-test-case-matrix)
  - [2. Test Suite Evidence](#2-test-suite-evidence)
  - [3. Benchmark Evidence](#3-benchmark-evidence)
  - [4. Debugging Notes](#4-debugging-notes)

## 1. Test Case Matrix

Semua delapan baris berikut adalah test otomatis di `tests/test_suite.py`.
Kolom hasil aktual merujuk pada source dan eksekusi test suite yang tercatat
di bawah.

| ID    | Kategori            | Skenario                                                     | Expected / actual yang diperiksa                                                                               |
| ----- | ------------------- | ------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- |
| TC-01 | Normal              | Graf fixture 6 simpul A–F, 4 tugas, depot A, `W_max=240`     | Urutan T2,T3,T4,T1; rute A,C,D,E,A; terjadwal T2,T3,T4; travel 85, servis 135, total 220                       |
| TC-02 | Normal              | Dataset Tangsel: 15 simpul, 12 tugas, depot N01, `W_max=480` | Rute N01,N03,N07,N04,N09,N05,N10,N11,N01; 7 ID dijadwalkan; 2 tugas darurat; travel 141, servis 335, total 476 |
| TC-03 | Normal / stabilitas | Tiga tugas dengan priority dan deadline sama                 | Merge Sort mempertahankan urutan T_A,T_B,T_C                                                                   |
| TC-04 | Boundary            | Satu tugas tepat menghabiskan 240 menit termasuk pulang      | T1 diterima; travel 30, servis 210, total 240                                                                  |
| TC-05 | Boundary            | Daftar tugas kosong                                          | Rute `[A]`, daftar tugas kosong, waktu operasional 0                                                           |
| TC-06 | Boundary            | Dua tugas co-located di N05                                  | Kedua tugas dijadwalkan; route N01,N05,N05,N01; travel 30 dan total 140                                        |
| TC-07 | Edge case           | Simpul Z terisolasi dan tugas valid di B                     | T99 dialihkan; T1 terjadwal; rute A,B,A                                                                        |
| TC-08 | Invalid             | Bobot sisi negatif dan `w_max=0`                             | Kedua input ditolak dengan `ValueError`                                                                        |

Test suite tidak mencakup malformed JSON, ID duplikat, depot tidak terdaftar,
atau endpoint adjacency yang hilang dari key graf. Validasi kode pada beberapa
kondisi tersebut tidak menggantikan test otomatis.

## 2. Test Suite Evidence

Perintah yang dijalankan: `python3 -m tests.test_suite`. Exit code: `0`.
Output aktual:

```text
========================================================================
RUNNING UNIT TEST SUITE: SERVISGO DAA OPTIMIZER (D08)
========================================================================
[TC-01] Normal: Small Simulation Dataset (6 Nodes, 4 Tasks). .... [PASS]
[TC-02] Normal: Full Tangsel Dataset (15 Nodes, 12 Tasks). ...... [PASS]
[TC-03] Normal: Stable Sort Tie-Breaker Check. .................. [PASS]
[TC-04] Boundary: Exact W_max Capacity Hit (240/240m). .......... [PASS]
[TC-05] Boundary: Empty Task List (N=0). ........................ [PASS]
[TC-06] Boundary: Co-Located Tasks at Node N05 (Travel=0m). ..... [PASS]
[TC-07] Edge Case: Unreachable Node Z (Distance=INF). ........... [PASS]
[TC-08] Invalid: Negative Edge Weight & Zero W_max ............. [PASS]
------------------------------------------------------------------------
SUMMARY: 8/8 Tests Passed (100.0%) | Total Elapsed Time: 1.16 ms
========================================================================
```

Durasi yang dicetak oleh runner pada run tersebut adalah 1.16 ms. Durasi test
dapat berubah; status tiap kasus dan exit code merupakan bukti utamanya.

## 3. Benchmark Evidence

Perintah `python3 -m tests.benchmark_runner` selesai dengan exit code `0`.
Angka aktualnya dirangkum di [D07](07_comparative_analysis.md). Benchmark
menampilkan `Skipped (N > 10)` untuk Brute Force pada Tangsel dan ketiga
skenario skala; bukan timeout atau hasil eksperimental Brute Force. Tidak ada
run Floyd-Warshall pada proyek ini.

## 4. Debugging Notes

Komentar di source menyebut tiga perbaikan yang relevan; pengujian saat ini
mengonfirmasi perilaku hasil perbaikannya:

1. **Jarak nol:** skor memakai `travel_to_candidate + 1.0` untuk mencegah
   pembagian nol. Regresi diuji di TC-06.
2. **Perjalanan pulang:** Greedy dan FCFS memasukkan waktu kembali ke depot
   dalam cek `W_max`. Batas inklusif tepat 240 menit diperiksa di TC-04.
3. **Sorting stabil:** `_merge()` menggunakan `key_left <= key_right`; TC-03
   memeriksa kestabilan untuk kunci identik.

Tidak ada log debugging historis terpisah dalam repositori; karena itu,
catatan di sini menyatakan perilaku kode saat ini dan bukti regresi, bukan
merekonstruksi sesi debugging yang tidak tersedia.
