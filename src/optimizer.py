import time
from pathlib import Path
from typing import Any, Dict, List, Union

from src.algorithms.dijkstra import AdjacencyList, build_distance_matrix
from src.algorithms.first_come_first_served import fcfs_schedule_and_route
from src.algorithms.greedy_routing import greedy_schedule_and_route
from src.algorithms.merge_sort import merge_sort_tasks
from src.models import (
    RoadGraph,
    Task,
    load_graph_from_json,
    load_tasks_from_json,
)


def _extract_adjacency_list(
    graph: Union[RoadGraph, AdjacencyList],
) -> AdjacencyList:
    """Mengambil adjacency list baik dari objek RoadGraph maupun dict mentah."""
    if isinstance(graph, RoadGraph):
        return graph.adjacency_list
    return graph


def solve_servisgo_routing(
    tasks: List[Task],
    graph: Union[RoadGraph, AdjacencyList],
    depot: str,
    w_max: int,
) -> Dict[str, Any]:
    """
    Menjalankan pipeline optimasi penjadwalan dan rute teknisi ServisGo.

    Arguments for this function:
        tasks: Daftar tiket pesanan pelanggan (objek Task).
        graph: Objek RoadGraph atau dictionary adjacency list jaringan jalan.
        depot: ID simpul markas awal dan akhir teknisi.
        w_max: Kapasitas maksimal durasi kerja shift (dalam menit).

    Returns:
        Dictionary berisi rute kunjungan, tugas terjadwal, tugas dialihkan,
        urutan hasil Merge Sort, metrik waktu operasional, dan waktu eksekusi CPU.

    Raises:
        ValueError: Jika w_max <= 0, depot tidak ada di graf, atau ada bobot negatif.
    """
    if w_max <= 0:
        raise ValueError(
            f"Kapasitas jam kerja (w_max) harus lebih besar dari 0, diterima: {w_max}."
        )

    adj_list = _extract_adjacency_list(graph)
    if depot not in adj_list:
        raise ValueError(f"Simpul Depot '{depot}' tidak ditemukan di dalam graf.")

    # Validasi bobot negatif pada seluruh sisi graf sebelum diproses (TC-08)
    for u, neighbors in adj_list.items():
        for edge in neighbors:
            if int(edge[1]) < 0:
                raise ValueError(
                    f"Bobot jalan tidak boleh negatif: sisi ({u} -> {edge[0]}) bernilai {edge[1]}."
                )

    start_perf = time.perf_counter()

    # Kasus batas antrean kosong (TC-05)
    if not tasks:
        elapsed_ms = (time.perf_counter() - start_perf) * 1000.0
        return {
            "route": [depot],
            "scheduled": [],
            "unscheduled": [],
            "sorted_order": [],
            "total_travel_time": 0,
            "total_service_time": 0,
            "total_operational_time": 0,
            "elapsed_ms": round(elapsed_ms, 4),
        }

    # Tahap 1: Pengurutan antrean pesanan secara stabil dengan Merge Sort
    sorted_tasks = merge_sort_tasks(tasks)

    # Tahap 2: Pembangunan matriks jarak terpendek pada K simpul aktif dengan Dijkstra
    active_nodes = [depot] + [task.node for task in sorted_tasks]
    dist_matrix = build_distance_matrix(adj_list, active_nodes)

    # Tahap 3: Seleksi tugas dan penyusunan rute dengan Greedy Heuristic
    schedule_result = greedy_schedule_and_route(
        sorted_tasks=sorted_tasks,
        dist_matrix=dist_matrix,
        depot=depot,
        w_max=w_max,
    )

    elapsed_ms = (time.perf_counter() - start_perf) * 1000.0

    schedule_result["sorted_order"] = [t.id for t in sorted_tasks]
    schedule_result["elapsed_ms"] = round(elapsed_ms, 4)
    return schedule_result


def compare_with_fcfs(
    tasks: List[Task],
    graph: Union[RoadGraph, AdjacencyList],
    depot: str,
    w_max: int,
) -> Dict[str, Any]:
    """
    Membandingkan hasil optimasi ServisGo terhadap metode baseline FCFS
    menggunakan matriks jarak Dijkstra yang sama.
    """
    adj_list = _extract_adjacency_list(graph)
    active_nodes = [depot] + [task.node for task in tasks]
    dist_matrix = build_distance_matrix(adj_list, active_nodes)

    optimized_res = solve_servisgo_routing(tasks, adj_list, depot, w_max)
    fcfs_res = fcfs_schedule_and_route(tasks, dist_matrix, depot, w_max)

    return {
        "optimized": optimized_res,
        "fcfs_baseline": fcfs_res,
    }


def main() -> None:
    """Entry point CLI untuk menjalankan simulasi pada dataset Tangerang Selatan."""
    base_dir = Path(__file__).resolve().parent.parent
    graph_path = base_dir / "data" / "tangsel_road_graph.json"
    tasks_path = base_dir / "data" / "sample_tasks.json"

    if not graph_path.exists() or not tasks_path.exists():
        print("Dataset JSON tidak ditemukan di direktori 'data/'.")
        return

    road_graph = load_graph_from_json(graph_path)
    shift_cfg, daily_tasks = load_tasks_from_json(tasks_path)

    comparison = compare_with_fcfs(
        tasks=daily_tasks,
        graph=road_graph,
        depot=shift_cfg.depot,
        w_max=shift_cfg.w_max,
    )
    opt = comparison["optimized"]
    fcfs = comparison["fcfs_baseline"]

    emergency_total = sum(1 for t in daily_tasks if t.priority == 3)
    emergency_done = sum(1 for t in opt["scheduled"] if t.priority == 3)

    print("=" * 72)
    print(f"SERVISGO ROUTING & SCHEDULING OPTIMIZER | {shift_cfg.shift_name}")
    print("=" * 72)
    print(f"Merge Sort Order : {opt['sorted_order']}")
    print(f"Optimal Route    : {' -> '.join(opt['route'])}")
    print(f"Scheduled ({len(opt['scheduled'])}/{len(daily_tasks)}) : {[t.id for t in opt['scheduled']]}")
    print(f"Unscheduled      : {[t.id for t in opt['unscheduled']]}")
    print(f"Emergency SLA    : {emergency_done}/{emergency_total} terpenuhi")
    print(f"Travel Time      : {opt['total_travel_time']} menit (FCFS: {fcfs['total_travel_time']} menit)")
    print(f"Service Time     : {opt['total_service_time']} menit")
    print(f"Operational Time : {opt['total_operational_time']} / {shift_cfg.w_max} menit")
    print(f"CPU Execution    : {opt['elapsed_ms']} ms")
    print("=" * 72)


if __name__ == "__main__":
    main()