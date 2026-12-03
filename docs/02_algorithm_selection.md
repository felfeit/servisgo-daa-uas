# 02. Algorithm Selection Matrix (D02)

## Table of Contents

- [02. Algorithm Selection Matrix (D02)](#02-algorithm-selection-matrix-d02)
  - [Table of Contents](#table-of-contents)
  - [1. Strategies for Distributing the Computational Load](#1-strategies-for-distributing-the-computational-load)
  - [2. Problem Matrix – Algorithm – Rationale for Selection](#2-problem-matrix--algorithm--rationale-for-selection)
  - [3. Analysis of Algorithm Selection \& Comparison of Alternative Algorithms](#3-analysis-of-algorithm-selection--comparison-of-alternative-algorithms)
    - [3.1. Subproblem 1: Sorting the Order Queue (`Merge Sort`)](#31-subproblem-1-sorting-the-order-queue-merge-sort)
    - [3.2. Subproblem 2: Travel Time Search Between Locations (`Dijkstra's Algorithm`)](#32-subproblem-2-travel-time-search-between-locations-dijkstras-algorithm)
    - [3.3. Subproblem 3: Task Selection \& Route Ordering (`Greedy Heuristic`)](#33-subproblem-3-task-selection--route-ordering-greedy-heuristic)

---

## 1. Strategies for Distributing the Computational Load

Berdasarkan spesifikasi input, output, dan batasan yang telah didefinisikan pada [01. Analisis Kasus (D01)](01_analisis_kasus.md), permasalahan penjadwalan dan penentuan rute teknisi tidak dapat diselesaikan secara optimal hanya dengan satu algoritma. Oleh karena itu,  permasalahan dipecah menjadi **tiga sub-masalah komputasi berurutan** yang saling terhubung:

1. **Sub-Masalah 1: Pengurutan Antrean Pesanan (*Order Prioritization*)**

    Mengurutkan $N$ data pesanan pelanggan secara terstruktur berdasarkan tingkat urgensi ($p_i$) dan batas waktu layanan (*deadline* $dl_i$) sebelum proses penjadwalan dimulai.

2. **Sub-Masalah 2: Pencarian Waktu Tempuh Terpendek (*Shortest Path Computation*)**

    Menghitung jarak tempuh minimum antar titik lokasi aktif (Depot dan lokasi pelanggan) pada graf jaringan jalan raya berbobot positif $G = (V, E)$.

3. **Sub-Masalah 3: Seleksi Tugas & Penentuan Urutan Kunjungan (*Scheduling & Vehicle Routing*)**

    Memilih kombinasi tugas yang memenuhi batas *deadline* serta kapasitas jam kerja harian ($W_{\max}$), sekaligus mengurutkan rute perjalanan teknisi agar efisien.

---

## 2. Problem Matrix – Algorithm – Rationale for Selection

| Sub-Masalah Komputasi                                                    | Karakteristik Data Input                                                                                                                                    | Algoritma Terpilih & Paradigma                                | Kompleksitas Waktu & Ruang                                           | Algoritma Alternatif yang Dipertimbangkan                                   | Alasan Algoritma Terpilih                                                                                                                                                                                                                                           |
| :----------------------------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------ | :------------------------------------------------------------------- | :-------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **1. Pengurutan Antrean Pesanan (*Order Prioritization*)**               | Array dinamis berukuran $N$ berisi objek `ServiceRequest` dengan atribut komposit `(priority, deadline)` dan urutan kedatangan (*timestamp*).               | **Merge Sort** (*Divide and Conquer*)                         | **Waktu:** $\Theta(N \log N)$ (*Best, Avg, Worst*) **Ruang:** $O(N)$ | *Quick Sort*, *Insertion Sort*, *Bubble Sort*                               | Menjamin performa stabil $\Theta(N \log N)$ tanpa risiko degradasi $O(N^2)$, serta bersifat **stable sort** sehingga urutan waktu masuk pesanan (*FIFO*) tetap terjaga saat prioritas dan *deadline* bernilai identik.                                              |
| **2. Pencarian Waktu Tempuh Antar Lokasi (*Shortest Path Computation*)** | Graf jaringan jalan $G(V, E)$ berarah/tak berarah dengan bobot waktu tempuh non-negatif ($w \ge 0$), bersifat *sparse*, dengan $K$ titik aktif ($K \ll V$). | **Dijkstra's Algorithm** dengan *Binary Min-Heap* (*Greedy*)  | **Waktu:** $O(K \cdot (V + E) \log V)$ **Ruang:** $O(V + E + K^2)$   | *Floyd-Warshall*, *Bellman-Ford*, *BFS*                                     | Bobot waktu tempuh jalan raya tidak pernah negatif (mengeliminasi *Bellman-Ford*) dan hanya sebagian kecil simpul kota yang memiliki pesanan harian, sehingga menjalankan Dijkstra pada $K$ titik aktif jauh lebih hemat dibanding $O(V^3)$ milik *Floyd-Warshall*. |
| **3. Seleksi Tugas & Urutan Rute (*Scheduling & Vehicle Routing*)**      | Daftar tugas terurut, matriks waktu tempuh $K \times K$, kendala *deadline* tiap tugas, dan batas jam kerja $W_{\max}$.                                     | **Greedy Heuristic** (*Earliest Deadline + Nearest Neighbor*) | **Waktu:** $O(N^2)$ **Ruang:** $O(N)$                                | *Brute Force TSP* ($O(N!)$), *DP Held-Karp* ($O(N^2 2^N)$), *FCFS* ($O(N)$) | Variasi *TSP with Time Windows* termasuk kategori **NP-Hard**. Algoritma Brute-Force akan mengalami ledakan kombinatorial untuk $N > 15$, sedangkan *Greedy Heuristic* menghasilkan jadwal yang layak dan mendekati optimal dalam waktu polinomial $O(N^2)$.        |

---

## 3. Analysis of Algorithm Selection & Comparison of Alternative Algorithms

### 3.1. Subproblem 1: Sorting the Order Queue (`Merge Sort`)

- **Fungsi Algoritma Terpilih sebagai Solusi Subproblem 1:** Mengurutkan seluruh pesanan yang masuk ke dalam antrean kandidat dengan urutan prioritas tertinggi terlebih dahulu (`priority` tertinggi), diikuti batas waktu paling mendesak (`deadline` terdekat).
- **Perbandingan dengan Algoritma Alternatif:**
  - *Insertion Sort / Bubble Sort:* Memiliki kompleksitas $O(N^2)$ pada kasus rata-rata dan terburuk, sehingga kurang efisien ketika terjadi lonjakan pesanan harian.
  - *Quick Sort:* Meskipun rata-rata berjalan dalam $O(N \log N)$, *Quick Sort* standar bersifat *unstable* (dapat mengacak urutan pesanan yang memiliki prioritas dan *deadline* sama) serta memiliki kasus terburuk $O(N^2)$ jika pemilihan *pivot* kurang tepat pada data yang sudah hampir terurut.
- **Alasan Algoritma Terpilih:** **Merge Sort** menjamin kompleksitas waktu **$\Theta(N \log N)$** di segala kondisi data. Sifat **stable sort** pada tahap penggabungan (*merge*) memastikan bahwa apabila dua pelanggan memesan layanan dengan tingkat urgensi dan *deadline* yang persis sama, pelanggan yang memesan lebih awal tetap diprioritaskan (*fairness*).

### 3.2. Subproblem 2: Travel Time Search Between Locations (`Dijkstra's Algorithm`)

- **Fungsi Algoritma Terpilih sebagai Solusi Subproblem 2:** Membangun matriks waktu tempuh terpendek (`DistanceMatrix`) antar seluruh simpul aktif (Depot dan lokasi pelanggan) dengan menelusuri ruas jalan pada graf $G(V, E)$.
- **Perbandingan dengan Algoritma Alternatif:**
  - *Breadth-First Search (BFS):* Hanya valid untuk graf tak berbobot (*unweighted*), sehingga tidak dapat membedakan jalan tol/arteri yang cepat dengan jalan lingkungan yang lambat.
  - *Bellman-Ford ($O(V \cdot E)$):* Dirancang untuk mendeteksi siklus bobot negatif. Karena waktu tempuh perjalanan tidak mungkin bernilai negatif ($w(u, v) \ge 0$), penggunaan *Bellman-Ford* menimbulkan *overhead* komputasi yang tidak perlu.
  - *Floyd-Warshall ($O(V^3)$):* Menghitung jalur terpendek untuk seluruh pasangan simpul di dalam peta kota. Pada peta besar dengan ribuan persimpangan ($|V| = 1.000$), kompleksitas kubik $O(V^3)$ memakan waktu dan memori yang besar.
- **Alasan Algoritma Terpilih:** Jaringan jalan perkotaan merupakan *sparse graph* dengan bobot positif, dan jumlah lokasi pelanggan harian ($K$) jauh lebih sedikit daripada total persimpangan jalan kota ($K \ll V$). Menjalankan **Dijkstra berbasis Min-Priority Queue** khusus dari $K$ titik aktif membutuhkan waktu **$O(K \cdot (V + E) \log V)$**, memberikan hasil jarak terpendek yang eksak sekaligus hemat memori.

### 3.3. Subproblem 3: Task Selection & Route Ordering (`Greedy Heuristic`)

- **Fungsi Algoritma Terpilih sebagai Solusi Subproblem 3:** Menentukan kombinasi pesanan yang dapat dikerjakan dan menyusun urutan perjalanan teknisi langkah demi langkah dengan mengevaluasi rasio urgensi terhadap jarak tempuh terdekat, sambil memvalidasi kepatuhan terhadap *deadline* dan waktu pulang ke `Depot`.
- **Perbandingan dengan Algoritma Alternatif:**
  - *First-Come First-Served (FCFS):* Sangat cepat ($O(N)$), tetapi mengabaikan urgensi darurat dan menyebabkan rute bolak-balik (*zig-zag*) karena hanya mengikuti urutan waktu masuk pesanan.
  - *Exhaustive Search / Brute Force ($O(N!)$):* Memeriksa seluruh permutasi urutan kunjungan untuk menemukan rute terbaik mutlak. Untuk $N = 20$ pesanan saja, terdapat $20! \approx 2,43 \times 10^{18}$ kombinasi yang mustahil diselesaikan secara *real-time*.
  - *Dynamic Programming Held-Karp ($O(N^2 \cdot 2^N)$):* Tetap mengalami pertumbuhan eksponensial pada waktu dan memori ketika $N > 20$.
- **Alasan Algoritma Terpilih:** Persoalan penentuan rute dengan batasan waktu (*Traveling Salesperson Problem with Time Windows*) termasuk kategori masalah **NP-Hard**. Pendekatan **Greedy Heuristic** mengurangi secara drastis kompleksitas pencarian rute menjadi **$O(N^2)$**, memungkinkan sistem memberikan keputusan jadwal secara *real-time* (dalam hitungan milidetik) dengan tetap menjamin $0\%$ pelanggaran kendala waktu.
