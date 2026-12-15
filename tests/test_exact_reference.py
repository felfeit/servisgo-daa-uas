"""
Uji untuk Exact Reference Solver (tests/exact_reference.py).

Dijalankan terpisah dari tests/test_suite.py agar keluaran acuan D08 tidak berubah:
    python3 -m unittest tests.test_exact_reference -v

Yang divalidasi:
1. DP eksak identik dengan brute force repo pada skenario kecil dan instans acak.
2. Hasil Greedy tidak pernah lebih baik dari optimum eksak (sifat yang harus selalu
   berlaku; pelanggaran berarti solver eksak salah).
3. Nilai acuan dataset Tangsel: Greedy 2 darurat / 7 tugas / 141 menit tempuh,
   optimum eksak 2 darurat / 8 tugas / 110 menit tempuh.
"""

import random
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.algorithms.dijkstra import build_distance_matrix
from src.models import Task, load_graph_from_json, load_tasks_from_json
from src.optimizer import solve_servisgo_routing
from tests.benchmark_runner import (
    brute_force_schedule_and_route,
    generate_synthetic_scenario,
)
from tests.exact_reference import exact_schedule_and_route


def objective(res):
    """Tujuan leksikografis: (darurat, jumlah tugas, -waktu tempuh)."""
    return (
        sum(1 for t in res["scheduled"] if t.priority == 3),
        len(res["scheduled"]),
        -res["total_travel_time"],
    )


class TestExactReference(unittest.TestCase):
    def test_matches_brute_force_on_small_simulation(self) -> None:
        graph = {
            "A": [("B", 15), ("C", 25), ("F", 10)],
            "B": [("A", 15), ("C", 30), ("D", 20), ("E", 25)],
            "C": [("A", 25), ("B", 30), ("D", 15), ("F", 20)],
            "D": [("B", 20), ("C", 15), ("E", 10)],
            "E": [("B", 25), ("D", 10), ("F", 25)],
            "F": [("A", 10), ("C", 20), ("E", 25)],
        }
        tasks = [
            Task("T1", "B", "Cuci AC Split Reguler", 60, 240, 1),
            Task("T2", "C", "Perbaikan Korsleting Listrik", 45, 90, 3),
            Task("T3", "D", "Perbaikan Pipa Air Bocor", 50, 180, 2),
            Task("T4", "E", "Isi Freon & Pengecekan Modul AC", 40, 200, 1),
        ]
        dm = build_distance_matrix(graph, ["A"] + [t.node for t in tasks])
        bf = brute_force_schedule_and_route(tasks, dm, "A", 240, timeout_sec=30)
        ex = exact_schedule_and_route(tasks, dm, "A", 240)
        self.assertEqual(objective(ex), objective(bf))

    def test_matches_brute_force_and_dominates_greedy_on_random_instances(self) -> None:
        for seed in range(25):
            graph, depot, tasks = generate_synthetic_scenario(60, 7, 480, seed)
            rng = random.Random(seed)
            # Longgarkan deadline agar banyak tugas layak sehingga uji tidak trivial
            tasks = [
                Task(t.id, t.node, t.service_name, t.duration, rng.randint(120, 480), t.priority)
                for t in tasks
            ]
            dm = build_distance_matrix(graph, [depot] + [t.node for t in tasks])
            bf = brute_force_schedule_and_route(tasks, dm, depot, 480, timeout_sec=30)
            ex = exact_schedule_and_route(tasks, dm, depot, 480)
            greedy = solve_servisgo_routing(tasks, graph, depot, 480)
            with self.subTest(seed=seed):
                self.assertEqual(objective(ex), objective(bf))
                self.assertLessEqual(objective(greedy), objective(ex))

    def test_empty_and_infeasible_inputs(self) -> None:
        dm = {"A": {"A": 0, "B": 10}, "B": {"A": 10, "B": 0}}
        self.assertEqual(exact_schedule_and_route([], dm, "A", 480)["scheduled"], [])
        too_long = [Task("T1", "B", "x", 500, 900, 1)]
        self.assertEqual(exact_schedule_and_route(too_long, dm, "A", 480)["scheduled"], [])

    def test_rejects_large_instances(self) -> None:
        tasks = [Task(f"T{i}", "B", "x", 1, 480, 1) for i in range(16)]
        dm = {"A": {"A": 0, "B": 1}, "B": {"A": 1, "B": 0}}
        with self.assertRaises(ValueError):
            exact_schedule_and_route(tasks, dm, "A", 480)

    def test_tangsel_reference_values_and_greedy_gap(self) -> None:
        graph = load_graph_from_json(ROOT_DIR / "data" / "tangsel_road_graph.json")
        cfg, tasks = load_tasks_from_json(ROOT_DIR / "data" / "sample_tasks.json")
        dm = build_distance_matrix(graph.adjacency_list, [cfg.depot] + [t.node for t in tasks])
        ex = exact_schedule_and_route(tasks, dm, cfg.depot, cfg.w_max)
        greedy = solve_servisgo_routing(tasks, graph, cfg.depot, cfg.w_max)

        self.assertEqual(objective(greedy), (2, 7, -141))
        self.assertEqual(objective(ex), (2, 8, -110))
        # Komponen pertama tujuan adalah jumlah darurat maksimum yang dapat dicapai
        # jadwal apa pun: hanya 2 dari 3 tugas darurat yang mungkin terlayani.
        self.assertEqual(sum(1 for t in tasks if t.priority == 3), 3)


if __name__ == "__main__":
    unittest.main()
