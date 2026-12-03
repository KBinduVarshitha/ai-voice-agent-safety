import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from benchmark import run_benchmark


class BenchmarkTests(unittest.TestCase):
    def test_benchmark_capacity_invariant(self):
        metrics = run_benchmark(count=10000, workers=8)
        self.assertEqual(metrics["calls"], 10000)
        self.assertGreater(metrics["throughput_calls_per_second"], 0)
        self.assertEqual(metrics["allowed"] + metrics["blocked"], 10000)


if __name__ == "__main__":
    unittest.main()
