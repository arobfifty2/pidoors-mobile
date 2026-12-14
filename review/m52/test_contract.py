"""Offline contract oracle and v0.4.11 compatibility checks. No application imports."""
import ast
from datetime import datetime, timedelta
import json
from pathlib import Path
import threading
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULES = json.loads((HERE / "rules.json").read_text())


def controller_helpers():
    names = {"doors_grant_zone", "parse_group_doors", "group_grants_zone",
             "check_schedule", "_schedule_matches", "_coerce_schedule_time",
             "_time_in_window", "is_holiday_denied"}
    path = ROOT / "pidoors/pidoors.py"
    tree = ast.parse(path.read_text(encoding="utf8"))
    tree.body = [x for x in tree.body if isinstance(x, ast.FunctionDef) and x.name in names]
    env = dict(datetime=datetime, timedelta=timedelta, json=json, debug=lambda _: None,
               cache_lock=threading.Lock(), local_cache={}, zone="Sim-B")
    exec(compile(tree, str(path), "exec"), env)
    return env


class Legacy(unittest.TestCase):
    def setUp(self):
        self.h = controller_helpers()

    def test_physical_list(self):
        grant = self.h["doors_grant_zone"]
        for doors, expected in [("Sim-A, Sim-B", True), ("*", True),
                                ("Sim-B2", False), (None, False), ("", False)]:
            self.assertEqual(grant(doors, "Sim-B"), expected)

    def test_groups(self):
        class Rows:
            def execute(inner, query, params):
                self.assertEqual(params, (901,))
            def fetchone(inner):
                return {"doors": raw}
        for raw, expected in [('["Sim-B"]', True), ("Sim-A,Sim-B", True),
                              (None, False), ("[broken", False), ("*", False)]:
            self.assertEqual(self.h["group_grants_zone"](Rows(), 901), expected)

    def test_schedule(self):
        monday = datetime(2030, 1, 7, 9)
        check = self.h["check_schedule"]
        self.assertFalse(check(902, monday))
        self.assertTrue(check(None, monday))
        row = {"monday_start": timedelta(0), "monday_end": timedelta(hours=9)}
        self.h["local_cache"]["schedules"] = {"902": row}
        self.assertTrue(check(902, monday))
        self.assertFalse(check(902, monday + timedelta(seconds=1)))
        row["windows"] = [{"day": 0, "start": "09:00", "end": "12:00"},
                          {"day": 0, "start": "22:00", "end": "06:00"}]
        for hours, expected in [(0, True), (3, True), (4, False), (14, True),
                                (16, True), (22, False)]:
            self.assertEqual(check(902, monday + timedelta(hours=hours)), expected)
        row["windows"] = [{"day": 0, "start": "invalid", "end": "12:00"}]
        self.assertFalse(check(902, monday))

    def test_holiday(self):
        self.h["local_cache"]["holidays"] = [
            dict(date="2030-01-01", recurring=True, access_denied=True)]
        self.assertTrue(self.h["is_holiday_denied"](datetime(2031, 1, 1)))
        self.assertFalse(self.h["is_holiday_denied"](datetime(2031, 1, 2)))

    def test_ui_contract(self):
        app = (ROOT / "pidoors-ui/src/App.tsx").read_text(encoding="utf8")
        cards = (ROOT / "pidoors-ui/src/api/cards.ts").read_text(encoding="utf8")
        for route in ("cards", "cards/import", "schedules", "groups", "holidays"):
            self.assertIn(f'path="{route}" element={{<RequireAdmin>', app)
        for marker in ("cards/import", "/api/cards/export", "encodeURIComponent(id)"):
            self.assertIn(marker, cards)


def transition(kind, action, state, role, *, own=True, stale=False, past_due=False):
    allowed, result, required = RULES[kind][action]
    if role != required or (role == "owner" and not own):
        raise PermissionError
    if stale or state not in allowed:
        raise ValueError
    if action == "expire" and not past_due:
        raise ValueError
    if past_due and action in ("accept", "reinstate", "suspend"):
        raise ValueError
    return result


def eligible(employee=True, device="bound", credential="active", valid=True,
             group=True, schedule=True, holiday=False, door=True):
    # Mobile contract only. No legacy permission union or hardware output.
    return all((employee, device == "bound", credential == "active", valid,
                group, schedule, holiday is False, door))


class Contract(unittest.TestCase):
    def test_roles(self):
        for kind, actions in RULES.items():
            for action, (states, _, required) in actions.items():
                expected = {"accept": "owner", "expire": "system", "bind": "system"}.get(action, "admin")
                self.assertEqual(required, expected)
                for role in {"anonymous", "viewer", "owner", "admin", "system"} - {expected}:
                    with self.assertRaises(PermissionError):
                        transition(kind, action, states[0], role)
        with self.assertRaises(PermissionError):
            transition("enrollment", "accept", "pending", "owner", own=False)

    def test_enrollment(self):
        self.assertEqual(transition("enrollment", "invite", "absent", "admin"), "pending")
        self.assertEqual(transition("enrollment", "accept", "pending", "owner"), "accepted")
        for state in ("accepted", "expired", "canceled", "absent"):
            with self.assertRaises(ValueError):
                transition("enrollment", "accept", state, "owner")
        with self.assertRaises(ValueError):
            transition("enrollment", "accept", "pending", "owner", past_due=True)

    def test_lifecycle(self):
        state = "absent"
        for action, expected in [("issue","active"), ("suspend","suspended"),
                                 ("reinstate","active"), ("revoke","revoked")]:
            state = transition("credential", action, state, "admin")
            self.assertEqual(state, expected)
        for old in ("expired", "revoked"):
            for action in ("reinstate", "suspend", "issue"):
                with self.assertRaises(ValueError):
                    transition("credential", action, old, "admin")
            self.assertNotIn("reissue", RULES["credential"])
        for old in ("active", "suspended"):
            self.assertEqual(transition("credential", "expire", old, "system", past_due=True), "expired")
        with self.assertRaises(ValueError):
            transition("credential", "reinstate", "suspended", "admin", past_due=True)
        with self.assertRaises(ValueError):
            transition("device", "revoke", "bound", "admin", stale=True)

    def test_employee(self):
        self.assertEqual(transition("employee", "deactivate", "enabled", "admin"), "disabled")
        self.assertEqual(transition("employee", "reactivate", "disabled", "admin"), "enabled")
        with self.assertRaises(ValueError):
            transition("employee", "reactivate", "enabled", "admin")

    def test_policy(self):
        self.assertTrue(eligible())
        for field, value in dict(employee=False, device="revoked", credential="suspended",
                                 valid=False, group=None, schedule=None, holiday=True, door=False).items():
            self.assertFalse(eligible(**{field: value}))
        for state in ("revoked", "expired", "unknown"):
            self.assertFalse(eligible(credential=state))

    def test_health(self):
        def sync(target, ack):
            if ack is None or ack > target:
                return "unknown"
            return "current" if ack == target else "behind"
        for connection in ("online", "stale", "offline", "unknown"):
            for ack, expected in [(None,"unknown"), (4,"behind"), (5,"current"), (6,"unknown")]:
                self.assertEqual((connection, sync(5, ack)), (connection, expected))


if __name__ == "__main__":
    unittest.main(verbosity=2)
