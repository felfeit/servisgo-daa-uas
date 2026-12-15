# ServisGo: Technician Scheduling and Routing

Proyek tugas Desain dan Analisis Algoritma ini menyusun jadwal satu teknisi
home-service menggunakan tiga komponen: Merge Sort untuk mengurutkan tugas,
Dijkstra untuk menghitung waktu tempuh jalan, dan heuristik Greedy untuk memilih
tugas yang layak. Implementasi memakai Python standard library.

## Dataset and Reference Results

Dataset pada [data/](data/) berisi graf Tangerang Selatan dengan 15 simpul dan
12 tugas. Kapasitas shift pada `sample_tasks.json` adalah `W_max = 480` menit.
Pada eksekusi acuan `python3 -m src.optimizer`, sistem menjadwalkan 7 dari 12
tugas, memenuhi 2 dari 3 tugas darurat, menempuh 141 menit, dan menggunakan
476 menit termasuk perjalanan pulang. Rute:

`N01 -> N03 -> N07 -> N04 -> N09 -> N05 -> N10 -> N11 -> N01`

Waktu CPU pada terminal berubah antar-eksekusi; angka dan keluaran runner
lengkap dicatat di [D05](docs/05_input_and_output.md) dan
[D08](docs/08_test_plan_and_evidence.md).

## Run

```bash
python3 -m src.optimizer
python3 -m tests.test_suite
python3 -m tests.benchmark_runner
```

Inti program (`src/` dan `tests/`) hanya memakai Python standard library.
Pembuat grafik makalah `scripts/generate_figures.py` memerlukan `matplotlib`
dan `numpy` (lihat [requirements.txt](requirements.txt)):

```bash
pip install -r requirements.txt
python3 scripts/generate_figures.py   # dijalankan dari root repositori
```

Lihat [D09](docs/09_reproduction_guide.md) untuk langkah reproduksi dan keluaran
acuan.

## Documentation D01–D09

1. [D01 — Analisis kasus](docs/01_case_analysis.md)
2. [D02 — Pemilihan algoritma](docs/02_algorithm_selection.md)
3. [D03 — Arsitektur dan desain](docs/03_architecture_and_design.md)
4. [D04 — Implementasi kode sumber](docs/04_source_code.md)
5. [D05 — Input dan output](docs/05_input_and_output.md)
6. [D06 — Trace dan kompleksitas](docs/06_trace_and_complexity_analysis.md)
7. [D07 — Analisis komparatif](docs/07_comparative_analysis.md)
8. [D08 — Rencana uji dan bukti](docs/08_test_plan_and_evidence.md)
9. [D09 — Panduan reproduksi](docs/09_reproduction_guide.md)
