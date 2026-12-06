# 07. Comparative Analysis (D07)

## Contents

- [07. Comparative Analysis (D07)](#07-comparative-analysis-d07)
  - [Contents](#contents)
  - [1. Complementary Pipeline Contributions](#1-complementary-pipeline-contributions)
  - [2. Algorithm Comparison](#2-algorithm-comparison)
    - [Dijkstra vs. Floyd-Warshall](#dijkstra-vs-floyd-warshall)
    - [Greedy vs. Brute Force vs. FCFS](#greedy-vs-brute-force-vs-fcfs)
  - [3. Actual Benchmark Results](#3-actual-benchmark-results)
  - [4. Limitations and Edge Cases](#4-limitations-and-edge-cases)

## 1. Complementary Pipeline Contributions

Merge Sort menentukan urutan evaluasi dan tie-break yang stabil. Dijkstra
mengubah graf jalan menjadi waktu tempuh terpendek yang dapat digunakan antar
lokasi aktif. Greedy memilih langkah yang layak dengan mempertimbangkan skor
prioritas/jarak dan constraint deadline serta perjalanan pulang. Masing-masing
menangani masalah berbeda; tidak ada satu komponen yang sendiri menyelesaikan
semua persoalan.

## 2. Algorithm Comparison

### Dijkstra vs. Floyd-Warshall

Untuk K simpul aktif, Dijkstra menghitung jalur dari sumber yang diperlukan
dengan perkiraan `O(K(V+E) log V)`. Floyd-Warshall menghitung semua pasangan
dengan `O(V^3)` waktu dan `O(V^2)` ruang. Runner proyek tidak mengimplementasi
atau mengukur Floyd-Warshall; perbandingan ini teoretis, bukan klaim timing
eksperimental. Dijkstra tepat untuk bobot non-negatif dan kebutuhan sumber
terbatas.

### Greedy vs. Brute Force vs. FCFS

- **Greedy ServisGo:** kandidat dinilai berulang, dengan cek deadline dan
  kepulangan. Cepat untuk skala uji ini, tetapi bersifat heuristik.
- **Brute Force runner:** memeriksa permutasi dengan tujuan leksikografis
  (jumlah tugas darurat, jumlah tugas, lalu perjalanan lebih singkat). Kode
  hanya mengaktifkannya di skenario kecil N=4, dengan timeout 2 detik.
- **FCFS:** memeriksa tugas satu kali sesuai urutan input dan tetap mematuhi
  deadline serta batas pulang. Kesederhanaannya tidak menjamin prioritas
  darurat atau rute lebih pendek.

## 3. Actual Benchmark Results

Snapshot dari `python3 -m tests.benchmark_runner` pada lingkungan saat ini.
Seed generator sintetis adalah 42. Waktu CPU bukan konstanta dan hasil tabel
adalah satu run.

| Skenario                   |     Brute Force | ServisGo CPU | Tugas Opt / FCFS | Travel Opt / FCFS | SLA darurat Opt |
| -------------------------- | --------------: | -----------: | ---------------: | ----------------: | --------------: |
| Small Sim (N=4, V=6)       |         0,07 ms |      0,05 ms |       3/4 vs 3/4 |       85 / 80 mnt |      1/1 (100%) |
| Tangsel Full (N=12, V=15)  | Dilewati (N>10) |      0,19 ms |     7/12 vs 6/12 |     141 / 146 mnt |       2/3 (67%) |
| Scale Test (N=50, V=500)   | Dilewati (N>10) |     30,99 ms |     6/50 vs 4/50 |     152 / 227 mnt |       1/6 (17%) |
| Scale Test (N=100, V=1000) | Dilewati (N>10) |    132,19 ms |   7/100 vs 4/100 |     237 / 210 mnt |      3/15 (20%) |
| Scale Test (N=200, V=2500) | Dilewati (N>10) |    828,98 ms |   6/200 vs 4/200 |     166 / 290 mnt |       1/38 (3%) |

Penghematan travel dihitung dari angka runner sebagai
`(FCFS - Opt) / FCFS * 100%`: Small Sim −6,3%, Tangsel +3,4%, N=50 +33,0%,
N=100 −12,9%, dan N=200 +42,8%. Nilai negatif berarti travel Greedy lebih
panjang dari FCFS. Benchmark tidak membuktikan kualitas solusi optimal, dan
SLA pada skenario besar yang rendah menunjukkan prioritas skor lokal bukan
jaminan semua panggilan darurat terlayani.

## 4. Limitations and Edge Cases

- **Greedy trap:** pilihan skor terbaik sekarang dapat menghabiskan kapasitas
  yang dibutuhkan beberapa tugas berikutnya; tidak ada backtracking.
- **Bobot statis:** tidak ada pembaruan kondisi lalu lintas selama shift.
- **Satu teknisi:** tidak ada koordinasi multi-teknisi atau optimasi tugas
  lintas shift.
- **Lokasi tak terjangkau:** Dijkstra memberi infinity dan Greedy melewati
  tugas tersebut. Ini dicakup TC-07.
- **Tugas co-located:** jarak 0 aman karena smoothing `+1.0`; perjalanan antar
  tugas di lokasi sama tidak menambah waktu jalan.
- **ID tidak unik:** `visited_ids` berbentuk set ID, sedangkan validasi model
  tidak menolak duplikasi; input produksi perlu menjaga ID unik.
- **Perbandingan aktual tidak sama dengan klaim dokumen lama:** data Tangsel
  memberi 141 menit Opt vs 146 menit FCFS dan hanya 2/3 SLA darurat. Benchmark
  yang tersedia tidak menjalankan Floyd-Warshall atau Brute Force pada skala
  besar.
