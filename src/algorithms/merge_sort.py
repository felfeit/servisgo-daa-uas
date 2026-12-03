from typing import List
from src.models import Task


def merge_sort_tasks(tasks: List[Task]) -> List[Task]:
    """
    Mengurutkan list objek Task menggunakan algoritma Merge Sort rekursif.

    Arguments for this function:
        tasks: Daftar pesanan pelanggan yang belum terurut.

    Returns:
        Daftar objek Task baru yang sudah terurut berdasarkan (-priority, deadline).
    """
    # Base case: list dengan 0 atau 1 elemen sudah dalam keadaan terurut
    if len(tasks) <= 1:
        return list(tasks)

    # Divide: pecah list menjadi dua bagian seimbang
    mid = len(tasks) // 2
    left_half = merge_sort_tasks(tasks[:mid])
    right_half = merge_sort_tasks(tasks[mid:])

    # Conquer: gabungkan kedua bagian secara terurut
    return _merge(left_half, right_half)


def _merge(left: List[Task], right: List[Task]) -> List[Task]:
    """
    Menggabungkan dua list Task terurut menjadi satu list terurut.

    Menggunakan operator '<=' pada kunci komparasi untuk menjamin sifat
    Stable Sort (pesanan dengan prioritas dan deadline identik tetap
    mempertahankan urutan kedatangan awal / FIFO).
    """
    merged: List[Task] = []
    i = 0
    j = 0

    while i < len(left) and j < len(right):
        # Kunci komparasi: -priority agar nilai 3 (Darurat) berada di depan 1 (Reguler)
        key_left = (-left[i].priority, left[i].deadline)
        key_right = (-right[j].priority, right[j].deadline)

        # Fix Bug #3 (TC-03): '<=' mempertahankan urutan relatif elemen bernilai kembar
        if key_left <= key_right:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    # Salin sisa elemen jika salah satu subarray lebih dulu habis
    while i < len(left):
        merged.append(left[i])
        i += 1

    while j < len(right):
        merged.append(right[j])
        j += 1

    return merged