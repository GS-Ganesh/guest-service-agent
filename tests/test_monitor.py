import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "demo"))
from monitor import (MAX_API_CALLS, MAX_CARDS, FakePMS, State, classify,  # noqa: E402
                     run_child_monitor, run_main_monitor)

NOW = datetime(2030, 1, 10, 9, 0)


def conv(n, text, author="guest"):
    return {"id": f"c{n}", "guest": f"Guest {n}", "unit": f"Unit {n}", "check_in": "2030-01-10",
            "check_out": "2030-01-12", "updated_at": f"2030-01-10T08:{n:02d}:00",
            "messages": [{"author": author, "text": text}]}


def queued(cid, received="2030-01-10T08:59:00"):
    return {"conversation_id": cid, "received_at": received, "status": "PENDING"}


class MonitorTests(unittest.TestCase):
    def test_escalation_wins_over_a_routine_request(self):
        self.assertEqual(classify("Can we check in early? Also I want a refund")[0], "escalate")

    def test_unclear_message_goes_to_a_person(self):
        self.assertEqual(classify("hmm about that thing")[0], "escalate")

    def test_escalation_card_has_no_draft(self):
        state = State()
        run_main_monitor(FakePMS([conv(1, "There is a leak")], []), state, NOW)
        self.assertNotIn("draft", state.cards[0])

    def test_agent_has_no_way_to_send(self):
        self.assertFalse([m for m in dir(FakePMS) if "send" in m or "reply" in m])

    def test_host_already_replied_posts_nothing(self):
        state = State()
        run_main_monitor(FakePMS([conv(1, "Sorted", author="host")], []), state, NOW)
        self.assertEqual(state.cards, [])

    def test_dedup_guard_skips_overlapping_run(self):
        pms, state = FakePMS([conv(1, "wifi?")], []), State()
        run_main_monitor(pms, state, NOW)
        self.assertTrue(run_main_monitor(pms, state, NOW + timedelta(minutes=2)).startswith("skipped"))

    def test_unchanged_conversation_is_not_fetched_again(self):
        pms, state = FakePMS([conv(1, "wifi?")], []), State()
        run_main_monitor(pms, state, NOW)
        run_main_monitor(pms, state, NOW + timedelta(minutes=10))
        self.assertEqual((pms.calls, len(state.cards)), (1, 1))

    def test_duplicate_webhook_posts_one_card(self):
        state = State(webhook_queue=[queued("c1"), queued("c1")])
        run_main_monitor(FakePMS([conv(1, "wifi?")], []), state, NOW)
        self.assertEqual(len(state.cards), 1)

    def test_stale_webhook_is_out_of_scope(self):
        state = State(webhook_queue=[queued("c1", "2030-01-10T01:00:00")])
        run_main_monitor(FakePMS([], []), state, NOW)
        self.assertEqual(state.webhook_queue[0]["status"], "OUT_OF_SCOPE")

    def test_budgets_hold_and_no_message_is_lost(self):
        pms, state = FakePMS([conv(n, "wifi?") for n in range(1, 9)], []), State()
        for i in range(4):
            before = len(state.cards)
            run_main_monitor(pms, state, NOW + timedelta(minutes=10 * i))
            self.assertLessEqual(pms.calls, MAX_API_CALLS)
            self.assertLessEqual(len(state.cards) - before, MAX_CARDS)
        self.assertEqual(len({c["conversation"] for c in state.cards}), 8)
        self.assertEqual(len(state.cards), 8)

    def test_calendar_conflict_ignores_cancelled_stays(self):
        stay = {"unit": "Unit 1", "check_in": "2030-01-06", "check_out": "2030-01-10"}
        for status, note in (("confirmed", "Calendar: conflict"), ("cancelled", "Calendar: no conflict")):
            state = State()
            run_main_monitor(FakePMS([conv(1, "early check-in?")], [{**stay, "status": status}]), state, NOW)
            self.assertEqual(state.cards[0]["note"], note)

    def test_child_monitor_is_safe_to_rerun(self):
        state = State()
        run_main_monitor(FakePMS([conv(1, "more towels please")], []), state, NOW)
        self.assertEqual((len(run_child_monitor(state)), len(run_child_monitor(state))), (1, 0))


if __name__ == "__main__":
    unittest.main()
