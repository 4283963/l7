"""LogTemplateMiner 单元测试。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from log_parser.template_miner import LogTemplateMiner


class TestLogTemplateMiner(unittest.TestCase):
    """日志模板挖掘器测试类。"""

    def setUp(self) -> None:
        self.miner = LogTemplateMiner(
            similarity_threshold=0.7,
            max_templates=100,
            min_cluster_size=2,
            preprocess_config={
                "lowercase": True,
                "remove_numbers": True,
                "replace_uuids": True,
                "replace_ips": True,
            },
        )

    def test_process_single_log(self) -> None:
        template, is_new = self.miner.process_log(
            "2024-01-15 10:30:25 ERROR order-service: Order ORD-12345 failed",
            service="order-service"
        )
        self.assertIsNotNone(template)
        self.assertTrue(is_new)

    def test_process_similar_logs(self) -> None:
        logs = [
            "2024-01-15 10:30:25 INFO order-service: Order ORD-12345 created for user a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "2024-01-15 10:31:25 INFO order-service: Order ORD-12346 created for user b2c3d4e5-f6a7-8901-bcde-f12345678901",
            "2024-01-15 10:32:25 INFO order-service: Order ORD-12347 created for user c3d4e5f6-a7b8-9012-cdef-123456789012",
        ]

        for log in logs:
            self.miner.process_log(log, service="order-service")

        stats = self.miner.get_stats()
        self.assertEqual(stats["total_logs_processed"], 3)

    def test_process_different_logs(self) -> None:
        logs = [
            "INFO: User logged in from 192.168.1.100",
            "ERROR: Database connection timeout after 5000ms",
            "WARN: Cache miss for key order:12345",
        ]

        stats = self.miner.process_batch(logs, service="test-service")
        self.assertEqual(stats["total_logs"], 3)

    def test_get_significant_templates(self) -> None:
        logs = [
            "INFO: User alice logged in",
            "INFO: User bob logged in",
            "INFO: User charlie logged in",
            "ERROR: Database connection timeout",
        ]

        self.miner.process_batch(logs, service="test-service")
        significant = self.miner.get_significant_templates()

        self.assertGreaterEqual(len(significant), 1)

    def test_export_templates(self) -> None:
        logs = [
            "INFO: User alice logged in",
            "INFO: User bob logged in",
            "INFO: User charlie logged in",
        ]

        self.miner.process_batch(logs, service="user-service")
        exported = self.miner.export_templates()

        self.assertIsInstance(exported, list)
        self.assertGreater(len(exported), 0)

        for t in exported:
            self.assertIn("template", t)
            self.assertIn("count", t)
            self.assertIn("service", t)

    def test_empty_batch(self) -> None:
        stats = self.miner.process_batch([], service="test")
        self.assertEqual(stats["total_logs"], 0)

    def test_service_extraction(self) -> None:
        template, _ = self.miner.process_log(
            "[order-service] INFO: Order created"
        )
        self.assertEqual(template.service, "order-service")


if __name__ == "__main__":
    unittest.main()
