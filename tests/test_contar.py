import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from contar import collect


def event(kind, payload, timestamp, ordinal=1):
    return json.dumps({"type": kind, "payload": payload, "timestamp": timestamp, "ordinal": ordinal})


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = pathlib.Path(self.tmp.name)
        self.active = self.home / "sessions" / "2025" / "01"
        self.active.mkdir(parents=True)
        self.archive = self.home / "archived_sessions"
        self.archive.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, rows, archived=False):
        target = (self.archive if archived else self.active) / name
        target.write_text("\n".join(rows) + "\n{bad truncated", encoding="utf-8")
        return target

    def test_turn_tokens_dedup_and_ignore_cumulative_thread(self):
        rows = [
            event("session_meta", {"session_id": "s1", "cwd": "C:/private/project"}, "2025-01-01T10:00:00Z"),
            event("turn_context", {"model": "gpt-test"}, "2025-01-01T10:00:01Z"),
            event("response_item", {"type": "message", "id": "u1", "role": "user", "content": [{"text": "secret"}]}, "2025-01-01T10:01:00Z"),
            event("response_item", {"type": "message", "id": "a1", "role": "assistant", "content": "secret answer"}, "2025-01-01T10:02:00Z"),
            event("token_usage_record", {"response_id": "r1", "model": "gpt-6-luna", "turn_token_usage": {"input_tokens": 10, "output_tokens": 4, "total_tokens": 14}, "thread_token_usage": {"input_tokens": 1000, "total_tokens": 1000}}, "2025-01-01T10:02:01Z"),
            event("token_usage_record", {"response_id": "r1", "turn_token_usage": {"input_tokens": 10, "output_tokens": 4, "total_tokens": 14}}, "2025-01-01T10:02:02Z", 2),
        ]
        self.write("rollout-a.jsonl", rows)
        self.write("rollout-copy.jsonl", rows, archived=True)
        data = collect(self.home, year=2025)
        self.assertEqual(data["sessions"], 1)
        self.assertEqual(data["prompts"], 1)
        self.assertEqual(data["responses"], 1)
        self.assertEqual(data["tokens"]["total_tokens"], 14)
        self.assertEqual(data["tokens"]["input_tokens"], 10)
        self.assertNotIn("secret", json.dumps(data))
        self.assertNotIn("C:/private", json.dumps(data))
        self.assertEqual(data["models"], {"gpt-6-luna": 1})

    def test_internal_review_mode_is_not_reported_as_a_model(self):
        rows = [
            event("turn_context", {"model": "codex-auto-review"}, "2025-01-01T10:00:00Z"),
            event("token_usage_record", {"response_id": "r2", "model": "gpt-6.2-sol", "turn_token_usage": {"total_tokens": 7}}, "2025-01-01T10:00:01Z"),
            event("token_usage_record", {"response_id": "r3", "model": "codex-auto-review", "turn_token_usage": {"total_tokens": 1}}, "2025-01-01T10:00:02Z"),
        ]
        self.write("rollout-models.jsonl", rows)
        self.assertEqual(collect(self.home, year=2025)["models"], {"gpt-6.2-sol": 1})

    def test_year_filter_and_empty_period(self):
        rows = [event("session_meta", {"session_id": "s2"}, "2024-12-31T23:00:00Z"),
                event("response_item", {"type": "message", "id": "u2", "role": "user", "content": "ok"}, "2024-12-31T23:01:00Z")]
        self.write("rollout-b.jsonl", rows)
        self.assertEqual(collect(self.home, year=2024)["prompts"], 1)
        self.assertEqual(collect(self.home, year=2025)["prompts"], 0)

    def test_missing_fields_and_unknown_events(self):
        self.write("rollout-c.jsonl", [event("future_event", {"unknown": True}, "2025-02-01T00:00:00Z"),
                                       event("response_item", {"type": "custom_tool_call", "name": "exec", "call_id": "c1"}, "2025-02-01T00:01:00Z")])
        data = collect(self.home, year=2025)
        self.assertEqual(data["tools"], {"exec": 1})


if __name__ == "__main__":
    unittest.main()
