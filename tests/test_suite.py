"""
Automated Unit & Edge-Case Test Suite for ServisGo Routing & Scheduling Optimizer (D08).

Memvalidasi seluruh skenario pengujian yang didokumentasikan pada
docs/06_test_cases_dan_debugging.md:
- TC-01: Dataset simulasi kecil (6 simpul A-F, 4 tugas, W_max = 240)
- TC-02: Dataset operasional penuh Tangsel (15 simpul N01-N15, 12 tugas, W_max = 480)
- TC-03: Kestabilan pengurutan Merge Sort pada prioritas & deadline identik
- TC-04: Batas kapasitas pas (Exact W_max hit 240/240 menit)
- TC-05: Antrean pesanan kosong (N = 0)
- TC-06: Dua tugas di lokasi yang sama (Co-located tasks, travel = 0 menit)
- TC-07: Simpul pelanggan terisolasi (Disconnected node, distance = INF)
- TC-08: Penolakan input tidak valid (bobot sisi negatif & W_max <= 0)
"""

import sys
import time
import unittest
from pathlib import Path

# Pastikan direktori root proyek masuk ke sys.path agar dapat dijalankan langsung
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.algorithms.merge_sort import merge_sort_tasks
from src.models import Task, load_graph_from_json, load_tasks_from_json
from src.optimizer import solve_servisgo_routing


class TestServisGoOptimizer(unittest.TestCase):
    """Kumpulan pengujian fungsional, boundary, dan edge-case sistem ServisGo."""

    def setUp(self) -> None:
        # Graf simulasi kecil 6 simpul (A-F) dengan F sebagai simpul transit
        self.small_graph = {
            "A": [("B", 15), ("C", 25), ("F", 10)],
            "B": [("A", 15), ("C", 30), ("D", 20), ("E", 25)],
            "C": [("A", 25), ("B", 30), ("D", 15), ("F", 20)],
            "D": [("B", 20), ("C", 15), ("E", 10)],
            "E": [("B", 25), ("D", 10), ("F", 25)],
            "F": [("A", 10), ("C", 20), ("E", 25)],
        }
        self.small_tasks = [
            Task("T1", "B", "Cuci AC Split Reguler", 60, 240, 1),
            Task("T2", "C", "Perbaikan Korsleting Listrik", 45, 90, 3),
            Task("T3", "D", "Perbaikan Pipa Air Bocor", 50, 180, 2),
            Task("T4", "E", "Isi Freon & Pengecekan Modul AC", 40, 200, 1),
        ]

    def test_tc01_small_simulation_dataset(self) -> None:
        """[TC-01] Normal: Small Simulation Dataset (6 Nodes, 4 Tasks)."""
        res = solve_servisgo_routing(
            tasks=self.small_tasks,
            graph=self.small_graph,
            depot="A",
            w_max=240,
        )
        self.assertEqual(res["sorted_order"], ["T2", "T3", "T4", "T1"])
        self.assertEqual(res["route"], ["A", "C", "D", "E", "A"])
        self.assertEqual([t.id for t in res["scheduled"]], ["T2", "T3", "T4"])
        self.assertEqual([t.id for t in res["unscheduled"]], ["T1"])
        self.assertEqual(res["total_travel_time"], 85)
        self.assertEqual(res["total_service_time"], 135)
        self.assertEqual(res["total_operational_time"], 220)

    def test_tc02_full_tangsel_dataset(self) -> None:
        """[TC-02] Normal: Full Tangsel Dataset (15 Nodes, 12 Tasks)."""
        graph_path = ROOT_DIR / "data" / "tangsel_road_graph.json"
        tasks_path = ROOT_DIR / "data" / "sample_tasks.json"

        road_graph = load_graph_from_json(graph_path)
        shift_cfg, daily_tasks = load_tasks_from_json(tasks_path)

        res = solve_servisgo_routing(
            tasks=daily_tasks,
            graph=road_graph,
            depot=shift_cfg.depot,
            w_max=shift_cfg.w_max,
        )
        scheduled_ids = [t.id for t in res["scheduled"]]
        emergency_done = sum(1 for t in res["scheduled"] if t.priority == 3)

        self.assertEqual(
            res["route"],
            ["N01", "N03", "N07", "N04", "N09", "N05", "N10", "N11", "N01"],
        )
        self.assertEqual(
            scheduled_ids,
            ["T02", "T07", "T04", "T11", "T09", "T10", "T08"],
        )
        self.assertEqual(emergency_done, 2)
        self.assertEqual(res["total_travel_time"], 141)
        self.assertEqual(res["total_service_time"], 335)
        self.assertEqual(res["total_operational_time"], 476)

    def test_tc03_stable_sort_tie_breaker(self) -> None:
        """[TC-03] Normal: Stable Sort Tie-Breaker Check."""
        tied_tasks = [
            Task("T_A", "B", "Layanan A", 30, 180, 2),
            Task("T_B", "C", "Layanan B", 30, 180, 2),
            Task("T_C", "D", "Layanan C", 30, 180, 2),
        ]
        sorted_res = merge_sort_tasks(tied_tasks)
        self.assertEqual([t.id for t in sorted_res], ["T_A", "T_B", "T_C"])

    def test_tc04_exact_wmax_capacity_hit(self) -> None:
        """[TC-04] Boundary: Exact W_max Capacity Hit (240/240m)."""
        # Pergi A->B (15m) + Servis (210m) + Pulang B->A (15m) = 240m pas
        exact_task = [Task("T1", "B", "Overhaul Unit Besar", 210, 240, 2)]
        res = solve_servisgo_routing(
            tasks=exact_task,
            graph=self.small_graph,
            depot="A",
            w_max=240,
        )
        self.assertEqual([t.id for t in res["scheduled"]], ["T1"])
        self.assertEqual(res["total_travel_time"], 30)
        self.assertEqual(res["total_service_time"], 210)
        self.assertEqual(res["total_operational_time"], 240)

    def test_tc05_empty_task_list(self) -> None:
        """[TC-05] Boundary: Empty Task List (N=0)."""
        res = solve_servisgo_routing(
            tasks=[],
            graph=self.small_graph,
            depot="A",
            w_max=480,
        )
        self.assertEqual(res["route"], ["A"])
        self.assertEqual(res["scheduled"], [])
        self.assertEqual(res["unscheduled"], [])
        self.assertEqual(res["total_travel_time"], 0)
        self.assertEqual(res["total_operational_time"], 0)

    def test_tc06_co_located_tasks(self) -> None:
        """[TC-06] Boundary: Co-Located Tasks at Node N05 (Travel=0m)."""
        graph = {
            "N01": [("N05", 15)],
            "N05": [("N01", 15)],
        }
        co_located_tasks = [
            Task("T03", "N05", "Pipa Induk Bocor", 60, 150, 3),
            Task("T09", "N05", "Bongkar Pasang AC", 50, 360, 2),
        ]
        res = solve_servisgo_routing(
            tasks=co_located_tasks,
            graph=graph,
            depot="N01",
            w_max=240,
        )
        self.assertEqual([t.id for t in res["scheduled"]], ["T03", "T09"])
        self.assertEqual(res["route"], ["N01", "N05", "N05", "N01"])
        # 15m berangkat + 0m pindah lokasi + 15m pulang = 30m
        self.assertEqual(res["total_travel_time"], 30)
        self.assertEqual(res["total_operational_time"], 140)

    def test_tc07_disconnected_unreachable_node(self) -> None:
        """[TC-07] Edge Case: Unreachable Node Z (Distance=INF)."""
        graph_with_island = dict(self.small_graph)
        graph_with_island["Z"] = []  # Simpul terisolasi tanpa jalan penghubung

        tasks = [
            Task("T99", "Z", "Tugas di Pulau Terisolasi", 30, 100, 3),
            Task("T1", "B", "Cuci AC Reguler", 45, 200, 1),
        ]
        res = solve_servisgo_routing(
            tasks=tasks,
            graph=graph_with_island,
            depot="A",
            w_max=240,
        )
        self.assertEqual([t.id for t in res["scheduled"]], ["T1"])
        self.assertEqual([t.id for t in res["unscheduled"]], ["T99"])
        self.assertEqual(res["route"], ["A", "B", "A"])

    def test_tc08_invalid_negative_weight_and_zero_wmax(self) -> None:
        """[TC-08] Invalid: Negative Edge Weight & Zero W_max."""
        negative_graph = {
            "A": [("B", -5)],
            "B": [("A", -5)],
        }
        with self.assertRaises(ValueError):
            solve_servisgo_routing(
                tasks=self.small_tasks,
                graph=negative_graph,
                depot="A",
                w_max=240,
            )

        with self.assertRaises(ValueError):
            solve_servisgo_routing(
                tasks=self.small_tasks,
                graph=self.small_graph,
                depot="A",
                w_max=0,
            )


def run_formatted_suite() -> bool:
    """Menjalankan seluruh test case dengan format laporan terminal D08."""
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestServisGoOptimizer)
    test_cases = list(suite)

    print("=" * 72)
    print("RUNNING UNIT TEST SUITE: SERVISGO DAA OPTIMIZER (D08)")
    print("=" * 72)

    passed = 0
    start_all = time.perf_counter()

    for test in test_cases:
        result = unittest.TestResult()
        test.run(result)
        label = test.shortDescription() or test._testMethodName
        status = "PASS" if result.wasSuccessful() else "FAIL"
        if result.wasSuccessful():
            passed += 1
        dots = "." * max(2, 64 - len(label))
        print(f"{label} {dots} [{status}]")

        if not result.wasSuccessful():
            for _, traceback_str in result.failures + result.errors:
                print(traceback_str)

    elapsed_ms = (time.perf_counter() - start_all) * 1000.0
    total = len(test_cases)
    pct = (passed / total * 100.0) if total else 0.0

    print("-" * 72)
    print(
        f"SUMMARY: {passed}/{total} Tests Passed ({pct:.1f}%) | "
        f"Total Elapsed Time: {elapsed_ms:.2f} ms"
    )
    print("=" * 72)
    return passed == total


if __name__ == "__main__":
    success = run_formatted_suite()
    sys.exit(0 if success else 1)