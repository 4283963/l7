"""LogPreprocessor 单元测试。"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from log_parser.log_preprocessor import LogPreprocessor


class TestLogPreprocessor(unittest.TestCase):
    """日志预处理器测试类。"""

    def setUp(self) -> None:
        self.processor = LogPreprocessor(
            lowercase=True,
            remove_numbers=True,
            remove_special_chars=False,
            replace_uuids=True,
            replace_ips=True,
        )

    def test_lowercase(self) -> None:
        result = self.processor.process("ERROR: Something Went Wrong")
        self.assertEqual(result, "error: something went wrong")

    def test_replace_uuid(self) -> None:
        result = self.processor.process("User a1b2c3d4-e5f6-7890-abcd-ef1234567890 logged in")
        self.assertIn("<UUID>", result)

    def test_replace_ip(self) -> None:
        result = self.processor.process("Connection from 192.168.1.100 established")
        self.assertIn("<IP>", result)

    def test_replace_numbers(self) -> None:
        result = self.processor.process("Order 12345 created with 3 items")
        self.assertIn("<NUM>", result)

    def test_replace_timestamp(self) -> None:
        result = self.processor.process("Event at 2024-01-15T10:30:25.123Z occurred")
        self.assertIn("<TIMESTAMP>", result)

    def test_complex_log(self) -> None:
        log = '[2024-01-15 10:30:25] ERROR order-service: Order ORD-12345 failed for user a1b2c3d4-e5f6-7890-abcd-ef1234567890 from 192.168.1.100'
        result = self.processor.process(log)
        self.assertIn("<TIMESTAMP>", result)
        self.assertIn("<UUID>", result)
        self.assertIn("<IP>", result)

    def test_empty_input(self) -> None:
        self.assertEqual(self.processor.process(""), "")
        self.assertEqual(self.processor.process("   "), "")

    def test_extract_service(self) -> None:
        self.assertEqual(
            LogPreprocessor.extract_service_from_log("[order-service] something happened"),
            "order-service"
        )
        self.assertEqual(
            LogPreprocessor.extract_service_from_log("service=payment-service processing request"),
            "payment-service"
        )
        self.assertIsNone(
            LogPreprocessor.extract_service_from_log("no service info here")
        )

    def test_extract_http_status(self) -> None:
        self.assertEqual(
            LogPreprocessor.extract_http_status("GET /api/users 200 1234"),
            200
        )
        self.assertEqual(
            LogPreprocessor.extract_http_status("POST /api/orders 500 Internal Server Error"),
            500
        )
        self.assertIsNone(
            LogPreprocessor.extract_http_status("no status code here")
        )

    def test_batch_processing(self) -> None:
        logs = [
            "ERROR: Something failed at 2024-01-15T10:30:25Z",
            "INFO: User 12345 logged in",
            "",
            None,
        ]
        results = self.processor.process_batch(logs)
        self.assertEqual(len(results), 2)


if __name__ == "__main__":
    unittest.main()
