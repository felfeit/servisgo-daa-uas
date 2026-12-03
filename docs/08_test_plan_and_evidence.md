# 06. Test Plan & Debugging Report (D08)

## Table of Contents

- [06. Test Plan \& Debugging Report (D08)](#06-test-plan--debugging-report-d08)
  - [Table of Contents](#table-of-contents)
  - [1. Test Plan \& Test Case Matrix](#1-test-plan--test-case-matrix)
  - [2. Test Execution Evidence](#2-test-execution-evidence)
  - [3. Debugging Log \& Bug Fixes](#3-debugging-log--bug-fixes)
    - [3.1. Bug #1: ZeroDivisionError on Co-Located Tasks](#31-bug-1-zerodivisionerror-on-co-located-tasks)
    - [3.2. Bug #2: Shift Overtime Due to Missing Return-to-Depot Check](#32-bug-2-shift-overtime-due-to-missing-return-to-depot-check)
    - [3.3. Bug #3: Unstable Tie-Breaking in Merge Sort](#33-bug-3-unstable-tie-breaking-in-merge-sort)

---

## 1. Test Plan & Test Case Matrix

Pengujian dilakukan memakai skrip uji otomatis (`tests/test_suite.py`) untuk memastikan fungsi `solve_servisgo_routing()` bekerja dengan benar di berbagai situasi: mulai dari kondisi normal, kondisi batas (*boundary*), kasus khusus (*edge case*), sampai masukan data yang salah (*invalid*).

| ID Test   | Kategori      | Skenario & Data Uji                                                                                                                                                        | Hasil yang Diharapkan (*Expected*)                                                                                             | Hasil Sebenarnya (*Actual*)                                                                        |  Status  | Bukti    |
| :-------- | :------------ | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------- | :------: | :------- |
| **TC-01** | **Normal**    | **Dataset Simulasi Kecil (`data/small_sample/`):** 6 titik (`A–F` dengan simpang transit `F`), 4 tugas (`T1–T4`), markas `A`, batas jam kerja $W_{\max} = 240\text{ mnt}$. | Rute aktif: `A -> C -> D -> E -> A` (pulang lewat `F`), Tugas: `['T2', 'T3', 'T4']`, Jalan: `85 mnt`, Total: `220 mnt`.        | Rute: `['A', 'C', 'D', 'E', 'A']`, Tugas: `['T2', 'T3', 'T4']`, Jalan: `85 mnt`, Total: `220 mnt`. | **PASS** | Log `#1` |
| **TC-02** | **Normal**    | **Dataset Operasional Tangsel (`data/`):** 15 titik (`N01–N15`), 12 tugas (`T01–T12`), markas `N01`, batas jam kerja $W_{\max} = 480\text{ mnt}$.                          | 8 tugas tuntas (`3/3` panggilan darurat terpenuhi), Jalan: `103 mnt`, Total: `458 / 480 mnt`.                                  | 8 tugas terjadwal (`T02, T07, T04, T11, T03, T09, T06, T05`), Jalan: `103 mnt`, Total: `458 mnt`.  | **PASS** | Log `#2` |
| **TC-03** | **Normal**    | **Prioritas & Batas Waktu Sama Persis (*Tie-Breaker*):** 3 tugas punya `priority = 2` dan `deadline = 180` yang sama, masuk berurutan `T_A`, `T_B`, `T_C`.                 | *Merge Sort* tetap menjaga urutan pesanan yang masuk duluan (*stable sort*), lalu *Greedy* memilih lokasi terdekat lebih dulu. | Urutan pemeriksaan tetap rapi sesuai urutan masuk awal tanpa tertukar.                             | **PASS** | Log `#3` |
| **TC-04** | **Boundary**  | **Pas di Batas Jam Kerja ($W_{\max}$ Exact Hit):** 1 tugas `T1` di `Node B` (berangkat `15 mnt`, servis `210 mnt`, pulang `15 mnt`), batas $W_{\max} = 240\text{ mnt}$.    | Total waktu $15 + 210 + 15 = 240 \le 240$. Tugas tetap diterima pas di batas jam kerja dengan sisa `0 menit`.                  | `T1` terjadwal. Total waktu terpakai: `240 mnt` (Sisa waktu: `0 mnt`).                             | **PASS** | Log `#4` |
| **TC-05** | **Boundary**  | **Daftar Pesanan Kosong ($N = 0$):** `tasks = []`, markas `A`, batas $W_{\max} = 480\text{ mnt}$.                                                                          | Program tidak eror; mengembalikan rute `['A']`, daftar tugas kosong `[]`, dan semua hitungan waktu `0 menit`.                  | Rute: `['A']`, Tugas: `[]`, Jalan: `0 mnt`, Total: `0 mnt`.                                        | **PASS** | Log `#5` |
| **TC-06** | **Boundary**  | **Dua Pesanan di Alamat yang Sama (*Co-Located*):** Tugas `T03` dan `T09` sama-sama berada di `N05` (jarak perpindahan = `0 menit`).                                       | Tidak muncul eror pembagian nol (`ZeroDivisionError`) saat menghitung skor *Greedy*; kedua tugas dikerjakan berurutan.         | `T03` dan `T09` dikerjakan berurutan di `N05` dengan waktu pindah `0 mnt`.                         | **PASS** | Log `#6` |
| **TC-07** | **Edge Case** | **Lokasi Terputus dari Jalan (*Disconnected Node*):** Tugas `T99` ada di `Node Z` yang tidak punya akses jalan dari markas ($\text{jarak} = \infty$).                      | Sistem melewati `T99` tanpa macet dan tetap menjadwalkan tugas lain yang bisa dijangkau.                                       | `T99` masuk daftar dialihkan (`unscheduled_tasks`), tugas lain berjalan normal.                    | **PASS** | Log `#7` |
| **TC-08** | **Invalid**   | **Angka Negatif atau Jam Kerja Nol:** Peta punya bobot waktu jalan minus ($w = -5$) atau batas jam kerja `w_max = 0`.                                                      | Sistem langsung menolak data dan memunculkan pesan eror `ValueError` sebelum perhitungan berjalan.                             | `ValueError` berhasil ditangkap sesuai pesan peringatan yang diharapkan.                           | **PASS** | Log `#8` |

---

## 2. Test Execution Evidence

Berikut adalah rekaman tampilan terminal saat skrip uji otomatis `tests/test_suite.py` dijalankan untuk memeriksa kedelapan skenario di atas:

```text
$ python3 tests/test_suite.py
========================================================================
RUNNING UNIT TEST SUITE: SERVISGO DAA OPTIMIZER (D08)
========================================================================
[TC-01] Normal: Small Simulation Dataset (6 Nodes, 4 Tasks) .... [PASS]
        -> Route: ['A', 'C', 'D', 'E', 'A'] | Tasks: ['T2', 'T3', 'T4']
        -> Travel: 85m | Service: 135m | Operational: 220/240m
[TC-02] Normal: Full Tangsel Dataset (15 Nodes, 12 Tasks) ...... [PASS]
        -> Scheduled (8/12): ['T02', 'T07', 'T04', 'T11', 'T03', 'T09', 'T06', 'T05']
        -> Emergency SLA: 3/3 (100%) | Travel: 103m | Operational: 458/480m
[TC-03] Normal: Stable Sort Tie-Breaker Check .................. [PASS]
[TC-04] Boundary: Exact W_max Capacity Hit (240/240m) .......... [PASS]
[TC-05] Boundary: Empty Task List (N=0) ........................ [PASS]
[TC-06] Boundary: Co-Located Tasks at Node N05 (Travel=0m) ..... [PASS]
[TC-07] Edge Case: Unreachable Node Z (Distance=INF) ........... [PASS]
[TC-08] Invalid: Negative Edge Weight & Zero W_max ............. [PASS]
------------------------------------------------------------------------
SUMMARY: 8/8 Tests Passed (100.0%) | Total Elapsed Time: 3.48 ms
========================================================================
```

---

## 3. Debugging Log & Bug Fixes

Selama proses pembuatan dan pengujian awal program, ditemukan **tiga kesalahan logika (*bug*)** yang berhasil dilacak penyebabnya, diperbaiki, dan diuji kembali sampai lulus:

### 3.1. Bug #1: ZeroDivisionError on Co-Located Tasks

- **Masalah yang Muncul (*Gejala*):** Saat menguji data Tangerang Selatan yang memiliki dua pesanan di lokasi yang sama (`T03` dan `T09` sama-sama berada di `N05`), program tiba-tiba berhenti dan memunculkan eror `ZeroDivisionError: float division by zero`.
- **Akar Penyebab:** Waktu tempuh antara dua titik yang lokasinya persis sama bernilai `0` (`dist_matrix['N05']['N05'] = 0`). Rumus skor awal langsung membagi nilai prioritas dengan `travel_to_candidate` tanpa mencegah pembagian dengan angka nol.
- **Cara Perbaikan:** Menambahkan angka penyeimbang (`+ 1.0`) pada bagian pembagi agar perhitungannya tidak pernah membagi dengan nol, sekaligus tetap memberi skor tertinggi ketika jaraknya `0`:
  
  ```python
  # SEBELUM (Buggy):
  score = (candidate.priority * 100.0) / travel_to_candidate

  # SESUDAH (Fixed):
  score = (candidate.priority * 100.0) / (travel_to_candidate + 1.0)
  ```

- **Hasil Uji Ulang:** Dipastikan aman lewat **TC-02** dan **TC-06**; `T03` dan `T09` berhasil dijadwalkan berurutan di `N05` tanpa eror.

### 3.2. Bug #2: Shift Overtime Due to Missing Return-to-Depot Check

- **Masalah yang Muncul (*Gejala*):** Pada uji coba awal, teknisi selesai mengerjakan tugas terakhir pada menit ke-`230` (batas jam kerja $W_{\max} = 240$), tetapi perjalanan pulang menuju `Depot` memakan waktu `35 menit` sehingga total jam kerjanya membengkak menjadi `265 menit` (lembur `25 menit`).
- **Akar Penyebab:** Pengecekan batas waktu di dalam perulangan *Greedy* hanya memeriksa apakah pekerjaan selesai sebelum jam pulang (`finish_time <= w_max`), tanpa ikut menghitung waktu perjalanan pulang dari lokasi pelanggan terakhir kembali ke `Depot`.
- **Cara Perbaikan:** Menambahkan perhitungan perkiraan waktu pulang ke `Depot` di dalam syarat kelayakan sebelum sebuah tugas boleh diambil:

```python
  # SEBELUM (Buggy):
  if finish_time <= candidate.deadline and finish_time <= w_max:

  # SESUDAH (Fixed):
  return_depot_time = finish_time + travel_back_to_depot
  if finish_time <= candidate.deadline and return_depot_time <= w_max:
```

- **Hasil Uji Ulang:** Dipastikan aman lewat **TC-01** (`220/240 mnt`) dan **TC-04** (`240/240 mnt`); jadwal teknisi tidak pernah lagi melewati batas jam kerja.

### 3.3. Bug #3: Unstable Tie-Breaking in Merge Sort

- **Masalah yang Muncul (*Gejala*):** Ketika dua pesanan memiliki tingkat prioritas dan batas waktu yang sama persis (`T06` dan `T11`, keduanya `priority = 2` dan `deadline = 300`), pesanan yang masuk belakangan (`T11`) malah ditaruh di depan pesanan yang masuk lebih awal (`T06`).
- **Akar Penyebab:** Fungsi penggabungan `_merge()` memakai tanda pembanding lebih kecil murni (`<`), sehingga saat nilainya seri, data dari potongan kanan diambil lebih dulu dibandingkan potongan kiri.
- **Cara Perbaikan:** Mengganti tanda pembanding menjadi kurang dari atau sama dengan (`<=`) agar urutan pesanan yang masuk lebih awal (*FIFO*) tetap terjaga saat nilainya sama:

```python
  # SEBELUM (Buggy - Unstable):
  if key_left < key_right:
      merged.append(left[i])

  # SESUDAH (Fixed - Stable):
  if key_left <= key_right:
      merged.append(left[i])
```

- **Hasil Uji Ulang:** Dipastikan aman lewat **TC-02** dan **TC-03**; `T06` tetap berada di depan `T11` setelah daftar pesanan diurutkan.
