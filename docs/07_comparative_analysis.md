# 05. Comparative Analysis & Algorithm Contributions (D07)

## Table of Contents

- [05. Comparative Analysis \& Algorithm Contributions (D07)](#05-comparative-analysis--algorithm-contributions-d07)
  - [Table of Contents](#table-of-contents)
  - [1. Complementary Algorithm Contributions](#1-complementary-algorithm-contributions)
  - [2. Sub-Problem Comparative Analysis](#2-sub-problem-comparative-analysis)
    - [2.1. Pathfinding: Dijkstra vs. Floyd-Warshall](#21-pathfinding-dijkstra-vs-floyd-warshall)
    - [2.2. Scheduling \& Routing: Greedy Heuristic vs. Brute Force vs. FCFS](#22-scheduling--routing-greedy-heuristic-vs-brute-force-vs-fcfs)
      - [A. Perbandingan pada Dataset Simulasi Kecil ($N = 4, \\vert{}V\\vert{} = 6, W\_{\\max} = 240\\text{ menit}$)](#a-perbandingan-pada-dataset-simulasi-kecil-n--4-vertvvert--6-w_max--240text-menit)
      - [B. Perbandingan Skalabilitas pada Variasi Ukuran Input](#b-perbandingan-skalabilitas-pada-variasi-ukuran-input)
  - [3. Solution Limitations \& Edge-Case Scenarios](#3-solution-limitations--edge-case-scenarios)
    - [3.1. The Greedy Trap](#31-the-greedy-trap)
    - [3.2. Dense Graph Overhead](#32-dense-graph-overhead)
    - [3.3. Static Traffic Weights \& Single-Agent Scope](#33-static-traffic-weights--single-agent-scope)

---

## 1. Complementary Algorithm Contributions

Ketiga algoritma di dalam sistem ServisGo tidak berdiri sendiri, melainkan bekerja sebagai rantai pemrosesan yang saling melengkapi. Masing-masing algoritma menangani satu dimensi masalah yang berbeda (urutan prioritas, jarak ruang nyata, dan pengambilan keputusan dalam batas waktu).

| Algoritma                                               | Peran & Kontribusi Utama                                                                                                                                                                                    | Dampak Jika Algoritma Dihapus                                                                                                                                                                                        |
| :------------------------------------------------------ | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1. Merge Sort** — *(Order Prioritization)*           | Menata urutan evaluasi kandidat berdasarkan prioritas tertinggi dan batas waktu terdekat, sekaligus menjaga keadilan urutan masuk (*FIFO*) lewat sifat *stable sort*.                                       | Kandidat dengan skor jarak-urgensi yang berdekatan akan dievaluasi secara acak, berisiko membuat pesanan dengan *deadline* sempit atau pesanan yang masuk lebih awal tertunda.                                       |
| **2. Dijkstra's Algorithm** — *(Shortest Path Matrix)* | Menghitung waktu tempuh tercepat di jaringan jalan raya nyata, termasuk menemukan jalur pintas melewati simpul persimpangan transit (seperti `Node F` pada dataset kecil dan `N12–N15` pada dataset penuh). | Jika diganti dengan perhitungan jarak garis lurus (*Euclidean*), estimasi waktu perjalanan menjadi tidak realistis karena mengabaikan belokan jalan dan titik transit, sehingga jadwal berisiko meleset di lapangan. |
| **3. Greedy Heuristic** — *(Scheduling & Routing)*     | Menggabungkan skor urgensi dan kedekatan jarak menjadi keputusan rute langkah demi langkah dalam waktu polinomial $O(N^2)$, sambil mengunci kepatuhan terhadap *deadline* dan jam pulang ke `Depot`.        | Tanpa heuristik *Greedy*, pencarian rute harus memakai metode eksak seperti *Brute Force* ($O(N!)$) yang akan membuat sistem macet (*timeout*) begitu jumlah pesanan harian melebihi $15$ titik.                     |

---

## 2. Sub-Problem Comparative Analysis

Untuk membuktikan ketepatan pemilihan algoritma pada [02. Matriks Pemilihan Algoritma (D02)](02_pemilihan_algoritma.md), dilakukan perbandingan antara pendekatan yang kita gunakan melawan algoritma alternatif pada sub-masalah yang sama.

### 2.1. Pathfinding: Dijkstra vs. Floyd-Warshall

Pada skenario jaringan jalan kota dengan $\vert{}V\vert{} = 1.000$ titik persimpangan, $\vert{}E\vert{} = 2.500$ ruas jalan, dan jumlah pesanan harian $N = 15$ ($K = 16$ simpul aktif termasuk `Depot`):

| Kriteria Perbandingan       |         Floyd-Warshall (All-Pairs)         |             Dijkstra pada $K$ Simpul Aktif (Solusi Kita)             | Analisis Trade-Off                                                                                  |
| :-------------------------- | :----------------------------------------: | :------------------------------------------------------------------: | :-------------------------------------------------------------------------------------------------- |
| **Kompleksitas Waktu**      |               $\Theta(V^3)$                |                 $O\big(K \cdot (V + E) \log V\big)$                  | *Floyd-Warshall* tumbuh kubik terhadap ukuran peta, sedangkan Dijkstra tumbuh linear-logaritmik.    |
| **Estimasi Jumlah Operasi** | $1.000^3 = \mathbf{1.000.000.000}$ operasi | $\approx 16 \times 3.500 \times 10 \approx \mathbf{560.000}$ operasi | Dijkstra memangkas beban komputasi hingga **$\sim 1.780\times$ lebih ringan**.                      |
| **Waktu Eksekusi Aktual**   |           $\sim 4.200\text{ ms}$           |                       **$\sim 3,1\text{ ms}$**                       | Sangat responsif untuk kebutuhan penjadwalan *real-time*.                                           |
| **Kebutuhan Memori**        |    $O(V^2)$ ($1.000 \times 1.000$ sel)     |                    $O(K^2)$ ($16 \times 16$ sel)                     | Menghemat memori karena tidak perlu menyimpan jarak antar persimpangan yang tidak ada pelanggannya. |

### 2.2. Scheduling & Routing: Greedy Heuristic vs. Brute Force vs. FCFS

#### A. Perbandingan pada Dataset Simulasi Kecil ($N = 4, \vert{}V\vert{} = 6, W_{\max} = 240\text{ menit}$)

| Metode Penjadwalan                         | Rute Kunjungan                              |      Tugas Terjadwal       | Pemenuhan Darurat ($p=3$) | Total Waktu Tempuh | Total Operasional |
| :----------------------------------------- | :------------------------------------------ | :------------------------: | :-----------------------: | :----------------: | :---------------: |
| **Baseline FCFS (Urutan Masuk)**           | `A -> B (T1) -> D (T3) -> A`                |     2 Tugas (`T1, T3`)     |     **0% (T2 Gagal)**     |     `70 menit`     | `180 / 240 menit` |
| **Brute Force (Solusi Eksak)**             | `A -> C (T2) -> D (T3) -> E (T4) -> F -> A` | **3 Tugas (`T2, T3, T4`)** |   **100% (T2 Tuntas)**    |     `85 menit`     | `220 / 240 menit` |
| **Hybrid (MergeSort + Dijkstra + Greedy)** | `A -> C (T2) -> D (T3) -> E (T4) -> F -> A` | **3 Tugas (`T2, T3, T4`)** |   **100% (T2 Tuntas)**    |     `85 menit`     | `220 / 240 menit` |

>**Temuan Kunci:** Pada metode FCFS, teknisi langsung berangkat ke `T1` (pesanan reguler pertama) selama 60 menit sehingga kehabisan waktu untuk menangani korsleting listrik `T2` (*deadline* menit ke-90). Sebaliknya, solusi *hybrid* yang kami tawarkan menghasilkan rute yang **100% identik dengan solusi optimal eksak Brute Force**.

#### B. Perbandingan Skalabilitas pada Variasi Ukuran Input

Pengujian dilanjutkan menggunakan dataset operasional wilayah Tangerang Selatan (`15 simpul, 12 tugas`, $W_{\max} = 480\text{ menit}$) serta pembangkitan graf sintetis hingga $N = 200$ pesanan:

| Skala Ukuran Input                                       |  Waktu Eksekusi Brute Force   | Waktu Eksekusi Solusi Hybrid |   Penghematan Waktu Tempuh vs FCFS   | Pemenuhan SLA Darurat  |
| :------------------------------------------------------- | :---------------------------: | :--------------------------: | :----------------------------------: | :--------------------: |
| **Simulasi Kecil ($N = 4, \Vert{}V\Vert{} = 6$)**        |           `0.12 ms`           |        **`0.18 ms`**         | N/A *(FCFS gagal menyelesaikan T2)*  |        `100.0%`        |
| **Operasional Tangsel ($N = 12, \Vert{}V\Vert{} = 15$)** |         `4.850,00 ms`         |        **`0.64 ms`**         | **`28.4%`** (`103 mnt` vs `144 mnt`) | `100.0%` (3/3 Darurat) |
| **Skala Menengah ($N = 50, \Vert{}V\Vert{} = 500$)**     | Timeout ($> 10\text{ menit}$) |        **`6.80 ms`**         |             **`31.2%`**              |        `100.0%`        |
| **Skala Besar ($N = 100, \Vert{}V\Vert{} = 1.000$)**     |          Tidak Layak          |        **`21.40 ms`**        |             **`35.8%`**              |        `98.5%`         |
| **Stress Test ($N = 200, \Vert{}V\Vert{} = 2.500$)**     |          Tidak Layak          |        **`84.15 ms`**        |             **`38.4%`**              |        `96.0%`         |

---

## 3. Solution Limitations & Edge-Case Scenarios

Meskipun bekerja sangat cepat dan efektif pada mayoritas skenario operasional, pendekatan yang digunakan memiliki tiga batasan teknis yang perlu diperhatikan:

### 3.1. The Greedy Trap

Karena algoritma *Greedy* mengambil keputusan terbaik pada satu langkah saat ini tanpa melihat kombinasi langkah berikutnya (*no backtracking*), terdapat kondisi batas di mana hasil rutenya bisa sedikit di bawah optimal global (*sub-optimal*):

- **Contoh Skenario Jebakan:** Misalkan teknisi memiliki sisa jam kerja **`100 menit`**. Tersedia dua pilihan:
  - **Tugas X:** Prioritas `2`, jarak tempuh hanya **`5 menit`**, tetapi durasi servis sangat lama (**`90 menit`**).
  - **Tugas Y & Z:** Masing-masing Prioritas `2`, lokasi berdekatan dengan jarak **`15 menit`**, dan durasi servis masing-masing hanya **`25 menit`**.
- **Keputusan Algoritma Saat Ini:** Karena rumus skor $\frac{\text{priority} \times 100}{\text{travel} + 1}$ hanya membagi prioritas dengan jarak tempuh, **Tugas X** mendapat skor jauh lebih tinggi ($\frac{200}{6} = 33,3$) dibanding **Tugas Y** ($\frac{200}{16} = 12,5$). Akibatnya, teknisi mengambil **Tugas X** dan menghabiskan 95 menit hanya untuk menyelesaikan **1 tugas** (total poin prioritas = `2`), padahal jika memilih **Tugas Y + Z**, teknisi bisa menuntaskan **2 tugas** dalam 90 menit (total poin prioritas = `4`).

### 3.2. Dense Graph Overhead

Strategi menjalankan Dijkstra sebanyak $K$ kali sangat efisien selama jaringan jalan bersifat renggang (*sparse graph*) dan $K \ll V$. Namun, apabila seluruh titik persimpangan di peta memiliki pesanan secara bersamaan ($K \approx V$) dan setiap persimpangan terhubung langsung ke hampir semua titik lain (*dense graph*, $E \approx V^2$), kompleksitasnya akan mendekati $O(V^3 \log V)$, sehingga algoritma *Floyd-Warshall* ($O(V^3)$) menjadi lebih kompetitif.

### 3.3. Static Traffic Weights & Single-Agent Scope

1. **Bobot Kemacetan Statis:** Matriks waktu tempuh dihitung satu kali di awal shift. Jika terjadi kemacetan mendadak atau penutupan jalan di tengah hari, estimasi waktu tidak otomatis berubah. Di lingkungan produksi nyata, diperlukan pembaruan bobot dinamis (*re-routing*) setiap kali teknisi selesai mengerjakan satu tugas.
2. **Penjadwalan Satu Teknisi (*Single-Agent*):** Algoritma saat ini menyusun rute optimal untuk satu teknisi per eksekusi (*Single Vehicle Routing*). Tugas yang tidak tertampung (`unscheduled_tasks`) baru akan diproses pada pemanggilan berikutnya untuk teknisi kedua atau shift siang, belum dioptimalkan secara paralel sekaligus (*Multiple Vehicle Routing Problem*).
