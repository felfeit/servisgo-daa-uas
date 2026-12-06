# 03. Architecture and Solution Design (D03)

## Contents

- [03. Architecture and Solution Design (D03)](#03-architecture-and-solution-design-d03)
  - [Contents](#contents)
  - [1. Data Flow](#1-data-flow)
  - [2. Diagram](#2-diagram)
  - [3. Pseudocode Matching the Implementation](#3-pseudocode-matching-the-implementation)
  - [4. Output Contract](#4-output-contract)

## 1. Data Flow

1. `src.optimizer.main()` menentukan path dataset relatif terhadap root repo,
   membaca graf dan konfigurasi shift dari JSON.
2. `compare_with_fcfs()` membangun matriks jarak, memanggil solver ServisGo,
   lalu menghitung baseline FCFS dengan matriks yang sama.
3. Solver memvalidasi `W_max`, depot, dan bobot sisi; mengurutkan tugas dengan
   Merge Sort; menjalankan Dijkstra dari setiap simpul aktif unik; dan
   menyusun jadwal dengan Greedy.
4. CLI mencetak urutan tugas, rute, tugas terjadwal, metrik waktu, dan durasi
   eksekusi.

## 2. Diagram

![Diagram alur ServisGo](../images/system_flowchart_diagram.png)

Diagram menggambarkan aliran validasi, sorting, pencarian jarak, seleksi, dan
keluaran. Source code tetap menjadi acuan apabila label diagram berbeda dari
nama fungsi di implementasi.

## 3. Pseudocode Matching the Implementation

```text
solve(tasks, graph, depot, W_max):
    tolak jika W_max <= 0 atau depot tidak ada di adjacency list
    tolak jika ada bobot sisi negatif
    jika tasks kosong:
        kembalikan depot saja dan semua metrik waktu nol

    sorted_tasks = merge_sort_tasks(tasks)
    active_nodes = depot + lokasi tugas (unik, urutan dipertahankan)
    dist_matrix = Dijkstra dari setiap active_node yang ada di graf
                   untuk node yang tidak ada, catat jarak tak hingga

    current_node = depot; current_time = 0
    selama masih ada ID tugas belum dikunjungi:
        untuk setiap kandidat yang belum dikunjungi:
            hitung waktu selesai dan waktu pulang ke depot
            layak jika selesai <= deadline dan pulang <= W_max
            skor = priority * 100 / (waktu tempuh ke kandidat + 1)
        pilih kandidat layak dengan skor tertinggi
        jika tidak ada kandidat layak: berhenti
        tambahkan leg perjalanan dan durasi servis ke state

    tandai sisa tugas sebagai unscheduled
    tambahkan leg pulang ke depot bila teknisi sudah berpindah
    kembalikan rute, tugas, dan metrik
```

`compare_with_fcfs()` menjalankan solver dan FCFS terpisah. FCFS mempertahankan
urutan kedatangan input, tetapi memakai pengecekan deadline dan kapasitas
pulang yang sama. Pada CLI, matriks jarak FCFS dibuat dari daftar tugas asli;
solver membuat matriksnya sendiri dari daftar yang sudah diurutkan.

## 4. Output Contract

Contoh dataset utama menggunakan depot `N01`, 15 simpul dan `W_max = 480`.
Keluaran acuan mencakup rute
`N01 -> N03 -> N07 -> N04 -> N09 -> N05 -> N10 -> N11 -> N01`, 7 tugas
terjadwal, perjalanan 141 menit, servis 335 menit, dan total operasional 476
menit. Rincian lengkap tersedia di [D05](05_input_and_output.md).
