from typing import Dict, List, Set
from src.models import Task


def greedy_schedule_and_route(
    sorted_tasks: List[Task],
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
) -> Dict:
    """
    Menyusun jadwal dan rute kunjungan teknisi secara Greedy.

    Arguments for this function:
        sorted_tasks: Daftar objek Task yang telah diurutkan oleh Merge Sort.
        dist_matrix: Matriks waktu tempuh terpendek antar simpul aktif hasil Dijkstra.
        depot: ID simpul markas awal dan akhir teknisi.
        w_max: Kapasitas maksimal jam kerja teknisi dalam satu shift (menit).

    Returns:
        Dictionary berisi rute kunjungan, daftar tugas terjadwal & dialihkan,
        serta metrik waktu perjalanan, waktu servis, dan total operasional.
    """
    if not sorted_tasks:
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
    visited_ids: Set[str] = set()

    while len(visited_ids) < len(sorted_tasks):
        best_task = None
        best_score: float = -1.0

        for candidate in sorted_tasks:
            if candidate.id in visited_ids:
                continue

            travel_to_candidate = dist_matrix.get(curr_node, {}).get(
                candidate.node, float("inf")
            )
            travel_back_to_depot = dist_matrix.get(candidate.node, {}).get(
                depot, float("inf")
            )

            # Lewati jika lokasi tugas tidak terjangkau dari posisi saat ini atau Depot (TC-07)
            if travel_to_candidate == float("inf") or travel_back_to_depot == float("inf"):
                continue

            finish_time = curr_time + int(travel_to_candidate) + candidate.duration
            return_depot_time = finish_time + int(travel_back_to_depot)

            # Look-ahead feasibility check (Fix Bug #2 / TC-04):
            # 1. Selesai sebelum/tepat pada deadline pelanggan
            # 2. Cukup waktu untuk pulang kembali ke Depot sebelum W_max habis
            if finish_time <= candidate.deadline and return_depot_time <= w_max:
                # Rumus skor heuristik dengan +1.0 smoothing (Fix Bug #1 / TC-06)
                score = (candidate.priority * 100.0) / (travel_to_candidate + 1.0)

                if score > best_score:
                    best_score = score
                    best_task = candidate

        # Jika ditemukan kandidat layak dengan skor tertinggi, masukkan ke jadwal
        if best_task is not None:
            step_travel = int(dist_matrix[curr_node][best_task.node])
            curr_time += step_travel + best_task.duration
            total_travel_time += step_travel
            total_service_time += best_task.duration
            curr_node = best_task.node

            route.append(curr_node)
            scheduled_tasks.append(best_task)
            visited_ids.add(best_task.id)
        else:
            # Tidak ada lagi kandidat yang muat dalam batas deadline maupun jam kerja
            break

    # Pisahkan pesanan yang tidak tertampung untuk dialihkan ke teknisi/shift lain
    unscheduled_tasks: List[Task] = [
        t for t in sorted_tasks if t.id not in visited_ids
    ]

    # Tambahkan perjalanan pulang dari lokasi pelanggan terakhir kembali ke Depot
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