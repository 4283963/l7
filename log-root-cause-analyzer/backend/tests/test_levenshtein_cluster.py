"""LevenshteinCluster 单元测试。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from log_parser.levenshtein_cluster import LevenshteinCluster, LogTemplate


class TestLevenshteinCluster(unittest.TestCase):
    """Levenshtein 聚类器测试类。"""

    def setUp(self) -> None:
        self.cluster = LevenshteinCluster(
            threshold=0.7,
            max_templates=100,
            min_cluster_size=1,
        )

    def test_add_single_log(self) -> None:
        template, is_new = self.cluster.add_log("user logged in from 192.168.1.100")
        self.assertIsNotNone(template)
        self.assertTrue(is_new)
        self.assertEqual(template.template, "user logged in from 192.168.1.100")

    def test_add_similar_log(self) -> None:
        self.cluster.add_log("user logged in from 192.168.1.100")
        template, is_new = self.cluster.add_log("user logged in from 192.168.1.101")

        self.assertIsNotNone(template)
        self.assertFalse(is_new)
        self.assertEqual(template.count, 2)

    def test_add_different_log(self) -> None:
        self.cluster.add_log("user logged in from 192.168.1.100")
        template, is_new = self.cluster.add_log("database connection timeout")

        self.assertIsNotNone(template)
        self.assertTrue(is_new)

    def test_template_update(self) -> None:
        self.cluster.add_log("user alice logged in successfully")
        template, _ = self.cluster.add_log("user bob logged in successfully")

        self.assertIn("<*>", template.template)
        self.assertEqual(template.count, 2)

    def test_empty_log(self) -> None:
        template, is_new = self.cluster.add_log("")
        self.assertIsNone(template)
        self.assertFalse(is_new)

    def test_max_templates(self) -> None:
        cluster = LevenshteinCluster(threshold=0.5, max_templates=3)
        for i in range(10):
            cluster.add_log(f"unique log message {i}")

        self.assertLessEqual(len(cluster.templates), 3)

    def test_invalid_threshold(self) -> None:
        with self.assertRaises(ValueError):
            LevenshteinCluster(threshold=0)
        with self.assertRaises(ValueError):
            LevenshteinCluster(threshold=1.5)

    def test_get_significant_templates(self) -> None:
        cluster = LevenshteinCluster(threshold=0.5, min_cluster_size=2)
        cluster.add_log("user alice logged in")
        cluster.add_log("user bob logged in")
        cluster.add_log("completely different message")

        significant = cluster.get_significant_templates()
        self.assertEqual(len(significant), 1)

    def test_get_stats(self) -> None:
        self.cluster.add_log("message one")
        self.cluster.add_log("message two")

        stats = self.cluster.get_template_stats()
        self.assertEqual(stats["total_templates"], 1)
        self.assertEqual(stats["total_logs_processed"], 2)

    def test_clear(self) -> None:
        self.cluster.add_log("message one")
        self.cluster.clear()
        self.assertEqual(len(self.cluster.templates), 0)

    def test_lcs_similarity(self) -> None:
        sim = self.cluster._similarity(
            "user <*> logged in",
            "user alice logged in"
        )
        self.assertGreater(sim, 0.5)

    def test_lcs_length(self) -> None:
        tokens1 = ["user", "logged", "in"]
        tokens2 = ["user", "bob", "logged", "in"]
        lcs = LevenshteinCluster._lcs_length(tokens1, tokens2)
        self.assertEqual(lcs, 3)


if __name__ == "__main__":
    unittest.main()
