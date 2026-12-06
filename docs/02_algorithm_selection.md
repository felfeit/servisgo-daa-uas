# 02. Algorithm Selection (D02)

## Contents

- [02. Algorithm Selection (D02)](#02-algorithm-selection-d02)
  - [Contents](#contents)
  - [1. Algorithm Pipeline](#1-algorithm-pipeline)
  - [2. Comparing the Choices](#2-comparing-the-choices)
  - [3. Limits of Interpretation](#3-limits-of-interpretation)

## 1. Algorithm Pipeline

Ketiga komponen menjalankan sub-masalah berurutan: Merge Sort menata tugas,
Dijkstra membangun waktu tempuh dari simpul aktif, lalu Greedy memilih tugas
dan memperbarui rute. FCFS hanya digunakan sebagai baseline pembanding.

## 2. Comparing the Choices

| Sub-masalah       | Implementasi                                                                                          | Kompleksitas                                                      | Alternatif dan pertimbangan                                                                                                        |
| ----------------- | ----------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Mengurutkan tugas | Merge Sort rekursif, kunci `(-priority, deadline)`, stabil                                            | Waktu `Theta(N log N)`; ruang `O(N)`                              | Bubble/Insertion Sort dapat `O(N^2)`; Merge Sort memberi batas waktu konsisten dan menjaga urutan input untuk kunci sama           |
| Waktu tempuh      | Dijkstra dengan `heapq` pada adjacency list, dijalankan untuk setiap simpul aktif unik                | `O(K(V+E) log V)`; penyimpanan matriks aktual `O(KV)` selain graf | Floyd-Warshall menghitung semua pasangan dalam `O(V^3)` dan ruang `O(V^2)`; tidak diimplementasikan atau diukur dalam runner       |
| Seleksi dan rute  | Greedy: scan kandidat yang belum dikunjungi, cek deadline dan perjalanan pulang, pilih skor tertinggi | Waktu `O(N^2)`; ruang tambahan `O(N)` selain matriks jarak        | FCFS berjalan linear untuk seleksi tetapi mengabaikan prioritas; Brute Force tumbuh faktorial dan hanya dicoba pada skenario kecil |

`K` adalah jumlah simpul aktif unik (depot dan lokasi tugas), `V` jumlah simpul
graf, `E` jumlah sisi yang tersimpan di adjacency list, dan `N` jumlah tugas.
Heap Dijkstra menggunakan strategi *lazy deletion*: entri lama dilewati saat
keluar dari heap. Kompleksitas Dijkstra lazim ditulis
`O((V+E) log V)` per sumber untuk graf sederhana.

Skor Greedy di kode adalah:

```text
score = (priority * 100.0) / (travel_to_candidate + 1.0)
```

Penyebut `+1.0` menghindari pembagian nol pada tugas di lokasi yang sama.
Pengurutan awal tidak memaksa deadline terdekat selalu dipilih; pengurutan
menentukan urutan scan dan memecah skor yang sama karena pembaruan best hanya
terjadi bila skor benar-benar lebih besar.

## 3. Limits of Interpretation

- Semua bobot harus non-negatif agar Dijkstra benar.
- Pemeriksaan kelayakan menjamin setiap tugas yang dipilih selesai sebelum
  deadline dan masih memungkinkan pulang ke depot pada saat keputusan dibuat.
- Greedy tidak melakukan *backtracking* sehingga tidak menjamin jumlah tugas
  maksimum, total waktu tempuh minimum, atau semua tugas darurat terlayani.
- Benchmark saat ini mengukur FCFS dan solusi ServisGo. Floyd-Warshall tidak
  dijalankan. Brute Force dijalankan hanya pada `N=4`; pada `N>10` runner
  menampilkan `Skipped (N > 10)`, jadi angka historis yang mengklaim hasil
  Brute Force skala besar tidak didukung oleh runner saat ini.
