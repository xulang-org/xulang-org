"""Shared fairness classification, cohort aggregation, and model-disclosure helpers."""
from __future__ import annotations

import math

LEGACY_AES_WORKLOADS = frozenset({
    "aes128_encrypt", "aes128_decrypt", "aes128_key_setup",
    "aes192_encrypt", "aes192_decrypt", "aes192_key_setup",
    "aes256_encrypt", "aes256_decrypt", "aes256_key_setup",
})

STDLIB_CRYPTO_WORKLOADS = frozenset({"sha256_chain", "md5_chain"})

MICRO_WORKLOADS = frozenset({"startup", "fib", "loop_sum", "method_sum"})

CONCURRENCY_MODEL_META: dict[str, dict] = {
    "chan_ping": {
        "xu_en": "M:N coroutines + chan",
        "xu_zh": "M:N 协作式微协程 + chan",
        "go_en": "M:N goroutines + chan (same model)",
        "go_zh": "M:N goroutine + chan（同模型）",
        "rust_en": "std::thread OS thread + sync_channel (cross-model)",
        "rust_zh": "OS std::thread + sync_channel（跨模型参照）",
        "c_en": None,
        "c_zh": None,
        "cpp_en": "std::thread OS thread + mutex/condvar channel (cross-model)",
        "cpp_zh": "OS std::thread + mutex/condvar 通道（跨模型参照）",
    },
    "http_concurrent": {
        "xu_en": "M:N coroutines + net/http",
        "xu_zh": "M:N 协作式微协程 + net/http",
        "go_en": "M:N goroutines + net/http (same model)",
        "go_zh": "M:N goroutine + net/http（同模型）",
        "rust_en": "std::thread OS threads + TcpListener (cross-model)",
        "rust_zh": "OS std::thread + TcpListener（跨模型参照）",
        "c_en": None,
        "c_zh": None,
        "cpp_en": "std::thread OS threads + POSIX/Winsock2 TCP server (cross-model)",
        "cpp_zh": "OS std::thread + POSIX/Winsock2 TCP 服务（跨模型参照）",
    },
    "thread_ring": {
        "xu_en": "503 M:N cooperative coroutines + chan",
        "xu_zh": "503 个 M:N 协作式微协程 + chan",
        "go_en": "503 M:N goroutines + chan (same model)",
        "go_zh": "503 个 M:N goroutine + chan（同模型）",
        "rust_en": "503 OS std::thread + sync_channel (cross-model)",
        "rust_zh": "503 个 OS std::thread + sync_channel（跨模型参照）",
        "c_en": "503 OS pthreads/Win32 threads + condvar (cross-model)",
        "c_zh": "503 个 OS pthreads/Win32 线程（跨模型参照）",
        "cpp_en": "503 OS std::thread + mutex/condvar (cross-model)",
        "cpp_zh": "503 个 OS std::thread + mutex/condvar（跨模型参照）",
    },
    "skynet": {
        "xu_en": "10-ary M:N coroutine fan-out + chan",
        "xu_zh": "10 叉树 M:N 协程扇出 + chan",
        "go_en": "10-ary goroutine fan-out + chan (same model)",
        "go_zh": "10 叉树 goroutine 扇出 + chan（同模型）",
        "rust_en": "Fixed OS thread pool + work-stealing queue (cross-model)",
        "rust_zh": "固定 OS 线程池 + 工作窃取队列（跨模型参照）",
        "c_en": None,
        "c_zh": None,
        "cpp_en": "Fixed OS std::thread pool + atomic task tree (cross-model)",
        "cpp_zh": "固定 OS std::thread 线程池 + 原子任务树（跨模型参照）",
    },
    "parallel_mapreduce": {
        "xu_en": "8 M:N coroutine workers + chan",
        "xu_zh": "8 个 M:N 协程 worker + chan",
        "go_en": "8 goroutine workers + chan (same model)",
        "go_zh": "8 个 goroutine worker + chan（同模型）",
        "rust_en": "8 OS std::thread workers + sync_channel (cross-model)",
        "rust_zh": "8 个 OS std::thread worker（跨模型参照）",
        "c_en": None,
        "c_zh": None,
        "cpp_en": "8 OS std::thread workers + bounded channel (cross-model)",
        "cpp_zh": "8 个 OS std::thread worker + 有界通道（跨模型参照）",
    },
    "onebrc_parallel": {
        "xu_en": "8 M:N coroutine workers + chan",
        "xu_zh": "8 个 M:N 协程 worker + chan",
        "go_en": "8 goroutine workers + chan (same model)",
        "go_zh": "8 个 goroutine worker + chan（同模型）",
        "rust_en": "8 OS std::thread workers + sync_channel (cross-model)",
        "rust_zh": "8 个 OS std::thread worker（跨模型参照）",
        "c_en": "8 OS pthreads/Win32 threads (cross-model)",
        "c_zh": "8 个 OS pthreads/Win32 线程（跨模型参照）",
        "cpp_en": "8 OS std::thread workers + ring queue (cross-model)",
        "cpp_zh": "8 个 OS std::thread worker + 环形队列（跨模型参照）",
    },
    "resp_kv_concurrent": {
        "xu_en": "8 M:N coroutine workers + chan",
        "xu_zh": "8 个 M:N 协程 worker + chan",
        "go_en": "8 goroutine workers + chan (same model)",
        "go_zh": "8 个 goroutine worker + chan（同模型）",
        "rust_en": "8 OS std::thread workers + sync_channel (cross-model)",
        "rust_zh": "8 个 OS std::thread worker（跨模型参照）",
        "c_en": "8 OS pthreads/Win32 threads (cross-model)",
        "c_zh": "8 个 OS pthreads/Win32 线程（跨模型参照）",
        "cpp_en": "8 OS std::thread workers + ring queue (cross-model)",
        "cpp_zh": "8 个 OS std::thread worker + 环形队列（跨模型参照）",
    },
}


def _positive(val: object) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(val)
        and val > 0
    )


def geomean(values: list[float]) -> float | None:
    pos = [float(v) for v in values if _positive(v)]
    if not pos:
        return None
    return math.exp(sum(math.log(v) for v in pos) / len(pos))


def dataset_fairness_version(data_or_meta: dict) -> int:
    if not isinstance(data_or_meta, dict):
        return 1
    meta = data_or_meta.get("metadata") if "metadata" in data_or_meta else data_or_meta
    if isinstance(meta, dict) and isinstance(meta.get("suite_fairness_version"), int):
        return int(meta["suite_fairness_version"])
    platforms = data_or_meta.get("platforms")
    if isinstance(platforms, dict):
        for pdata in platforms.values():
            if not isinstance(pdata, dict):
                continue
            pmeta = pdata.get("metadata")
            if isinstance(pmeta, dict) and isinstance(pmeta.get("suite_fairness_version"), int):
                return int(pmeta["suite_fairness_version"])
            for row in pdata.get("benches", []):
                if isinstance(row, dict) and row.get("cohort"):
                    return 2
    for row in data_or_meta.get("benches", []):
        if isinstance(row, dict) and row.get("cohort"):
            return 2
    return 1


def classify_workload(bench: dict, fairness_version: int = 1) -> str:
    explicit = bench.get("cohort")
    if isinstance(explicit, str) and explicit:
        return explicit
    name = bench.get("name", "")
    category = bench.get("category", "")
    if category == "concurrency":
        return "concurrency"
    if fairness_version < 2 and name in LEGACY_AES_WORKLOADS:
        return "crypto_hw_asym"
    if name in STDLIB_CRYPTO_WORKLOADS:
        return "crypto_stdlib"
    if name in MICRO_WORKLOADS:
        return "micro_folded" if fairness_version < 2 else "micro"
    return "core"


def is_core_workload(bench: dict, fairness_version: int = 1) -> bool:
    return classify_workload(bench, fairness_version) == "core"


def compute_scope_metrics(benches: list[dict], scope: str, fairness_version: int = 1) -> dict:
    if scope == "core":
        selected = [b for b in benches if is_core_workload(b, fairness_version)]
    elif scope == "concurrency":
        selected = [b for b in benches if classify_workload(b, fairness_version) == "concurrency"]
    else:
        selected = list(benches)

    ok_count = sum(
        1 for b in selected
        if isinstance(b, dict) and b.get("xu_status", "ok") == "ok" and _positive(b.get("xu_wall_ms"))
    )
    peers: dict[str, dict] = {}
    for peer in ("c", "cpp", "rust", "go"):
        key = f"ratio_vs_{peer}"
        ratios = [float(b[key]) for b in selected if isinstance(b, dict) and _positive(b.get(key))]
        peers[peer] = {
            "geo": geomean(ratios),
            "wins": sum(1 for r in ratios if r <= 1.0),
            "compared": len(ratios),
        }
    return {
        "count": len(selected),
        "ok_count": ok_count,
        "peers": peers,
    }


def workload_disclosure(bench: dict, fairness_version: int, en: bool) -> dict | None:
    name = bench.get("name", "")
    cohort = classify_workload(bench, fairness_version)

    if cohort == "crypto_hw_asym":
        if name.endswith("_key_setup"):
            return {
                "kind": "crypto_hw_asym",
                "badge": "0.18.2 Static vs Dynamic S-Box" if en else "0.18.2 静态 vs 动态 S-Box 差异",
                "note": (
                    "In the 0.18.2 snapshot, Xu #crypto/aes uses static S-box tables while peer ports rebuild S-boxes in software per cipher; excluded from the Core Single-Threaded cohort (remediated to symmetric software in the updated bench suite)."
                    if en else
                    "0.18.2 快照中 Xu #crypto/aes 使用静态 S-Box 表，而对照语言每次构造均动态生成 S-Box；本项不计入「单线程同构核心」均值（bench 上游已整改回对称纯软件实现）。"
                ),
            }
        return {
            "kind": "crypto_hw_asym",
            "badge": "0.18.2 HW AES vs SW Lookup" if en else "0.18.2 硬件 AES vs 纯软件查表",
            "note": (
                "In the 0.18.2 snapshot, Xu #crypto/aes invokes hardware AES-NI / ARMv8 Crypto instructions while C/Rust/Go/Swift peers run pure-software byte lookup tables; excluded from the Core Single-Threaded cohort (split into symmetric SW vs stdlib HW in the updated bench suite)."
                if en else
                "0.18.2 快照中 Xu #crypto/aes 调用硬件 AES-NI / ARMv8 Crypto 指令，而 C/Rust/Go/Swift 对照为纯软件字节查表实现（产生 5–28× 软硬件差距）；本项不计入「单线程同构核心」均值（bench 上游已拆分为对称纯软件与 stdlib 硬件两轨）。"
            ),
        }

    if cohort == "crypto_stdlib":
        return {
            "kind": "crypto_stdlib",
            "badge": "Stdlib Crypto Path" if en else "标准库密码路径差异",
            "note": (
                "Uses language standard-library or platform crypto implementations (SHA-256 uses hardware instructions on ARM64); excluded from the Core Single-Threaded cohort."
                if en else
                "调用各语言标准库或平台密码学实现（如 ARM64 上 SHA-256 使用硬件指令），各语言底层路径存在差异；本项不计入「单线程同构核心」均值。"
            ),
        }

    if cohort == "micro_folded":
        if name == "fib":
            return {
                "kind": "micro_folded",
                "badge": "0.18.2 O(log n) Fast Doubling" if en else "0.18.2 快照折叠为 O(log n)",
                "note": (
                    "In the 0.18.2 snapshot, Xu's opt_recurrence pass rewrote naive binary fib(34) into O(log n) 7-step fast doubling; excluded from the Core Single-Threaded cohort (anti-folding runtime bounds added in the updated bench suite)."
                    if en else
                    "0.18.2 快照中 Xu 优化器（opt_recurrence）将双递归 fib(34) 重写为 O(log n) 快速倍增；本项不计入「单线程同构核心」均值（bench 上游已添加防折叠运行时上界）。"
                ),
            }
        if name in ("loop_sum", "method_sum"):
            return {
                "kind": "micro_folded",
                "badge": "0.18.2 O(1) Periodic Fold" if en else "0.18.2 快照周期循环折叠",
                "note": (
                    f"In the 0.18.2 snapshot, Xu's opt_periodic pass folded {name}'s constant-bound bitwise reduction to O(1); excluded from the Core Single-Threaded cohort (anti-folding runtime bounds added in the updated bench suite)."
                    if en else
                    f"0.18.2 快照中 Xu 优化器（opt_periodic）将 {name} 的常量上界按位归约循环折叠为 O(1) 闭式；本项不计入「单线程同构核心」均值（bench 上游已添加防折叠运行时上界）。"
                ),
            }
        return {
            "kind": "micro_folded",
            "badge": "Process Startup Micro" if en else "进程冷启动微基准",
            "note": (
                "Measures empty-process launch overhead rather than compute throughput; excluded from the Core Single-Threaded cohort."
                if en else
                "度量空进程冷启动开销而非计算吞吐；本项不计入「单线程同构核心」均值。"
            ),
        }

    if cohort == "micro":
        return {
            "kind": "micro",
            "badge": "Microbenchmark" if en else "微基准隔离项",
            "note": (
                "Microbenchmark / process-startup cell kept separate from the Core Single-Threaded cohort."
                if en else
                "进程冷启动或微基准项，与「单线程同构核心」口径分开统计。"
            ),
        }

    if cohort == "concurrency":
        meta = CONCURRENCY_MODEL_META.get(name, {})
        has_c = _positive(bench.get("c_wall_ms"))
        models = [
            ("Xu", meta.get("xu_en" if en else "xu_zh") or ("M:N coroutines" if en else "M:N 微协程"), "same"),
            ("Go", meta.get("go_en" if en else "go_zh") or ("goroutines (same model)" if en else "goroutine（同模型）"), "same"),
            ("Rust", meta.get("rust_en" if en else "rust_zh") or ("OS threads (cross-model)" if en else "OS 线程（跨模型）"), "cross"),
        ]
        c_desc = meta.get("c_en" if en else "c_zh")
        if has_c and c_desc:
            models.append(("C", c_desc, "cross"))
        if not has_c and c_desc is None:
            if fairness_version >= 2:
                c_note = (
                    "No C measurements for this workload."
                    if en else
                    "本项暂无 C 实测数据。"
                )
            else:
                c_note = (
                    "No C measurements in 0.18.2."
                    if en else
                    "0.18.2 暂无 C 实测数据。"
                )
        elif not has_c:
            if fairness_version >= 2:
                c_note = (
                    "No C measurements for this workload."
                    if en else
                    "本项暂无 C 实测数据。"
                )
            else:
                c_note = (
                    "0.18.2 published snapshot has no C measurements."
                    if en else
                    "0.18.2 已发布快照暂无 C 实测数据。"
                )
        else:
            c_note = ""
        note = (
            f"Xu cooperative M:N coroutines vs Go goroutines (same scheduler model) and Rust OS std::thread / thread pool (cross-model reference). {c_note} Excluded from the Core Single-Threaded cohort."
            if en else
            f"Xu 协作式 M:N 微协程对比 Go goroutine（同为协程模型）与 Rust OS std::thread / 线程池（跨模型参照）。{c_note} 本项不计入「单线程同构核心」均值。"
        ).strip()
        return {
            "kind": "concurrency",
            "badge": "M:N Coroutines vs OS Threads" if en else "协作式微协程 vs OS 线程",
            "note": note,
            "models": models,
        }

    return None
