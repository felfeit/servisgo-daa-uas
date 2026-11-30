# 04. Execution Trace & Complexity Analysis (D06)

## Table of Contents
1. [Execution Trace](#1-execution-trace)
   - [1.1. Step 1: Sorting with Merge Sort](#11-step-1-sorting-with-merge-sort)
   - [1.2. Step 2: Dijkstra's Algorithm from Depot (A)](#12-step-2-dijkstras-algorithm-from-depot-a)
   - [1.3. Step 3: Greedy Task Selection & Routing](#13-step-3-greedy-task-selection--routing)
2. [Algortihm Correctness Analysis](#2-algorithm-correctness-analysis)
3. [Time & Space Complexity Analysis](#3-time--space-complexity-analysis)
4. [System Assumptions & Input Scaling Impact](#4-system-assumptions--input-scaling-impact)

---

## 1. Execution Trace

Penelusuran (*trace*) berikut menggunakan dataset simulasi (`data/small_sample/`) dengan kapasitas shift pagi **$W_{\max} = 240\text{ menit}$**, titik awal **`Depot (A)`**, graf jaringan jalan 6 simpul (`A–F`), dan 4 pesanan pelanggan (`T1–T4`) sebagaimana dikunci pada [03. Arsitektur & Desain Solusi (D03)](03_arsitektur_dan_desain.md).

### 1.1. Step 1: Sorting with Merge Sort

Setiap tugas dibandingkan menggunakan kunci komposit `(-priority, deadline)` agar prioritas tertinggi berada di depan, diikuti batas waktu paling mendesak.

* **State Awal Array ($N = 4$):**
  $$[\;\mathbf{T1}\;(p=1, dl=240),\;\; \mathbf{T2}\;(p=3, dl=90),\;\; \mathbf{T3}\;(p=2, dl=180),\;\; \mathbf{T4}\;(p=1, dl=200)\;]$$

| Tahap Rekursi | Operasi | Subarray yang Diproses | Hasil State | Keterangan Keputusan |
| :--- | :--- | :--- | :--- | :--- |
| **1. Divide (L1)** | Pecah tengah (`mid = 2`) | `[T1, T2, T3, T4]` | `Left: [T1, T2]`<br>`Right: [T3, T4]` | Pembagian array menjadi dua bagian seimbang. |
| **2. Divide (L2)** | Pecah cabang kiri (`mid = 1`) | `[T1, T2]` | `[T1]` dan `[T2]` | Mencapai *base case* (`len == 1`). |
| **3. Merge (L2)** | Gabung cabang kiri | `[T1]` vs `[T2]` | **`[T2, T1]`** | Kunci `T2 (-3, 90) <= T1 (-1, 240)` $\rightarrow$ `T2` masuk lebih dulu. |
| **4. Divide (L2)** | Pecah cabang kanan (`mid = 1`) | `[T3, T4]` | `[T3]` dan `[T4]` | Mencapai *base case* (`len == 1`). |
| **5. Merge (L2)** | Gabung cabang kanan | `[T3]` vs `[T4]` | **`[T3, T4]`** | Kunci `T3 (-2, 180) <= T4 (-1, 200)` $\rightarrow$ `T3` masuk lebih dulu. |
| **6. Merge (L1)** | Gabung akhir (`Final Merge`) | `[T2, T1]` vs `[T3, T4]` | **`[T2, T3, T4, T1]`** | 1. `T2 (-3, 90)` vs `T3 (-2, 180)` $\rightarrow$ ambil **`T2`**<br>2. `T1 (-1, 240)` vs `T3 (-2, 180)` $\rightarrow$ ambil **`T3`**<br>3. `T1 (-1, 240)` vs `T4 (-1, 200)` $\rightarrow$ prioritas sama, `200 <= 240` $\rightarrow$ ambil **`T4`**<br>4. Sisa elemen $\rightarrow$ ambil **`T1`** |

---

### 1.2. Step 2: Dijkstra's Algorithm from Depot (`A`)

Algoritma Dijkstra dijalankan untuk setiap simpul aktif (`A, B, C, D, E`). Tabel berikut menelusuri perubahan isi `Min-Heap` dan tabel jarak terpendek `dist[]` saat memulai pencarian dari **`Depot (A)`**:

| Step | Pop dari Min-Heap `(dist, u)` | Tetangga `(v, w)` yang Diperiksa | Kondisi Relaksasi (`dist[u] + w < dist[v]`) | Tabel Jarak `dist[A..F]` Setelah Update | Isi `Min-Heap` Setelah Iterasi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Init** | — | — | Inisialisasi sumber `A = 0`, lainnya `∞` | `A:0, B:∞, C:∞, D:∞, E:∞, F:∞` | `[(0, A)]` |
| **1** | `(0, A)` | `(B, 15)`<br>`(C, 25)`<br>`(F, 10)` | `0 + 15 < ∞` $\rightarrow$ Update `B = 15`<br>`0 + 25 < ∞` $\rightarrow$ Update `C = 25`<br>`0 + 10 < ∞` $\rightarrow$ Update `F = 10` | `A:0, B:15, C:25, D:∞, E:∞, F:10` | `[(10, F), (15, B), (25, C)]` |
| **2** | `(10, F)` | `(A, 10)`<br>`(C, 20)`<br>`(E, 25)` | `10 + 10 = 20 > 0` (A tetap)<br>`10 + 20 = 30 > 25` (C tetap)<br>`10 + 25 < ∞` $\rightarrow$ **Update `E = 35`** | `A:0, B:15, C:25, D:∞, E:35, F:10` | `[(15, B), (25, C), (35, E)]` |
| **3** | `(15, B)` | `(A, 15)`<br>`(C, 30)`<br>`(D, 20)`<br>`(E, 25)` | `15 + 15 = 30 > 0` (A tetap)<br>`15 + 30 = 45 > 25` (C tetap)<br>`15 + 20 < ∞` $\rightarrow$ **Update `D = 35`**<br>`15 + 25 = 40 > 35` (E tetap `35` via `F`) | `A:0, B:15, C:25, D:35, E:35, F:10` | `[(25, C), (35, D), (35, E)]` |
| **4** | `(25, C)` | `(A, 25), (B, 30), (D, 15), (F, 20)` | Semua jarak baru $\ge$ nilai `dist[]` saat ini | `A:0, B:15, C:25, D:35, E:35, F:10` | `[(35, D), (35, E)]` |
| **5** | `(35, D)` | `(B, 20), (C, 15), (E, 10)` | `35 + 10 = 45 > 35` (E tetap `35`) | `A:0, B:15, C:25, D:35, E:35, F:10` | `[(35, E)]` |
| **6** | `(35, E)` | `(B, 25), (D, 10), (F, 25)` | Tidak ada pembaruan jarak (`Min-Heap` kosong) | **`A:0, B:15, C:25, D:35, E:35, F:10`** | `[]` *(Terminasi)* |

> **Temuan Jalur Transit:** Pada Step 2 & 3, Dijkstra membuktikan bahwa jalur dari `A` ke `E` (dan sebaliknya) lebih cepat ditempuh melalui simpul transit `F` (`A -> F -> E` = **35 menit**) daripada melalui `B` (`A -> B -> E` = 40 menit).

---

### 1.3. Step 3: Greedy Task Selection & Routing

Status awal sebelum perulangan: `curr_node = A`, `curr_time = 0`, `total_travel = 0`, `W_max = 240`, `Visited = {}`.

| Iterasi | Posisi & Waktu Awal | Kandidat Belum Dikunjungi | Jarak Tempuh (`Travel`) | Cek Deadline (`Finish <= dl`) | Cek Pulang Depot (`Finish + Back <= 240`) | Skor Heuristik $\frac{p \times 100}{\text{Travel}+1}$ | Keputusan & Perubahan State |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **1** | `Node A`<br>`t = 0` | **T2 (Node C)**<br>T3 (Node D)<br>T4 (Node E)<br>T1 (Node B) | `25 mnt`<br>`35 mnt`<br>`35 mnt`<br>`15 mnt` | `0+25+45 = 70 <= 90` (**Ya**)<br>`0+35+50 = 85 <= 180` (**Ya**)<br>`0+35+40 = 75 <= 200` (**Ya**)<br>`0+15+60 = 75 <= 240` (**Ya**) | `70+25 = 95 <= 240` (**Ya**)<br>`85+35 = 120 <= 240` (**Ya**)<br>`75+35 = 110 <= 240` (**Ya**)<br>`75+15 = 90 <= 240` (**Ya**) | **T2: `11,54`**<br>T3: `5,56`<br>T4: `2,78`<br>T1: `6,25` | **Pilih `T2` (Node C)**<br>`curr_node = C`<br>`curr_time = 70`<br>`total_travel = 25`<br>`Visited = {T2}` |
| **2** | `Node C`<br>`t = 70` | **T3 (Node D)**<br>T4 (Node E)<br>T1 (Node B) | `15 mnt`<br>`25 mnt`<br>`30 mnt` | `70+15+50 = 135 <= 180` (**Ya**)<br>`70+25+40 = 135 <= 200` (**Ya**)<br>`70+30+60 = 160 <= 240` (**Ya**) | `135+35 = 170 <= 240` (**Ya**)<br>`135+35 = 170 <= 240` (**Ya**)<br>`160+15 = 175 <= 240` (**Ya**) | **T3: `12,50`**<br>T4: `3,85`<br>T1: `3,23` | **Pilih `T3` (Node D)**<br>`curr_node = D`<br>`curr_time = 135`<br>`total_travel = 40`<br>`Visited = {T2, T3}` |
| **3** | `Node D`<br>`t = 135` | **T4 (Node E)**<br>T1 (Node B) | `10 mnt`<br>`20 mnt` | `135+10+40 = 185 <= 200` (**Ya**)<br>`135+20+60 = 215 <= 240` (**Ya**) | `185+35 = 220 <= 240` (**Ya**)<br>`215+15 = 230 <= 240` (**Ya**) | **T4: `9,09`**<br>T1: `4,76` | **Pilih `T4` (Node E)**<br>`curr_node = E`<br>`curr_time = 185`<br>`total_travel = 50`<br>`Visited = {T2, T3, T4}` |
| **4** | `Node E`<br>`t = 185` | T1 (Node B) | `25 mnt` | `185+25+60 = 270 > 240` (**Gagal**) | `270+15 = 285 > 240` (**Gagal**) | *Ditolak* | **Terminasi Loop.**<br>Pulang `E -> A` (`+35 mnt`).<br>`total_travel = 85 mnt`<br>`curr_time = 220 mnt` |

---

## 2. Algorithm Correctness Analysis

### 2.1. Merge Sort Correctness
Kebenaran fungsi penggabungan `_merge(left, right)` dijamin oleh aturan (*loop invariant*) bahwa **list hasil sementara (`merged`) selalu terjaga dalam kondisi terurut di setiap iterasi perulangan `while`**:
* **Kondisi Awal:** Sebelum perulangan dimulai, `merged` masih kosong (`[]`), sehingga secara otomatis sudah terurut.
* **Proses Perulangan:** Pada setiap langkah, elemen terkecil antara `left[i]` dan `right[j]` dibandingkan menggunakan operator `<=` lalu ditambahkan ke bagian akhir `merged`. Karena `left` dan `right` masing-masing sudah terurut dari pemanggilan rekursif sebelumnya, penambahan elemen terkecil berikutnya memastikan urutan `merged` tidak pernah rusak sekaligus menjaga posisi antrean awal (*stable sort*) jika nilainya sama.
* **Kondisi Akhir:** Saat salah satu subarray habis diperiksa, sisa elemen dari subarray lainnya langsung disalin ke belakang `merged`, menghasilkan daftar tugas yang terurut sempurna.

### 2.2. Dijkstra's Algorithm Correctness
Algoritma Dijkstra menjamin jalur yang ditemukan dari titik asal ke setiap simpul tujuan adalah jalur dengan waktu tempuh paling minimum karena dua mekanisme utama:
* **Pemilihan Jarak Terkecil:** Struktur data `min_heap` selalu memproses simpul dengan akumulasi waktu tempuh terkecil terlebih dahulu.
* **Asumsi Bobot Non-Negatif:** Karena waktu tempuh jalan raya selalu bernilai positif atau nol (`weight >= 0`), menambahkan ruas jalan baru tidak akan pernah mengurangi total waktu tempuh. Dengan demikian, setiap kali sebuah simpul keluar dari `min_heap` untuk pertama kalinya, jarak terpendek menuju simpul tersebut sudah final dan tidak mungkin ada rute memutar lain yang lebih cepat.

### 2.3. Greedy Routing Feasibility Guarantee
Meskipun pendekatan *Greedy* bersifat heuristik dalam memilih urutan kunjungan, algoritma ini memiliki **jaminan mutlak dalam mematuhi batasan waktu (*constraint safety*)**:
* Setiap kandidat tugas yang dievaluasi wajib lolos dua kondisi pengecekan di dalam blok `if`:
  1. `finish_time <= candidate.deadline` (pekerjaan selesai sebelum atau tepat pada batas waktu pelanggan).
  2. `finish_time + travel_back_to_depot <= w_max` (teknisi masih memiliki sisa waktu yang cukup untuk pulang kembali ke `Depot` sebelum jam kerja berakhir).
* Karena kedua syarat ini dikunci sebelum tugas dimasukkan ke `scheduled_tasks`, sistem dijamin **tidak akan pernah** menghasilkan jadwal yang terlambat maupun lembur (*overtime*).

---

## 3. Time & Space Complexity Analysis

### 3.1. Analisis Per Komponen Algoritma

1. **Tahap 1 - Merge Sort:**
   * **Persamaan Rekurensi:** Array berukuran $N$ dibagi menjadi dua bagian yang berukuran $N/2$, ditambah waktu penggabungan linear $O(N)$:
     $$T_{\text{sort}}(N) = 2T_{\text{sort}}\left(\frac{N}{2}\right) + O(N)$$
   * **Kompleksitas Waktu:** Berdasarkan *Master Theorem* Kasus 2 ($a = 2, b = 2, f(N) = \Theta(N^{\log_2 2})$), diperoleh **$\Theta(N \log N)$** untuk *Best, Average,* maupun *Worst Case*.
   * **Kompleksitas Ruang:** Alokasi array sementara saat proses penggabungan membutuhkan memori **$O(N)$** ditambah tumpukan rekursi $O(\log N)$, sehingga total **$O(N)$**.

2. **Tahap 2 - Dijkstra's Algorithm (Multi-Source Aktif):**
   * **Satu Kali Eksekusi Dijkstra:** Menggunakan struktur data *Adjacency List* dan *Binary Min-Heap*, setiap simpul masuk/keluar *heap* dalam $O(\log V)$ dan setiap sisi direlaksasi maksimal satu kali dalam $O(\log V)$, menghasilkan **$O((V + E) \log V)$**.
   * **Eksekusi sebanyak $K$ Simpul Aktif:** Karena Dijkstra hanya dijalankan dari $K$ simpul unik yang aktif ($K = |\{\text{Depot}\} \cup \text{Lokasi Pelanggan}| \le N + 1$), total kompleksitas waktunya adalah:
     $$T_{\text{path}}(K, V, E) = O\big(K \cdot (V + E) \log V\big)$$
   * **Kompleksitas Ruang:** Menyimpan representasi graf $O(V + E)$, *Min-Heap* $O(V)$, dan tabel matriks jarak antar simpul aktif sebesar **$O(V + E + K^2)$**.

3. **Tahap 3 - Greedy Scheduling & Routing:**
   * **Kompleksitas Waktu:** Perulangan utama `while` berjalan paling banyak $N$ iterasi (satu kali per tugas yang dijadwalkan). Di dalam setiap iterasi, perulangan `for` memeriksa maksimal $N$ kandidat tugas dengan pembacaan jarak $O(1)$ dari `dist_matrix`:
     $$T_{\text{route}}(N) = \sum_{i=0}^{N-1} (N - i) = \frac{N(N + 1)}{2} = \Theta(N^2)$$
   * **Kompleksitas Ruang:** Menyimpan list `route`, `scheduled_tasks`, dan himpunan `visited_ids` sebesar **$O(N)$**.

### 3.2. Kompleksitas Total Sistem Terintegrasi

Menggabungkan seluruh tahapan secara sekuensial (dengan subtitusi batas atas $K \le N + 1$), total kompleksitas waktu dan ruang sistem ServisGo adalah:

$$T_{\text{total}}(N, V, E) = \underbrace{\Theta(N \log N)}_{\text{Merge Sort}} + \underbrace{O\big(N (V + E) \log V\big)}_{\text{Dijkstra } K \text{ Titik}} + \underbrace{\Theta(N^2)}_{\text{Greedy Routing}}$$

$$S_{\text{total}}(N, V, E) = O(V + E + N^2)$$

---

## 4. System Assumptions & Impact of Input Size Growth

### 4.1. Core Modeling Assumptions
1. **Bobot Graf Statis & Non-Negatif:** Waktu tempuh antar persimpangan jalan ($w(u, v) \ge 0$) diasumsikan konstan selama durasi satu shift kerja berlangsung.
2. **Waktu Layanan Deterministik:** Durasi pengerjaan perbaikan ($d_i$) diasumsikan akurat sesuai estimasi standar tiket layanan dan tidak mengalami perpanjangan mendadak di lapangan.
3. **Kapasitas Logistik Teknisi Tidak Terbatas:** Suku cadang dan peralatan kerja diasumsikan sudah tersedia lengkap di kendaraan teknisi sejak berangkat dari `Depot`, sehingga teknisi tidak perlu kembali ke gudang di tengah shift.

### 4.2. Input Size Growth Sensitivity Analysis

| Skenario Pertumbuhan Input | Komponen Dominan (*Bottleneck*) | Dampak terhadap Performa Sistem |
| :--- | :--- | :--- |
| **Perluasan Peta Kota ($V, E \to \infty$, $N$ tetap)**<br>Contoh: Cakupan diperluas dari Tangsel ke seluruh Jabodetabek | ($V = 50.000$). | **Tahap 2: Dijkstra**<br>$O(K(V + E)\log V)$ | Waktu pencarian rute meningkat secara linear-logaritmik terhadap ukuran jalan. Tahap 1 dan Tahap 3 tidak terpengaruh sama sekali karena $N$ konstan. |
| **Lonjakan Pesanan Harian ($N \to \infty$, $V, E$ tetap)**<br>*Contoh: Promo servis besar-besaran ($N = 500$ pesanan dalam satu kecamatan).* | **Tahap 3: Greedy Routing**<br>$\Theta(N^2)$ | Pertumbuhan kuadratik pada seleksi rute mulai mendominasi dibanding $\Theta(N \log N)$ milik *Merge Sort*, sementara jumlah pemanggilan Dijkstra dibatasi oleh jumlah simpul unik ($K \le V$). |
| **Skala Operasional Normal ($N \le 200, \|V\| \le 2.500$)** | **Seimbang (Sub-100 ms)** | Keseluruhan *pipeline* berjalan dalam waktu polinomial rendah ($< 85\text{ ms}$), jauh di bawah batas toleransi *real-time* $2.000\text{ ms}$ pada kriteria keberhasilan D01. |

---

[← Sebelumnya: 03. Arsitektur & Desain Solusi](03_arsitektur_dan_desain.md) | [Kembali ke README](../README.md) | [Selanjutnya: 05. Analisis Komparatif & Kontribusi →](05_analisis_komparatif.md)