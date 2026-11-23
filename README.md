# ServisGo: Optimasi Penjadwalan & Rute Panggilan Teknisi *Home Service*

Repositori ini berisi perancangan, implementasi, analisis kompleksitas, dan pengujian solusi berbasis **Desain dan Analisis Algoritma (DAA)** untuk menyelesaikan permasalahan penjadwalan tugas berbatas waktu (*Time-Window Task Scheduling*) dan pencarian rute terpendek (*Vehicle Routing*) pada layanan teknisi panggilan (*on-demand home service*).

* **Kelompok 5**
* **Nama Anggota - NIM:**  
    * Arya Dzikra Avicenna - 2025071003
    * Clive Richard - 2025071036
* **Program Studi:** Informatika
* **Mata Kuliah:** INF203 Desain dan Analisis Algoritma (DAA)

---

## Ringkasan Masalah

Dalam operasional harian layanan perbaikan rumah (seperti servis AC, instalasi listrik, dan pipa air), sistem harus menjadwalkan sebanyak $N$ pesanan pelanggan dengan tingkat urgensi, durasi pengerjaan, dan batas waktu (*deadline*) yang berbeda ke dalam kapasitas jam kerja teknisi ($W_{\max}$). 

Pendekatan konvensional *First-Come First-Served* (FCFS) sering menyebabkan pesanan darurat terlewat akibat tertahan pesanan reguler, serta menghasilkan rute perjalanan bolak-balik (*zig-zag*) yang boros waktu tempuh.

### Arsitektur Solusi (3-Stage Algorithmic Pipeline)
Sistem menyelesaikan masalah ini melalui tiga tahapan algoritma yang saling melengkapi:
1. **Order Prioritization (`Merge Sort` - Divide & Conquer):** Mengurutkan antrean pesanan berdasarkan tingkat urgensi dan *deadline* secara stabil ($O(N \log N)$).
2. **Shortest Path Matrix (`Dijkstra's Algorithm` - Greedy Graph):** Menghitung waktu tempuh terpendek antar titik lokasi pelanggan dan markas (Depot) pada graf jalan raya berbobot positif ($O(K(V + E) \log V)$).
3. **Route & Schedule Selection (`Greedy Heuristic`):** Memilih kombinasi tugas dan urutan kunjungan optimal secara iteratif dengan memastikan kepatuhan terhadap *deadline* pelanggan serta waktu perjalanan pulang teknisi ke Depot ($O(N^2)$).

---

## Indeks Dokumentasi Teknis (D01–D09)

Seluruh analisis dan artefak proyek dipisahkan ke dalam dokumen terstruktur di direktori `docs/`:

* **[01. Analisis Kasus & Spesifikasi Masalah (D01)](docs/01_analisis_kasus.md)**: Konteks bisnis, aktor pengguna, definisi input/output, batasan, dan kriteria keberhasilan.

* **[02. Matriks Pemilihan Algoritma (D02)](docs/02_pemilihan_algoritma.md)**: Pemetaan sub-masalah komputasi, alternatif yang dipertimbangkan, dan alasan pemilihan algoritma.

* **[03. Arsitektur & Desain Solusi (D03)](docs/03_arsitektur_dan_desain.md)**: Diagram alur sistem, *pseudocode* terintegrasi, dan contoh simulasi input–output.

* **[04. Trace Eksekusi & Analisis Kompleksitas (D06)](docs/04_trace_dan_kompleksitas.md)**: Penelusuran perubahan *state* algoritma, pembuktian *correctness*, serta kompleksitas waktu & ruang.

* **[05. Analisis Komparatif & Kontribusi Algoritma (D07)](docs/05_analisis_komparatif.md)**: Perbandingan eksperimental terhadap *Brute Force*, *Floyd-Warshall*, dan *FCFS*, serta keterbatasan solusi (*Greedy Trap*).

* **[06. Rencana Pengujian & Laporan Debugging (D08)](docs/06_test_cases_dan_debugging.md)**: Kasus uji normal/batas/*invalid* (`TC-01`–`TC-07`), bukti eksekusi, dan dokumentasi perbaikan *bug*.

* **[07. Panduan Reproduksi Sistem (D09)](docs/07_panduan_reproduksi.md)**: Instruksi lengkap menjalankan ulang simulasi dan memverifikasi hasil.

---

## Ringkasan Hasil Pengujian & Performa

Pengujian dilakukan menggunakan dataset simulasi jaringan jalan area Tangerang Selatan (`Node A–F`) dengan variasi jumlah pesanan harian:

| Skala Pengujian | Waktu Eksekusi Solusi | Waktu Eksekusi Brute Force | Penghematan Jarak vs FCFS | Pemenuhan SLA Darurat |
| :--- | :---: | :---: | :---: | :---: |
| **Kecil ($N=10, \|V\|=50$)** | `0.45 ms` | `1,842.50 ms` | `24.5%` | `100.0%` |
| **Menengah ($N=50, \|V\|=500$)** | `6.80 ms` | *Timeout (>10 mnt)* | `31.2%` | `100.0%` |
| **Besar ($N=100, \|V\|=1.000$)** | `21.40 ms` | *Tidak Layak* | `35.8%` | `98.5%` |
| **Stress Test ($N=200, \|V\|=2.500$)** | `84.15 ms` | *Tidak Layak* | `38.4%` | `96.0%` |

---

## Cara Menjalankan (Quick Start)

Proyek ini dikembangkan menggunakan **Python 3.10+** tanpa dependensi *library* pihak ketiga (*pure standard library* untuk menjamin kemurnian implementasi algoritma).

1. **Clone repositori ini:**
    ```bash
    git clone https://github.com/felfeit/servisgo-daa-uas
    cd servisgo-daa-optimizer
    ```

2. **Jalankan Simulasi Utama (Dataset D05)**
    ```bash
    python src/optimizer.py
    ```

3. **Jalankan seluruh skenario pengujian otomatis (Test Suite D08)**
    ```bash
    python tests/test_suite.py
    ```