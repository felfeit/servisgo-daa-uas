# 09. Reproduction Guide (D09)

## Contents

- [09. Reproduction Guide (D09)](#09-reproduction-guide-d09)
  - [Contents](#contents)
  - [1. Prerequisites](#1-prerequisites)
  - [2. Project Structure](#2-project-structure)
  - [3. Running the Program and Tests](#3-running-the-program-and-tests)
  - [4. Configuration and Reference Output](#4-configuration-and-reference-output)

## 1. Prerequisites

- Python 3; dokumentasi ini diverifikasi dengan Python 3.14.5. Proyek tidak
  menetapkan versi minimum atau rentang dukungan resmi.
- Algoritma utama dan test memakai standard library. Generator gambar
  `scripts/generate_figures.py` memerlukan `matplotlib` dan `numpy`; pasang
  keduanya dari root repositori:

  ```bash
  python3 -m pip install -r requirements.txt
  ```
- Jalankan perintah dari root repositori agar import `src.*` berfungsi.

## 2. Project Structure

```text
data/       dataset graf jalan dan tugas
docs/       dokumentasi D01–D09
src/        model, pipeline optimizer, dan algoritma
tests/      unittest serta benchmark runner
images/     diagram yang dirujuk D03
```

## 3. Running the Program and Tests

Dari direktori root:

```bash
python3 -m src.optimizer
python3 -m tests.test_suite
python3 -m tests.benchmark_runner
python3 scripts/generate_figures.py
```

Perintah pertama menjalankan CLI pada file JSON di `data/`. Perintah kedua
menjalankan delapan test menggunakan `unittest`. Perintah ketiga menjalankan
perbandingan skala/baseline dan membuat graf sintetis deterministik. Perintah
keempat menghasilkan visualisasi dan snapshot benchmark; perintah ini
memerlukan dependensi yang tercantum di `requirements.txt`.

## 4. Configuration and Reference Output

- Depot dan batas shift dikonfigurasi pada `data/sample_tasks.json`, melalui
  `shift_config.depot` dan `shift_config.w_max`; nilai aktualnya `N01` dan
  480 menit.
- Graf dikonfigurasi pada `data/tangsel_road_graph.json`; bobot sisi dalam
  menit dan harus non-negatif.
- Benchmark memberi `seed=42` pada setiap graf sintetis; parameter ukuran
  adalah N/V = 50/500, 100/1000, dan 200/2500. Nilai hasil skala karena itu
  deterministik kecuali metrik waktu CPU.
- Acuan CLI: urutan sort
  `[T02,T03,T07,T04,T06,T11,T09,T10,T01,T05,T08,T12]`, 7 tugas dijadwalkan,
  rute `N01 -> N03 -> N07 -> N04 -> N09 -> N05 -> N10 -> N11 -> N01`,
  travel 141 menit, servis 335 menit, total 476/480 menit, SLA darurat 2/3.
- Acuan suite: `8/8` test lulus dan exit code 0 pada eksekusi yang
  didokumentasikan. Acuan angka lengkap ada di [D05](05_input_and_output.md),
  [D07](07_comparative_analysis.md), dan [D08](08_test_plan_and_evidence.md).

Nilai `elapsed_ms` dan waktu benchmark bergantung pada mesin serta kondisi
eksekusi sehingga jangan dipakai sebagai konstanta yang harus persis sama.
