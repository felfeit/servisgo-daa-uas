# 05. Actual Inputs and Outputs (D05)

## Contents

- [05. Actual Inputs and Outputs (D05)](#05-actual-inputs-and-outputs-d05)
  - [Contents](#contents)
  - [1. Input Files](#1-input-files)
  - [2. Data Schema](#2-data-schema)
  - [3. Execution Snapshot](#3-execution-snapshot)
  - [4. Interpretation](#4-interpretation)

## 1. Input Files

Program CLI membaca:

- `data/tangsel_road_graph.json`: wilayah Tangerang Selatan, 15 simpul dan
  adjacency list berbobot menit.
- `data/sample_tasks.json`: shift penuh 08.00–16.00 WIB, depot `N01`,
  `w_max = 480` menit, dan 12 tugas.

Graf menyimpan nama simpul pada `nodes`, bukan koordinat geografis. Adjacency
list menyimpan sisi sebagai `[simpul_tujuan, waktu_menit]`. Graf memuat 55
entri sisi berarah dalam JSON; pasangan dua arah dicantumkan eksplisit.

| ID  | Nama lokasi                        |
| --- | ---------------------------------- |
| N01 | Depot Pusat Bintaro Sektor 7       |
| N02 | Pondok Aren                        |
| N03 | Ciputat Timur                      |
| N04 | Pamulang Barat                     |
| N05 | BSD City Serpong                   |
| N06 | Alam Sutera                        |
| N07 | Cinere / Cirendeu                  |
| N08 | Graha Raya                         |
| N09 | Ciater                             |
| N10 | Muncul / Puspiptek                 |
| N11 | Jombang                            |
| N12 | Simpang Tol Pondok Ranji (Transit) |
| N13 | Simpang Gaplek (Transit)           |
| N14 | Simpang Viktor (Transit)           |
| N15 | Simpang Melati Mas (Transit)       |

## 2. Data Schema

| Berkas                    | Field/struktur                        | Catatan                                                                                                                    |
| ------------------------- | ------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `tangsel_road_graph.json` | `metadata`, `nodes`, `adjacency_list` | `metadata.unit = "minutes"`; simpul jalan tersimpan sebagai key dan tetangga sebagai pasangan `[id, bobot]`                |
| `sample_tasks.json`       | `shift_config`, `tasks`               | Shift berisi `shift_name`, `depot`, `w_max`; tugas berisi `id`, `node`, `service_name`, `duration`, `deadline`, `priority` |

Deadline dihitung dari awal shift, bukan waktu kalender. Prioritas 1 berarti
reguler, 2 penting, dan 3 darurat. Nilai waktu jalan, durasi, deadline, serta
`w_max` seluruhnya dalam menit.

| ID  | Lokasi | Layanan                               | Durasi | Deadline | Prioritas |
| --- | ------ | ------------------------------------- | -----: | -------: | --------: |
| T01 | N02    | Cuci AC Split 1 PK                    |     45 |      420 |         1 |
| T02 | N03    | Korsleting Panel MCB Utama            |     50 |       90 |         3 |
| T03 | N05    | Pipa Induk Bocor Deras                |     60 |      150 |         3 |
| T04 | N04    | Perbaikan Pompa Air Mati              |     45 |      240 |         2 |
| T05 | N08    | Servis Rutin Kulkas 2 Pintu           |     40 |      450 |         1 |
| T06 | N06    | Isi Freon R32 & Cek Tekanan           |     35 |      300 |         2 |
| T07 | N07    | Ganti Stop Kontak Terbakar            |     40 |      180 |         3 |
| T08 | N11    | Pembersihan Toren Air                 |     55 |      480 |         1 |
| T09 | N05    | Bongkar Pasang AC Kantor (Co-located) |     50 |      360 |         2 |
| T10 | N10    | Instalasi Water Heater                |     60 |      400 |         2 |
| T11 | N09    | Perbaikan Mesin Cuci Error            |     35 |      300 |         2 |
| T12 | N02    | Cek Kebocoran Pipa Wastafel           |     30 |      480 |         1 |

Koneksi jalan pada data (tetangga dan bobot menit; misalnya `N02:10` berarti
ada sisi ke N02 dengan bobot 10):

```text
N01: N02:10, N08:14, N12:8
N02: N01:10, N08:12, N11:11, N12:9
N03: N07:12, N11:14, N12:13, N13:10
N04: N07:15, N09:12, N13:9, N14:11
N05: N06:14, N09:10, N14:12, N15:8
N06: N05:14, N08:11, N15:7
N07: N03:12, N04:15, N13:14
N08: N01:14, N02:12, N06:11, N15:10
N09: N04:12, N05:10, N11:13, N14:8
N10: N04:18, N14:10
N11: N02:11, N03:14, N09:13, N12:10
N12: N01:8, N02:9, N03:13, N11:10
N13: N03:10, N04:9, N07:14, N14:13
N14: N04:11, N05:12, N09:8, N10:10, N13:13
N15: N05:8, N06:7, N08:10
```

## 3. Execution Snapshot

Berikut keluaran yang terekam saat menjalankan `python3 -m src.optimizer`:

```text
========================================================================
SERVISGO ROUTING & SCHEDULING OPTIMIZER | Shift Penuh Harian (08.00 - 16.00 WIB)
========================================================================
Merge Sort Order : ['T02', 'T03', 'T07', 'T04', 'T06', 'T11', 'T09', 'T10', 'T01', 'T05', 'T08', 'T12']
Optimal Route    : N01 -> N03 -> N07 -> N04 -> N09 -> N05 -> N10 -> N11 -> N01
Scheduled (7/12) : ['T02', 'T07', 'T04', 'T11', 'T09', 'T10', 'T08']
Unscheduled      : ['T03', 'T06', 'T01', 'T05', 'T12']
Emergency SLA    : 2/3 terpenuhi
Travel Time      : 141 menit (FCFS: 146 menit)
Service Time     : 335 menit
Operational Time : 476 / 480 menit
CPU Execution    : 0.2091 ms
========================================================================
```

`CPU Execution` adalah pengukuran `solve_servisgo_routing()` pada satu
eksekusi: mencakup sorting, matriks Dijkstra milik solver, dan Greedy, tetapi
tidak mencakup perhitungan baseline FCFS yang dilakukan `main()` melalui
`compare_with_fcfs()`. Angkanya akan bervariasi. Keluaran runner tes dan
benchmark terpisah ada di [D08](08_test_plan_and_evidence.md).

## 4. Interpretation

Merge Sort menghasilkan urutan prioritas menurun lalu deadline menaik, dengan
urutan asli dipertahankan untuk kunci yang sama. Greedy memilih tujuh tugas dan
menolak lima lainnya. Dua dari tiga tugas darurat selesai; T03 memiliki deadline
menit ke-150 dan tidak lagi layak setelah T02 dan T07 terjadwal. Jumlah waktu
perjalanan 141 menit sudah mencakup perjalanan pulang, servis 335 menit, dan
total 476 menit masih di bawah `W_max` dengan sisa 4 menit. Rute hanya
menampilkan simpul tugas aktif; lintasan melalui simpul transit terdapat dalam
perhitungan Dijkstra, bukan dalam list route.
