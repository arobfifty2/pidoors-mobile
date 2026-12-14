"""Synthetic scenarios. Each request opens a new PHP process and PDO session."""
import json
import subprocess
from contextlib import ExitStack

NOW = "2030-01-01 00:00:00"
END = "2031-01-01 00:00:00"
ADMIN = ["panel", 1]
SYSTEM = ["system", 0]


def job(key, op, owner=1, rev=1, actor=ADMIN, now=NOW, **fields):
    if actor == ADMIN:
        fields.setdefault("reason", {"create":"onboarding","invite":"onboarding","cancel":"withdrawn",
            "issue":"onboarding","suspend":"review","reinstate":"reviewed","revoke":"retired",
            "lose":"lost","reissue":"replacement","deactivate":"offboarding","reactivate":"return"}.get(op))
        if op == "reissue":
            fields.setdefault("deviceRev", 1)
    return dict(actor=actor, key=key, now=now,
                request=dict(op=op, owner=owner, rev=rev, **fields))


def exercise(cmd, env):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")

    def parallel(*jobs):
        with ExitStack() as stack:
            processes = [stack.enter_context(subprocess.Popen(
                cmd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                text=True)) for _ in jobs]
            # Every worker must have verified the marker before releasing any.
            for p in processes:
                assert p.stdout.readline().strip() == "ready"
            for p, payload in zip(processes, jobs):
                p.stdin.write(json.dumps(payload) + "\n")
                p.stdin.flush()
            results = []
            for p in processes:
                out, _ = p.communicate(timeout=15)
                assert p.returncode == 0, out
                results.append(json.loads(out))
            return results

    def call(payload):
        return parallel(payload)[0]

    def snapshot():
        return call({"snapshot": True})

    def ok(payload):
        result = call(payload)
        assert "correlation" in result, result
        return result

    def denied(payload, reason):
        actual = call(payload)
        assert actual == {"error": reason}, (actual, reason)

    def row(data, kind, pk):
        return next(item for item in data[kind] if item["id"] == pk)

    def invite(owner, tag, rev=1):
        return job(tag, "invite", owner, rev, verified=True, fixture=tag, until=END)

    def accept(owner, pk, tag, key):
        return job(key, "accept", owner, actor=["employee", owner], id=pk,
                   identity=True, binding=True, fixture=tag)

    before = snapshot()
    assert call({"grants": True}) == [1142] * 6
    print("PASS physical and audit write restrictions")
    a = accept(1, 43, "fixture-c", "consume")
    for actor in (["panel", 2], ["panel", 3], ["employee", 1], ["anonymous", 0]):
        denied(job("off", "deactivate", actor=actor), "forbidden")
    denied(dict(a, actor=["employee", 2]), "forbidden")
    for field, bad in [("identity", False), ("binding", False), ("fixture", "wrong")]:
        denied(dict(a, request=dict(a["request"], **{field: bad})), "proof")
    denied(dict(a, now=END), "expired")
    denied(invite(1, "duplicate"), "duplicate")
    assert snapshot() == before
    print("PASS role, ownership, bootstrap and deadline denials")
    assert call(dict(a, fault=True)) == {"sql": 1062}
    assert snapshot() == before
    print("PASS second audit failure rolls back enrollment, device, ledger and first event")
    left, right = parallel(a, dict(a, key="other"))
    winner = a if "device" in left else dict(a, key="other")
    assert sum("device" in r for r in (left,right)) == 1, (left,right)
    assert {"error":"stale"} in (left,right)
    confirmed = ok(winner)
    assert confirmed in (left,right)
    denied(dict(winner, request=dict(winner["request"], identity=False)), "proof")
    data = snapshot()
    assert len(data["devices"]) == 3 and len(data["operations"]) == 1
    assert len(data["events"]) == 2
    assert {e["correlation_id"] for e in data["events"]} == {confirmed["correlation"]}
    print("PASS competing keys consume once with two correlated events")
    person = ok(job("new", "create", 0, label="Fictional Taylor"))["id"]
    invitation = invite(person, "second")
    first, second = parallel(invitation, invitation)
    assert first == second and "id" in first, (first,second)
    consume = accept(person, first["id"], "second", "same")
    receipts = parallel(consume, consume)
    assert receipts[0] == receipts[1] == ok(consume)
    assert sum(d["employee_id"] == person for d in snapshot()["devices"]) == 1
    denied(dict(consume, request=dict(consume["request"], rev=2)), "key-conflict")
    denied(dict(invitation, request=dict(invitation["request"], fixture="different")), "key-conflict")
    denied(job("second", "deactivate", person), "key-conflict")
    denied(job("second", "invite", 1, verified=True, fixture="second", until=END), "key-conflict")
    print("PASS durable replay across PHP processes, key conflicts and identical-key race")
    denied(job("bad-proof", "invite", 2, verified=False, fixture="test", until=END), "proof")
    denied(job("bad", "reinstate", id=61), "state")
    ok(job("pause", "suspend", id=61))
    denied(job("stale", "reinstate", id=61), "stale")
    ok(job("resume", "reinstate", id=61, rev=2))
    ok(job("retire", "revoke", id=61, rev=3))
    retired = row(snapshot(), "credentials", 61)
    assert retired["state"] == "revoked" and row(snapshot(), "devices", 51)["state"] == "bound"
    denied(job("restore", "reinstate", id=61, rev=4), "state")
    denied(job("cross", "reissue", id=61, rev=4, device=receipts[0]["device"], until=END), "missing")
    denied(job("bad-target", "reissue", id=61, rev=4, device=51, deviceRev=2, until=END), "stale")
    successor = ok(job("replace", "reissue", id=61, rev=4, device=51, until=END))
    assert successor["id"] != 61 and successor["replaces"] == 61
    denied(job("again", "reissue", id=61, rev=4, device=confirmed["device"], until=END), "successor")
    assert row(snapshot(), "credentials", 61) == retired
    print("PASS individual revocation, suspension, terminal source and unique successor")
    lost = ok(job("lost", "lose", id=52))
    data = snapshot()
    assert row(data,"devices",52)["state"] == "revoked"
    assert row(data,"credentials",62)["state"] == "revoked"
    assert row(data,"credentials",successor["id"])["state"] == "active"
    assert sum(e["correlation_id"] == lost["correlation"] for e in data["events"]) == 2
    denied(job("unsafe", "issue", device=52, until=END), "device")
    fresh = ok(invite(1,"replacement"))
    new = ok(accept(1, fresh["id"],"replacement","bind-new"))
    replacement = ok(job("swap","reissue",id=62,rev=2,device=new["device"],until=END))
    assert replacement["replaces"] == 62
    print("PASS lost-device isolation, new enrollment and replacement")
    issued = ok(job("issue","issue",person,device=receipts[0]["device"],until=END))
    denied(job("early","expire",person,actor=SYSTEM,id=issued["id"]), "deadline")
    ok(job("elapsed","expire",person,actor=SYSTEM,id=issued["id"],now=END))
    assert row(snapshot(),"credentials",issued["id"])["state"] == "expired"
    canceled = ok(invite(2,"cancel-invite"))
    ok(job("cancel","cancel",2,id=canceled["id"]))
    denied(accept(2,canceled["id"],"cancel-invite","late"),"stale")
    due = ok(invite(2,"time-limit"))
    ok(job("timeout","expireInvite",2,actor=SYSTEM,id=due["id"],now=END))
    print("PASS issuance, expiration boundary and invitation cancellation")
    pending = ok(invite(1,"pending"))
    off = ok(job("off","deactivate"))
    assert ok(job("off","deactivate")) == off
    assert ok(job("lost","lose",id=52)) == lost
    denied(job("off","deactivate",rev=2),"key-conflict")
    denied(job("another","deactivate"),"disabled")
    assert all(e["reason_code"] == "offboarding" for e in snapshot()["events"]
               if e["correlation_id"] == off["correlation"])
    denied(winner,"disabled")
    denied(invite(1,"blocked"),"disabled")
    assert row(snapshot(),"enrollments",pending["id"])["state"] == "canceled"
    ok(job("back","reactivate",rev=off["rev"]))
    data = snapshot()
    assert all(d["state"]=="revoked" for d in data["devices"] if d["employee_id"]==1)
    assert all(c["state"]=="revoked" for c in data["credentials"] if c["employee_id"]==1)
    assert row(data,"employees",1)["enabled"] == 1
    assert data["cards"] == before["cards"]
    ok(invite(1,"reverified",rev=3))
    print("PASS employee off/on, no resurrection, physical cards unchanged")
    pending = ok(invite(2,"race"))
    result, disable = parallel(accept(2,pending["id"],"race","race-bind"),job("race-off","deactivate",2))
    assert "correlation" in disable and ("device" in result or result == {"error":"disabled"})
    data = snapshot()
    assert not any(d["state"]=="bound" and d["employee_id"]==2 for d in data["devices"])
    assert not row(data,"employees",2)["enabled"]
    assert data["cards"] == before["cards"]
    assert {e["correlation_id"] for e in data["events"]} == {o["correlation_id"] for o in data["operations"]}
    print("PASS acceptance versus deactivation serializes to disabled")
