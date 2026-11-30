# 06. Test Plan & Debugging Report (D08)

## Table of Contents
1. [Test Plan & Test Case Matrix](#1-test-plan--test-case-matrix)
2. [Test Execution Evidence](#2-test-execution-evidence)
3. [Debugging Log & Bug Fixes](#3-debugging-log--bug-fixes)
   - [3.1. Bug #1: ZeroDivisionError on Co-Located Tasks](#31-bug-1-zerodivisionerror-on-co-located-tasks)
   - [3.2. Bug #2: Shift Overtime Due to Missing Return-to-Depot Check](#32-bug-2-shift-overtime-due-to-missing-return-to-depot-check)
   - [3.3. Bug #3: Unstable Tie-Breaking in Merge Sort](#33-bug-3-unstable-tie-breaking-in-merge-sort)

---

## 1. Test Plan & Test Case Matrix

Pengujian dilakukan menggunakan *unit test suite* (`tests/test_suite.py`) untuk memvalidasi kebenaran fungsi `solve_servisgo_routing()` pada skenario normal, kasus batas (*boundary*), dan input tidak valid (*invalid*).

| ID Test | Kategori | Skenario & Input Uji | Expected Result | Actual Result | Status | Bukti |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **TC-01** | **Normal** | **Dataset Simulasi Kecil (`data/small_sample/`):** 6 simpul (`A–F` dengan transit `F`), 4 tugas (`T1–T4`), Depot `A`, $W_{\max} = 240\text{ mnt}$. | Rute aktif: `A -> C -> D -> E -> A` (pulang via `F`), Tugas: `['T2', 'T3', 'T4']`, Travel: `85 mnt`, Total: `220 mnt`. | Rute: `['A', 'C', 'D', 'E', 'A']`, Tugas: `['T2', 'T3', 'T4']`, Travel: `85 mnt`, Total: `220 mnt`. | **PASS** | Log `#1` |
| **TC-02** | **Normal** | **Dataset Operasional Tangsel (`data/`):** 15 simpul (`N01–N15`), 12 tugas (`T01–T12`), Depot `N01`, $W_{\max} = 480\text{ mnt}$. | 8 tugas selesai (`3/3` darurat terpenuhi), Travel: `103 mnt`, Total: `458 / 480 mnt`. | 8 tugas terjadwal (`T02, T07, T04, T11, T03, T09, T06, T05`), Travel: `103 mnt`, Total: `458 mnt`. | **PASS** | Log `#2` |
| **TC-03** | **Normal** | **Tie-Breaker Prioritas & Deadline Identik:** 3 tugas memiliki `priority = 2` dan `deadline = 180` yang sama, dengan urutan masuk `T_A`, `T_B`, `T_C`. | *Merge Sort* menjaga urutan kedatangan awal (*stable sort*), dan *Greedy* memilih jarak terdekat lebih dulu. | Urutan evaluasi tetap stabil sesuai urutan input awal tanpa pengacakan. | **PASS** | Log `#3` |
| **TC-04** | **Boundary** | **Batas Kapasitas Pas ($W_{\max}$ Exact Hit):** 1 tugas `T1` di `Node B` (pergi `15 mnt`, servis `210 mnt`, pulang `15 mnt`), $W_{\max} = 240\text{ mnt}$. | Total waktu $15 + 210 + 15 = 240 \le 240$. Tugas tetap diterima dengan sisa waktu `0 menit`. | `T1` terjadwal. Total waktu operasional: `240 mnt` (Sisa kapasitas: `0 mnt`). | **PASS** | Log `#4` |
| **TC-05** | **Boundary** | **Antrean Pesanan Kosong ($N = 0$):** `tasks = []`, Depot `A`, $W_{\max} = 480\text{ mnt}$. | Tidak ada *error* indeks kosong; mengembalikan rute `['A']`, tugas `[]`, dan waktu `0 menit`. | Rute: `['A']`, Tugas: `[]`, Travel: `0 mnt`, Total: `0 mnt`. | **PASS** | Log `#5` |
| **TC-06** | **Boundary** | **Dua Tugas di Lokasi Sama (*Co-Located*):** Tugas `T03` dan `T09` sama-sama berada di `N05` (jarak transisi antar-tugas = `0 menit`). | Tidak terjadi `ZeroDivisionError` saat menghitung skor *Greedy*; kedua tugas dikerjakan berurutan. | `T03` dan `T09` dieksekusi berurutan di `N05` dengan waktu tempuh transisi `0 mnt`. | **PASS** | Log `#6` |
| **TC-07** | **Edge Case** | **Simpul Terisolasi (*Disconnected Node*):** Tugas `T99` berada di `Node Z` yang tidak terhubung ke jalan mana pun ($\text{jarak} = \infty$). | Sistem melewati `T99` tanpa *crash* dan tetap menjadwalkan tugas lain yang terjangkau. | `T99` masuk ke `unscheduled_tasks`, tugas lain tetap terjadwal normal. | **PASS** | Log `#7` |
| **TC-08** | **Invalid** | **Input Negatif / Kapasitas Nol:** Graf memiliki bobot jalan negatif ($w = -5$) atau parameter `w_max = 0`. | Validator menolak input dan membangkitkan `ValueError` sebelum algoritma berjalan. | `ValueError` berhasil ditangkap sesuai pesan validasi yang diharapkan. | **PASS** | Log `#8` |

---

## 2. Test Execution Evidence

Berikut adalah rekaman keluaran (*console log*) hasil eksekusi skrip pengujian otomatis `tests/test_suite.py`:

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

Selama proses pengembangan dan pengujian awal prototipe, ditemukan **tiga kesalahan logika (*bug*)** yang berhasil diidentifikasi, diperbaiki, dan diuji ulang:

### 3.1. Bug #1: ZeroDivisionError on Co-Located Tasks

* **Gejala (*Symptom*):** Saat menguji dataset operasional Tangerang Selatan yang memiliki dua pesanan di lokasi yang sama (`T03` dan `T09` sama-sama berlokasi di `N05`), program berhenti mendadak dengan pesan error `ZeroDivisionError: float division by zero`.
* **Penyebab (*Root Cause*):** Waktu tempuh antar dua titik yang identik bernilai `dist_matrix['N05']['N05'] = 0`. Rumus skor awal membagi prioritas langsung dengan `travel_to_candidate` tanpa penanganan nilai nol.
* **Perbaikan Kode:** Menambahkan konstanta *smoothing* `+ 1.0` pada bagian penyebut agar pembagian selalu valid sekaligus memberikan skor tertinggi saat jarak tempuh bernilai `0`:
  ```python
  # SEBELUM (Buggy):
  score = (candidate.priority * 100.0) / travel_to_candidate

  # SESUDAH (Fixed):
  score = (candidate.priority * 100.0) / (travel_to_candidate + 1.0)
  ```
* **Verifikasi Uji Ulang:** Divalidasi melalui **TC-02** dan **TC-06**; `T03` dan `T09` berhasil dijadwalkan berurutan di `N05` tanpa error.

### 3.2. Bug #2: Shift Overtime Due to Missing Return-to-Depot Check

* **Gejala (*Symptom*):** Pada pengujian awal, teknisi menyelesaikan pekerjaan terakhir di menit ke-`230` (batas $W_{\max} = 240$), tetapi perjalanan pulang menuju `Depot` memakan waktu `35 menit` sehingga total jam kerja membengkak menjadi `265 menit` (*overtime* 25 menit).
* **Penyebab (*Root Cause*):** Pengecekan kelayakan di dalam perulangan *Greedy* hanya memeriksa `finish_time <= w_max` tanpa memperhitungkan waktu perjalanan pulang dari lokasi tugas kandidat kembali ke `Depot`.
* **Perbaikan Kode:** Menambahkan pengecekan *look-ahead* waktu kepulangan ke `Depot` di dalam syarat kelayakan tugas:
  ```python
  # SEBELUM (Buggy):
  if finish_time <= candidate.deadline and finish_time <= w_max:

  # SESUDAH (Fixed):
  return_depot_time = finish_time + travel_back_to_depot
  if finish_time <= candidate.deadline and return_depot_time <= w_max:
  ```
* **Verifikasi Uji Ulang:** Divalidasi melalui **TC-01** (`220/240 mnt`) dan **TC-04** (`240/240 mnt`); tidak ada lagi pelanggaran batas jam kerja.

### 3.3. Bug #3: Unstable Tie-Breaking in Merge Sort

* **Gejala (*Symptom*):** Ketika dua pesanan memiliki tingkat prioritas dan *deadline* yang sama persis (`T06` dan `T11`, keduanya `priority = 2` dan `deadline = 300`), pesanan yang masuk belakangan (`T11`) ditempatkan di depan pesanan yang masuk lebih awal (`T06`).
* **Penyebab (*Root Cause*):** Fungsi penggabungan `_merge()` menggunakan operator perbandingan kurang dari murni (`<`), sehingga elemen dari subarray kanan diambil lebih dulu ketika nilainya setara dengan subarray kiri.
* **Perbaikan Kode:** Mengubah operator perbandingan menjadi kurang dari atau sama dengan (`<=`) untuk mempertahankan urutan antrean awal (*FIFO*):
  ```python
  # SEBELUM (Buggy - Unstable):
  if key_left < key_right:
      merged.append(left[i])

  # SESUDAH (Fixed - Stable):
  if key_left <= key_right:
      merged.append(left[i])
  ```
* **Verifikasi Uji Ulang:** Divalidasi melalui **TC-02** dan **TC-03**; `T06` tetap berada di depan `T11` setelah proses pengurutan selesai.

---

[← Sebelumnya: 05. Comparative Analysis & Contributions](05_analisis_komparatif.md) | [Kembali ke README](../README.md) | [Selanjutnya: 07. Reproduction Guide →](07_panduan_reproduksi.md)