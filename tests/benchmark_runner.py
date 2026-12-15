"""
Scalability & Baseline Benchmark Runner for ServisGo Optimizer (D07 / D09).

Membandingkan performa dan kualitas jadwal antara:
1. ServisGo Optimizer (Merge Sort + Dijkstra + Greedy Heuristic)
2. Baseline First-Come, First-Served (FCFS)
3. Exact Brute Force Solver (dengan batas timeout agar tidak hang pada N besar)

Mengukur metrik:
- Waktu eksekusi CPU (ms)
- Penghematan waktu tempuh perjalanan vs FCFS (%)
- Tingkat pemenuhan SLA pesanan darurat (priority == 3)
"""

import itertools
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.algorithms.dijkstra import AdjacencyList, build_distance_matrix
from src.algorithms.first_come_first_served import fcfs_schedule_and_route
from src.algorithms.greedy_routing import greedy_schedule_and_route
from src.algorithms.merge_sort import merge_sort_tasks
from src.models import Task, load_graph_from_json, load_tasks_from_json
from src.optimizer import solve_servisgo_routing
from tests.exact_reference import MAX_EXACT_TASKS, exact_schedule_and_route


def brute_force_schedule_and_route(
    tasks: List[Task],
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
    timeout_sec: float = 2.0,
) -> Optional[Dict[str, Any]]:
    """
    Mencari kombinasi dan urutan kunjungan optimal mutlak dengan memeriksa seluruh
    permutasi tugas O(N!). Mengembalikan None jika melebihi `timeout_sec`.
    """
    start_time = time.perf_counter()
    best_score_tuple = (-1, -1, -float("inf"))  # (darurat_selesai, total_selesai, -travel)
    best_result: Optional[Dict[str, Any]] = None

    for perm in itertools.permutations(tasks):
        if (time.perf_counter() - start_time) > timeout_sec:
            return None

        curr_node = depot
        curr_time = 0
        travel_time = 0
        service_time = 0
        scheduled: List[Task] = []
        route = [depot]

        for task in perm:
            to_task = dist_matrix.get(curr_node, {}).get(task.node, float("inf"))
            to_depot = dist_matrix.get(task.node, {}).get(depot, float("inf"))
            if to_task == float("inf") or to_depot == float("inf"):
                continue

            finish_time = curr_time + int(to_task) + task.duration
            if finish_time <= task.deadline and (finish_time + int(to_depot)) <= w_max:
                curr_time = finish_time
                travel_time += int(to_task)
                service_time += task.duration
                curr_node = task.node
                route.append(curr_node)
                scheduled.append(task)

        if curr_node != depot:
            back_home = int(dist_matrix[curr_node][depot])
            travel_time += back_home
            curr_time += back_home
            route.append(depot)

        emergency_done = sum(1 for t in scheduled if t.priority == 3)
        candidate_tuple = (emergency_done, len(scheduled), -travel_time)

        if candidate_tuple > best_score_tuple:
            best_score_tuple = candidate_tuple
            best_result = {
                "route": route,
                "scheduled": scheduled,
                "total_travel_time": travel_time,
                "total_service_time": service_time,
                "total_operational_time": curr_time,
            }

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    if best_result is not None:
        best_result["elapsed_ms"] = round(elapsed_ms, 4)
    return best_result


def generate_synthetic_scenario(
    num_vertices: int,
    num_tasks: int,
    w_max: int = 480,
    seed: int = 42,
) -> Tuple[AdjacencyList, str, List[Task]]:
    """
    Membangun graf jaringan jalan terhubung (sparse graph) dan antrean tugas acak
    dengan seed tetap untuk pengujian skalabilitas yang deterministik.
    """
    rng = random.Random(seed)
    nodes = [f"V{i:04d}" for i in range(num_vertices)]
    depot = nodes[0]
    adj: AdjacencyList = {node: [] for node in nodes}

    # 1. Buat spanning tree agar seluruh simpul dijamin terhubung
    for i in range(1, num_vertices):
        parent = nodes[rng.randint(0, i - 1)]
        weight = rng.randint(5, 20)
        adj[nodes[i]].append((parent, weight))
        adj[parent].append((nodes[i], weight))

    # 2. Tambahkan ruas jalan alternatif (~1.5x jumlah simpul) untuk membentuk siklus jalan
    extra_edges = int(num_vertices * 1.5)
    for _ in range(extra_edges):
        u = rng.choice(nodes)
        v = rng.choice(nodes)
        if u != v:
            weight = rng.randint(6, 25)
            adj[u].append((v, weight))
            adj[v].append((u, weight))

    # 3. Bangkitkan tiket pesanan pelanggan
    tasks: List[Task] = []
    for idx in range(1, num_tasks + 1):
        target_node = rng.choice(nodes[1:])
        priority = rng.choices([1, 2, 3], weights=[0.5, 0.3, 0.2])[0]
        duration = rng.choice([30, 40, 45, 50, 60])
        deadline = (
            rng.randint(90, 210)
            if priority == 3
            else rng.randint(240, w_max)
        )
        tasks.append(
            Task(
                id=f"SYN-{idx:03d}",
                node=target_node,
                service_name=f"Layanan Sintetis #{idx}",
                duration=duration,
                deadline=deadline,
                priority=priority,
            )
        )

    return adj, depot, tasks


def _timed_runs(fn: Any, repeats: int) -> Tuple[Any, List[float]]:
    """Menjalankan `fn` sebanyak `repeats` kali (+1 pemanasan bila repeats > 1).

    Mengembalikan (hasil run pertama, daftar waktu per run dalam ms tanpa pemanasan).
    """
    runs: List[float] = []
    first: Any = None
    for i in range(repeats + (1 if repeats > 1 else 0)):
        t0 = time.perf_counter()
        out = fn()
        elapsed = (time.perf_counter() - t0) * 1000.0
        if i == 0:
            first = out
        if repeats == 1 or i > 0:
            runs.append(elapsed)
    return first, runs


def evaluate_scenario(
    label: str,
    graph: AdjacencyList,
    depot: str,
    tasks: List[Task],
    w_max: int,
    run_brute_force: bool = False,
    repeats: int = 1,
    run_exact: bool = False,
) -> Dict[str, Any]:
    """Menjalankan benchmark satu skenario dan menghitung seluruh metrik komparasi.

    Kunci string lama (`opt_time`, `bf_time`, `emergency_sla`, ...) dipertahankan agar
    keluaran `main()` tidak berubah. Kunci numerik ditambahkan untuk konsumen lain:
    - opt_ms / opt_ms_min / opt_ms_max : waktu `solve_servisgo_routing` (median, min,
      maks dari `repeats` run; repeats=1 berarti satu kali jalan seperti sebelumnya).
    - matrix_ms  : waktu pembangunan matriks jarak (Dijkstra dari tiap simpul aktif).
    - decision_ms: waktu Merge Sort + Greedy saja (matriks sudah tersedia). Ini yang
      sebanding dengan `bf_ms`, karena brute force juga memakai matriks yang sudah jadi.
    - exact      : optimum eksak (DP) bila `run_exact` dan N <= MAX_EXACT_TASKS.
    """
    active_nodes = [depot] + [t.node for t in tasks]
    dist_matrix = build_distance_matrix(graph, active_nodes)

    # 1. ServisGo Optimizer (end-to-end: Dijkstra + Merge Sort + Greedy)
    opt_res: Dict[str, Any] = {}
    opt_runs: List[float] = []
    for i in range(repeats + (1 if repeats > 1 else 0)):
        run_res = solve_servisgo_routing(tasks, graph, depot, w_max)
        if i == 0:
            opt_res = run_res
        if repeats == 1 or i > 0:
            opt_runs.append(run_res["elapsed_ms"])
    opt_ms = statistics.median(opt_runs)

    # Rincian waktu: matriks jarak vs keputusan (Merge Sort + Greedy)
    _, matrix_runs = _timed_runs(lambda: build_distance_matrix(graph, active_nodes), repeats)
    _, decision_runs = _timed_runs(
        lambda: greedy_schedule_and_route(merge_sort_tasks(tasks), dist_matrix, depot, w_max),
        repeats,
    )

    # 2. FCFS Baseline
    t0_fcfs = time.perf_counter()
    fcfs_res = fcfs_schedule_and_route(tasks, dist_matrix, depot, w_max)
    fcfs_ms = round((time.perf_counter() - t0_fcfs) * 1000.0, 4)

    # 3. Brute Force (opsional untuk N kecil)
    bf_time_str = "Skipped (N > 10)"
    bf_ms: Optional[float] = None
    bf_status = "skipped"
    if run_brute_force:
        bf_res = brute_force_schedule_and_route(tasks, dist_matrix, depot, w_max, timeout_sec=2.0)
        bf_time_str = f"{bf_res['elapsed_ms']:.2f} ms" if bf_res else "Timeout (> 2.0s)"
        bf_ms = bf_res["elapsed_ms"] if bf_res else None
        bf_status = "ok" if bf_res else "timeout"

    # 4. Optimum eksak (opsional, N kecil)
    exact_info: Optional[Dict[str, Any]] = None
    if run_exact and len(tasks) <= MAX_EXACT_TASKS:
        ex = exact_schedule_and_route(tasks, dist_matrix, depot, w_max)
        exact_info = {
            "emergency": ex["emergency_done"],
            "scheduled": len(ex["scheduled"]),
            "travel": ex["total_travel_time"],
            "service": ex["total_service_time"],
            "scheduled_ids": [t.id for t in ex["scheduled"]],
            "elapsed_ms": ex["elapsed_ms"],
        }

    # Hitung SLA Darurat & Efisiensi Waktu Tempuh
    total_emergency = sum(1 for t in tasks if t.priority == 3)
    opt_emergency = sum(1 for t in opt_res["scheduled"] if t.priority == 3)
    sla_pct = (opt_emergency / total_emergency * 100.0) if total_emergency > 0 else 100.0

    fcfs_travel = fcfs_res["total_travel_time"]
    opt_travel = opt_res["total_travel_time"]
    if fcfs_travel > 0:
        travel_diff_pct = ((fcfs_travel - opt_travel) / fcfs_travel) * 100.0
    else:
        travel_diff_pct = 0.0

    opt_n = len(opt_res["scheduled"])
    fcfs_n = len(fcfs_res["scheduled"])

    return {
        "scenario": label,
        "bf_time": bf_time_str,
        "opt_time": f"{opt_ms:.2f} ms",
        "fcfs_time": f"{fcfs_ms:.2f} ms",
        "opt_scheduled": f"{opt_n}/{len(tasks)}",
        "fcfs_scheduled": f"{fcfs_n}/{len(tasks)}",
        "opt_travel": opt_travel,
        "fcfs_travel": fcfs_travel,
        "travel_saving_pct": round(travel_diff_pct, 1),
        "emergency_sla": f"{opt_emergency}/{total_emergency} ({sla_pct:.0f}%)",
        # --- kunci numerik tambahan ---
        "n_tasks": len(tasks),
        "n_vertices": len(graph),
        "repeats": repeats,
        "opt_ms": round(opt_ms, 4),
        "opt_ms_min": round(min(opt_runs), 4),
        "opt_ms_max": round(max(opt_runs), 4),
        "matrix_ms": round(statistics.median(matrix_runs), 4),
        "decision_ms": round(statistics.median(decision_runs), 4),
        "fcfs_ms": fcfs_ms,
        "bf_ms": bf_ms,
        "bf_status": bf_status,
        "opt_n": opt_n,
        "fcfs_n": fcfs_n,
        "opt_emergency": opt_emergency,
        "total_emergency": total_emergency,
        "sla_pct": sla_pct,
        "opt_travel_per_task": round(opt_travel / opt_n, 2) if opt_n else None,
        "fcfs_travel_per_task": round(fcfs_travel / fcfs_n, 2) if fcfs_n else None,
        "exact": exact_info,
    }


def main() -> None:
    """Menjalankan seluruh rangkaian benchmark dari skala kecil hingga stress test."""
    scenarios: List[Tuple[str, AdjacencyList, str, List[Task], int, bool]] = []

    # Skenario 1: Simulasi Kecil (N=4, |V|=6)
    small_graph: AdjacencyList = {
        "A": [("B", 15), ("C", 25), ("F", 10)],
        "B": [("A", 15), ("C", 30), ("D", 20), ("E", 25)],
        "C": [("A", 25), ("B", 30), ("D", 15), ("F", 20)],
        "D": [("B", 20), ("C", 15), ("E", 10)],
        "E": [("B", 25), ("D", 10), ("F", 25)],
        "F": [("A", 10), ("C", 20), ("E", 25)],
    }
    small_tasks = [
        Task("T1", "B", "Cuci AC Split Reguler", 60, 240, 1),
        Task("T2", "C", "Perbaikan Korsleting Listrik", 45, 90, 3),
        Task("T3", "D", "Perbaikan Pipa Air Bocor", 50, 180, 2),
        Task("T4", "E", "Isi Freon & Pengecekan Modul AC", 40, 200, 1),
    ]
    scenarios.append(("Small Sim (N=4, V=6)", small_graph, "A", small_tasks, 240, True))

    # Skenario 2: Operasional Penuh Tangsel (N=12, |V|=15)
    graph_path = ROOT_DIR / "data" / "tangsel_road_graph.json"
    tasks_path = ROOT_DIR / "data" / "sample_tasks.json"
    if graph_path.exists() and tasks_path.exists():
        road_graph = load_graph_from_json(graph_path)
        shift_cfg, daily_tasks = load_tasks_from_json(tasks_path)
        scenarios.append(
            ("Tangsel Full (N=12, V=15)", road_graph.adjacency_list, shift_cfg.depot, daily_tasks, shift_cfg.w_max, False)
        )

    # Skenario 3 - 5: Uji Skalabilitas & Stress Test Sintetis
    for n_tasks, n_verts in [(50, 500), (100, 1000), (200, 2500)]:
        syn_graph, syn_depot, syn_tasks = generate_synthetic_scenario(
            num_vertices=n_verts,
            num_tasks=n_tasks,
            w_max=480,
            seed=42,
        )
        scenarios.append(
            (f"Scale Test (N={n_tasks}, V={n_verts})", syn_graph, syn_depot, syn_tasks, 480, False)
        )

    print("=" * 108)
    print("SERVISGO ALGORITHM BENCHMARK & SCALABILITY REPORT (D07 / D09)")
    print("=" * 108)
    header = (
        f"{'Scenario':<27} | {'Brute Force':<15} | {'ServisGo CPU':<12} | "
        f"{'Tasks (Opt/FCFS)':<16} | {'Travel (Opt/FCFS)':<17} | {'Emergency SLA':<13}"
    )
    print(header)
    print("-" * 108)

    for label, g, d, t_list, w_max, run_bf in scenarios:
        res = evaluate_scenario(label, g, d, t_list, w_max, run_brute_force=run_bf)
        travel_col = f"{res['opt_travel']}m / {res['fcfs_travel']}m"
        tasks_col = f"{res['opt_scheduled']} vs {res['fcfs_scheduled']}"
        print(
            f"{res['scenario']:<27} | {res['bf_time']:<15} | {res['opt_time']:<12} | "
            f"{tasks_col:<16} | {travel_col:<17} | {res['emergency_sla']:<13}"
        )

    print("=" * 108)


if __name__ == "__main__":
    main()