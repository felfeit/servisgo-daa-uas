# 06. Execution Trace and Complexity Analysis (D06)

## Contents

- [06. Execution Trace and Complexity Analysis (D06)](#06-execution-trace-and-complexity-analysis-d06)
  - [Contents](#contents)
  - [1. Merge Sort Trace](#1-merge-sort-trace)
  - [2. Dijkstra Trace](#2-dijkstra-trace)
  - [3. Greedy Trace](#3-greedy-trace)
  - [4. Correctness and Constraint Guarantees](#4-correctness-and-constraint-guarantees)
  - [5. Complexity and Scaling Impact](#5-complexity-and-scaling-impact)

Trace di bawah memakai dataset Tangsel CLI: `N=12`, 15 simpul, depot `N01`,
`W_max=480`. Kompleksitas memakai `N` jumlah tugas, `V` jumlah simpul, `E`
jumlah entri sisi, dan `K` simpul aktif unik.

## 1. Merge Sort Trace

Kunci pengurutan adalah `(-priority, deadline)`. Daftar awal mengikuti urutan
`T01` sampai `T12`. Pemecahan rekursif menghasilkan potongan satu elemen,
kemudian penggabungan memberi urutan:

```text
[T01..T06] -> [T02, T03, T04, T06, T01, T05]
[T07..T12] -> [T07, T11, T09, T10, T08, T12]
Gabungan    -> [T02, T03, T07, T04, T06, T11, T09, T10, T01, T05, T08, T12]
```

T02, T03, T07 berprioritas 3 dan berurutan deadline 90, 150, 180. Prioritas
2 diurutkan T04, T06, T11, T09, T10 menurut deadline 240, 300, 300, 360, 400.
T06 tetap mendahului T11 karena keduanya berkunci sama dan `_merge()` memilih
elemen kiri menggunakan `<=`. Tugas prioritas 1 mengakhiri urutan.

## 2. Dijkstra Trace

Matriks dibangun dari 11 simpul aktif unik: depot N01 dan lokasi tugas
N02–N11. Dijkstra tetap menelusuri graf lengkap 15 simpul, termasuk simpang
transit N12–N15.

Contoh run dari N01:

1. Inisialisasi jarak N01=0 dan lainnya tak hingga. Relaksasi sisi langsung
   memberi N02=10, N08=14, N12=8.
2. Min-heap mengeluarkan N12 pada jarak 8; relaksasi dari N12 memberi N11=18
   dan N03=21. Entri yang tidak memperbaiki jarak yang sudah ada diabaikan.
3. N02 (10), N08 (14), N11 (18), lalu N03 (21) dikeluarkan berikutnya sesuai
   prioritas; N03 memberi jalur N07=33. Proses berlanjut sampai heap kosong.
4. Nilai akhir dari N01 ke simpul aktif adalah:

| Tujuan |  N01 |  N02 |  N03 |  N04 |  N05 |  N06 |  N07 |  N08 |  N09 |  N10 |  N11 |
| ------ | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Menit  |    0 |   10 |   21 |   40 |   32 |   25 |   33 |   14 |   31 |   49 |   18 |

Contoh pemanfaatan jalur transit: N01→N03 memiliki jarak 21 menit melalui
N12; N01→N07 berjarak 33 menit melalui N12 dan N03. Untuk rute yang dipilih,
leg terpendeknya adalah N01→N03=21, N03→N07=12, N07→N04=15,
N04→N09=12, N09→N05=10, N05→N10=22, N10→N11=31, dan N11→N01=18 menit.

## 3. Greedy Trace

Di setiap putaran, kode memindai kandidat sesuai urutan Merge Sort, memeriksa
`finish_time <= deadline` dan `return_depot_time <= W_max`, lalu memilih skor
terbesar. Nilai skor di bawah dibulatkan untuk penyajian; perhitungan kode
menggunakan float.

| Putaran | Posisi / waktu awal | Pilihan (jarak; selesai; skor) | Alasan ringkas                                               |
| ------: | ------------------- | ------------------------------ | ------------------------------------------------------------ |
|       1 | N01 / 0             | T02 (21; 71; 13,6364)          | Skor tertinggi di antara kandidat layak; deadline 90         |
|       2 | N03 / 71            | T07 (12; 123; 23,0769)         | T03 selesai menit 166, melewati deadline 150                 |
|       3 | N07 / 123           | T04 (15; 183; 12,5000)         | Skor layak tertinggi                                         |
|       4 | N04 / 183           | T11 (12; 230; 15,3846)         | Skor layak tertinggi                                         |
|       5 | N09 / 230           | T09 (10; 290; 18,1818)         | Skor layak tertinggi                                         |
|       6 | N05 / 290           | T10 (22; 372; 8,6957)          | T06 selesai menit 339 dan melewati deadline 300              |
|       7 | N10 / 372           | T08 (31; 458; 3,1250)          | Perkiraan pulang dari N11 selesai menit 476                  |
|       8 | N11 / 458           | Tidak ada                      | Tugas tersisa gagal deadline atau batas shift; loop berhenti |

State akhir: `curr_time=458` sebelum pulang; perjalanan N11→N01 menambah
18 menit. Dengan demikian perjalanan total `21+12+15+12+10+22+31+18=141`,
servis `50+40+45+35+50+60+55=335`, dan operasional `141+335=476`.
Tugas terjadwal `[T02,T07,T04,T11,T09,T10,T08]`; sisanya
`[T03,T06,T01,T05,T12]`.

## 4. Correctness and Constraint Guarantees

- **Merge Sort:** Invariant `_merge()` adalah prefix `merged` selalu terurut
  dan berisi elemen terkecil berikutnya dari dua prefix input yang belum
  dikonsumsi. Base case list berukuran 0 atau 1 sudah terurut. Penggabungan
  stabil mempertahankan urutan input pada kunci identik.
- **Dijkstra:** Dengan bobot non-negatif, jarak minimum yang dikeluarkan dari
  min-heap tidak dapat diperbaiki melalui sisi yang belum diproses. Setiap
  relaksasi hanya mengganti jarak bila ditemukan nilai yang lebih kecil;
  entri heap usang dilewati. Bobot negatif ditolak.
- **Greedy:** Setiap tugas yang dimasukkan telah lolos tenggat penyelesaian dan
  perkiraan waktu pulang ke depot pada saat pemilihan. Karena rute hanya
  bertambah melalui kandidat yang lolos cek tersebut, hasil terjadwal
  memenuhi kedua kendala itu, dengan asumsi bobot jalan dan durasi benar.
  Jaminan ini tidak menyatakan jadwal optimal atau bahwa semua tugas feasible
  akan terpilih.

## 5. Complexity and Scaling Impact

| Komponen           | Waktu                                                                   | Ruang tambahan                                                                                        |
| ------------------ | ----------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Merge Sort         | `Theta(N log N)`                                                        | `O(N)` untuk hasil merge dan `O(log N)` stack rekursi; total `O(N)`                                   |
| Satu Dijkstra heap | `O((V+E) log V)` pada graf sederhana                                    | `O(V+E)` termasuk graf/heap; tabel jarak `O(V)`                                                       |
| Matriks jarak      | `K` pencarian: `O(K(V+E) log V)`                                        | Kode menyimpan semua dictionary hasil Dijkstra, masing-masing berisi jarak simpul graf: `O(KV + K^2)` |
| Greedy             | Paling banyak N putaran, tiap putaran memindai hingga N tugas: `O(N^2)` | `O(N)` di luar matriks                                                                                |
| Total              | `O(N log N + K(V+E) log V + N^2)`                                       | `O(V+E+KV+K^2+N)`                                                                                     |

Kompleksitas ruang matriks aktual lebih besar daripada matriks `K×K` sederhana:
`dijkstra_shortest_path()` mengembalikan jarak ke seluruh simpul graf dan
`build_distance_matrix()` menyimpan hasil setiap source. Jika peta membesar
sementara tugas tetap, biaya Dijkstra dan memori `K*V` meningkat. Jika jumlah
tugas/lokasi aktif meningkat, jumlah source `K` dan iterasi Greedy meningkat;
Greedy tumbuh kuadratik terhadap N. Runner aktual pada N=50, 100, 200
menunjukkan waktu 30,99 ms, 132,19 ms, dan 828,98 ms pada satu eksekusi
masing-masing; angka pengukuran dapat berubah antar mesin/run.
