from typing import Dict, List
from src.models import Task


def fcfs_schedule_and_route(
    tasks: List[Task],
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
) -> Dict:
    """
    Menyusun jadwal dan rute teknisi berdasarkan urutan masuk pesanan (FCFS). Sebagai algoritma perbandingan dengan algoritma Greedy.

    Arguments for this function:
        tasks: Daftar objek Task mentah sesuai urutan kedatangan awal.
        dist_matrix: Matriks waktu tempuh terpendek antar simpul aktif hasil Dijkstra.
        depot: ID simpul markas awal dan akhir teknisi.
        w_max: Kapasitas maksimal jam kerja teknisi dalam satu shift (menit).

    Returns:
        Dictionary berisi rute kunjungan, daftar tugas terjadwal & dialihkan,
        serta metrik waktu perjalanan, waktu servis, dan total operasional.
    """
    if not tasks:
        return {
            "route": [depot],
            "scheduled": [],
            "unscheduled": [],
            "total_travel_time": 0,
            "total_service_time": 0,
            "total_operational_time": 0,
        }

    curr_node: str = depot
    curr_time: int = 0
    total_travel_time: int = 0
    total_service_time: int = 0

    route: List[str] = [depot]
    scheduled_tasks: List[Task] = []
    unscheduled_tasks: List[Task] = []

    # Iterasi linear O(N) murni mengikuti urutan kedatangan tiket
    for task in tasks:
        travel_to_task = dist_matrix.get(curr_node, {}).get(
            task.node, float("inf")
        )
        travel_back_to_depot = dist_matrix.get(task.node, {}).get(
            depot, float("inf")
        )

        if travel_to_task == float("inf") or travel_back_to_depot == float("inf"):
            unscheduled_tasks.append(task)
            continue

        finish_time = curr_time + int(travel_to_task) + task.duration
        return_depot_time = finish_time + int(travel_back_to_depot)

        # Tetap mematuhi batas deadline & jam pulang Depot agar perbandingan adil
        if finish_time <= task.deadline and return_depot_time <= w_max:
            step_travel = int(travel_to_task)
            curr_time += step_travel + task.duration
            total_travel_time += step_travel
            total_service_time += task.duration
            curr_node = task.node

            route.append(curr_node)
            scheduled_tasks.append(task)
        else:
            unscheduled_tasks.append(task)

    # Tambahkan perjalanan kembali ke Depot jika teknisi sempat keluar markas
    if curr_node != depot:
        travel_home = int(dist_matrix[curr_node][depot])
        total_travel_time += travel_home
        curr_time += travel_home
        route.append(depot)

    return {
        "route": route,
        "scheduled": scheduled_tasks,
        "unscheduled": unscheduled_tasks,
        "total_travel_time": total_travel_time,
        "total_service_time": total_service_time,
        "total_operational_time": curr_time,
    }