"""Offline reference demo of the main monitor and one child monitor.

Standard library only. No network, no credentials, fictional data.
A keyword classifier stands in for the LLM so every run gives the same result.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

MIN_GAP = timedelta(minutes=4)
STALE_AFTER = timedelta(hours=6)
MAX_API_CALLS = 5
MAX_CARDS = 3

ESCALATE = ("damage", "broken", "refund", "discount", "cancel", "locked out", "dirty",
            "not working", "leak", "lost", "unsafe", "smoke", "scared")
ROUTE = {"cleaning": ("clean", "towels"), "luggage": ("luggage", "bags")}
CLOSERS = ("thanks", "thank you", "ok", "okay", "great")
FAQ = {
    "wifi": "The Wi-Fi name and password are on the card beside the router.",
    "parking": "Guest parking is in the marked bays. Please share your plate number so we can register it.",
}


class BudgetExceeded(Exception):
    pass


class FakePMS:
    """Stands in for the property management system API. Deliberately has no send method."""

    def __init__(self, conversations, reservations):
        self._conversations = {c["id"]: c for c in conversations}
        self._reservations = reservations
        self.calls = 0

    def _spend(self):
        if self.calls >= MAX_API_CALLS:
            raise BudgetExceeded
        self.calls += 1

    def list_inbox(self):
        self._spend()
        rows = [{"id": c["id"], "updated_at": c["updated_at"]} for c in self._conversations.values()]
        return sorted(rows, key=lambda r: r["updated_at"], reverse=True)

    def get_conversation(self, conversation_id):
        self._spend()
        return self._conversations[conversation_id]

    def has_conflict(self, unit, date, kind):
        """Early check-in clashes with a check-out that day; late checkout with a check-in."""
        self._spend()
        edge = "check_out" if kind == "early" else "check_in"
        return any(r["unit"] == unit and r[edge] == date and r["status"] != "cancelled"
                   for r in self._reservations)


@dataclass
class State:
    """Stands in for the shared sheet."""
    last_run: datetime = None
    seen: dict = field(default_factory=dict)
    webhook_queue: list = field(default_factory=list)
    tasks: list = field(default_factory=list)
    cards: list = field(default_factory=list)
    log: list = field(default_factory=list)


def classify(text):
    """Return (outcome, detail). Escalation is checked first, so it always wins."""
    t = text.lower().strip()
    for word in ESCALATE:
        if word in t:
            return "escalate", word
    if "early check" in t or "check in early" in t:
        return "draft", "early"
    if "late check" in t or "check out late" in t:
        return "draft", "late"
    for kind, words in ROUTE.items():
        if any(w in t for w in words):
            return "route", kind
    for topic in FAQ:
        if topic in t.replace("wi-fi", "wifi"):
            return "draft", topic
    if t.rstrip("!. ") in CLOSERS:
        return "ignore", "courtesy closer"
    return "escalate", "unclear message"


def stay_change_draft(pms, conversation, kind):
    date = conversation["check_in"] if kind == "early" else conversation["check_out"]
    try:
        conflict = pms.has_conflict(conversation["unit"], date, kind)
    except BudgetExceeded:
        return "Let me check this with the team and reply here.", "Calendar: not checked (budget reached)"
    if conflict:
        return ("We need that time to prepare the home between stays. We will message you here if it changes.",
                "Calendar: conflict")
    return "Our standard time applies for now. Let me check with the team and reply here.", "Calendar: no conflict"


def build_card(pms, conversation, message, outcome, detail):
    card = {"conversation": conversation["id"], "guest": conversation["guest"],
            "unit": conversation["unit"], "said": message["text"], "type": outcome}
    if outcome == "escalate":
        card["note"] = f"Needs a person. Reason: {detail}"
    elif detail in ("early", "late"):
        card["draft"], card["note"] = stay_change_draft(pms, conversation, detail)
    elif outcome == "route":
        card["draft"] = "Thanks for letting us know. I have passed this to the team."
        card["note"] = f"Added to the {detail} queue"
    else:
        card["draft"] = FAQ[detail]
        card["note"] = f"Known answer: {detail}"
    return card


def run_main_monitor(pms, state, now):
    """One scheduled run. Returns a short status string."""
    if state.last_run and now - state.last_run < MIN_GAP:
        return "skipped: last run too recent"
    state.last_run = now
    pms.calls = 0
    posted = 0

    def handle(conversation_id):
        """Return False when the card cap is reached and the work must wait."""
        nonlocal posted
        conversation = pms.get_conversation(conversation_id)
        updated_at, message = conversation["updated_at"], conversation["messages"][-1]
        if state.seen.get(conversation_id) == updated_at:
            return True
        if message["author"] == "host":
            outcome = "done: host already replied"
        else:
            outcome, detail = classify(message["text"])
            if outcome != "ignore":
                if posted >= MAX_CARDS:
                    return False
                state.cards.append(build_card(pms, conversation, message, outcome, detail))
                posted += 1
                if outcome == "route":
                    state.tasks.append({"kind": detail, "unit": conversation["unit"],
                                        "conversation": conversation_id, "status": "PENDING"})
        state.seen[conversation_id] = updated_at
        state.log.append((now.isoformat(), conversation_id, outcome))
        return True

    try:
        # Fast lane: only the conversations a webhook told us about.
        for row in state.webhook_queue:
            if row["status"] != "PENDING":
                continue
            if now - datetime.fromisoformat(row["received_at"]) > STALE_AFTER:
                row["status"] = "OUT_OF_SCOPE"
            elif handle(row["conversation_id"]):
                row["status"] = "DONE"
            else:
                return "stopped: card cap reached, rest waits for next run"
        # Fallback: poll, but fetch only what changed.
        for row in pms.list_inbox():
            if state.seen.get(row["id"]) != row["updated_at"] and not handle(row["id"]):
                return "stopped: card cap reached, rest waits for next run"
    except BudgetExceeded:
        return "stopped: API budget reached, rest waits for next run"
    return "complete"


def run_child_monitor(state, already_handled=(), limit=5):
    """Reads the queue only, never the PMS. Safe to run twice."""
    notices = []
    for task in [t for t in state.tasks if t["status"] == "PENDING"][:limit]:
        if task["conversation"] in already_handled:
            task["status"] = "DONE"
        else:
            notices.append(f"{task['kind']} request for {task['unit']}")
            task["status"] = "POSTED"
    return notices
