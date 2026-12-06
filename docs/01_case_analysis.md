# 01. Case Analysis and Problem Specification (D01)

## Contents

- [01. Case Analysis and Problem Specification (D01)](#01-case-analysis-and-problem-specification-d01)
  - [Contents](#contents)
  - [1. Operational Context](#1-operational-context)
  - [2. Problem Statement](#2-problem-statement)
  - [3. Inputs and Outputs](#3-inputs-and-outputs)
  - [4. Constraints and Validation](#4-constraints-and-validation)
  - [5. Evaluation Criteria](#5-evaluation-criteria)

## 1. Operational Context

ServisGo mengolah antrean permintaan servis rumah untuk satu teknisi. Setiap
tugas memiliki lokasi pada graf jalan, jenis layanan, durasi, tenggat
penyelesaian (*deadline*), dan tingkat prioritas. Sistem memilih sebagian
tugas yang dapat diselesaikan dalam satu shift, lalu mengembalikan teknisi ke
depot sebelum kapasitas kerja habis.

## 2. Problem Statement

Diberikan daftar tugas, depot, graf jalan berbobot waktu tempuh non-negatif,
dan batas shift `W_max`, tentukan urutan kunjungan yang layak. Implementasi
mendahulukan prioritas lebih tinggi, lalu deadline lebih awal saat mengurutkan
kandidat; selama pemilihan rute, sistem memaksimalkan skor
`priority * 100 / (waktu_tempuh_ke_tugas + 1)`. Ini adalah heuristik, bukan
pencarian solusi global optimal.

## 3. Inputs and Outputs

| Masukan | Bentuk aktual                                                                  | Arti                                                             |
| ------- | ------------------------------------------------------------------------------ | ---------------------------------------------------------------- |
| Tugas   | Objek `Task`: `id`, `node`, `service_name`, `duration`, `deadline`, `priority` | `duration` dan `deadline` dalam menit; prioritas 1, 2, atau 3    |
| Graf    | `RoadGraph` dengan `nodes`, `adjacency_list`, dan metadata                     | Sisi berisi simpul tujuan dan bobot menit                        |
| Depot   | ID simpul                                                                      | Titik awal dan akhir rute                                        |
| `W_max` | Integer menit                                                                  | Kapasitas maksimum waktu operasional, termasuk perjalanan pulang |

Hasil solver adalah dictionary yang berisi `route`, `scheduled`, `unscheduled`,
`sorted_order`, `total_travel_time`, `total_service_time`,
`total_operational_time`, dan `elapsed_ms`. Rute adalah list ID simpul aktif,
bukan lintasan setiap simpang yang dilewati.

## 4. Constraints and Validation

- Bobot jalan harus non-negatif; data Tangsel saat ini menggunakan bobot positif.
- Tugas yang diterima harus selesai pada atau sebelum `deadline`.
- Setelah tiap calon tugas, perkiraan perjalanan pulang ke depot harus tetap
  muat dalam `W_max`.
- Tugas di lokasi yang tidak terjangkau dilewati dan masuk daftar
  `unscheduled`.
- `Task` memeriksa ID/lokasi tidak kosong, durasi dan deadline positif, serta
  prioritas dalam `{1, 2, 3}`. `ShiftConfig` memeriksa depot tidak kosong dan
  `w_max > 0`. Validasi graf di model menolak adjacency kosong dan bobot
  negatif; solver juga memastikan depot tersedia.
- Kode tidak memeriksa keunikan ID tugas, konsistensi semua endpoint sisi
  dengan `nodes`, atau format skema JSON secara menyeluruh. ID tugas unik
  merupakan asumsi input.

## 5. Evaluation Criteria

Uji fungsional memeriksa hasil rute, batas deadline/shift, sorting stabil,
lokasi terisolasi, dan input tidak valid. Kinerja dibandingkan dengan FCFS
melalui runner benchmark. Hasil aktual pada dataset Tangsel adalah 7/12 tugas,
2/3 darurat, waktu perjalanan 141 menit dan waktu operasional 476/480 menit;
angka tersebut merupakan hasil satu eksekusi acuan, bukan jaminan semua
skenario memenuhi SLA.
