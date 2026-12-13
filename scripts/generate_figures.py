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
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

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
    return list(reversed(path))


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
            t_to = int(dist_matrix[curr_node][cand.node])
            t_back = int(dist_matrix[cand.node][depot])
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
        t_to = int(dist_matrix[fcfs_node][cand.node])
        t_back = int(dist_matrix[cand.node][depot])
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

    return {
        "opt_steps": opt_steps,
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
    """Gambar 1: Topologi Graf Jalan Tangsel (15 Simpul, 55 Sisi) & Rute Optimal."""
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

    drawn_pairs = set()
    for u, neighbors in adj_list.items():
        for v, w in neighbors:
            pair = tuple(sorted((u, v)))
            if pair in drawn_pairs:
                continue
            drawn_pairs.add(pair)
            x1, y1 = coords[u]
            x2, y2 = coords[v]
            ax.plot([x1, x2], [y1, y2], color="#CBD5E1", lw=1.4, zorder=1)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(
                mx,
                my,
                f"{w}",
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
        "N13": (0.0, -0.34, "center"),
        "N14": (-0.22, -0.15, "right"),
        "N15": (0.0, -0.34, "center"),
    }

    served_nodes = {s["to"] for s in opt_steps}
    for nid, (x, y) in coords.items():
        if nid == "N01":
            fc, ec, marker, sz = "#DC2626", "#7F1D1D", "s", 240
        elif nid in {"N12", "N13", "N14", "N15"}:
            fc, ec, marker, sz = "#F8FAFC", "#475569", "^", 170
        elif nid == "N05":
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
            fontweight="medium",
            zorder=6,
        )

    ax.annotate(
        "N05 (BSD): T03 tidak layak setelah T02 (selesai mnt {x} > deadline); T09 terlayani di #5",
        xy=coords["N05"],
        xytext=(0.25, 2.55),
        fontsize=7.6,
        color="#78350F",
        bbox=dict(boxstyle="round,pad=0.35", fc="#FEF3C7", ec="#F59E0B", lw=1),
        arrowprops=dict(arrowstyle="->", color="#B45309", lw=1.2),
        zorder=7,
    )

    legend_handles = [
        mpatches.Patch(color="#DC2626", label="Depot Utama (N01)"),
        mpatches.Patch(color="#2563EB", label="Simpul Pelanggan Terlayani"),
        mpatches.Patch(
            color="#F59E0B", label="Simpul Co-Located (T09 Terlayani, T03 Terlewat)"
        ),
        mpatches.Patch(
            color="#E2E8F0", label="Simpul Pelanggan Tidak Terjadwal (N02, N06, N08)"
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
            [0], [0], color="#2563EB", lw=2, label="Lintasan Rute Optimal (#1–#7)"
        ),
        plt.Line2D(
            [0],
            [0],
            color="#0D9488",
            lw=2,
            linestyle="--",
            label="Perjalanan Pulang ke Depot (#8)",
        ),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower left",
        fontsize=7.5,
        frameon=True,
        facecolor="white",
        framealpha=0.96,
    )
    ax.set_title(
        "Topologi Graf Jalan Tangerang Selatan (15 Simpul, 55 Sisi) dan Rute Optimal ServisGo",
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

    ax.axvline(150, color="#DC2626", linestyle=":", linewidth=1.4)
    ax.annotate(
        "Tenggat T03 (150 mnt)\nT02 selesai mnt ke-71; transit ke N05\n+ servis 60m = mnt ke-166 (Terlewat)",
        xy=(150, 2.02),
        xytext=(164, 2.18),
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
    opt_res: Dict[str, Any], fcfs_res: Dict[str, Any], total_tasks: int, w_max: int
) -> None:
    """Gambar 3: Perbandingan Kinerja Operasional & Proporsi Utilisasi Shift."""
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(10.5, 4.4), dpi=300, gridspec_kw={"width_ratios": [1.25, 1.05]}
    )

    opt_emerg = sum(1 for t in opt_res["scheduled"] if t.priority == 3)
    fcfs_emerg = sum(1 for t in fcfs_res["scheduled"] if t.priority == 3)

    metrics = [
        f"Tugas Terlayani\n(dari {total_tasks} Tiket)",
        "SLA Darurat\n(dari 3 Tiket)",
        "Waktu Tempuh\n(Menit)",
    ]
    opt_vals = [len(opt_res["scheduled"]), opt_emerg, opt_res["total_travel_time"]]
    fcfs_vals = [len(fcfs_res["scheduled"]), fcfs_emerg, fcfs_res["total_travel_time"]]

    x = np.arange(len(metrics))
    width = 0.34
    rects1 = ax1.bar(
        x - width / 2,
        opt_vals,
        width,
        label="ServisGo Optimizer",
        color="#2563EB",
        edgecolor="white",
    )
    rects2 = ax1.bar(
        x + width / 2,
        fcfs_vals,
        width,
        label="Baseline FCFS",
        color="#94A3B8",
        edgecolor="white",
    )

    for rect in rects1:
        h = rect.get_height()
        ax1.text(
            rect.get_x() + rect.get_width() / 2,
            h + 3,
            f"{h}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color="#1E3A8A",
        )
    for rect in rects2:
        h = rect.get_height()
        ax1.text(
            rect.get_x() + rect.get_width() / 2,
            h + 3,
            f"{h}",
            ha="center",
            va="bottom",
            fontsize=9,
            color="#475569",
        )

    ax1.set_xticks(x)
    ax1.set_xticklabels(metrics)
    ax1.set_ylabel("Jumlah Tiket / Menit")
    ax1.set_ylim(0, max(max(opt_vals), max(fcfs_vals)) * 1.2)
    ax1.set_title("(a) Komparasi Output Dataset Tangsel", pad=10)
    ax1.legend(loc="upper left", fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    categories = ["ServisGo\nOptimizer", "Baseline\nFCFS"]
    service_t = np.array(
        [opt_res["total_service_time"], fcfs_res["total_service_time"]]
    )
    travel_t = np.array([opt_res["total_travel_time"], fcfs_res["total_travel_time"]])
    idle_t = w_max - (service_t + travel_t)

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
            util_pct = (service_t[i] + travel_t[i]) / (w_max / 100)
            ax2.text(
                bx[i],
                w_max + 8,
                f"Buffer: {idle_t[i]} mnt ({util_pct:.1f}%)",
                ha="center",
                va="bottom",
                color="#1E293B",
                fontsize=7.8,
                fontweight="bold",
            )

    ax2.set_xticks(bx)
    ax2.set_xticklabels(categories)
    ax2.set_xlim(-0.55, 1.55)
    ax2.set_ylabel("Alokasi Kapasitas Shift (Menit)")
    ax2.set_ylim(0, w_max + 55)
    ax2.set_title(f"(b) Proporsi Utilisasi Shift (W_max = {w_max} mnt)", pad=10)
    ax2.legend(loc="lower right", fontsize=7.8, framealpha=0.95)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.savefig(IMAGES_DIR / "fig3_opt_vs_fcfs_metrics.png", dpi=300)
    plt.close()


def generate_fig4_scalability(bench_records: List[Dict[str, Any]]) -> None:
    """Gambar 4: Skalabilitas Komputasi CPU (Live Hardware) & Trade-off SLA."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.4), dpi=300)

    scen_labels = [r["short_label"] for r in bench_records]
    opt_cpu = [r["opt_ms"] for r in bench_records]
    bf_ms_0 = bench_records[0]["bf_ms"]

    sx = np.arange(len(scen_labels))
    ax1.plot(
        sx,
        opt_cpu,
        marker="o",
        linewidth=2.3,
        markersize=7,
        color="#2563EB",
        label="ServisGo Pipeline (Polinomial)",
    )

    if bf_ms_0 is not None:
        ax1.scatter(
            [0],
            [bf_ms_0],
            marker="D",
            s=65,
            color="#DC2626",
            zorder=5,
            label="Brute Force O(N!) [N > 10 Dilewati]",
        )
        if bf_ms_0 >= opt_cpu[0]:
            ax1.text(
                0,
                opt_cpu[0] * 0.58,
                f"Opt: {opt_cpu[0]:.2f} ms",
                ha="center",
                va="top",
                fontsize=7.8,
                fontweight="bold",
                color="#1E3A8A",
            )
            ax1.text(
                0,
                bf_ms_0 * 1.42,
                f"BF: {bf_ms_0:.2f} ms",
                ha="center",
                va="bottom",
                fontsize=7.6,
                fontweight="bold",
                color="#DC2626",
            )
        else:
            ax1.text(
                0,
                opt_cpu[0] * 1.45,
                f"Opt: {opt_cpu[0]:.2f} ms",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold",
                color="#1E3A8A",
            )
            ax1.text(
                0,
                bf_ms_0 * 0.58,
                f"BF: {bf_ms_0:.2f} ms",
                ha="center",
                va="top",
                fontsize=7.6,
                fontweight="bold",
                color="#DC2626",
            )

    ax1.axhline(
        1000,
        color="#64748B",
        linestyle="--",
        linewidth=1.1,
        label="Batas Respons Real-Time (1.000 ms)",
    )

    for i in range(1, len(opt_cpu)):
        offset_y = 1.42 if opt_cpu[i] < 450 else 0.58
        ax1.text(
            sx[i],
            opt_cpu[i] * offset_y,
            f"{opt_cpu[i]:.2f} ms",
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color="#1E3A8A",
        )

    ax1.set_yscale("log")
    ax1.set_xticks(sx)
    ax1.set_xticklabels(scen_labels)
    ax1.set_ylabel("Waktu Eksekusi CPU (ms, Skala Logaritmik)")
    y_min = min(opt_cpu[0], bf_ms_0 or opt_cpu[0]) * 0.30
    y_max = max(max(opt_cpu) * 3.2, 2600)
    ax1.set_ylim(y_min, y_max)
    ax1.set_title("(a) Skalabilitas Komputasi CPU (Seed = 42)", pad=10)
    ax1.legend(loc="upper left", fontsize=7.8)
    ax1.grid(True, which="major", linestyle="--", alpha=0.4)

    opt_trv = [r["opt_travel"] for r in bench_records]
    fcfs_trv = [r["fcfs_travel"] for r in bench_records]
    sla_pct = [r["sla_pct"] for r in bench_records]

    w2 = 0.33
    ax2.bar(sx - w2 / 2, opt_trv, w2, label="Travel ServisGo (mnt)", color="#2563EB")
    ax2.bar(sx + w2 / 2, fcfs_trv, w2, label="Travel FCFS (mnt)", color="#CBD5E1")
    ax2.set_xticks(sx)
    ax2.set_xticklabels(scen_labels)
    ax2.set_ylabel("Total Waktu Tempuh (Menit)", color="#1E3A8A")
    ax2.set_ylim(0, max(max(opt_trv), max(fcfs_trv)) * 1.2)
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
    ax2_twin.set_ylabel("Pemenuhan SLA Darurat (%)", color="#DC2626")
    ax2_twin.set_ylim(0, 122)

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(
        lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=7.4, framealpha=0.95
    )
    ax2.set_title("(b) Waktu Tempuh vs. SLA Darurat pada Kepadatan Tinggi", pad=10)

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
        res = evaluate_scenario(full_label, g, d, t_list, w_max, run_brute_force=run_bf)
        opt_ms = float(res["opt_time"].replace(" ms", ""))
        bf_ms = (
            float(res["bf_time"].replace(" ms", ""))
            if "ms" in res["bf_time"]
            else None
        )
        sla_pct = int(res["emergency_sla"].split("(")[1].replace("%)", ""))
        bench_records.append(
            {
                "scenario": full_label,
                "short_label": short_label,
                "bf_time": res["bf_time"],
                "bf_ms": bf_ms,
                "opt_time": res["opt_time"],
                "opt_ms": opt_ms,
                "opt_scheduled": res["opt_scheduled"],
                "fcfs_scheduled": res["fcfs_scheduled"],
                "opt_travel": res["opt_travel"],
                "fcfs_travel": res["fcfs_travel"],
                "travel_saving_pct": res["travel_saving_pct"],
                "emergency_sla": res["emergency_sla"],
                "sla_pct": sla_pct,
            }
        )

    # 3. Ekspor keempat grafik ke folder images/
    generate_fig1_graph_route(road_graph.adjacency_list, daily_tasks, trace)
    generate_fig2_gantt_timeline(trace, len(daily_tasks), shift_cfg.w_max)
    generate_fig3_opt_vs_fcfs(opt_res, fcfs_res, len(daily_tasks), shift_cfg.w_max)
    generate_fig4_scalability(bench_records)

    # 4. Simpan snapshot JSON & cetak rekap konsisten untuk tabel jurnal
    snapshot = {
        "hardware_env": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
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
        "scalability_benchmark_seed42": bench_records,
    }
    snapshot_path = RESULTS_DIR / "m1_benchmark_snapshot.json"
    with open(snapshot_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2)

    print("=" * 84)
    print(f"HARDWARE : {snapshot['hardware_env']['platform']} ({snapshot['hardware_env']['machine']})")
    print(f"PYTHON   : {snapshot['hardware_env']['python_version']}")
    print(f"TANGSEL  : {opt_res['elapsed_ms']:.4f} ms | Route: {' -> '.join(opt_res['route'])}")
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