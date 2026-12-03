import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple, Union


@dataclass
class Task:
    """Merepresentasikan satu tiket pesanan layanan teknisi home service."""

    id: str
    node: str
    service_name: str
    duration: int
    deadline: int
    priority: int  # 1 = Reguler, 2 = Penting, 3 = Darurat

    def __post_init__(self) -> None:
        if not self.id or not self.node:
            raise ValueError("ID tugas dan ID simpul lokasi tidak boleh kosong.")
        if self.duration <= 0:
            raise ValueError(
                f"Durasi servis tugas '{self.id}' harus lebih besar dari 0 menit."
            )
        if self.deadline <= 0:
            raise ValueError(
                f"Deadline tugas '{self.id}' harus lebih besar dari 0 menit."
            )
        if self.priority not in (1, 2, 3):
            raise ValueError(
                f"Prioritas tugas '{self.id}' harus bernilai 1 (Reguler), 2 (Penting), atau 3 (Darurat)."
            )

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Task":
        """Membuat objek Task dari dictionary hasil parsing JSON."""
        return cls(
            id=str(data["id"]),
            node=str(data["node"]),
            service_name=str(data.get("service_name", "Layanan Umum")),
            duration=int(data["duration"]),
            deadline=int(data["deadline"]),
            priority=int(data["priority"]),
        )


@dataclass
class ShiftConfig:
    """Merepresentasikan konfigurasi shift kerja harian dan titik Depot."""

    shift_name: str
    depot: str
    w_max: int  # Kapasitas total jam kerja dalam menit (misal: 240 atau 480)

    def __post_init__(self) -> None:
        if not self.depot:
            raise ValueError("Simpul Depot tidak boleh kosong.")
        if self.w_max <= 0:
            raise ValueError(
                f"Kapasitas jam kerja (w_max) harus lebih besar dari 0, diterima: {self.w_max}."
            )

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShiftConfig":
        """Membuat objek ShiftConfig dari dictionary hasil parsing JSON."""
        return cls(
            shift_name=str(data.get("shift_name", "Shift Operasional")),
            depot=str(data["depot"]),
            w_max=int(data["w_max"]),
        )


@dataclass
class RoadGraph:
    """Merepresentasikan graf jaringan jalan raya berbobot non-negatif."""

    nodes: Dict[str, str]
    adjacency_list: Dict[str, List[Tuple[str, int]]]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.adjacency_list:
            raise ValueError("Adjacency list graf jalan raya tidak boleh kosong.")

        for u, neighbors in self.adjacency_list.items():
            for edge in neighbors:
                v, weight = str(edge[0]), int(edge[1])
                if weight < 0:
                    raise ValueError(
                        f"Bobot jalan tidak boleh negatif: sisi ({u} -> {v}) bernilai {weight}."
                    )

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RoadGraph":
        """Membuat objek RoadGraph dari dictionary hasil parsing JSON."""
        raw_adj = data.get("adjacency_list", {})
        parsed_adj: Dict[str, List[Tuple[str, int]]] = {
            str(u): [(str(edge[0]), int(edge[1])) for edge in neighbors]
            for u, neighbors in raw_adj.items()
        }
        return cls(
            nodes={str(k): str(v) for k, v in data.get("nodes", {}).items()},
            adjacency_list=parsed_adj,
            metadata=dict(data.get("metadata", {})),
        )


def load_graph_from_json(filepath: Union[str, Path]) -> RoadGraph:
    """Membaca dan memvalidasi file JSON graf jaringan jalan."""
    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)
    return RoadGraph.from_dict(data)


def load_tasks_from_json(filepath: Union[str, Path]) -> Tuple[ShiftConfig, List[Task]]:
    """Membaca dan memvalidasi file JSON konfigurasi shift beserta antrean pesanan."""
    with open(filepath, "r", encoding="utf-8") as file:
        data = json.load(file)
    config = ShiftConfig.from_dict(data["shift_config"])
    tasks = [Task.from_dict(item) for item in data.get("tasks", [])]
    return config, tasks