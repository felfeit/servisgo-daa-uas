"""
Exact Reference Solver untuk ServisGo (DP bitmask).

Memberi optimum mutlak sebagai pembanding kualitas heuristik Greedy pada instans
kecil (N <= 15), tanpa perlu memeriksa N! permutasi seperti brute force.

Model yang dipakai identik dengan `brute_force_schedule_and_route` dan Greedy:
- teknisi berangkat dari depot pada menit 0, tanpa waktu tunggu;
- sebuah tugas hanya boleh dikerjakan bila selesai <= deadline dan masih sempat
  kembali ke depot sebelum W_max;
- tujuan leksikografis: (jumlah tugas darurat terlayani, jumlah tugas terlayani,
  -total waktu tempuh termasuk perjalanan pulang).

Kunci efisiensi: untuk himpunan tugas yang sama, total waktu layanan tetap, sehingga
waktu selesai minimum pada (himpunan, tugas terakhir) setara dengan waktu tempuh
minimum. Cukup menyimpan satu nilai per (himpunan, tugas terakhir).

Kompleksitas: O(2^N * N^2) waktu, O(2^N * N) memori.
"""

import time
from typing import Any, Dict, List, Optional, Tuple

from src.models import Task

MAX_EXACT_TASKS = 15


def exact_schedule_and_route(
    tasks: List[Task],
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
    max_tasks: int = MAX_EXACT_TASKS,
) -> Dict[str, Any]:
    """Mengembalikan jadwal optimum mutlak (format hasil mirip Greedy/brute force)."""
    n = len(tasks)
    if n > max_tasks:
        raise ValueError(f"Exact reference dibatasi N <= {max_tasks} (diberi N = {n}).")
    start = time.perf_counter()
    inf = float("inf")

    # best[(mask, last)] = (waktu selesai minimum, kunci induk)
    best: Dict[Tuple[int, int], Tuple[int, Optional[Tuple[int, int]]]] = {(0, -1): (0, None)}
    frontier: List[Tuple[int, int]] = [(0, -1)]
    for _ in range(n):
        next_frontier: List[Tuple[int, int]] = []
        for mask, last in frontier:
            t_now = best[(mask, last)][0]
            node = depot if last < 0 else tasks[last].node
            for j, task in enumerate(tasks):
                if mask >> j & 1:
                    continue
                to_task = dist_matrix[node][task.node]
                to_depot = dist_matrix[task.node][depot]
                if to_task == inf or to_depot == inf:
                    continue
                finish = t_now + int(to_task) + task.duration
                if finish > task.deadline or finish + int(to_depot) > w_max:
                    continue
                key = (mask | (1 << j), j)
                if key not in best:
                    next_frontier.append(key)
                    best[key] = (finish, (mask, last))
                elif finish < best[key][0]:
                    best[key] = (finish, (mask, last))
        frontier = next_frontier

    best_key: Tuple[int, int] = (0, -1)
    best_obj: Tuple[int, int, int] = (0, 0, 0)
    for (mask, last), (t_end, _) in best.items():
        if last < 0:
            continue
        service = sum(tasks[j].duration for j in range(n) if mask >> j & 1)
        total_op = t_end + int(dist_matrix[tasks[last].node][depot])
        travel = total_op - service
        emergencies = sum(1 for j in range(n) if mask >> j & 1 and tasks[j].priority == 3)
        obj = (emergencies, bin(mask).count("1"), -travel)
        if obj > best_obj:
            best_obj, best_key = obj, (mask, last)

    order: List[int] = []
    key: Optional[Tuple[int, int]] = best_key
    while key is not None and key[1] >= 0:
        order.append(key[1])
        key = best[key][1]
    order.reverse()

    scheduled = [tasks[j] for j in order]
    route = [depot] + [t.node for t in scheduled] + ([depot] if scheduled else [])
    service_time = sum(t.duration for t in scheduled)
    travel_time = -best_obj[2] if scheduled else 0
    return {
        "route": route,
        "scheduled": scheduled,
        "total_travel_time": travel_time,
        "total_service_time": service_time,
        "total_operational_time": service_time + travel_time,
        "emergency_done": best_obj[0],
        "elapsed_ms": round((time.perf_counter() - start) * 1000.0, 4),
    }
