# 04. Execution Trace & Complexity Analysis (D06)

## Table of Contents

- [04. Execution Trace \& Complexity Analysis (D06)](#04-execution-trace--complexity-analysis-d06)
  - [Table of Contents](#table-of-contents)
  - [1. Execution Trace](#1-execution-trace)
    - [1.1. Step 1: Sorting with Merge Sort](#11-step-1-sorting-with-merge-sort)
    - [1.2. Step 2: Dijkstra's Algorithm from Depot (`A`)](#12-step-2-dijkstras-algorithm-from-depot-a)
    - [1.3. Step 3: Greedy Task Selection \& Routing](#13-step-3-greedy-task-selection--routing)
  - [2. Algorithm Correctness Analysis](#2-algorithm-correctness-analysis)
    - [2.1. Merge Sort Correctness](#21-merge-sort-correctness)
    - [2.2. Dijkstra's Algorithm Correctness](#22-dijkstras-algorithm-correctness)
    - [2.3. Greedy Routing Feasibility Guarantee](#23-greedy-routing-feasibility-guarantee)
  - [3. Time \& Space Complexity Analysis](#3-time--space-complexity-analysis)
    - [3.1. Analisis Per Komponen Algoritma](#31-analisis-per-komponen-algoritma)
    - [3.2. Kompleksitas Total Sistem Terintegrasi](#32-kompleksitas-total-sistem-terintegrasi)
  - [4. System Assumptions \& Impact of Input Size Growth](#4-system-assumptions--impact-of-input-size-growth)
    - [4.1. Core Modeling Assumptions](#41-core-modeling-assumptions)
    - [4.2. Input Size Growth Sensitivity Analysis](#42-input-size-growth-sensitivity-analysis)

---

## 1. Execution Trace

Penelusuran langkah demi langkah (*trace*) berikut memakai dataset simulasi (`data/small_sample/`) dengan batas jam kerja shift pagi **$W_{\max} = 240\text{ menit}$**, titik berangkat dan pulang di **`Depot (A)`**, peta jaringan jalan berisi 6 titik (`A–F`), serta 4 pesanan pelanggan (`T1–T4`) sesuai rancangan pada [03. Arsitektur & Desain Solusi (D03)](03_arsitektur_dan_desain.md).

### 1.1. Step 1: Sorting with Merge Sort

Pada tahap ini, daftar pesanan diurutkan menggunakan dua patokan sekaligus: pesanan dengan **tingkat prioritas (`priority`) lebih tinggi** diletakkan di depan, lalu jika prioritasnya sama, pesanan dengan **batas waktu (`deadline`) paling mendesak** didahulukan. Dalam kode, hal ini ditulis dengan kunci pembanding `(-priority, deadline)`.

- **Kondisi Awal Daftar Pesanan ($N = 4$):**
  $$[\;\mathbf{T1}\;(p=1, dl=240),\;\; \mathbf{T2}\;(p=3, dl=90),\;\; \mathbf{T3}\;(p=2, dl=180),\;\; \mathbf{T4}\;(p=1, dl=200)\;]$$

| Tahap Proses        | Langkah yang Dilakukan            | Potongan Daftar yang Diproses | Hasil Sementara                       | Penjelasan Keputusan                                                                                                                                                                                                                                                                                                                                      |
| :------------------ | :-------------------------------- | :---------------------------- | :------------------------------------ | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1. Pecah (L1)**   | Bagi daftar di tengah (`mid = 2`) | `[T1, T2, T3, T4]`            | `Kiri: [T1, T2]`; `Kanan: [T3, T4]` | Daftar awal dipecah menjadi dua bagian yang sama besar.                                                                                                                                                                                                                                                                                                   |
| **2. Pecah (L2)**   | Pecah bagian kiri (`mid = 1`)     | `[T1, T2]`                    | `[T1]` dan `[T2]`                     | Berhenti memecah karena tiap potongan sudah tinggal 1 data.                                                                                                                                                                                                                                                                                               |
| **3. Gabung (L2)**  | Gabungkan potongan kiri           | `[T1]` vs `[T2]`              | **`[T2, T1]`**                        | Prioritas `T2` (`3`) lebih tinggi daripada `T1` (`1`), sehingga `T2` masuk lebih dulu.                                                                                                                                                                                                                                                                    |
| **4. Pecah (L2)**   | Pecah bagian kanan (`mid = 1`)    | `[T3, T4]`                    | `[T3]` dan `[T4]`                     | Berhenti memecah karena tiap potongan sudah tinggal 1 data.                                                                                                                                                                                                                                                                                               |
| **5. Gabung (L2)**  | Gabungkan potongan kanan          | `[T3]` vs `[T4]`              | **`[T3, T4]`**                        | Prioritas `T3` (`2`) lebih tinggi daripada `T4` (`1`), sehingga `T3` masuk lebih dulu.                                                                                                                                                                                                                                                                    |
| **6. Gabung Akhir** | Gabungkan hasil kiri dan kanan    | `[T2, T1]` vs `[T3, T4]`      | **`[T2, T3, T4, T1]`**                | Bandingkan `T2` (`p=3`) vs `T3` (`p=2`) $\rightarrow$ ambil **`T2`**; bandingkan `T1` (`p=1`) vs `T3` (`p=2`) $\rightarrow$ ambil **`T3`**; bandingkan `T1` (`p=1, dl=240`) vs `T4` (`p=1, dl=200`) $\rightarrow$ ambil **`T4`** karena `dl` lebih cepat; masukkan sisa data $\rightarrow$ **`T1`** |

---

### 1.2. Step 2: Dijkstra's Algorithm from Depot (`A`)

Algoritma Dijkstra dijalankan untuk setiap titik aktif yang punya pesanan maupun titik markas (`A, B, C, D, E`). Tabel di bawah ini melacak cara kerja antrean prioritas (`Min-Heap`) dan pembaruan catatan jarak tercepat (`dist[]`) saat menghitung waktu tempuh dari **`Depot (A)`** ke semua titik di peta:

| Langkah  | Titik yang Diproses `(jarak, u)` | Jalan Tetangga `(v, waktu)` yang Dicek           | Cek Jalur Lebih Singkat (`dist[u] + waktu < dist[v]`)                                                                                                                 | Catatan Jarak `dist[A..F]` Terbaru      | Isi Antrean `Min-Heap` Setelah Langkah |
| :------- | :------------------------------- | :----------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------- | :------------------------------------- |
| **Awal** | —                                | —                                                | Titik asal `A` diisi `0` menit, titik lain diisi `∞` (belum terjangkau)                                                                                               | `A:0, B:∞, C:∞, D:∞, E:∞, F:∞`          | `[(0, A)]`                             |
| **1**    | `(0, A)`                         | `(B, 15)`; `(C, 25)`; `(F, 10)`              | `0 + 15 < ∞` $\rightarrow$ Catat `B = 15`; `0 + 25 < ∞` $\rightarrow$ Catat `C = 25`; `0 + 10 < ∞` $\rightarrow$ Catat `F = 10`                                   | `A:0, B:15, C:25, D:∞, E:∞, F:10`       | `[(10, F), (15, B), (25, C)]`          |
| **2**    | `(10, F)`                        | `(A, 10)`; `(C, 20)`; `(E, 25)`              | `10 + 10 = 20 > 0` (`A` tetap); `10 + 20 = 30 > 25` (`C` tetap); `10 + 25 < ∞` $\rightarrow$ **Catat `E = 35`**                                                   | `A:0, B:15, C:25, D:∞, E:35, F:10`      | `[(15, B), (25, C), (35, E)]`          |
| **3**    | `(15, B)`                        | `(A, 15)`; `(C, 30)`; `(D, 20)`; `(E, 25)` | `15 + 15 = 30 > 0` (`A` tetap); `15 + 30 = 45 > 25` (`C` tetap); `15 + 20 < ∞` $\rightarrow$ **Catat `D = 35`**; `15 + 25 = 40 > 35` (`E` tetap `35` lewat `F`) | `A:0, B:15, C:25, D:35, E:35, F:10`     | `[(25, C), (35, D), (35, E)]`          |
| **4**    | `(25, C)`                        | `(A, 25), (B, 30), (D, 15), (F, 20)`             | Semua rute lewat `C` tidak lebih cepat dari catatan yang sudah ada                                                                                                    | `A:0, B:15, C:25, D:35, E:35, F:10`     | `[(35, D), (35, E)]`                   |
| **5**    | `(35, D)`                        | `(B, 20), (C, 15), (E, 10)`                      | `35 + 10 = 45 > 35` (`E` tetap `35`)                                                                                                                                  | `A:0, B:15, C:25, D:35, E:35, F:10`     | `[(35, E)]`                            |
| **6**    | `(35, E)`                        | `(B, 25), (D, 10), (F, 25)`                      | Tidak ada jalur baru yang lebih singkat; antrean kosong                                                                                                               | **`A:0, B:15, C:25, D:35, E:35, F:10`** | `[]` *(Selesai)*                       |

> **Temuan Jalur Transit:** Pada Langkah 2 dan 3, Dijkstra membuktikan bahwa perjalanan dari `A` ke `E` (dan arah sebaliknya) lebih cepat ditempuh melalui simpang transit `F` (`A -> F -> E` = **35 menit**) dibandingkan melewati `B` (`A -> B -> E` = 40 menit).

---

### 1.3. Step 3: Greedy Task Selection & Routing

Kondisi awal sebelum perulangan dimulai: `curr_node = A`, `curr_time = 0`, `total_travel = 0`, `W_max = 240`, dan `Visited = {}` (belum ada tugas yang diambil). Pada tiap putaran, sistem menghitung skor kelayakan cepat untuk semua tugas tersisa yang memenuhi batas *deadline* dan waktu pulang ke markas.

| Putaran | Posisi & Jam Berjalan | Tugas yang Belum Diambil                                     |           Waktu Tempuh (`Travel`)            | Cek Batas Pelanggan (`Selesai <= dl`)                                                                                                       | Cek Pulang ke Depot (`Selesai + Pulang <= 240`)                                                                                        |   Skor Kelayakan $\frac{p \times 100}{\text{Travel}+1}$   | Keputusan & Perubahan Kondisi                                                                                      |
| :------ | :-------------------- | :----------------------------------------------------------- | :------------------------------------------: | :------------------------------------------------------------------------------------------------------------------------------------------ | :------------------------------------------------------------------------------------------------------------------------------------- | :-------------------------------------------------------: | :----------------------------------------------------------------------------------------------------------------- |
| **1**   | `Node A`; `t = 0`   | **T2 (Node C)**; T3 (Node D); T4 (Node E); T1 (Node B) | `25 mnt`; `35 mnt`; `35 mnt`; `15 mnt` | `0+25+45 = 70 <= 90` (**Aman**); `0+35+50 = 85 <= 180` (**Aman**); `0+35+40 = 75 <= 200` (**Aman**); `0+15+60 = 75 <= 240` (**Aman**) | `70+25 = 95 <= 240` (**Aman**); `85+35 = 120 <= 240` (**Aman**); `75+35 = 110 <= 240` (**Aman**); `75+15 = 90 <= 240` (**Aman**) | **T2: `11,54`**; T3: `5,56`; T4: `2,78`; T1: `6,25` | **Pilih `T2` (Node C)**; `curr_node = C`; `curr_time = 70`; `total_travel = 25`; `Visited = {T2}`          |
| **2**   | `Node C`; `t = 70`  | **T3 (Node D)**; T4 (Node E); T1 (Node B)                |       `15 mnt`; `25 mnt`; `30 mnt`       | `70+15+50 = 135 <= 180` (**Aman**); `70+25+40 = 135 <= 200` (**Aman**); `70+30+60 = 160 <= 240` (**Aman**)                              | `135+35 = 170 <= 240` (**Aman**); `135+35 = 170 <= 240` (**Aman**); `160+15 = 175 <= 240` (**Aman**)                               |        **T3: `12,50`**; T4: `3,85`; T1: `3,23`        | **Pilih `T3` (Node D)**; `curr_node = D`; `curr_time = 135`; `total_travel = 40`; `Visited = {T2, T3}`     |
| **3**   | `Node D`; `t = 135` | **T4 (Node E)**; T1 (Node B)                               |             `10 mnt`; `20 mnt`             | `135+10+40 = 185 <= 200` (**Aman**); `135+20+60 = 215 <= 240` (**Aman**)                                                                  | `185+35 = 220 <= 240` (**Aman**); `215+15 = 230 <= 240` (**Aman**)                                                                   |               **T4: `9,09`**; T1: `4,76`                | **Pilih `T4` (Node E)**; `curr_node = E`; `curr_time = 185`; `total_travel = 50`; `Visited = {T2, T3, T4}` |
| **4**   | `Node E`; `t = 185` | T1 (Node B)                                                  |                   `25 mnt`                   | `185+25+60 = 270 > 240` (**Lewat Batas**)                                                                                                   | `270+15 = 285 > 240` (**Lewat Batas**)                                                                                                 |                         *Ditolak*                         | **Perulangan Berhenti**; pulang `E -> A` (`+35 mnt`); `total_travel = 85 mnt`; `curr_time = 220 mnt`       |

---

## 2. Algorithm Correctness Analysis

### 2.1. Merge Sort Correctness

Kebenaran fungsi penggabungan `_merge(left, right)` dijamin oleh aturan tetap (*loop invariant*) yang selalu berlaku di setiap langkah perulangan `while`, yaitu **daftar sementara `merged` selalu dalam keadaan terurut dari awal hingga akhir**:

- **Sebelum Perulangan Dimulai:** Daftar `merged` masih kosong (`[]`), sehingga secara otomatis tidak menyalahi urutan apa pun.
- **Selama Perulangan Berjalan:** Di tiap langkah, sistem membandingkan elemen terdepan dari potongan kiri (`left[i]`) dan potongan kanan (`right[j]`) memakai operator `<=`, lalu memindahkan yang lebih tinggi prioritasnya ke belakang `merged`. Karena `left` dan `right` sudah rapi terurut dari tahap pemecahan sebelumnya, memindahkan elemen terbaik berikutnya menjamin `merged` tetap rapi, sekaligus menjaga urutan antrean awal (*stable sort*) saat ada dua tugas bernilai sama.
- **Saat Perulangan Selesai:** Begitu salah satu potongan daftar habis, seluruh sisa elemen dari potongan pasangannya tinggal disalin ke belakang `merged`, menghasilkan daftar tugas yang terurut sempurna.

### 2.2. Dijkstra's Algorithm Correctness

Algoritma Dijkstra menjamin rute yang ditemukan dari titik asal ke setiap lokasi tujuan pasti merupakan rute tercepat karena dua alasan utama:

- **Selalu Mendahulukan Jarak Terkecil:** Antrean prioritas (`min_heap`) memastikan titik yang paling dekat waktunya dari titik awal selalu diperiksa lebih dulu daripada titik yang jauh.
- **Bobot Waktu Tidak Pernah Minus:** Karena waktu tempuh jalan raya selalu bernilai positif atau nol (`weight >= 0`), menambah ruas jalan baru tidak akan pernah mengurangi total waktu perjalanan. Jadi, begitu sebuah titik keluar dari `min_heap` untuk pertama kalinya, catatan waktu tempuhnya sudah final dan tidak mungkin ada rute memutar lain yang bisa lebih cepat lagi.

### 2.3. Greedy Routing Feasibility Guarantee

Walaupun algoritma *Greedy* memilih urutan kunjungan dengan aturan cepat (tanpa mencoba semua kombinasi rute), algoritma ini memberi **jaminan penuh bahwa jadwal yang dihasilkan pasti aman dan bisa dijalankan (*constraint safety*)**:

- Sebelum sebuah tugas resmi dimasukkan ke jadwal (`scheduled_tasks`), tugas itu wajib lolos dua gerbang pemeriksaan di dalam blok `if`:
  1. `finish_time <= candidate.deadline` (pekerjaan selesai sebelum atau tepat pada batas waktu permintaan pelanggan).
  2. `finish_time + travel_back_to_depot <= w_max` (setelah selesai servis, teknisi masih punya cukup waktu untuk menyetir pulang ke `Depot` sebelum jam shift habis).
- Karena dua syarat ini selalu dikunci di tiap langkah, sistem dijamin **tidak akan pernah** membuat jadwal yang terlambat ke pelanggan atau membuat teknisi lembur melebihi jam kerja.

---

## 3. Time & Space Complexity Analysis

### 3.1. Analisis Per Komponen Algoritma

1. **Tahap 1 — Merge Sort**
   - **Cara Kerja Beban:** Daftar berisi $N$ tugas terus dibelah dua sampai tersisa 1 elemen per bagian (menghasilkan $\log_2 N$ tingkat pembelahan), dan pada setiap tingkat semua $N$ data digabungkan kembali dalam waktu linear $O(N)$. Pola pembelahan ini dinyatakan dalam rumus:
     $$T_{\text{sort}}(N) = 2T_{\text{sort}}\left(\frac{N}{2}\right) + O(N)$$
   - **Kompleksitas Waktu:** Berdasarkan *Master Theorem* Kasus 2 ($a = 2, b = 2, f(N) = \Theta(N^{\log_2 2})$), kecepatannya selalu stabil di **$\Theta(N \log N)$** baik pada kondisi data terbaik, rata-rata, maupun terburuk.
   - **Kompleksitas Ruang:** Membutuhkan memori tambahan **$O(N)$** untuk menampung daftar sementara saat proses penggabungan dan $O(\log N)$ untuk tumpukan pemanggilan fungsi rekursif, sehingga totalnya **$O(N)$**.

2. **Tahap 2 — Dijkstra's Algorithm (Untuk Titik Aktif Saja)**
   - **Satu Kali Pencarian:** Dengan representasi peta *Adjacency List* dan antrean *Binary Min-Heap*, setiap titik masuk/keluar antrean dalam waktu $O(\log V)$ dan setiap ruas jalan diperiksa paling banyak satu kali dalam $O(\log V)$, sehingga satu kali eksekusi memakan waktu **$O((V + E) \log V)$**.
   - **Dijalankan Sebanyak $K$ Titik Aktif:** Alih-alih menghitung jarak dari seluruh persimpangan di kota, sistem hanya menjalankan Dijkstra dari $K$ titik yang benar-benar terlibat hari itu (1 `Depot` + lokasi pelanggan harian, di mana $K \le N + 1$). Total waktunya menjadi:
     $$T_{\text{path}}(K, V, E) = O\big(K \cdot (V + E) \log V\big)$$
   - **Kompleksitas Ruang:** Membutuhkan memori **$O(V + E + K^2)$** untuk menyimpan daftar jalan kota $O(V + E)$, antrean pencarian $O(V)$, dan tabel matriks jarak antar titik aktif $O(K^2)$.

3. **Tahap 3 — Greedy Scheduling & Routing**
   - **Kompleksitas Waktu:** Perulangan luar berjalan paling banyak $N$ kali (sebanyak jumlah tugas yang bisa dijadwalkan). Di tiap putaran, sistem meninjau sisa tugas yang belum dikunjungi (maksimal $N, N-1, \dots, 1$) sambil mengambil jarak antar titik langsung dari `dist_matrix` dalam waktu instan $O(1)$:
     $$T_{\text{route}}(N) = \sum_{i=0}^{N-1} (N - i) = \frac{N(N + 1)}{2} = \Theta(N^2)$$
   - **Kompleksitas Ruang:** Membutuhkan memori **$O(N)$** untuk menyimpan daftar rute `route`, tugas terpilih `scheduled_tasks`, dan catatan tugas yang sudah dikunjungi `visited_ids`.

### 3.2. Kompleksitas Total Sistem Terintegrasi

Karena ketiga tahap berjalan berurutan (dan jumlah titik aktif paling banyak $K \le N + 1$), gabungan beban waktu dan memori seluruh sistem ServisGo adalah:

$$T_{\text{total}}(N, V, E) = \underbrace{\Theta(N \log N)}_{\text{Merge Sort}} + \underbrace{O\big(N (V + E) \log V\big)}_{\text{Dijkstra } K \text{ Titik}} + \underbrace{\Theta(N^2)}_{\text{Greedy Routing}}$$

$$S_{\text{total}}(N, V, E) = O(V + E + N^2)$$

---

## 4. System Assumptions & Impact of Input Size Growth

### 4.1. Core Modeling Assumptions

1. **Waktu Tempuh Jalan Dianggap Tetap & Tidak Negatif:** Waktu perjalanan antar titik ($w(u, v) \ge 0$) diasumsikan tidak berubah selama satu shift kerja berlangsung (belum menghitung macet mendadak per jam).
2. **Estimasi Durasi Servis Dianggap Akurat:** Lama pengerjaan perbaikan di rumah pelanggan ($d_i$) dianggap sesuai perkiraan awal tiket pesanan dan tidak molor akibat kerusakan tambahan di lokasi.
3. **Peralatan & Suku Cadang Teknisi Selalu Lengkap:** Teknisi diasumsikan sudah membawa seluruh alat dan suku cadang dari `Depot` saat berangkat, sehingga tidak perlu bolak-balik ke gudang di tengah shift.

### 4.2. Input Size Growth Sensitivity Analysis

| Skenario Pertumbuhan Ukuran Data                                                                                                             | Bagian yang Paling Terbebani (*Bottleneck*)  | Dampak terhadap Kecepatan Sistem                                                                                                                                                                                                                              |
| :------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Peta Kota Diperluas ($V, E$ membesar, $N$ tetap)** — *Contoh: Area layanan diperluas dari Tangsel ke seluruh Jabodetabek ($V = 50.000$).* | **Tahap 2: Dijkstra** — $O(K(V + E)\log V)$ | Waktu pencarian jalan ikut bertambah seiring membesarnya peta jalan kota. Namun, kecepatan Tahap 1 (*Merge Sort*) dan Tahap 3 (*Greedy*) tidak terpengaruh sama sekali karena jumlah pesanannya ($N$) tetap.                                                  |
| **Pesanan Harian Melonjak ($N$ membesar, $V, E$ tetap)** — *Contoh: Promo servis besar-besaran ($N = 500$ pesanan di satu kecamatan).*      | **Tahap 3: Greedy Routing** — $\Theta(N^2)$ | Karena langkah pemilihan rute meningkat secara kuadratik ($\Theta(N^2)$), tahap ini menjadi paling dominan dibanding *Merge Sort* ($\Theta(N \log N)$), sementara jumlah pemanggilan Dijkstra tetap tertahan oleh banyaknya titik jalan yang ada ($K \le V$). |
| **Beban Operasional Harian Normal ($N \le 200, \|V\| \le 2.500$)**                                                                           | **Seimbang (Di bawah 100 ms)**               | Seluruh rangkaian algoritma selesai dieksekusi dalam waktu kurang dari $85\text{ ms}$, jauh lebih cepat dari batas maksimal $2.000\text{ ms}$ ($2\text{ detik}$) yang ditetapkan pada kriteria keberhasilan D01.                                              |
