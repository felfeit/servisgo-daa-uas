# 03. Architecture & Design Solutions (D03)

## Table of Contents

- [03. Architecture \& Design Solutions (D03)](#03-architecture--design-solutions-d03)
  - [Table of Contents](#table-of-contents)
  - [1. Data Flow Architecture (Pipeline)](#1-data-flow-architecture-pipeline)
  - [2. System Flowchart](#2-system-flowchart)
  - [3. Pseudocode for the Integrated Solution](#3-pseudocode-for-the-integrated-solution)
  - [4. Manual Input–Output Simulation with Small Dataset](#4-manual-inputoutput-simulation-with-small-dataset)
    - [4.1. Simulation Input Data Specifications](#41-simulation-input-data-specifications)
    - [4.2. Manual Solution Steps](#42-manual-solution-steps)
      - [Step 1: Sorting with Merge Sort](#step-1-sorting-with-merge-sort)
      - [Step 2: Dijkstra’s Shortest-Path Matrix](#step-2-dijkstras-shortest-path-matrix)
      - [Step 3: Greedy Selection Iteration](#step-3-greedy-selection-iteration)
    - [4.3. Simulation Results](#43-simulation-results)
  - [5. Evaluation and Testing Plan](#5-evaluation-and-testing-plan)

---

## 1. Data Flow Architecture (Pipeline)

Solusi optimasi dirancang sebagai rangkaian pemrosesan tiga tahap (*3-stage algorithmic pipeline*) di mana keluaran dari satu algoritma menjadi masukan terstruktur bagi algoritma berikutnya:

1. **Tahap 1: Pre-processing & Sorting (`Merge Sort`)**
   Menerima daftar mentah tiket pesanan $T$, lalu mengurutkannya secara stabil berdasarkan prioritas tertinggi (`priority` tertinggi) dan batas waktu paling mendesak (`deadline` terdekat).
2. **Tahap 2: Shortest Path Matrix (`Dijkstra's Algorithm`)**
   Mengekstrak himpunan simpul unik yang aktif (`Depot` + lokasi pelanggan), lalu menjalankan pencarian jalur terpendek pada graf jaringan jalan $G = (V, E)$ untuk membangun matriks waktu tempuh tercepat `DistanceMatrix`.
3. **Tahap 3: Greedy Selection & Routing (`Greedy Heuristic`):**
   Memilih kombinasi pesanan dan menyusun rute perjalanan langkah demi langkah dengan mengevaluasi skor urgensi-jarak serta memastikan kepatuhan terhadap *deadline* pelanggan dan batas jam kerja kembali ke `Depot` ($W_{\max}$).

---

## 2. System Flowchart

Diagram berikut memodelkan alur kendali (*control flow*) dan pengambilan keputusan di dalam mesin optimasi ServisGo:

![Flowchart Sistem Optimasi ServisGo](../images/system_flowchart_diagram.png)

*Gambar 2.1: Diagram alur terintegrasi dari tahap validasi input, pengurutan Merge Sort, pembentukan matriks jarak Dijkstra, hingga seleksi rute Greedy.*

---

## 3. Pseudocode for the Integrated Solution

```text
ALGORITHM OptimizeHomeServiceRouting(Tasks, Graph, Depot, W_max)
// Input:
//   Tasks : Array objek Task {id, node, service_name, duration, deadline, priority}
//   Graph : Adjacency List graf jalan raya berbobot non-negatif
//   Depot : Simpul titik keberangkatan dan kepulangan teknisi
//   W_max : Batas maksimal durasi kerja shift (dalam menit)
// Output:
//   Result: Objek berisi Rute R, Tugas Terjadwal S, Tugas Dialihkan U, dan Metrik Waktu

BEGIN
    // -----------------------------------------------------------------
    // VALIDASI AWAL & KASUS BATAS KOSONG
    // -----------------------------------------------------------------
    IF W_max <= 0 THEN
        RAISE ValueError("Kapasitas jam kerja harus lebih besar dari 0")
    END IF

    IF length(Tasks) == 0 THEN
        RETURN {route: [Depot], scheduled: [], unscheduled: [], travel: 0, total: 0}
    END IF

    // -----------------------------------------------------------------
    // TAHAP 1: MERGE SORT (Divide and Conquer) - O(N log N)
    // Mengurutkan berdasarkan (-priority ASC, deadline ASC) secara stabil
    // -----------------------------------------------------------------
    SortedTasks <- MergeSort(Tasks)

    // -----------------------------------------------------------------
    // TAHAP 2: DIJKSTRA'S ALGORITHM - O(K * (V + E) log V)
    // Membangun matriks waktu tempuh terpendek khusus untuk simpul aktif
    // -----------------------------------------------------------------
    ActiveNodes <- UniqueSet({Depot} UNION {t.node FOR EACH t IN SortedTasks})
    Initialize DistanceMatrix[ActiveNodes][ActiveNodes] with INFINITY

    FOR EACH source IN ActiveNodes DO
        ShortestPaths <- DijkstraWithMinHeap(Graph, source)
        FOR EACH target IN ActiveNodes DO
            DistanceMatrix[source][target] <- ShortestPaths[target]
        END FOR
    END FOR

    // -----------------------------------------------------------------
    // TAHAP 3: GREEDY SCHEDULING & ROUTING - O(N^2)
    // -----------------------------------------------------------------
    CurrentNode <- Depot
    CurrentTime <- 0
    TotalTravelTime <- 0
    TotalServiceTime <- 0
    Route <- [Depot]
    ScheduledTasks <- []
    Visited <- Empty Set

    WHILE length(Visited) < length(SortedTasks) DO
        BestTask <- NULL
        BestScore <- -1.0

        FOR EACH candidate IN SortedTasks DO
            IF candidate.id NOT IN Visited THEN
                TravelToTask <- DistanceMatrix[CurrentNode][candidate.node]
                TravelBackDepot <- DistanceMatrix[candidate.node][Depot]

                IF TravelToTask != INFINITY AND TravelBackDepot != INFINITY THEN
                    FinishTime <- CurrentTime + TravelToTask + candidate.duration
                    ReturnDepotTime <- FinishTime + TravelBackDepot

                    // Look-ahead feasibility check: Deadline pelanggan & Jam pulang Depot
                    IF FinishTime <= candidate.deadline AND ReturnDepotTime <= W_max THEN
                        Score <- (candidate.priority * 100.0) / (TravelToTask + 1.0)
                        IF Score > BestScore THEN
                            BestScore <- Score
                            BestTask <- candidate
                        END IF
                    END IF
                END IF
            END IF
        END FOR

        IF BestTask != NULL THEN
            StepTravel <- DistanceMatrix[CurrentNode][BestTask.node]
            CurrentTime <- CurrentTime + StepTravel + BestTask.duration
            TotalTravelTime <- TotalTravelTime + StepTravel
            TotalServiceTime <- TotalServiceTime + BestTask.duration
            CurrentNode <- BestTask.node

            Append CurrentNode to Route
            Append BestTask to ScheduledTasks
            Add BestTask.id to Visited
        ELSE
            BREAK
        END IF
    END WHILE

    // Kumpulkan tugas yang tidak muat dalam kapasitas shift
    UnscheduledTasks <- [t FOR EACH t IN SortedTasks IF t.id NOT IN Visited]

    // Tambahkan perjalanan kembali ke Depot jika teknisi sempat berpindah lokasi
    IF CurrentNode != Depot THEN
        TravelHome <- DistanceMatrix[CurrentNode][Depot]
        TotalTravelTime <- TotalTravelTime + TravelHome
        CurrentTime <- CurrentTime + TravelHome
        Append Depot to Route
    END IF

    RETURN {
        route: Route,
        scheduled: ScheduledTasks,
        unscheduled: UnscheduledTasks,
        total_travel_time: TotalTravelTime,
        total_service_time: TotalServiceTime,
        total_operational_time: CurrentTime
    }
END
```

---

## 4. Manual Input–Output Simulation with Small Dataset

Untuk memverifikasi logika desain sebelum implementasi kode, dilakukan penelusuran manual menggunakan dataset simulasi (`data/small_sample/`) dengan kapasitas shift pagi **$W_{\max} = 240\text{ menit}$** (08.00 – 12.00 WIB) dan titik awal **`Depot (A)`**.

### 4.1. Simulation Input Data Specifications

1. **Graf Jaringan Jalan ($|V| = 6$ simpul, termasuk 1 simpul transit `F`):**

   - `A` (Depot Bintaro) $\leftrightarrow$ `(B: 15), (C: 25), (F: 10)`
   - `B` (Pondok Aren) $\leftrightarrow$ `(A: 15), (C: 30), (D: 20), (E: 25)`
   - `C` (Ciputat) $\leftrightarrow$ `(A: 25), (B: 30), (D: 15), (F: 20)`
   - `D` (Pamulang) $\leftrightarrow$ `(B: 20), (C: 15), (E: 10)`
   - `E` (BSD City) $\leftrightarrow$ `(B: 25), (D: 10), (F: 25)`
   - `F` (Simpang Alam Sutera — *Transit Node*) $\leftrightarrow$ `(A: 10), (C: 20), (E: 25)`

2. **Daftar Pesanan Masuk ($N = 4$):**

   | ID Tugas | Lokasi | Jenis Layanan                   | Prioritas ($p_i$) | Durasi ($d_i$) | Deadline ($dl_i$) |
   | :------- | :----- | :------------------------------ | :---------------: | :------------: | :---------------: |
   | **T1**   | Node B | Cuci AC Split Reguler           |    1 (Reguler)    |    60 menit    |   Menit ke-240    |
   | **T2**   | Node C | Perbaikan Korsleting Listrik    |    3 (Darurat)    |    45 menit    |    Menit ke-90    |
   | **T3**   | Node D | Perbaikan Pipa Air Bocor        |    2 (Penting)    |    50 menit    |   Menit ke-180    |
   | **T4**   | Node E | Isi Freon & Pengecekan Modul AC |    1 (Reguler)    |    40 menit    |   Menit ke-200    |

### 4.2. Manual Solution Steps

#### Step 1: Sorting with Merge Sort

Mengurutkan berdasarkan `(-priority, deadline)`:
$$\text{Antrean Terurut} = [\mathbf{T2}\;(p=3, dl=90),\; \mathbf{T3}\;(p=2, dl=180),\; \mathbf{T4}\;(p=1, dl=200),\; \mathbf{T1}\;(p=1, dl=240)]$$

#### Step 2: Dijkstra’s Shortest-Path Matrix

Dijkstra menghitung jalur tercepat antar 5 simpul aktif (`A, B, C, D, E`). Perhatikan bahwa untuk rute `E` ke `A`, Dijkstra menemukan jalur pintas melalui simpul transit `F` (`E -> F -> A` = $25 + 10 = \mathbf{35\text{ menit}}$), lebih cepat dibanding jalur langsung `E -> B -> A` ($25 + 15 = 40\text{ menit}$):

| Dari \ Ke     | Depot (A) | Node B | Node C | Node D | Node E |
| :------------ | :-------: | :----: | :----: | :----: | :----: |
| **Depot (A)** |     0     |   15   |   25   |   35   |   35   |
| **Node B**    |    15     |   0    |   30   |   20   |   25   |
| **Node C**    |    25     |   30   |   0    |   15   |   35   |
| **Node D**    |    35     |   20   |   15   |   0    |   10   |
| **Node E**    |  **35**   |   25   |   35   |   10   |   0    |

#### Step 3: Greedy Selection Iteration

1. **Iterasi 1 (Posisi: `A`, Waktu: `0`):**
   - Kandidat `T2 (C)`: `finish = 0 + 25 + 45 = 70 <= 90` (*Deadline* aman), pulang ke `A` = `70 + 25 = 95 <= 240`. Skor = $300 / (25 + 1) = \mathbf{11,54}$ (Tertinggi).
   - **Keputusan:** Pilih **`T2`**. Posisi $\rightarrow$ `C`, Waktu $\rightarrow$ `70 menit`.
2. **Iterasi 2 (Posisi: `C`, Waktu: `70`):**
   - Kandidat `T3 (D)`: `finish = 70 + 15 + 50 = 135 <= 180`, pulang ke `A` = `135 + 35 = 170 <= 240`. Skor = $200 / (15 + 1) = \mathbf{12,50}$ (Tertinggi).
   - **Keputusan:** Pilih **`T3`**. Posisi $\rightarrow$ `D`, Waktu $\rightarrow$ `135 menit`.
3. **Iterasi 3 (Posisi: `D`, Waktu: `135`):**
   - Kandidat `T4 (E)`: `finish = 135 + 10 + 40 = 185 <= 200`, pulang ke `A` = `185 + 35 = 220 <= 240`. Skor = $100 / (10 + 1) = \mathbf{9,09}$.
   - Kandidat `T1 (B)`: `finish = 135 + 20 + 60 = 215 <= 240`, pulang ke `A` = `215 + 15 = 230 <= 240`. Skor = $100 / (20 + 1) = 4,76$.
   - **Keputusan:** Pilih **`T4`**. Posisi $\rightarrow$ `E`, Waktu $\rightarrow$ `185 menit`.
4. **Iterasi 4 (Posisi: `E`, Waktu: `185`):**
   - Sisa kandidat `T1 (B)`: `finish = 185 + 25 + 60 = 270 > 240` (Melanggar *deadline* dan $W_{\max}$).
   - **Terminasi Loop:** Tidak ada kandidat layak. Teknisi kembali dari `E` ke `A` melalui simpul transit `F` (`35 menit`).

### 4.3. Simulation Results

- **Rute Kunjungan Simpul Aktif:** `A -> C -> D -> E -> A` *(lintasan fisik penuh: `A -> C -> D -> E -> F -> A`)*
- **Tugas Terjadwal ($S$):** `['T2', 'T3', 'T4']` ($3$ pesanan selesai; $100\%$ pesanan darurat tertangani)
- **Tugas Dialihkan ($U$):** `['T1']`
- **Total Waktu Perjalanan:** $25 + 15 + 10 + 35 = \mathbf{85\text{ menit}}$
- **Total Waktu Servis:** $45 + 50 + 40 = \mathbf{135\text{ menit}}$
- **Total Waktu Operasional:** $85 + 135 = \mathbf{220\text{ menit}}$ (Sisa kapasitas: `20 menit` dari batas `240 menit`)

---

## 5. Evaluation and Testing Plan

Untuk mengukur kebenaran dan performa solusi secara objektif, pengujian dibagi menjadi tiga lapisan:

1. **Verifikasi Kebenaran Fungsional (*Unit & Edge Case Testing*):**
   - Menguji kesesuaian output program terhadap hasil simulasi manual (`TC-01`), kasus prioritas kembar (`TC-02`), batas kapasitas pas $W_{\max}$ (`TC-03`), antrean kosong $N=0$ (`TC-04`), lokasi pelanggan identik (`TC-05`), simpul terisolasi $\infty$ (`TC-06`), serta input bobot negatif (`TC-07`).
2. **Validasi Skala Operasional Nyata (*Full Operational Dataset*):**
   - Menjalankan sistem pada dataset wilayah Tangerang Selatan skala penuh (`15 simpul`, `12 pesanan`, $W_{\max} = 480\text{ menit}$) untuk memverifikasi kinerja pada graf multi-hop yang kompleks.
3. **Evaluasi Skalabilitas & Komparasi Baseline (*Benchmarking*):**
   - Membandingkan waktu eksekusi CPU (`ms`), penghematan total waktu perjalanan (`%`), dan tingkat pemenuhan SLA darurat (`%`) terhadap **Baseline FCFS** dan **Algoritma Eksak (Brute Force)** pada ukuran input $N \in \{10, 50, 100, 200\}$.
