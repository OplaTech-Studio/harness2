"""Unit tests for the A/B runner's schedule and the stream-json metrics."""
import json
import unittest

from eval.ab import schedule
from eval.kode_executor import stream_metrics


def ev(**kw):
    return json.dumps(kw)


class StreamMetricsTest(unittest.TestCase):
    def test_counts_calls_first_edit_denials_and_errors(self):
        out = "\n".join([
            ev(type="system", subtype="init"),
            ev(type="tool_use", id="1", name="read_file", input={}),
            ev(type="tool_result", id="1", is_error=False, content="body"),
            ev(type="tool_use", id="2", name="bash", input={}),
            ev(type="tool_result", id="2", is_error=True, content="bash requires interactive approval"),
            ev(type="tool_use", id="3", name="edit_file", input={}),
            ev(type="tool_result", id="3", is_error=False, content="edited"),
            ev(type="tool_use", id="4", name="write_file", input={}),
            "not json",
            ev(type="result", usage={"input": 10}, num_turns=4),
        ])
        self.assertEqual(stream_metrics(out), {"tool_calls": 4, "first_edit_call": 3, "denied": 1, "tool_errors": 1})

    def test_never_edited(self):
        out = ev(type="tool_use", id="1", name="grep", input={})
        self.assertIsNone(stream_metrics(out)["first_edit_call"])


class ScheduleTest(unittest.TestCase):
    def test_pairs_adjacent_alternating_and_real_tasks_first(self):
        jobs = schedule(["inj-scrub-sk-token", "auto-glob-no-match"], ["A", "B"], 2)
        self.assertEqual([j[1] for j in jobs[:2]], ["auto-glob-no-match"] * 2)  # real first, pair adjacent
        self.assertEqual({j[2] for j in jobs[:2]}, {"A", "B"})
        orders = [tuple(j[2] for j in jobs[i:i + 2]) for i in range(0, len(jobs), 2)]
        self.assertEqual(len(set(orders)), 2, "arm order must alternate")
        self.assertEqual(len(jobs), 8)


if __name__ == "__main__":
    unittest.main()
