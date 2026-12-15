"""
Automated Figure & Benchmark Snapshot Generator for ServisGo JITUS Paper.

Mengeksekusi pipeline aktual dari `src.*` dan `tests.benchmark_runner` pada
perangkat keras referensi untuk menghasilkan:
1. images/fig1_tangsel_graph_route.png    (Topologi Graf & Rute Optimal)
2. images/fig2_shift_timeline_gantt.png   (Gantt Chart Shift 480 Menit)
3. images/fig3_opt_vs_fcfs_metrics.png    (Komparasi Metrik & Utilisasi Shift)
4. images/fig4_scalability_benchmark.png  (Skalabilitas CPU & Trade-off SLA)
5. results/m1_benchmark_snapshot.json     (Rekap Angka Mentah & Spesifikasi Hardware)

Cara menjalankan dari root repositori:
    python3 scripts/generate_figures.py
"""

import heapq
import json
import platform
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

from src.algorithms.dijkstra import AdjacencyList, build_distance_matrix
from src.algorithms.first_come_first_served import fcfs_schedule_and_route
from src.algorithms.merge_sort import merge_sort_tasks
from src.models import Task, load_graph_from_json, load_tasks_from_json
from src.optimizer import solve_servisgo_routing
from tests.benchmark_runner import evaluate_scenario, generate_synthetic_scenario
from tests.exact_reference import exact_schedule_and_route

BENCH_REPEATS = 10  # jumlah run terukur per skenario (ditambah 1 pemanasan)
EXACT_MAX_TASKS_FOR_BENCH = 12  # skenario dengan N <= 12 mendapat acuan eksak (DP)

IMAGES_DIR = ROOT_DIR / "images"
RESULTS_DIR = ROOT_DIR / "results"
IMAGES_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "font.size": 9.5,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def cpu_model() -> str:
    """Nama CPU best-effort; `platform.processor()` sering kosong atau hanya 'arm'."""
    try:
        if sys.platform == "darwin":
            return subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True, timeout=5
            ).strip()
        if sys.platform.startswith("linux"):
            with open("/proc/cpuinfo", encoding="utf-8") as fh:
                for line in fh:
                    if line.lower().startswith("model name"):
                        return line.split(":", 1)[1].strip()
    except Exception:  # noqa: BLE001 - informasi hardware hanya pelengkap
        pass
    return platform.processor() or "unknown"


def dijkstra_shortest_paths_with_prev(
    adj_list: AdjacencyList, source: str
) -> Tuple[Dict[str, float], Dict[str, Any]]:
    """Menghitung jarak terpendek sekaligus pointer simpul sebelumnya untuk visualisasi jalur."""
    dist: Dict[str, float] = {v: float("inf") for v in adj_list}
    prev: Dict[str, Any] = {v: None for v in adj_list}
    dist[source] = 0.0
    pq: List[Tuple[float, str]] = [(0.0, source)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, w in adj_list.get(u, []):
            if d + int(w) < dist[v]:
                dist[v] = d + int(w)
                prev[v] = u
                heapq.heappush(pq, (dist[v], v))
    return dist, prev


def reconstruct_physical_path(
    prev_map: Dict[str, Dict[str, Any]], start: str, goal: str
) -> List[str]:
    """Merekonstruksi lintasan fisik (termasuk simpang transit) dari `start` ke `goal`."""
    path: List[str] = []
    curr: Any = goal
    while curr is not None:
        path.append(str(curr))
        if curr == start:
            break
        curr = prev_map[start][curr]
    else:
        # Rantai pointer berakhir (None) sebelum mencapai `start`: tidak terjangkau.
        raise ValueError(f"Simpul '{goal}' tidak terjangkau dari '{start}'.")
    return list(reversed(path))


def explain_unscheduled(
    task: Task,
    opt_steps: List[Dict[str, Any]],
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
) -> Dict[str, Any]:
    """Menjelaskan mengapa `task` tidak masuk jadwal Greedy, berdasarkan trace.

    Kelayakan `task` dicek dari setiap posisi/waktu sepanjang rute terjadwal
    (awal shift, lalu setelah tiap tugas selesai). Tugas dinyatakan "tidak layak
    setelah X" bila X adalah langkah pertama setelah posisi layak terakhirnya.
    Kunci hasil: task, reason ('deadline' | 'w_max' | 'unreachable' |
    'not_selected'), time (waktu selesai/pulang yang melanggar), after_task
    (ID tugas pemicu; None bila tak layak sejak awal), after_finish.
    """
    inf = float("inf")
    states = [(depot, 0, None)] + [
        (s["to"], s["finish"], s["task"].id) for s in opt_steps
    ]
    verdicts: List[Tuple[Any, Any]] = []
    for node, t_now, _ in states:
        d_to = dist_matrix[node][task.node]
        d_back = dist_matrix[task.node][depot]
        if d_to == inf or d_back == inf:
            verdicts.append(("unreachable", None))
            continue
        fin = t_now + int(d_to) + task.duration
        if fin > task.deadline:
            verdicts.append(("deadline", fin))
        elif fin + int(d_back) > w_max:
            verdicts.append(("w_max", fin + int(d_back)))
        else:
            verdicts.append((None, fin))

    last_ok = max((i for i, (r, _) in enumerate(verdicts) if r is None), default=-1)
    if last_ok == len(states) - 1:
        return {
            "task": task,
            "reason": "not_selected",
            "time": None,
            "after_task": None,
            "after_finish": None,
        }
    idx = last_ok + 1
    reason, tm = verdicts[idx]
    return {
        "task": task,
        "reason": reason,
        "time": tm,
        "after_task": states[idx][2],
        "after_finish": states[idx][1] if idx > 0 else None,
    }


def describe_cause(info: Dict[str, Any]) -> str:
    """Kalimat singkat penyebab sebuah tugas tidak terjadwal (dihitung dari data)."""
    t = info["task"]
    reason = info["reason"]
    if reason == "unreachable":
        return "simpul tidak terjangkau"
    if reason == "not_selected":
        return "masih layak di akhir rute, namun tidak terpilih"
    when = f"setelah {info['after_task']} selesai" if info["after_task"] else "sejak awal shift"
    if reason == "deadline":
        return f"tidak layak {when} ({t.id} baru selesai mnt ke-{info['time']} > {t.deadline})"
    return f"tidak layak {when} (jam pulang mnt ke-{info['time']} melewati batas shift)"


def trace_execution_steps(
    tasks: List[Task],
    adj_list: AdjacencyList,
    dist_matrix: Dict[str, Dict[str, float]],
    depot: str,
    w_max: int,
) -> Dict[str, Any]:
    """Merekam linimasa detik-per-detik (travel & service) untuk ServisGo dan FCFS."""
    prev_map: Dict[str, Dict[str, Any]] = {}
    for node in adj_list:
        _, prev_map[node] = dijkstra_shortest_paths_with_prev(adj_list, node)

    # Trace ServisGo (Merge Sort -> Greedy)
    sorted_tasks = merge_sort_tasks(tasks)
    curr_node, curr_time = depot, 0
    visited = set()
    opt_steps: List[Dict[str, Any]] = []

    while len(visited) < len(sorted_tasks):
        best_task = None
        best_score = -1.0
        for cand in sorted_tasks:
            if cand.id in visited:
                continue
            d_to = dist_matrix[curr_node][cand.node]
            d_back = dist_matrix[cand.node][depot]
            if d_to == float("inf") or d_back == float("inf"):
                continue  # sama seperti greedy_routing: lewati simpul tak terjangkau
            t_to, t_back = int(d_to), int(d_back)
            fin = curr_time + t_to + cand.duration
            if fin <= cand.deadline and (fin + t_back) <= w_max:
                score = (cand.priority * 100.0) / (t_to + 1.0)
                if score > best_score:
                    best_score = score
                    best_task = cand
        if best_task is None:
            break

        t_to = int(dist_matrix[curr_node][best_task.node])
        opt_steps.append(
            {
                "from": curr_node,
                "to": best_task.node,
                "task": best_task,
                "start_travel": curr_time,
                "arrive": curr_time + t_to,
                "finish": curr_time + t_to + best_task.duration,
                "travel": t_to,
                "score": round(best_score, 2),
                "physical_path": reconstruct_physical_path(
                    prev_map, curr_node, best_task.node
                ),
            }
        )
        curr_time += t_to + best_task.duration
        curr_node = best_task.node
        visited.add(best_task.id)

    opt_return_travel = int(dist_matrix[curr_node][depot]) if curr_node != depot else 0
    opt_return_path = (
        reconstruct_physical_path(prev_map, curr_node, depot)
        if curr_node != depot
        else [depot]
    )

    # Trace FCFS
    fcfs_node, fcfs_time = depot, 0
    fcfs_steps: List[Dict[str, Any]] = []
    for cand in tasks:
        d_to = dist_matrix[fcfs_node][cand.node]
        d_back = dist_matrix[cand.node][depot]
        if d_to == float("inf") or d_back == float("inf"):
            continue  # sama seperti first_come_first_served: lewati simpul tak terjangkau
        t_to, t_back = int(d_to), int(d_back)
        fin = fcfs_time + t_to + cand.duration
        if fin <= cand.deadline and (fin + t_back) <= w_max:
            fcfs_steps.append(
                {
                    "from": fcfs_node,
                    "to": cand.node,
                    "task": cand,
                    "start_travel": fcfs_time,
                    "arrive": fcfs_time + t_to,
                    "finish": fin,
                    "travel": t_to,
                }
            )
            fcfs_time = fin
            fcfs_node = cand.node

    fcfs_return_travel = int(dist_matrix[fcfs_node][depot]) if fcfs_node != depot else 0

    scheduled_ids = {s["task"].id for s in opt_steps}
    unscheduled_info = {
        t.id: explain_unscheduled(t, opt_steps, dist_matrix, depot, w_max)
        for t in tasks
        if t.id not in scheduled_ids
    }

    return {
        "opt_steps": opt_steps,
        "unscheduled_info": unscheduled_info,
        "opt_end_service": curr_time,
        "opt_return_travel": opt_return_travel,
        "opt_return_path": opt_return_path,
        "fcfs_steps": fcfs_steps,
        "fcfs_end_service": fcfs_time,
        "fcfs_return_travel": fcfs_return_travel,
    }


def generate_fig1_graph_route(
    adj_list: AdjacencyList, tasks: List[Task], trace: Dict[str, Any]
) -> None:
    """Gambar 1: Topologi Graf Jalan Tangsel & Rute Greedy ServisGo (jumlah simpul/sisi dihitung dari data)."""
    fig, ax = plt.subplots(figsize=(11.2, 7.0), dpi=300)

    nodes_meta = {
        "N01": "Depot Pusat\nBintaro Sektor 7",
        "N02": "Pondok Aren",
        "N03": "Ciputat Timur",
        "N04": "Pamulang Barat",
        "N05": "BSD City Serpong",
        "N06": "Alam Sutera",
        "N07": "Cinere / Cirendeu",
        "N08": "Graha Raya",
        "N09": "Ciater",
        "N10": "Muncul / Puspiptek",
        "N11": "Jombang",
        "N12": "Simpang Tol\nPondok Ranji",
        "N13": "Simpang\nGaplek",
        "N14": "Simpang\nViktor",
        "N15": "Simpang\nMelati Mas",
    }

    coords = {
        "N06": (0.9, 5.4),
        "N15": (2.3, 5.2),
        "N08": (4.0, 5.6),
        "N02": (6.0, 5.4),
        "N01": (7.7, 4.9),
        "N12": (7.7, 3.5),
        "N05": (1.6, 3.8),
        "N14": (3.7, 2.7),
        "N09": (5.1, 3.5),
        "N11": (6.5, 3.3),
        "N03": (8.8, 2.4),
        "N10": (3.8, 1.1),
        "N04": (5.5, 1.5),
        "N13": (7.2, 1.6),
        "N07": (8.9, 0.8),
    }

    weights = {(u, v): int(w) for u, nb in adj_list.items() for v, w in nb}
    n_directed = len(weights)
    n_pairs = len({tuple(sorted(k)) for k in weights})
    one_way = sorted(k for k in weights if (k[1], k[0]) not in weights)

    drawn_pairs = set()
    for u, neighbors in adj_list.items():
        for v, w in neighbors:
            pair = tuple(sorted((u, v)))
            if pair in drawn_pairs:
                continue
            drawn_pairs.add(pair)
            x1, y1 = coords[u]
            x2, y2 = coords[v]
            if (v, u) not in weights:
                # Jalan satu arah u -> v: gambar sebagai panah, bukan garis dua arah
                ax.annotate(
                    "",
                    xy=(x2, y2),
                    xytext=(x1, y1),
                    arrowprops=dict(
                        arrowstyle="-|>,head_length=0.45,head_width=0.25",
                        color="#94A3B8",
                        lw=1.4,
                        shrinkA=10,
                        shrinkB=10,
                    ),
                    zorder=1,
                )
                label = f"{w}"
            else:
                ax.plot([x1, x2], [y1, y2], color="#CBD5E1", lw=1.4, zorder=1)
                a, b = pair
                # Bobot asimetris ditampilkan "a->b / b->a" (urutan ID simpul)
                label = f"{w}" if weights[(a, b)] == weights[(b, a)] else f"{weights[(a, b)]}/{weights[(b, a)]}"
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(
                mx,
                my,
                label,
                fontsize=7.2,
                color="#475569",
                ha="center",
                va="center",
                bbox=dict(
                    boxstyle="round,pad=0.14",
                    fc="white",
                    ec="#E2E8F0",
                    lw=0.6,
                    alpha=0.95,
                ),
                zorder=5,
            )

    opt_steps = trace["opt_steps"]
    all_legs = [
        (s["physical_path"], f"#{idx + 1} ({s['task'].id})")
        for idx, s in enumerate(opt_steps)
    ]
    all_legs.append((trace["opt_return_path"], f"#{len(opt_steps) + 1} (Pulang)"))

    edge_usage: Dict[Tuple[str, ...], int] = {}
    for leg_idx, (path, _) in enumerate(all_legs):
        is_return = leg_idx == len(all_legs) - 1
        color = "#0D9488" if is_return else "#2563EB"
        ls = "--" if is_return else "-"
        for k in range(len(path) - 1):
            u, v = path[k], path[k + 1]
            key = tuple(sorted((u, v)))
            count = edge_usage.get(key, 0)
            edge_usage[key] = count + 1
            rad = 0.11 * (count if count % 2 == 1 else -count)
            ax.annotate(
                "",
                xy=coords[v],
                xytext=coords[u],
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.55,head_width=0.32",
                    color=color,
                    lw=2.1,
                    linestyle=ls,
                    shrinkA=14,
                    shrinkB=14,
                    connectionstyle=f"arc3,rad={rad}",
                ),
                zorder=3,
            )

    node_tasks: Dict[str, List[str]] = {}
    for t in tasks:
        node_tasks.setdefault(t.node, []).append(t.id)

    label_offsets = {
        "N01": (0.0, 0.36, "center"),
        "N02": (0.0, 0.36, "center"),
        "N03": (0.25, 0.0, "left"),
        "N04": (0.0, -0.36, "center"),
        "N05": (-0.24, 0.12, "right"),
        "N06": (0.0, 0.36, "center"),
        "N07": (0.25, 0.0, "left"),
        "N08": (0.0, 0.36, "center"),
        "N09": (0.0, 0.36, "center"),
        "N10": (0.0, -0.36, "center"),
        "N11": (0.0, -0.36, "center"),
        "N12": (0.24, 0.05, "left"),
        "N13": (0.0, 0.36, "center"),
        "N14": (-0.22, -0.15, "right"),
        "N15": (0.0, -0.34, "center"),
    }

    served_nodes = {s["to"] for s in opt_steps}

    scheduled_ids = {s["task"].id for s in opt_steps}
    sched_by_node: Dict[str, List[str]] = {}
    unsched_by_node: Dict[str, List[str]] = {}
    for t in tasks:
        target = sched_by_node if t.id in scheduled_ids else unsched_by_node
        target.setdefault(t.node, []).append(t.id)
    partial_nodes = sorted(set(sched_by_node) & set(unsched_by_node))
    unserved_nodes = sorted(set(unsched_by_node) - set(sched_by_node))
    colocated_label = "Simpul Co-Located (Terlayani: {}; Terlewat: {})".format(
        ", ".join(i for n in partial_nodes for i in sched_by_node[n]),
        ", ".join(i for n in partial_nodes for i in unsched_by_node[n]),
    )
    for nid, (x, y) in coords.items():
        if nid == "N01":
            fc, ec, marker, sz = "#DC2626", "#7F1D1D", "s", 240
        elif nid in {"N12", "N13", "N14", "N15"}:
            fc, ec, marker, sz = "#F8FAFC", "#475569", "^", 170
        elif nid in partial_nodes:
            fc, ec, marker, sz = "#F59E0B", "#92400E", "o", 220
        elif nid in served_nodes:
            fc, ec, marker, sz = "#2563EB", "#1E3A8A", "o", 210
        else:
            fc, ec, marker, sz = "#E2E8F0", "#64748B", "o", 180

        ax.scatter(
            [x], [y], s=sz, c=fc, edgecolors=ec, linewidths=1.6, marker=marker, zorder=4
        )
        txt_color = "white" if (nid == "N01" or nid in served_nodes) else "#0F172A"
        ax.text(
            x,
            y,
            nid,
            fontsize=7.5,
            fontweight="bold",
            color=txt_color,
            ha="center",
            va="center",
            zorder=6,
        )

        t_list = node_tasks.get(nid, [])
        badge = f"\n[{', '.join(t_list)}]" if t_list else ""
        dx, dy, ha = label_offsets[nid]
        ax.text(
            x + dx,
            y + dy,
            f"{nodes_meta[nid]}{badge}",
            fontsize=7.5,
            ha=ha,
            va="center",
            color="#1E293B",
            zorder=6,
        )

    missed_em = [
        i for i in trace["unscheduled_info"].values() if i["task"].priority == 3
    ]
    if missed_em:
        info = missed_em[0]
        mt = info["task"]
        served_here = [
            f"{s['task'].id} terlayani di #{k + 1}"
            for k, s in enumerate(opt_steps)
            if s["to"] == mt.node
        ]
        note_lines = [f"{mt.node}: {mt.id} Darurat (deadline {mt.deadline} mnt)"]
        note_lines += textwrap.wrap("Tidak terlayani: " + describe_cause(info), width=46)
        if served_here:
            note_lines.append("; ".join(served_here) + " (co-located)")
        if len(missed_em) > 1:
            note_lines.append(f"(+{len(missed_em) - 1} tiket darurat lain tidak terlayani)")
        ax.annotate(
            "\n".join(note_lines),
            xy=coords[mt.node],
            xytext=(0.25, 1.95),
            fontsize=7.6,
            color="#78350F",
            bbox=dict(boxstyle="round,pad=0.35", fc="#FEF3C7", ec="#F59E0B", lw=1),
            arrowprops=dict(arrowstyle="->", color="#B45309", lw=1.2),
            zorder=7,
        )

    legend_handles = [
        mpatches.Patch(color="#DC2626", label="Depot Utama (N01)"),
        mpatches.Patch(color="#2563EB", label="Simpul Pelanggan Terlayani"),
        *(
            [mpatches.Patch(color="#F59E0B", label=colocated_label)]
            if partial_nodes
            else []
        ),
        mpatches.Patch(
            color="#E2E8F0",
            label=f"Simpul Pelanggan Tidak Terjadwal ({', '.join(unserved_nodes)})",
        ),
        plt.Line2D(
            [0],
            [0],
            marker="^",
            color="w",
            label="Simpang Transit (N12–N15)",
            markerfacecolor="#F8FAFC",
            markeredgecolor="#475569",
            markersize=8,
        ),
        plt.Line2D(
            [0],
            [0],
            color="#2563EB",
            lw=2,
            label=f"Lintasan Rute Greedy (#1–#{len(opt_steps)})",
        ),
        plt.Line2D(
            [0],
            [0],
            color="#0D9488",
            lw=2,
            linestyle="--",
            label=f"Perjalanan Pulang ke Depot (#{len(opt_steps) + 1})",
        ),
    ]
    if one_way:
        legend_handles.append(
            plt.Line2D(
                [0],
                [0],
                color="#94A3B8",
                lw=1.6,
                label="Jalan satu arah (" + ", ".join(f"{a}→{b}" for a, b in one_way) + ")",
            )
        )
    ax.legend(
        handles=legend_handles,
        loc="lower left",
        fontsize=7.5,
        frameon=True,
        facecolor="white",
        framealpha=0.96,
    )
    ax.set_title(
        f"Graf Jalan Tangerang Selatan ({len(adj_list)} Simpul, {n_pairs} Ruas / {n_directed} Sisi Berarah) dan Rute Greedy ServisGo",
        pad=12,
    )
    ax.set_xlim(0.0, 10.2)
    ax.set_ylim(0.1, 6.3)
    ax.axis("off")
    plt.tight_layout()
    plt.savefig(IMAGES_DIR / "fig1_tangsel_graph_route.png", dpi=300)
    plt.close()


def generate_fig2_gantt_timeline(
    trace: Dict[str, Any], total_tasks: int, w_max: int
) -> None:
    """Gambar 2: Gantt Chart Linimasa Eksekusi Shift Harian (ServisGo vs FCFS)."""
    fig, ax = plt.subplots(figsize=(10.5, 4.3), dpi=300)
    prio_colors = {3: "#DC2626", 2: "#2563EB", 1: "#0D9488"}

    opt_steps = trace["opt_steps"]
    opt_end = trace["opt_end_service"]
    opt_ret = trace["opt_return_travel"]

    y_opt = 1.6
    for s in opt_steps:
        ax.barh(
            y_opt,
            s["travel"],
            left=s["start_travel"],
            height=0.45,
            color="#94A3B8",
            edgecolor="white",
            linewidth=0.8,
        )
        dur = s["task"].duration
        c = prio_colors[s["task"].priority]
        ax.barh(
            y_opt,
            dur,
            left=s["arrive"],
            height=0.45,
            color=c,
            edgecolor="white",
            linewidth=0.8,
        )
        ax.text(
            s["arrive"] + dur / 2,
            y_opt,
            f"{s['task'].id}\n({s['to']})",
            color="white",
            fontsize=7.8,
            fontweight="bold",
            ha="center",
            va="center",
        )
    ax.barh(
        y_opt,
        opt_ret,
        left=opt_end,
        height=0.45,
        color="#64748B",
        hatch="//",
        edgecolor="white",
        linewidth=0.8,
    )
    ax.text(
        opt_end + opt_ret / 2 - 4,
        y_opt + 0.32,
        f"Pulang ({opt_ret}m)",
        fontsize=7.2,
        color="#334155",
        ha="center",
    )

    fcfs_steps = trace["fcfs_steps"]
    fcfs_end = trace["fcfs_end_service"]
    fcfs_ret = trace["fcfs_return_travel"]

    y_fcfs = 0.6
    for s in fcfs_steps:
        ax.barh(
            y_fcfs,
            s["travel"],
            left=s["start_travel"],
            height=0.45,
            color="#94A3B8",
            edgecolor="white",
            linewidth=0.8,
        )
        dur = s["task"].duration
        c = prio_colors[s["task"].priority]
        ax.barh(
            y_fcfs,
            dur,
            left=s["arrive"],
            height=0.45,
            color=c,
            edgecolor="white",
            linewidth=0.8,
        )
        ax.text(
            s["arrive"] + dur / 2,
            y_fcfs,
            f"{s['task'].id}\n({s['to']})",
            color="white",
            fontsize=7.8,
            fontweight="bold",
            ha="center",
            va="center",
        )
    ax.barh(
        y_fcfs,
        fcfs_ret,
        left=fcfs_end,
        height=0.45,
        color="#64748B",
        hatch="//",
        edgecolor="white",
        linewidth=0.8,
    )
    ax.text(
        fcfs_end + fcfs_ret / 2,
        y_fcfs + 0.32,
        f"Pulang ({fcfs_ret}m)",
        fontsize=7.2,
        color="#334155",
        ha="center",
    )

    ax.axvline(w_max, color="#1E293B", linestyle="-", linewidth=1.6)
    ax.text(
        w_max + 4,
        2.25,
        f"Batas Shift\nW_max = {w_max} mnt",
        fontsize=8,
        fontweight="bold",
        color="#1E293B",
        va="top",
    )

    missed_em = [
        i for i in trace["unscheduled_info"].values() if i["task"].priority == 3
    ]
    for info in missed_em:
        ax.axvline(info["task"].deadline, color="#DC2626", linestyle=":", linewidth=1.4)
    if missed_em:
        info = missed_em[0]
        mt = info["task"]
        if info["reason"] == "deadline" and info["after_task"]:
            note = (
                f"Tenggat {mt.id} ({mt.deadline} mnt)\n"
                f"{info['after_task']} selesai mnt ke-{info['after_finish']}; transit ke {mt.node}\n"
                f"+ servis {mt.duration}m = mnt ke-{info['time']} (Terlewat)"
            )
        else:
            note = f"Tenggat {mt.id} ({mt.deadline} mnt)\n{describe_cause(info)}"
        ax.annotate(
            note,
            xy=(mt.deadline, 2.02),
            xytext=(mt.deadline + 14, 2.18),
            fontsize=7.6,
            color="#991B1B",
            bbox=dict(boxstyle="round,pad=0.3", fc="#FEF2F2", ec="#FCA5A5"),
            arrowprops=dict(arrowstyle="->", color="#DC2626", lw=1.1),
        )

    ax.set_yticks([y_fcfs, y_opt])
    ax.set_yticklabels(
        [
            f"Baseline FCFS\n({len(fcfs_steps)}/{total_tasks} Tugas | {fcfs_end + fcfs_ret}/{w_max} mnt)",
            f"ServisGo Optimizer\n({len(opt_steps)}/{total_tasks} Tugas | {opt_end + opt_ret}/{w_max} mnt)",
        ],
        fontweight="bold",
    )
    ax.set_xlabel("Waktu Operasional Sejak Awal Shift 08.00 WIB (Menit)")
    ax.set_xlim(0, w_max + 65)
    ax.set_ylim(0.1, 2.55)
    ax.grid(axis="x", linestyle="--", alpha=0.4)

    legend_gantt = [
        mpatches.Patch(color="#DC2626", label="Servis Darurat (P3)"),
        mpatches.Patch(color="#2563EB", label="Servis Penting (P2)"),
        mpatches.Patch(color="#0D9488", label="Servis Reguler (P1)"),
        mpatches.Patch(color="#94A3B8", label="Waktu Perjalanan Antar-Tugas"),
        mpatches.Patch(
            facecolor="#64748B",
            hatch="//",
            edgecolor="white",
            label="Perjalanan Pulang ke Depot",
        ),
    ]
    ax.legend(handles=legend_gantt, loc="lower right", ncol=3, fontsize=7.6, frameon=True)
    ax.set_title(
        f"Linimasa Eksekusi Shift Harian ({w_max} Menit): ServisGo Optimizer vs. Baseline FCFS",
        pad=10,
    )
    plt.tight_layout()
    plt.savefig(IMAGES_DIR / "fig2_shift_timeline_gantt.png", dpi=300)
    plt.close()


def generate_fig3_opt_vs_fcfs(
    opt_res: Dict[str, Any],
    fcfs_res: Dict[str, Any],
    total_tasks: int,
    w_max: int,
    exact_res: Optional[Dict[str, Any]] = None,
) -> None:
    """Gambar 3: Perbandingan Kinerja Operasional & Proporsi Utilisasi Shift."""
    fig, (ax_cnt, ax_trv, ax2) = plt.subplots(
        1,
        3,
        figsize=(13.2, 4.6),
        dpi=300,
        gridspec_kw={"width_ratios": [1.0, 0.62, 1.0]},
    )

    total_emergency = sum(
        1 for t in opt_res["scheduled"] + opt_res["unscheduled"] if t.priority == 3
    )

    # (nama legenda, hasil, warna); acuan eksak hanya bila tersedia
    series = [
        ("ServisGo Optimizer", opt_res, "#2563EB"),
        ("Baseline FCFS", fcfs_res, "#94A3B8"),
    ]
    if exact_res is not None:
        series.append(("Referensi Eksak (DP)", exact_res, "#1E293B"))

    def n_emergency(res: Dict[str, Any]) -> int:
        return sum(1 for t in res["scheduled"] if t.priority == 3)

    def grouped_bars(ax, labels, values_per_series, ylabel, title, legend=False):
        """Bar berkelompok per seri dengan skala sumbu-y sendiri."""
        gx = np.arange(len(labels))
        k = len(series)
        gw = 0.8 / k
        top = max(max(v) for v in values_per_series)
        for idx, ((name, _, color), vals) in enumerate(zip(series, values_per_series)):
            xs = gx + (idx - (k - 1) / 2) * gw
            rects = ax.bar(xs, vals, gw, label=name, color=color, edgecolor="white")
            for rect in rects:
                h = rect.get_height()
                ax.text(
                    rect.get_x() + rect.get_width() / 2,
                    h + top * 0.015,
                    f"{h}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                    fontweight="bold" if idx == 0 else "normal",
                    color="#1E3A8A" if idx == 0 else "#475569",
                )
        ax.set_xticks(gx)
        ax.set_xticklabels(labels)
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, top * 1.22)
        ax.set_title(title, pad=10)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        if legend:
            ax.legend(loc="upper right", fontsize=8.2)

    grouped_bars(
        ax_cnt,
        [f"Tugas Terlayani\n(dari {total_tasks} Tiket)", f"SLA Darurat\n(dari {total_emergency} Tiket)"],
        [[len(res["scheduled"]), n_emergency(res)] for _, res, _ in series],
        "Jumlah Tiket",
        "(a) Tugas Terlayani & SLA Darurat",
        legend=True,
    )
    grouped_bars(
        ax_trv,
        ["Waktu Tempuh\n(termasuk pulang)"],
        [[res["total_travel_time"]] for _, res, _ in series],
        "Menit",
        "(b) Waktu Tempuh",
    )

    categories = ["ServisGo\nOptimizer", "Baseline\nFCFS"]
    if exact_res is not None:
        categories.append("Referensi\nEksak (DP)")
    util_results = [res for _, res, _ in series]
    service_t = np.array([r["total_service_time"] for r in util_results])
    travel_t = np.array([r["total_travel_time"] for r in util_results])
    idle_t = w_max - (service_t + travel_t)
    assert (idle_t >= 0).all(), "Waktu operasional melebihi W_max: periksa definisi total_travel_time."

    bx = np.arange(len(categories))
    bw = 0.44
    ax2.bar(bx, service_t, bw, label="Waktu Servis", color="#0D9488")
    ax2.bar(
        bx, travel_t, bw, bottom=service_t, label="Waktu Perjalanan", color="#F59E0B"
    )
    ax2.bar(
        bx,
        idle_t,
        bw,
        bottom=service_t + travel_t,
        label="Sisa Kapasitas (Buffer)",
        color="#E2E8F0",
    )

    for i in range(len(categories)):
        ax2.text(
            bx[i],
            service_t[i] / 2,
            f"{service_t[i]} mnt\n({service_t[i] / (w_max / 100):.1f}%)",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=8.2,
        )
        ax2.text(
            bx[i],
            service_t[i] + travel_t[i] / 2,
            f"{travel_t[i]} mnt\n({travel_t[i] / (w_max / 100):.1f}%)",
            ha="center",
            va="center",
            color="white",
            fontweight="bold",
            fontsize=8.2,
        )
        if idle_t[i] >= 18:
            ax2.text(
                bx[i],
                service_t[i] + travel_t[i] + idle_t[i] / 2,
                f"{idle_t[i]} mnt\n({idle_t[i] / (w_max / 100):.1f}%)",
                ha="center",
                va="center",
                color="#334155",
                fontsize=7.8,
            )
        else:
            ax2.text(
                bx[i],
                w_max + 8,
                f"Buffer: {idle_t[i]} mnt ({idle_t[i] / (w_max / 100):.1f}%)",
                ha="center",
                va="bottom",
                color="#1E293B",
                fontsize=7.8,
                fontweight="bold",
            )

    ax2.set_xticks(bx)
    ax2.set_xticklabels(categories)
    ax2.set_xlim(-0.55, len(categories) - 0.45)
    ax2.set_ylabel("Alokasi Kapasitas Shift (Menit)")
    ax2.set_ylim(0, w_max + 55)
    ax2.set_title(f"(c) Proporsi Utilisasi Shift (W_max = {w_max} mnt)", pad=10)
    ax2.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.17),
        ncol=3,
        fontsize=7.8,
        framealpha=0.95,
    )
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    if exact_res is not None:
        fig.text(
            0.012,
            0.012,
            "Referensi Eksak = optimum mutlak (DP bitmask) pada dataset yang sama; "
            "Greedy tidak dijamin optimal.",
            fontsize=7.8,
            color="#475569",
        )
    plt.tight_layout(rect=[0, 0.045, 1, 1])
    plt.savefig(IMAGES_DIR / "fig3_opt_vs_fcfs_metrics.png", dpi=300)
    plt.close()


def generate_fig4_scalability(bench_records: List[Dict[str, Any]]) -> None:
    """Gambar 4: Skalabilitas Komputasi CPU (Live Hardware) & Trade-off SLA."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.4), dpi=300)

    scen_labels = [r["short_label"] for r in bench_records]
    opt_cpu = [r["opt_ms"] for r in bench_records]
    opt_lo = [r["opt_ms_min"] for r in bench_records]
    opt_hi = [r["opt_ms_max"] for r in bench_records]
    dec_cpu = [r["decision_ms"] for r in bench_records]
    bf_ms_0 = bench_records[0]["bf_ms"]
    reps = bench_records[0]["repeats"]

    sx = np.arange(len(scen_labels))
    ax1.fill_between(sx, opt_lo, opt_hi, color="#2563EB", alpha=0.18, linewidth=0)
    ax1.plot(
        sx,
        opt_cpu,
        marker="o",
        linewidth=2.3,
        markersize=7,
        color="#2563EB",
        label=f"Total ServisGo (Dijkstra + Greedy), median {reps} run",
    )
    ax1.plot(
        sx,
        dec_cpu,
        marker="s",
        linewidth=1.8,
        markersize=5,
        linestyle="--",
        color="#0D9488",
        label="Hanya Merge Sort + Greedy (matriks sudah ada)",
    )
    if bf_ms_0 is not None:
        ax1.scatter(
            [0],
            [bf_ms_0],
            marker="D",
            s=65,
            color="#DC2626",
            zorder=5,
            label="Brute Force N=4 (matriks sudah ada)",
        )
        ax1.annotate(
            f"BF {bf_ms_0:.3f}",
            (0, bf_ms_0),
            xytext=(10, 4),
            textcoords="offset points",
            fontsize=7.6,
            fontweight="bold",
            color="#DC2626",
        )
    ax1.axhline(
        1000,
        color="#64748B",
        linestyle="--",
        linewidth=1.1,
        label="Acuan 1.000 ms (konvensi, bukan hasil ukur)",
    )
    for i in range(len(opt_cpu)):
        ax1.annotate(
            f"{opt_cpu[i]:.2f}",
            (sx[i], opt_cpu[i]),
            xytext=(10, -10) if i == 0 else (0, 9),
            textcoords="offset points",
            ha="left" if i == 0 else "center",
            fontsize=7.8,
            fontweight="bold",
            color="#1E3A8A",
        )
        ax1.annotate(
            f"{dec_cpu[i]:.3f}",
            (sx[i], dec_cpu[i]),
            xytext=(0, -15),
            textcoords="offset points",
            ha="center",
            fontsize=7.2,
            color="#0F766E",
        )

    ax1.set_yscale("log")
    ax1.set_xticks(sx)
    ax1.set_xticklabels(scen_labels)
    ax1.set_ylabel("Waktu Eksekusi CPU (ms, Skala Logaritmik)")
    ax1.set_xlabel("Skenario (N tugas dan V simpul bertambah bersamaan)")
    lows = dec_cpu + ([bf_ms_0] if bf_ms_0 is not None else [])
    ax1.set_ylim(min(lows) * 0.12, max(max(opt_hi) * 8, 3000))
    ax1.set_title(f"(a) Waktu CPU per Skenario (median {reps} run, seed = 42)", pad=10)
    ax1.legend(loc="upper left", fontsize=7.0)
    ax1.grid(True, which="major", linestyle="--", alpha=0.4)

    opt_trv = [r["opt_travel_per_task"] or 0 for r in bench_records]
    fcfs_trv = [r["fcfs_travel_per_task"] or 0 for r in bench_records]
    sla_pct = [r["sla_pct"] for r in bench_records]

    w2 = 0.33
    ax2.bar(sx - w2 / 2, opt_trv, w2, label="Tempuh/tugas ServisGo (mnt)", color="#2563EB")
    ax2.bar(sx + w2 / 2, fcfs_trv, w2, label="Tempuh/tugas FCFS (mnt)", color="#CBD5E1")
    ax2.set_xticks(sx)
    ax2.set_xticklabels(
        [
            f"{lab}\n{r['opt_n']} vs {r['fcfs_n']}"
            for lab, r in zip(scen_labels, bench_records)
        ]
    )
    ax2.set_xlabel("Baris ke-3: tugas terlayani (ServisGo vs FCFS)")
    ax2.set_ylabel("Waktu Tempuh per Tugas Terlayani (Menit)", color="#1E3A8A")
    ax2.set_ylim(0, max(max(opt_trv), max(fcfs_trv)) * 1.45)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)
    ax2_twin.plot(
        sx,
        sla_pct,
        marker="s",
        color="#DC2626",
        linewidth=2,
        markersize=6,
        label="SLA Darurat ServisGo (%)",
    )
    for i, sp in enumerate(sla_pct):
        ax2_twin.text(
            sx[i],
            sp + 5.5,
            f"{sp}%",
            ha="center",
            va="bottom",
            fontsize=7.6,
            fontweight="bold",
            color="#DC2626",
            bbox=dict(
                boxstyle="round,pad=0.14", fc="white", ec="#FCA5A5", lw=0.7, alpha=0.95
            ),
        )
    exact_pts = [
        (i, r["exact"]["emergency"] / r["total_emergency"] * 100.0)
        for i, r in enumerate(bench_records)
        if r.get("exact") and r["total_emergency"] > 0
    ]
    if exact_pts:
        ax2_twin.scatter(
            [sx[i] for i, _ in exact_pts],
            [v for _, v in exact_pts],
            marker="x",
            s=70,
            linewidths=2,
            color="#111827",
            zorder=6,
            label="SLA maksimum (eksak, hanya N ≤ 12)",
        )
    ax2_twin.set_ylabel("Pemenuhan SLA Darurat (%)", color="#DC2626")
    ax2_twin.set_ylim(0, 122)

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(
        lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=7.4, framealpha=0.95
    )
    ax2.set_title("(b) Tempuh per Tugas dan SLA Darurat", pad=10)

    plt.tight_layout()
    plt.savefig(IMAGES_DIR / "fig4_scalability_benchmark.png", dpi=300)
    plt.close()


def main() -> None:
    graph_path = ROOT_DIR / "data" / "tangsel_road_graph.json"
    tasks_path = ROOT_DIR / "data" / "sample_tasks.json"

    road_graph = load_graph_from_json(graph_path)
    shift_cfg, daily_tasks = load_tasks_from_json(tasks_path)

    # 1. Jalankan simulasi utama Tangsel & catat trace
    opt_res = solve_servisgo_routing(
        daily_tasks, road_graph, shift_cfg.depot, shift_cfg.w_max
    )
    active_nodes = [shift_cfg.depot] + [t.node for t in daily_tasks]
    dist_matrix = build_distance_matrix(road_graph.adjacency_list, active_nodes)
    fcfs_res = fcfs_schedule_and_route(
        daily_tasks, dist_matrix, shift_cfg.depot, shift_cfg.w_max
    )
    trace = trace_execution_steps(
        daily_tasks,
        road_graph.adjacency_list,
        dist_matrix,
        shift_cfg.depot,
        shift_cfg.w_max,
    )

    exact_res = exact_schedule_and_route(
        daily_tasks, dist_matrix, shift_cfg.depot, shift_cfg.w_max
    )

    # 2. Jalankan seluruh rangkaian benchmark pada hardware aktif (Seed = 42)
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

    raw_scenarios: List[Tuple[str, str, AdjacencyList, str, List[Task], int, bool]] = [
        ("Small Sim (N=4, V=6)", "N=4\nV=6", small_graph, "A", small_tasks, 240, True),
        (
            "Tangsel Full (N=12, V=15)",
            "N=12\nV=15",
            road_graph.adjacency_list,
            shift_cfg.depot,
            daily_tasks,
            shift_cfg.w_max,
            False,
        ),
    ]
    for n_tasks, n_verts in [(50, 500), (100, 1000), (200, 2500)]:
        syn_g, syn_d, syn_t = generate_synthetic_scenario(
            num_vertices=n_verts, num_tasks=n_tasks, w_max=480, seed=42
        )
        raw_scenarios.append(
            (
                f"Scale Test (N={n_tasks}, V={n_verts})",
                f"N={n_tasks}\nV={n_verts}",
                syn_g,
                syn_d,
                syn_t,
                480,
                False,
            )
        )

    bench_records: List[Dict[str, Any]] = []
    for full_label, short_label, g, d, t_list, w_max, run_bf in raw_scenarios:
        res = evaluate_scenario(
            full_label,
            g,
            d,
            t_list,
            w_max,
            run_brute_force=run_bf,
            repeats=BENCH_REPEATS,
            run_exact=len(t_list) <= EXACT_MAX_TASKS_FOR_BENCH,
        )
        # Kunci string lama tetap ada di `res`; kunci numerik dipakai langsung (tanpa parsing teks)
        bench_records.append(
            {**res, "short_label": short_label, "sla_pct": round(res["sla_pct"])}
        )

    # 3. Ekspor keempat grafik ke folder images/
    generate_fig1_graph_route(road_graph.adjacency_list, daily_tasks, trace)
    generate_fig2_gantt_timeline(trace, len(daily_tasks), shift_cfg.w_max)
    generate_fig3_opt_vs_fcfs(
        opt_res, fcfs_res, len(daily_tasks), shift_cfg.w_max, exact_res
    )
    generate_fig4_scalability(bench_records)

    # 4. Simpan snapshot JSON & cetak rekap konsisten untuk tabel jurnal
    snapshot = {
        "hardware_env": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "cpu_model": cpu_model(),
            "python_version": platform.python_version(),
        },
        "tangsel_cli_run": {
            "route": opt_res["route"],
            "scheduled_ids": [t.id for t in opt_res["scheduled"]],
            "unscheduled_ids": [t.id for t in opt_res["unscheduled"]],
            "travel_time_min": opt_res["total_travel_time"],
            "service_time_min": opt_res["total_service_time"],
            "operational_time_min": opt_res["total_operational_time"],
            "cpu_elapsed_ms": opt_res["elapsed_ms"],
        },
        "tangsel_exact_reference": {
            "scheduled_ids": [t.id for t in exact_res["scheduled"]],
            "route": exact_res["route"],
            "emergency_done": exact_res["emergency_done"],
            "travel_time_min": exact_res["total_travel_time"],
            "service_time_min": exact_res["total_service_time"],
            "operational_time_min": exact_res["total_operational_time"],
        },
        "benchmark_repeats": BENCH_REPEATS,
        "scalability_benchmark_seed42": bench_records,
    }
    snapshot_path = RESULTS_DIR / "m1_benchmark_snapshot.json"
    with open(snapshot_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2)

    print("=" * 84)
    print(f"HARDWARE : {snapshot['hardware_env']['platform']} ({snapshot['hardware_env']['machine']})")
    print(f"PYTHON   : {snapshot['hardware_env']['python_version']}")
    print(f"TANGSEL  : {opt_res['elapsed_ms']:.4f} ms | Route: {' -> '.join(opt_res['route'])}")
    print(
        f"EXACT    : {len(exact_res['scheduled'])} tugas, {exact_res['emergency_done']} darurat, "
        f"{exact_res['total_travel_time']} mnt tempuh | Greedy: {len(opt_res['scheduled'])} tugas, "
        f"{sum(1 for t in opt_res['scheduled'] if t.priority == 3)} darurat, "
        f"{opt_res['total_travel_time']} mnt tempuh"
    )
    print("-" * 84)
    for r in bench_records:
        print(
            f"{r['scenario']:<27} | BF: {r['bf_time']:<15} | Opt: {r['opt_time']:<10} | "
            f"Tasks: {r['opt_scheduled']} vs {r['fcfs_scheduled']} | "
            f"Travel: {r['opt_travel']}/{r['fcfs_travel']}m | SLA: {r['emergency_sla']}"
        )
    print("=" * 84)
    print("Grafik 300 DPI tersimpan di:", IMAGES_DIR)
    print("Snapshot JSON tersimpan di :", snapshot_path)


if __name__ == "__main__":
    main()