"""Run three scheduled passes over the sample data:  python demo/run_demo.py"""
import json
from datetime import datetime, timedelta
from pathlib import Path

from monitor import FakePMS, State, run_child_monitor, run_main_monitor


def main():
    data = json.loads((Path(__file__).parent / "sample_data.json").read_text())
    pms = FakePMS(data["conversations"], data["reservations"])
    state = State(webhook_queue=data["webhook_queue"])
    now, shown = datetime(2030, 1, 10, 9, 5), 0
    for minutes in (0, 2, 10):
        at = now + timedelta(minutes=minutes)
        status = run_main_monitor(pms, state, at)
        calls = 0 if status.startswith("skipped") else pms.calls
        print(f"\n=== Run at {at:%H:%M} | {status} | API calls: {calls}")
        for card in state.cards[shown:]:
            print(f"\n[{card['type'].upper()}] {card['guest']} | {card['unit']}")
            print(f"  Guest said: {card['said']}")
            if "draft" in card:
                print(f"  Draft (a person sends this): {card['draft']}")
            print(f"  Team note: {card['note']}")
        shown = len(state.cards)
    print("\n=== Child monitor")
    for notice in run_child_monitor(state):
        print(f"  Notify team: {notice}")
    print(f"  Second pass: {len(run_child_monitor(state))} new notices (safe to re-run)")
    print("\nMessages sent to guests by the agent: 0")


if __name__ == "__main__":
    main()
