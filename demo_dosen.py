#!/usr/bin/env python3

import copy
import json
import sys
import time
from pathlib import Path

from src.algorithms.dijkstra import build_distance_matrix
from src.algorithms.merge_sort import merge_sort_tasks
from src.models import Task
from src.optimizer import solve_servisgo_routing


ROOT_DIR = Path(__file__).resolve().parent
GRAPH_PATH = ROOT_DIR / "data" / "tangsel_road_graph.json"
TASKS_PATH = ROOT_DIR / "data" / "sample_tasks.json"


def load_primary_data():
    with GRAPH_PATH.open("r", encoding="utf-8") as file:
        graph_document = json.load(file)
    with TASKS_PATH.open("r", encoding="utf-8") as file:
        tasks_document = json.load(file)
    return graph_document, tasks_document


def tasks_from_document(document):
    return [Task.from_dict(item) for item in copy.deepcopy(document["tasks"])]


def adjacency_from_document(document):
    raw = copy.deepcopy(document["adjacency_list"])
    return {str(node): [(str(edge[0]), int(edge[1])) for edge in edges]
            for node, edges in raw.items()}


def emergency_sla(tasks, result):
    total = sum(task.priority == 3 for task in tasks)
    done = sum(task.priority == 3 for task in result["scheduled"])
    return done, total


def schedule_times(result, scheduled, depot):
    if not scheduled:
        return {}

    nodes = [depot] + [task.node for task in scheduled]
    dist_matrix = build_distance_matrix(
        {node: edges for node, edges in result["_adjacency"].items()},
        nodes,
    )
    elapsed = 0
    previous = depot
    times = {}
    for task in scheduled:
        travel = int(dist_matrix.get(previous, {}).get(task.node, 0))
        start = elapsed + travel
        elapsed = start + task.duration
        times[task.id] = (start, elapsed)
        previous = task.node
    return times


def print_scheduled_tasks(result, tasks):
    result_copy = dict(result)
    scheduled = result_copy["scheduled"]
    if not scheduled:
        print("  (tidak ada tugas terjadwal)")
    else:
        nodes = [result_copy["_depot"]] + [task.node for task in scheduled]
        dist_matrix = build_distance_matrix(
            result_copy["_adjacency"], nodes,
        )
        elapsed = 0
        previous = result_copy["_depot"]
        task_by_id = {task.id: task for task in tasks}
        print("  ID   Simpul  Mulai  Selesai  Deadline")
        print("  ---- ------- ------ -------- --------")
        for task in scheduled:
            travel = int(dist_matrix.get(previous, {}).get(task.node, 0))
            start = elapsed + travel
            finish = start + task.duration
            print(
                f"  {task.id:<4} {task.node:<7} {start:>6} {finish:>8} "
                f"{task_by_id[task.id].deadline:>8}"
            )
            elapsed = finish
            previous = task.node

    unscheduled = [task.id for task in result_copy["unscheduled"]]
    print("Tugas dialihkan/tidak terjadwal: " +
          (", ".join(unscheduled) if unscheduled else "(tidak ada)"))


def metrics(tasks, result):
    emergency_done, emergency_total = emergency_sla(tasks, result)
    return {
        "tasks": f"{len(result['scheduled'])}/{len(tasks)}",
        "emergency": f"{emergency_done}/{emergency_total}",
        "travel": result["total_travel_time"],
        "operational": result["total_operational_time"],
        "ms": result["elapsed_ms"],
    }


def print_comparison(baseline, scenario):
    print("\nPerbandingan Baseline vs Hasil Skenario")
    print(f"{'Metrik':<27} {'Baseline':>14} {'Skenario':>14}")
    print("-" * 57)
    rows = [
        ("Tugas Selesai", baseline["tasks"], scenario["tasks"]),
        ("Panggilan Darurat/SLA", baseline["emergency"], scenario["emergency"]),
        ("Total Waktu Tempuh", f"{baseline['travel']} m", f"{scenario['travel']} m"),
        ("Total Waktu Operasional", f"{baseline['operational']} m",
         f"{scenario['operational']} m"),
        ("Waktu Eksekusi", f"{baseline['ms']} ms", f"{scenario['ms']} ms"),
    ]
    for label, left, right in rows:
        print(f"{label:<27} {str(left):>14} {str(right):>14}")


def run_scenario(graph_document, tasks_document, depot, w_max,
                 graph_mutation=None, task_mutation=None):
    graph = copy.deepcopy(graph_document)
    tasks_data = copy.deepcopy(tasks_document)
    if graph_mutation:
        graph_mutation(graph)
    if task_mutation:
        task_mutation(tasks_data)

    adjacency = adjacency_from_document(graph)
    tasks = [Task.from_dict(item) for item in tasks_data["tasks"]]
    result = solve_servisgo_routing(tasks, adjacency, depot, w_max)
    # Internal fields are used only for demo rendering.
    result["_adjacency"] = adjacency
    result["_depot"] = depot
    return tasks, result


def print_result(description, baseline_tasks, baseline_result, tasks, result):
    print("\n" + "=" * 72)
    print(description)
    print("=" * 72)
    print_scheduled_tasks(result, tasks)
    print("\nUrutan rute: " + " -> ".join(result["route"]))
    print_comparison(metrics(baseline_tasks, baseline_result),
                     metrics(tasks, result))


def isolate_node(graph, node):
    adjacency = graph["adjacency_list"]
    adjacency[node] = []
    for source in adjacency:
        adjacency[source] = [edge for edge in adjacency[source]
                             if str(edge[0]) != node]


def mutate_task(tasks_document, task_id, field, value):
    for task in tasks_document["tasks"]:
        if task["id"] == task_id:
            task[field] = value
            return
    raise ValueError(f"Tugas '{task_id}' tidak ditemukan.")


def baseline(graph_document, tasks_document):
    graph = copy.deepcopy(graph_document)
    tasks_data = copy.deepcopy(tasks_document)
    adjacency = adjacency_from_document(graph)
    tasks = [Task.from_dict(item) for item in tasks_data["tasks"]]
    config = tasks_data["shift_config"]
    result = solve_servisgo_routing(tasks, adjacency, config["depot"],
                                    int(config["w_max"]))
    result["_adjacency"] = adjacency
    result["_depot"] = config["depot"]
    return tasks, result


def print_baseline(tasks, result):
    done, total = emergency_sla(tasks, result)
    print("\n" + "=" * 72)
    print("RINGKASAN BASELINE STANDARD")
    print("=" * 72)
    print(f"W_max = 480 menit | Depot = {result['_depot']}")
    print("Rute: " + " -> ".join(result["route"]))
    print(f"Jumlah tugas selesai: {len(result['scheduled'])}/{len(tasks)}")
    print(f"SLA darurat: {done}/{total}")
    print(f"Total waktu tempuh: {result['total_travel_time']} menit")
    print(f"Waktu operasional: {result['total_operational_time']} menit")


def print_greedy_scores(adjacency, tasks, depot):
    active = [depot] + [task.node for task in tasks]
    matrix = build_distance_matrix(adjacency, active)
    print("\nSkor greedy dari depot (priority * 100 / (jarak + 1.0)):")
    for task in merge_sort_tasks(tasks):
        distance = matrix.get(depot, {}).get(task.node, float("inf"))
        if distance == float("inf"):
            score = float("inf")
            score_text = "inf"
        else:
            score = task.priority * 100.0 / (distance + 1.0)
            score_text = f"{score:.2f}"
        print(f"  {task.id}: urutan={merge_sort_tasks(tasks).index(task) + 1}, "
              f"priority={task.priority}, jarak={distance}, skor={score_text}")


def prompt_int(message, default=None):
    suffix = f" [{default}]" if default is not None else ""
    raw = input(message + suffix + ": ").strip()
    if not raw and default is not None:
        return int(default)
    return int(raw)


def custom_scenario(graph_document, tasks_document, baseline_tasks,
                    baseline_result):
    w_max = prompt_int("W_max", 480)
    depot = input("Depot [N01]: ").strip() or "N01"

    priority_id = input("ID tugas untuk ubah priority (kosongkan bila tidak): ").strip()
    priority = None
    if priority_id:
        priority = prompt_int("Priority baru (1-3)")
        if priority not in (1, 2, 3):
            raise ValueError("Priority harus bernilai 1, 2, atau 3.")

    deadline_id = input("ID tugas untuk ubah deadline (kosongkan bila tidak): ").strip()
    deadline = None
    if deadline_id:
        deadline = prompt_int("Deadline baru")

    def task_mutation(tasks_data):
        if priority_id:
            mutate_task(tasks_data, priority_id, "priority", priority)
        if deadline_id:
            mutate_task(tasks_data, deadline_id, "deadline", deadline)

    tasks, result = run_scenario(graph_document, tasks_document, depot, w_max,
                                 task_mutation=task_mutation)
    changes = [f"W_max={w_max}", f"depot={depot}"]
    if priority_id:
        changes.append(f"{priority_id}.priority={priority}")
    if deadline_id:
        changes.append(f"{deadline_id}.deadline={deadline}")
    print_result("Perubahan custom: " + ", ".join(changes),
                 baseline_tasks, baseline_result, tasks, result)


def run_menu_choice(choice, graph_document, tasks_document,
                    baseline_tasks, baseline_result, auto=False):
    if choice == "0":
        print_result("Baseline Normal (Tangsel Default)",
                     baseline_tasks, baseline_result,
                     *baseline(graph_document, tasks_document))
        return

    if choice == "1":
        w_max = 300 if auto else prompt_int("W_max kustom", 300)
        tasks, result = run_scenario(graph_document, tasks_document, "N01",
                                     w_max)
        print_result(f"01A — Persempit shift: W_max 480 -> {w_max}",
                     baseline_tasks, baseline_result, tasks, result)
        return

    if choice == "2":
        depot = "N05" if auto else (input("Depot baru [N05]: ").strip() or "N05")
        tasks, result = run_scenario(graph_document, tasks_document, depot, 480)
        print_result(f"01B — Pindah depot: N01 -> {depot}",
                     baseline_tasks, baseline_result, tasks, result)
        return

    if choice == "3":
        task_id = ("T04" if auto else
                   (input("ID tugas untuk prioritas 3 [T04]: ").strip() or "T04"))

        def mutate(tasks_data):
            mutate_task(tasks_data, task_id, "priority", 3)

        tasks, result = run_scenario(graph_document, tasks_document, "N01", 480,
                                     task_mutation=mutate)
        print_result(f"02A — {task_id} priority dinaikkan menjadi 3",
                     baseline_tasks, baseline_result, tasks, result)
        print_greedy_scores(result["_adjacency"], tasks, "N01")
        return

    if choice == "4":
        task_id = "T04" if auto else (input("ID tugas [T04]: ").strip() or "T04")
        deadline = 60 if auto else prompt_int("Deadline baru", 60)

        def mutate(tasks_data):
            mutate_task(tasks_data, task_id, "deadline", deadline)

        tasks, result = run_scenario(graph_document, tasks_document, "N01", 480,
                                     task_mutation=mutate)
        print_result(f"02B — {task_id}.deadline dipersempit menjadi {deadline}",
                     baseline_tasks, baseline_result, tasks, result)
        return

    if choice == "5":
        def mutate(tasks_data):
            mutate_task(tasks_data, "T04", "node", "N05")
            mutate_task(tasks_data, "T12", "node", "N05")

        tasks, result = run_scenario(graph_document, tasks_document, "N01", 480,
                                     task_mutation=mutate)
        print_result("02C — T04 dan T12 dipindah ke simpul N05 (co-located)",
                     baseline_tasks, baseline_result, tasks, result)
        print("Catatan: perpindahan nol memakai smoothing travel_to + 1.0.")
        return

    if choice == "6":
        tasks, result = run_scenario(
            graph_document, tasks_document, "N01", 480,
            graph_mutation=lambda graph: isolate_node(graph, "N07"),
        )
        print_result("03A — N07 diisolasi (semua sisi masuk/keluar dihapus)",
                     baseline_tasks, baseline_result, tasks, result)
        return

    if choice == "7":
        def negative(graph):
            graph["adjacency_list"]["N01"].append(["N12", -5])

        print("\n" + "=" * 72)
        print("03B — Uji Bobot Jalan Negatif")
        print("=" * 72)
        try:
            run_scenario(graph_document, tasks_document, "N01", 480,
                         graph_mutation=negative)
        except ValueError as error:
            print(f"[ValueError tertangkap] {error}")
        print("Validasi negatif berjalan dengan aman; tidak ada exception tak tertangani.")
        return

    if choice == "8":
        custom_scenario(graph_document, tasks_document,
                        baseline_tasks, baseline_result)
        return

    print("Pilihan tidak dikenal.")


def print_menu():
    print("\nMENU SKENARIO DOSEN")
    print("[0] Baseline Normal (Tangsel Default)")
    print("[1] 01A — Persempit W_max")
    print("[2] 01B — Pindah depot")
    print("[3] 02A — Naikkan priority tugas menjadi 3")
    print("[4] 02B — Perketat deadline")
    print("[5] 02C — Dua tugas co-located")
    print("[6] 03A — Isolasi pelanggan N07")
    print("[7] 03B — Bobot jalan negatif")
    print("[8] Custom dadakan dosen")
    print("[q] Keluar")


def main():
    graph_document, tasks_document = load_primary_data()
    baseline_tasks, baseline_result = baseline(graph_document, tasks_document)
    print_baseline(baseline_tasks, baseline_result)

    if "--test" in sys.argv:
        print("\nMODE OTOMATIS: opsi 0-7")
        for choice in [str(number) for number in range(8)]:
            print(f"\n>>> Menjalankan opsi [{choice}]")
            try:
                run_menu_choice(choice, graph_document, tasks_document,
                                baseline_tasks, baseline_result, auto=True)
            except Exception as error:
                print(f"[UNHANDLED CHECK] Opsi {choice}: "
                      f"{type(error).__name__}: {error}")
                return 1
        print("\nOpsi 0-7 selesai tanpa exception tak tertangani.")
        return 0

    while True:
        print_menu()
        try:
            choice = input("Pilih skenario: ").strip().lower()
            if choice in ("q", "quit", "exit"):
                return 0
            run_menu_choice(choice, graph_document, tasks_document,
                            baseline_tasks, baseline_result)
        except (EOFError, KeyboardInterrupt):
            print("\nKeluar dari demo.")
            return 0
        except (ValueError, KeyError) as error:
            print(f"[Input/Error] {error}")


if __name__ == "__main__":
    sys.exit(main())
