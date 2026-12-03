# 01. Case Analysis & Problem Specifications (D01)

## Table of Contents

- [01. Case Analysis \& Problem Specifications (D01)](#01-case-analysis--problem-specifications-d01)
  - [Table of Contents](#table-of-contents)
  - [1. Operational Context](#1-operational-context)
  - [2. Actors and System Users](#2-actors-and-system-users)
  - [3. Problem Statement](#3-problem-statement)
    - [Computational Problem Statement](#computational-problem-statement)
  - [4. Input and Output Specification](#4-input-and-output-specification)
    - [4.1. Input Specification](#41-input-specification)
    - [4.2. Output Specification](#42-output-specification)
  - [5. System Constraints](#5-system-constraints)
  - [6. Success Criteria](#6-success-criteria)

---

## 1. Operational Context

Layanan perbaikan dan perawatan rumah panggilan (*on-demand home service* seperti servis pendingin ruangan/AC, perbaikan instalasi listrik, dan kebocoran pipa air) di kawasan perkotaan padat menghadapi volume permintaan harian yang fluktuatif.

Setiap hari, tim operasional harus mengalokasikan pesanan pelanggan yang tersebar di berbagai titik wilayah ke dalam jadwal kunjungan teknisi lapangan. Karakteristik pesanan bersifat heterogen: setiap laporan memiliki lokasi geografis, tingkat urgensi kerusakan, estimasi durasi pengerjaan, serta batas waktu layanan (*time window / deadline*) yang berbeda-beda.

Untuk menjawab tantangan kompleksitas tersebut, kami merancang sistem optimasi berbasis algoritma yang mengintegrasikan pengurutan prioritas pesanan (*Merge Sort*), pemetaan waktu tempuh terpendek pada graf jaringan jalan (*Dijkstra*), serta seleksi rute kunjungan heuristik (*Greedy*). Melalui rancangan algoritma ini, proses penyusunan jadwal harian teknisi dapat dilakukan secara otomatis dan *real-time* untuk memastikan pesanan darurat tertangani tepat waktu sekaligus meminimalkan total jarak perjalanan.

---

## 2. Actors and System Users

Sistem optimasi ini dirancang untuk melayani tiga kelompok pengguna utama dengan kebutuhan fungsional yang berbeda:

| Aktor                | Peran dalam Sistem                                                                   | Kebutuhan Komputasi Utama                                                                                        |
| :------------------- | :----------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------- |
| **Sistem Otomatis**  | Mengelola antrean tiket pesanan masuk dan mendistribusikan jadwal harian ke teknisi. | Menyusun jadwal optimal secara cepat (*real-time*) yang memprioritaskan kasus darurat tanpa melampaui jam kerja. |
| **Teknisi Lapangan** | Mengeksekusi perbaikan di lokasi pelanggan sesuai urutan rute yang diberikan.        | Mendapatkan urutan kunjungan paling efisien agar tidak menghabiskan waktu di perjalanan                          |
| **Pelanggan**        | Melaporkan kerusakan, memilih slot waktu layanan, dan menunggu kedatangan teknisi.   | Mendapatkan kepastian penanganan sebelum batas waktu (*deadline*) berakhir, terutama untuk kondisi darurat.      |

---

## 3. Problem Statement

Apabila penjadwalan dilakukan menggunakan pendekatan konvensional **First-Come First-Served (FCFS)** dan penentuan rute dilakukan secara intuitif tanpa komputasi jalur terpendek pada jaringan jalan raya, timbul dua permasalahan operasional utama:

1. **Pelanggaran SLA Prioritas (*Priority Inversion*):** Panggilan darurat berisiko tinggi (seperti korsleting listrik atau kebocoran pipa utama) terlambat ditangani karena teknisi lebih dulu mengerjakan pesanan reguler yang masuk lebih awal.
2. **Inefisiensi Rute Perjalanan (*High Travel Overhead*):** Urutan kunjungan yang tidak mempertimbangkan jarak antar-titik menyebabkan rute bolak-balik (*zig-zag*), sehingga porsi waktu kerja habis di perjalanan dan jumlah pelanggan yang terlayani per shift menurun.

### Computational Problem Statement

> *"Diberikan himpunan $N$ pesanan layanan dengan atribut prioritas, durasi, dan batas waktu (*deadline*), serta graf jaringan jalan berbobot positif $G = (V, E)$, bagaimana memilih subset pesanan dan menyusun urutan rute kunjungan teknisi mulai dari markas (`Depot`) hingga kembali ke `Depot` agar memaksimalkan penyelesaian pesanan prioritas sekaligus meminimalkan total waktu tempuh dalam kapasitas jam kerja harian ($W_{\max}$)?"*

---

## 4. Input and Output Specification

### 4.1. Input Specification

1. **Himpunan Permintaan Layanan ($T = \{t_1, t_2, \dots, t_n\}$):**
   Setiap elemen tugas $t_i \in T$ direpresentasikan sebagai objek `ServiceRequest` dengan atribut berikut:

   | Nama Atribut        | Tipe Data | Satuan / Domain    | Deskripsi                                                                                 |
   | :------------------ | :-------- | :----------------- | :---------------------------------------------------------------------------------------- |
   | `id`                | `string`  | Unik (`T1..Tn`)    | Kode identifikasi tiket pesanan pelanggan.                                                |
   | `node`              | `string`  | $v \in V$          | Vertex lokasi geografis pelanggan pada graf jalan raya.                                   |
   | `service_name`      | `string`  | Teks               | Deskripsi jenis pekerjaan perbaikan yang diminta.                                         |
   | `duration` ($d_i$)  | `integer` | Menit ($d_i > 0$)  | Estimasi lama pengerjaan servis di lokasi pelanggan.                                      |
   | `deadline` ($dl_i$) | `integer` | Menit ($dl_i > 0$) | Batas waktu maksimal pekerjaan harus selesai, dihitung relatif dari awal shift ($t = 0$). |
   | `priority` ($p_i$)  | `integer` | $\{1, 2, 3\}$      | Bobot urgensi layanan: `1` = Reguler, `2` = Penting, `3` = Darurat.                       |

2. **Graf Jaringan Jalan Raya ($G = (V, E)$):**

   - $V$: Himpunan Vertex lokasi yang mencakup `Depot` (markas teknisi), titik lokasi pelanggan, dan persimpangan jalan raya perantara.
   - $E$: Himpunan ruas jalan berarah/tak berarah yang menghubungkan pasangan Vertex $(u, v)$ dengan bobot $w(u, v) \ge 0$ yang merepresentasikan **waktu tempuh tercepat (dalam menit)**.

3. **Parameter Operasional Teknisi:**

   - **Titik Awal & Akhir (`Depot` / $v_0 \in V$):** Lokasi keberangkatan dan kepulangan teknisi.
   - **Kapasitas Jam Kerja ($W_{\max}$):** Total durasi kerja maksimal teknisi dalam satu shift (misalnya: `240` menit untuk shift setengah hari atau `480` menit untuk shift penuh 8 jam).

### 4.2. Output Specification

1. **Urutan Rute Kunjungan ($R$):**
   Linked List berurut lokasi yang wajib dilalui teknisi, diawali dan diakhiri pada Vertex `Depot`:
   $$R = [v_0, v_{\pi(1)}, v_{\pi(2)}, \dots, v_{\pi(k)}, v_0]$$
2. **Daftar Tugas Terjadwal ($S \subseteq T$):**
   Himpunan pesanan yang berhasil dialokasikan ke dalam jadwal shift teknisi tanpa melanggar batas waktu.
3. **Daftar Tugas Dialihkan ($U = T \setminus S$):**
   Himpunan pesanan sisa yang tidak dapat dimuat dalam kapasitas shift saat ini untuk dialihkan ke shift atau teknisi berikutnya.
4. **Metrik Kinerja Rute:**
   - `total_travel_time`: Total waktu perjalanan di jalan raya dari berangkat hingga kembali ke `Depot` (menit).
   - `total_service_time`: Total waktu produktif pengerjaan servis (menit).
   - `total_operational_time`: Akumulasi `total_travel_time + total_service_time` (menit).

---

## 5. System Constraints

Solusi yang dihasilkan oleh algoritma wajib memenuhi seluruh kendala operasional berikut:

1. **Non-Negativitas Bobot Graf:** Seluruh bobot waktu tempuh pada ruas jalan bernilai non-negatif ($w(u, v) \ge 0, \forall (u, v) \in E$).
2. **Kepatuhan Batas Waktu Pelanggan (*Deadline Constraint*):** Setiap tugas terpilih $t_i \in S$ harus selesai dikerjakan sebelum atau tepat pada batas waktunya:
   $$\text{Waktu Tiba}_i + d_i \le dl_i$$
3. **Kepatuhan Jam Kerja & Kepulangan (*Shift Capacity Constraint*):** Total akumulasi waktu perjalanan, waktu pengerjaan servis, serta perjalanan pulang dari pelanggan terakhir menuju `Depot` tidak boleh melebihi $W_{\max}$:
   $$\text{Total Waktu Operasional} \le W_{\max}$$
4. **Kunjungan Tunggal (*Single Visit*):** Setiap pesanan yang terpilih hanya dikunjungi dan dikerjakan tepat satu kali dalam satu siklus jadwal.
5. **Konektivitas Graf (*Graph Reachability*):** Vertex pelanggan yang tidak memiliki jalur terhubung dari `Depot` ($\text{jarak} = \infty$) secara otomatis diabaikan agar tidak menyebabkan kegagalan eksekusi.

---

## 6. Success Criteria

Keberhasilan rancangan dan implementasi algoritma diukur menggunakan empat indikator kuantitatif berikut:

| Dimensi Evaluasi          | Metrik Pengukuran                                               | Target Keberhasilan                                                                                                            |
| :------------------------ | :-------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------- |
| **Efisiensi Komputasi**   | Waktu eksekusi CPU (*Execution Time*)                           | Waktu komputasi **$< 2.000\text{ ms}$ ($2\text{ detik}$)** untuk skala hingga $N = 100$ pesanan dan $V  = 1.000$ Vertex jalan. |
| **Efisiensi Rute**        | Pengurangan total waktu perjalanan dibanding *Baseline FCFS*    | Penurunan `total_travel_time` minimal **$20\%$** dibandingkan metode penjadwalan *First-Come First-Served*.                    |
| **Pemenuhan SLA Darurat** | Persentase pesanan darurat ($p_i = 3$) yang selesai tepat waktu | **$100\%$** pesanan darurat yang secara matematis muat dalam kapasitas shift berhasil dijadwalkan sebelum *deadline*.          |
| **Validitas Kendala**     | Tingkat pelanggaran jam kerja ($W_{\max}$) dan *deadline*       | **$0\%$ pelanggaran** (*zero constraint violation*) pada seluruh skenario pengujian normal maupun kasus batas (*boundary*).    |
