import heapq
from typing import Dict, Iterable, List, Sequence, Tuple, Union

# Tipe data untuk Adjacency List: {"N01": [("N02", 10), ("N08", 14)], ...}
Edge = Union[Tuple[str, int], Sequence[Union[str, int]]]
AdjacencyList = Dict[str, List[Edge]]


def dijkstra_shortest_path(graph: AdjacencyList, source: str) -> Dict[str, float]:
    """
    Mencari waktu tempuh terpendek dari simpul `source` ke semua simpul di `graph`.
    Arguments for this function:
        graph: Representasi graf jalan raya dalam bentuk adjacency list.
        source: ID simpul awal pencarian.

    Returns:
        Dictionary berisi jarak terpendek {target_node: min_travel_time}.
        Simpul yang tidak terjangkau bernilai float('inf').

    Raises:
        ValueError: Jika `source` tidak ditemukan dalam graf atau terdapat bobot negatif.
    """
    if source not in graph:
        raise ValueError(f"Simpul asal '{source}' tidak ditemukan di dalam graf.")

    # Inisialisasi jarak seluruh simpul dengan tak hingga (infinity)
    distances: Dict[str, float] = {vertex: float("inf") for vertex in graph}
    distances[source] = 0.0

    # Priority Queue (Min-Heap) menyimpan tuple: (akumulasi_waktu_tempuh, id_simpul)
    min_heap: List[Tuple[float, str]] = [(0.0, source)]

    while min_heap:
        curr_dist, u = heapq.heappop(min_heap)

        # Lewati entri usang (stale entry) jika sudah ditemukan jalur yang lebih pendek
        if curr_dist > distances[u]:
            continue

        # Edge relaxation ke seluruh tetangga simpul u
        for neighbor in graph.get(u, []):
            v, weight = str(neighbor[0]), int(neighbor[1])

            if weight < 0:
                raise ValueError(
                    f"Bobot jalan tidak boleh negatif: sisi ({u} -> {v}) bernilai {weight}."
                )

            # Pastikan simpul tetangga terdaftar di tabel jarak meski tidak punya sisi keluar
            if v not in distances:
                distances[v] = float("inf")

            new_dist = curr_dist + weight
            if new_dist < distances[v]:
                distances[v] = new_dist
                heapq.heappush(min_heap, (new_dist, v))

    return distances


def build_distance_matrix(graph: AdjacencyList, active_nodes: Iterable[str]) -> Dict[str, Dict[str, float]]:
    """
    Membangun matriks waktu tempuh terpendek khusus untuk K simpul aktif
    (Depot + lokasi pelanggan) agar tidak perlu menghitung seluruh peta kota.

    Arguments for this function:
        graph: Representasi graf jaringan jalan raya.
        active_nodes: Kumpulan ID simpul unik yang terlibat dalam jadwal.

    Returns:
        Matriks jarak berbentuk 2D dalam bentuk nested dictionary: dist_matrix[asal][tujuan].
    """
    unique_nodes = list(dict.fromkeys(active_nodes))
    dist_matrix: Dict[str, Dict[str, float]] = {}

    for source in unique_nodes:
        if source in graph:
            dist_matrix[source] = dijkstra_shortest_path(graph, source)
        else:
            # Jika simpul pelanggan terisolasi/tidak ada di graf (edge case TC-07)
            dist_matrix[source] = {target: float("inf") for target in unique_nodes}
            dist_matrix[source][source] = 0.0

    return dist_matrix