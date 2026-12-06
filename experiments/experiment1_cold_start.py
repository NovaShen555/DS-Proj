"""Stage 1 course experiment: sparse content similarity and exact Top-K.

Uses Python built-in containers for algorithm data and no numerical package.
The synthetic catalog is deterministic and matches the course specification.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import json
import math
import os
import platform
import random
import statistics
import sys
import time
import winreg
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "experiments" / "results"


class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def cpu_model() -> str:
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
    except OSError:
        return platform.processor() or "Unknown CPU"


def installed_ram_gb() -> float:
    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(status)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
    kernel.GlobalMemoryStatusEx.restype = wintypes.BOOL
    if not kernel.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError(ctypes.get_last_error())
    return status.ullTotalPhys / 1024**3


def process_memory_mb() -> dict[str, float]:
    """Read this process's current and peak working set on Windows."""
    counters = PROCESS_MEMORY_COUNTERS_EX()
    counters.cb = ctypes.sizeof(counters)
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    ok = psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return {"working_set_mb": counters.WorkingSetSize / 1024**2,
            "peak_working_set_mb": counters.PeakWorkingSetSize / 1024**2,
            "private_bytes_mb": counters.PrivateUsage / 1024**2}


def generate_catalog(n_items: int, dimensions: int, seed: int) -> list[tuple[int, ...]]:
    rng = random.Random(seed)
    catalog = []
    for _ in range(n_items):
        nnz = rng.randint(5, 10)
        catalog.append(tuple(sorted(rng.sample(range(dimensions), nnz))))
    return catalog


def intersection_size(a: tuple[int, ...], b: tuple[int, ...]) -> int:
    i = j = shared = 0
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            shared += 1
            i += 1
            j += 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return shared


def similarity(metric: str, a: tuple[int, ...], b: tuple[int, ...]) -> float:
    shared = intersection_size(a, b)
    if metric == "jaccard":
        union = len(a) + len(b) - shared
        return shared / union if union else 0.0
    if metric == "cosine":
        denom = math.sqrt(len(a) * len(b))
        return shared / denom if denom else 0.0
    raise ValueError(f"Unsupported metric: {metric}")


def full_sort(catalog: list[tuple[int, ...]], query_id: int, metric: str, k: int) -> list[tuple[int, float]]:
    query = catalog[query_id]
    scores = [(item_id, similarity(metric, query, item))
              for item_id, item in enumerate(catalog) if item_id != query_id]
    scores.sort(key=lambda pair: (-pair[1], pair[0]))
    return scores[:k]


def _heap_push(heap: list[tuple[float, int, int]], value: tuple[float, int, int]) -> None:
    """Insert into a min-heap implemented only with a Python list."""
    index = len(heap)
    heap.append(value)
    while index:
        parent = (index - 1) // 2
        if heap[parent] <= value:
            break
        heap[index] = heap[parent]
        index = parent
    heap[index] = value


def _heap_replace_min(heap: list[tuple[float, int, int]], value: tuple[float, int, int]) -> None:
    """Replace the least preferred candidate and restore the min-heap."""
    heap[0] = value
    index = 0
    size = len(heap)
    while True:
        left = index * 2 + 1
        if left >= size:
            break
        right = left + 1
        child = right if right < size and heap[right] < heap[left] else left
        if heap[index] <= heap[child]:
            break
        heap[index], heap[child] = heap[child], heap[index]
        index = child


def heap_top_k(catalog: list[tuple[int, ...]], query_id: int, metric: str, k: int) -> list[tuple[int, float]]:
    """Keep only the best k candidates; priority breaks ties by lower item id."""
    query = catalog[query_id]
    heap: list[tuple[float, int, int]] = []
    for item_id, item in enumerate(catalog):
        if item_id == query_id:
            continue
        score = similarity(metric, query, item)
        candidate = (score, -item_id, item_id)
        if len(heap) < k:
            _heap_push(heap, candidate)
        elif candidate[:2] > heap[0][:2]:
            _heap_replace_min(heap, candidate)
    return [(item_id, score) for score, _, item_id in
            sorted(heap, key=lambda entry: (-entry[0], entry[2]))]


def run_self_checks() -> list[dict[str, object]]:
    checks: list[dict[str, object]] = []
    a, b, disjoint, empty = (0, 1, 2), (1, 2, 3), (8, 9), ()
    checks.append({"case": "known overlap", "jaccard": similarity("jaccard", a, b),
                   "cosine": similarity("cosine", a, b),
                   "passed": math.isclose(similarity("jaccard", a, b), .5) and
                             math.isclose(similarity("cosine", a, b), 2 / 3)})
    checks.append({"case": "disjoint vectors", "jaccard": similarity("jaccard", a, disjoint),
                   "cosine": similarity("cosine", a, disjoint),
                   "passed": similarity("jaccard", a, disjoint) == 0 and
                             similarity("cosine", a, disjoint) == 0})
    checks.append({"case": "zero vector", "jaccard": similarity("jaccard", empty, empty),
                   "cosine": similarity("cosine", empty, a),
                   "passed": similarity("jaccard", empty, empty) == 0 and
                             similarity("cosine", empty, a) == 0})
    fixture = [(0, 1), (0, 1), (1, 2), (2, 3), (0, 3), (0, 1)]
    exact = full_sort(fixture, 0, "jaccard", 3)
    checks.append({"case": "self exclusion and stable ties", "top_k": exact,
                   "passed": all(item_id != 0 for item_id, _ in exact) and
                             [item_id for item_id, _ in exact] == [1, 5, 2]})
    for metric in ("jaccard", "cosine"):
        exact = full_sort(fixture, 0, metric, 3)
        optimized = heap_top_k(fixture, 0, metric, 3)
        checks.append({"case": f"heap equals full sort ({metric})", "top_k": optimized,
                       "passed": exact == optimized})
    if not all(bool(row["passed"]) for row in checks):
        raise AssertionError(f"Self-check failure: {checks}")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", type=int, default=100_000)
    parser.add_argument("--dimensions", type=int, default=50)
    parser.add_argument("--k", type=int, default=10)
    parser.add_argument("--queries", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=20261001)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    if args.items < 2 or args.dimensions < 10 or args.k < 1 or args.k >= args.items:
        parser.error("items >= 2, dimensions >= 10, and 1 <= k < items are required")

    checks = run_self_checks()
    memory_before = process_memory_mb()
    catalog = generate_catalog(args.items, args.dimensions, args.seed)
    memory_after = process_memory_mb()
    nnz = [len(item) for item in catalog]
    query_ids = sorted({round(i * (args.items - 1) / max(1, args.queries - 1))
                        for i in range(args.queries)})
    rows: list[dict[str, object]] = []
    query_summaries = []
    for metric in ("jaccard", "cosine"):
        for query_id in query_ids:
            reference = full_sort(catalog, query_id, metric, args.k)
            heap_result = heap_top_k(catalog, query_id, metric, args.k)
            if reference != heap_result:
                raise AssertionError(f"Top-K mismatch for {metric}, query {query_id}")
            metric_row = {"metric": metric, "query_id": query_id,
                          "top_k_ids": [item for item, _ in reference],
                          "top_k_scores": [score for _, score in reference]}
            for method, function in (("full_sort", full_sort), ("bounded_heap", heap_top_k)):
                times = []
                for _ in range(args.repeats):
                    start = time.perf_counter()
                    result = function(catalog, query_id, metric, args.k)
                    times.append((time.perf_counter() - start) * 1000)
                    if result != reference:
                        raise AssertionError(f"Repeat mismatch for {metric}, query {query_id}, {method}")
                row = {"metric": metric, "query_id": query_id, "method": method,
                       "latency_ms_runs": times, "median_latency_ms": statistics.median(times),
                       "exact_top_k_match": True, "recall_at_10": 1.0}
                rows.append(row)
                metric_row[method + "_median_ms"] = row["median_latency_ms"]
            query_summaries.append(metric_row)

    memory_after_experiments = process_memory_mb()
    medians = {}
    for metric in ("jaccard", "cosine"):
        for method in ("full_sort", "bounded_heap"):
            values = [float(row["median_latency_ms"]) for row in rows
                      if row["metric"] == metric and row["method"] == method]
            medians[f"{metric}_{method}_median_ms"] = statistics.median(values)
    medians["bounded_heap_speedup_vs_full_sort_jaccard"] = (
        medians["jaccard_full_sort_median_ms"] / medians["jaccard_bounded_heap_median_ms"])
    medians["bounded_heap_speedup_vs_full_sort_cosine"] = (
        medians["cosine_full_sort_median_ms"] / medians["cosine_bounded_heap_median_ms"])

    result = {
        "experiment": "stage1_cold_start_content_recall",
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"platform": sys.platform, "python": sys.version.split()[0],
                        "cpu": cpu_model(), "logical_cpus": os.cpu_count(),
                        "ram_gb_installed": installed_ram_gb(),
                        "measurement": "perf_counter; process working set via Windows PSAPI"},
        "configuration": {"items": args.items, "dimensions": args.dimensions,
                           "nnz_min": min(nnz), "nnz_max": max(nnz),
                           "nnz_mean": statistics.mean(nnz), "density_mean": statistics.mean(nnz) / args.dimensions,
                           "k": args.k, "queries": query_ids, "repeats_per_query_method": args.repeats,
                           "random_seed": args.seed, "storage": "list of tuples of sorted integer dimension IDs",
                           "top_k_structure": "manually implemented binary min-heap using a list",
                           "algorithm_dependencies": "Python standard library only; no heapq or numerical packages"},
        "memory": {"before_catalog": memory_before, "after_catalog": memory_after,
                   "catalog_working_set_delta_mb": memory_after["working_set_mb"] - memory_before["working_set_mb"],
                   "after_experiments": memory_after_experiments, "limit_mb": 8192},
        "correctness_checks": checks,
        "aggregate": medians,
        "query_results": query_summaries,
        "measurements": rows,
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "stage1_cold_start_results.json"
    csv_path = args.output_dir / "stage1_cold_start_measurements.csv"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"json": str(json_path), "csv": str(csv_path),
                      "aggregate": medians, "memory": result["memory"],
                      "checks_passed": len(checks)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
