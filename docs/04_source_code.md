# 04. Source Code Implementation (D04)

## Contents

- [04. Source Code Implementation (D04)](#04-source-code-implementation-d04)
  - [Contents](#contents)
  - [1. Directory Structure](#1-directory-structure)
  - [2. Data Models and Validation](#2-data-models-and-validation)
  - [3. Pipeline and State](#3-pipeline-and-state)
  - [4. Special Case Handling](#4-special-case-handling)

## 1. Directory Structure

| Berkas                                      | Peran dan fungsi penting                                                                                                                             |
| ------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `src/models.py`                             | `Task`, `ShiftConfig`, `RoadGraph`; `from_dict()` mengubah JSON menjadi objek; `load_graph_from_json()` dan `load_tasks_from_json()` membaca dataset |
| `src/optimizer.py`                          | `_extract_adjacency_list()`, `solve_servisgo_routing()`, `compare_with_fcfs()`, dan entry point CLI `main()`                                         |
| `src/algorithms/merge_sort.py`              | `merge_sort_tasks()` membagi dan menggabungkan list; `_merge()` membandingkan `(-priority, deadline)` dengan `<=` untuk kestabilan                   |
| `src/algorithms/dijkstra.py`                | `dijkstra_shortest_path()` memakai min-heap; `build_distance_matrix()` menjalankannya dari simpul aktif unik                                         |
| `src/algorithms/greedy_routing.py`          | `greedy_schedule_and_route()` menilai kelayakan dan skor kandidat, lalu mengakumulasi rute serta metrik                                              |
| `src/algorithms/first_come_first_served.py` | `fcfs_schedule_and_route()` baseline berdasarkan urutan input                                                                                        |
| `tests/test_suite.py`                       | Delapan kasus `unittest` untuk fungsi, batas, edge case, dan input invalid                                                                           |
| `tests/benchmark_runner.py`                 | Mengukur solusi, FCFS, dan Brute Force untuk skenario kecil; membuat graf sintetis deterministik dengan seed 42                                      |
| `data/*.json`                               | Graf jalan Tangsel dan konfigurasi shift beserta tugas                                                                                               |

## 2. Data Models and Validation

- `Task.__post_init__()` menolak `id` atau `node` kosong, durasi/deadline
  nonpositif, dan prioritas di luar 1–3. `from_dict()` mengubah nilai yang
  diperlukan menjadi `str`/`int`; `service_name` default ke `"Layanan Umum"`.
- `ShiftConfig.__post_init__()` menolak depot kosong dan `w_max <= 0`.
- `RoadGraph.__post_init__()` menolak adjacency list kosong dan bobot negatif.
  `from_dict()` mengonversi pasangan adjacency menjadi tuple `(node, weight)`.
- `solve_servisgo_routing()` memeriksa `w_max`, keberadaan depot dalam
  adjacency list, dan bobot negatif sebelum menghitung rute. Pemeriksaan graf
  juga dilakukan untuk input adjacency mentah, bukan hanya `RoadGraph`.

Validasi tidak memastikan ID tugas unik atau bahwa setiap endpoint sisi
terdaftar dalam `nodes`. `dijkstra_shortest_path()` menolak source yang tidak
ada di graf. `build_distance_matrix()` memberi jarak tak hingga untuk lokasi
aktif yang tidak ada di graf; Greedy kemudian tidak menjadwalkannya.

## 3. Pipeline and State

`solve_servisgo_routing(tasks, graph, depot, w_max)` mengembalikan struktur:

```python
{
    "route": [...],
    "scheduled": [...],
    "unscheduled": [...],
    "sorted_order": [...],
    "total_travel_time": 0,
    "total_service_time": 0,
    "total_operational_time": 0,
    "elapsed_ms": 0.0,
}
```

Nama variabel state utama dalam Greedy:

- `curr_node`, `curr_time`: posisi dan menit operasional sebelum kandidat
  berikutnya dipilih.
- `total_travel_time`, `total_service_time`: akumulasi leg yang ditempuh dan
  durasi pekerjaan.
- `route`, `scheduled_tasks`, `visited_ids`: urutan simpul aktif, tugas
  terpilih, dan ID tugas yang sudah diproses.
- `best_task`, `best_score`: kandidat dengan skor tertinggi yang tetap layak
  pada iterasi itu.

Pemeriksaan kelayakan:

```python
finish_time = curr_time + int(travel_to_candidate) + candidate.duration
return_depot_time = finish_time + int(travel_back_to_depot)
if finish_time <= candidate.deadline and return_depot_time <= w_max:
    score = (candidate.priority * 100.0) / (travel_to_candidate + 1.0)
```

Sesudah loop, tugas dengan ID yang tidak ada pada `visited_ids` dipindah ke
`unscheduled`. Jika teknisi telah meninggalkan depot, perjalanan pulang
ditambahkan ke waktu dan rute.

## 4. Special Case Handling

- Antrean kosong mengembalikan rute `[depot]` dan semua metrik waktu nol.
- Lokasi tidak terjangkau dilewati; fungsi Dijkstra merepresentasikan jarak
  tidak terjangkau sebagai `float("inf")`.
- `+1.0` pada penyebut skor membuat jarak nol aman.
- Pemanggilan `_merge()` memilih elemen kiri saat kunci sama agar input
  mempertahankan urutan relatif.
- Penggunaan `visited_ids` mengasumsikan setiap `Task.id` unik; model belum
  memvalidasi keunikan ini.
- CLI memuat path dataset dari root repo. Bila file dataset tidak ditemukan,
  CLI mencetak pesan lalu kembali tanpa menjalankan solver.
  