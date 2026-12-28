"""Offline tests using fake AWS clients; no credentials or network required."""
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch


class FakeClientError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}


class SecurityEventTests(unittest.TestCase):
    def setUp(self):
        self.table = Mock()
        self.s3 = Mock()
        boto3 = types.ModuleType("boto3")
        boto3.resource = Mock(return_value=Mock(Table=Mock(return_value=self.table)))
        boto3.client = Mock(return_value=self.s3)
        botocore = types.ModuleType("botocore")
        exceptions = types.ModuleType("botocore.exceptions")
        exceptions.ClientError = FakeClientError
        with patch.dict(sys.modules, {
            "boto3": boto3, "botocore": botocore,
            "botocore.exceptions": exceptions,
        }), patch.dict(os.environ, {"SECURITY_LOG_BUCKET": "training-bucket"}):
            path = Path(__file__).resolve().parents[1] / "src" / "lambda_function.py"
            spec = importlib.util.spec_from_file_location("lambda_function", path)
            self.mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(self.mod)

    def run_event(self, event):
        with patch("builtins.print"):
            return self.mod.lambda_handler(event, None)

    def s3_event(self, key="incoming/test.json", bucket="training-bucket"):
        return {"Records": [{"eventSource": "aws:s3", "s3": {
            "bucket": {"name": bucket}, "object": {"key": key}}}]}

    def set_body(self, raw):
        self.s3.get_object.return_value = {
            "Body": io.BytesIO(raw), "ContentLength": len(raw)
        }

    def test_high(self):
        r = self.run_event({"event_id": "EVT-101", "failed_attempts": 15})
        self.assertEqual(r["event"]["severity"], "HIGH")
        self.assertEqual(r["event"]["status"], "OPEN")
        self.assertTrue(r["event"]["simulated"])
        self.assertEqual(self.table.put_item.call_args.kwargs["ConditionExpression"],
                         "attribute_not_exists(event_id)")

    def test_medium_boundary(self):
        r = self.run_event({"event_id": "EVT-102", "failed_attempts": 5})
        self.assertEqual(r["event"]["severity"], "MEDIUM")

    def test_low_boundary(self):
        r = self.run_event({"event_id": "EVT-103", "failed_attempts": 4})
        self.assertEqual(r["event"]["severity"], "LOW")
        self.assertEqual(r["event"]["status"], "MONITORING")

    def test_high_boundary(self):
        r = self.run_event({"event_id": "EVT-104", "failed_attempts": 10})
        self.assertEqual(r["event"]["severity"], "HIGH")

    def test_invalid_attempts(self):
        for value in (-5, True, "15", 2.5, None, 1000001):
            with self.subTest(value=value):
                self.assertIn("error", self.run_event({
                    "event_id": "EVT-105", "failed_attempts": value}))
        self.table.put_item.assert_not_called()

    def test_invalid_id(self):
        for value in ("", "bad id", None, "x" * 81):
            self.assertIn("error", self.run_event({
                "event_id": value, "failed_attempts": 1}))
        self.table.put_item.assert_not_called()

    def test_duplicate(self):
        self.table.put_item.side_effect = FakeClientError("ConditionalCheckFailedException")
        r = self.run_event({"event_id": "EVT-101", "failed_attempts": 15})
        self.assertEqual(r["error"], "Event ID already exists")

    def test_s3_success(self):
        self.set_body(json.dumps({"event_id": "EVT-106", "failed_attempts": 25}).encode())
        r = self.run_event(self.s3_event())["results"][0]
        self.assertEqual(r["event"]["source"], "Amazon S3")
        self.assertEqual(r["event"]["severity"], "HIGH")
        self.s3.get_object.assert_called_once_with(Bucket="training-bucket", Key="incoming/test.json")

    def test_wrong_bucket(self):
        r = self.run_event(self.s3_event(bucket="other"))["results"][0]
        self.assertIn("error", r)
        self.s3.get_object.assert_not_called()

    def test_wrong_prefix_or_extension(self):
        for key in ("outside/test.json", "incoming/test.txt"):
            self.assertIn("error", self.run_event(self.s3_event(key))["results"][0])
        self.s3.get_object.assert_not_called()

    def test_bad_json(self):
        self.set_body(b"not json")
        self.assertEqual(self.run_event(self.s3_event())["results"][0]["error"], "Invalid JSON file")
        self.table.put_item.assert_not_called()

    def test_large_file(self):
        self.set_body(b"x" * 16385)
        self.assertEqual(self.run_event(self.s3_event())["results"][0]["error"], "File too large")
        self.table.put_item.assert_not_called()

    def test_invalid_event_format(self):
        self.assertIn("error", self.run_event([]))


if __name__ == "__main__":
    unittest.main()
