"""Verify benchmark fairness cohorts, scorecard scoping, disclosures, and fib(34) labels."""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import benchmark_fairness as bf  # noqa: E402
import gen_blog_benchmark_section  # noqa: E402
import gen_llms  # noqa: E402


def _load_script(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


gen_benchmarks = _load_script("gen_benchmarks", "gen-benchmarks.py")
build_static = _load_script("build_static", "build-static.py")


class BenchmarkFairnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "www/benchmarks.json").read_text(encoding="utf-8"))
        cls.version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()

    def test_snapshot_cohort_classification_and_v2_behavior(self):
        self.assertEqual(bf.dataset_fairness_version(self.data), 2)
        benches = self.data["platforms"]["macos-arm64"]["benches"]
        counts = Counter(bf.classify_workload(b, fairness_version=2) for b in benches)
        self.assertEqual(counts["core"], 148)
        self.assertEqual(counts["crypto_stdlib"], 2)
        self.assertEqual(counts["micro"], 4)
        self.assertEqual(counts["concurrency"], 7)
        self.assertEqual(sum(counts.values()), 161)

        # In v1 datasets, AES is HW-asymmetric and fib is micro_folded.
        self.assertEqual(
            bf.classify_workload({"name": "aes128_encrypt", "category": "crypto"}, fairness_version=1),
            "crypto_hw_asym",
        )
        self.assertEqual(
            bf.classify_workload({"name": "fib", "category": "control"}, fairness_version=1),
            "micro_folded",
        )

        # In v2 datasets, software AES belongs in core unless explicitly marked otherwise,
        # while fib moves from micro_folded to micro.
        self.assertEqual(
            bf.classify_workload({"name": "aes128_encrypt", "category": "crypto"}, fairness_version=2),
            "core",
        )
        self.assertEqual(
            bf.classify_workload({"name": "fib", "category": "control"}, fairness_version=2),
            "micro",
        )
        self.assertEqual(
            bf.classify_workload(
                {"name": "crypto_aes_hw", "category": "crypto", "cohort": "crypto_hw_asym"},
                fairness_version=2,
            ),
            "crypto_hw_asym",
        )

    def test_dashboard_scorecard_defaults_to_core_and_includes_disclosures(self):
        benches = self.data["platforms"]["macos-arm64"]["benches"]
        fairness_version = bf.dataset_fairness_version(self.data)
        core = bf.compute_scope_metrics(benches, "core", fairness_version=fairness_version)
        all_suite = bf.compute_scope_metrics(benches, "all", fairness_version=fairness_version)
        for lang in ("en", "zh"):
            page = gen_benchmarks.render_page(self.data, lang)
            self.assertIn(f'{core["peers"]["c"]["geo"]:.3f}×', page)
            self.assertIn(f'{core["peers"]["rust"]["geo"]:.3f}×', page)
            self.assertIn(f'{all_suite["peers"]["c"]["geo"]:.3f}×', page)
            self.assertIn(f'{all_suite["peers"]["rust"]["geo"]:.3f}×', page)
            self.assertIn("selectBenchScorecardScope", page)
            self.assertIn('data-scope="core"', page)
            self.assertIn('data-scope="all"', page)
            self.assertIn("fib(34)", page)
            self.assertNotIn("fib 35", page)

            # Concurrency model pills & notes
            self.assertIn("thread_ring", page)
            self.assertIn("chan_ping", page)
            self.assertIn("std::thread", page)

            # Fairness v2 disclosures on AES, stdlib hashes, and microbenchmarks
            for name in ("aes128_encrypt", "fib", "loop_sum", "method_sum"):
                self.assertIn(f'id="workload-{name}"', page)
            self.assertIn("fairness v2", page)
            self.assertIn("sha256_chain", page)
            self.assertIn("md5_chain", page)

    def test_home_proof_metrics_use_core_cohort(self):
        benches = self.data["platforms"]["macos-arm64"]["benches"]
        core = bf.compute_scope_metrics(
            benches, "core", fairness_version=bf.dataset_fairness_version(self.data)
        )
        values = build_static.home_benchmark_values(self.data)
        self.assertEqual(values["bench_core_count"], str(core["count"]))
        self.assertEqual(values["bench_geo_c"], f'{core["peers"]["c"]["geo"]:.2f}')
        self.assertEqual(values["bench_geo_cpp"], f'{core["peers"]["cpp"]["geo"]:.2f}')
        self.assertEqual(values["bench_geo_rust"], f'{core["peers"]["rust"]["geo"]:.2f}')
        self.assertEqual(values["bench_peers_en"], "C, C++, Rust and Go")
        self.assertEqual(values["bench_peers_zh"], "C、C++、Rust、Go")

    def test_blog_section_separates_core_and_full_suite(self):
        benches = self.data["platforms"]["macos-arm64"]["benches"]
        fairness_version = bf.dataset_fairness_version(self.data)
        core = bf.compute_scope_metrics(benches, "core", fairness_version=fairness_version)
        all_suite = bf.compute_scope_metrics(benches, "all", fairness_version=fairness_version)
        for en in (True, False):
            html = gen_blog_benchmark_section.build_section(self.data, en)
            self.assertIn(f'{core["peers"]["c"]["geo"]:.3f}×', html)
            self.assertIn(f'{all_suite["peers"]["c"]["geo"]:.3f}×', html)
            self.assertIn("fairness v2", html)
            self.assertIn("std::thread", html)

    def test_llms_overview_discloses_core_and_total_cohorts(self):
        corpora = gen_llms.render_corpora(ROOT, self.version)
        llms_txt = corpora["llms.txt"]
        self.assertIn("148 Core Single-Threaded Isomorphic", llms_txt)
        self.assertIn("161 measured workload variants", llms_txt)
        self.assertNotIn("{{benchmark_", llms_txt)


if __name__ == "__main__":
    unittest.main()
