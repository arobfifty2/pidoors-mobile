"""Start ONLY with a temporary, marked M5.3 fixture. No external server argument."""
from contextlib import contextmanager
import http.client
import json
import os
from pathlib import Path
import runpy
import secrets
import socket
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
run = runpy.run_path(str(HERE.parent / "m53/run.py"))["run"]


@contextmanager
def portal(cmd, env, tmp, preview):
    # Accept one existing fictional invitation via the employee CLI seam.
    # The administration API cannot supply employee identity or device proofs.
    payload = dict(actor=["employee",1],key="fixture-device",now="2030-01-01 00:00:00",
                   request=dict(op="accept",owner=1,id=43,rev=1,fixture="fixture-c",
                                identity=True,binding=True))
    seeded = subprocess.run(cmd+[HERE.parent/"m53/worker.php"], input=json.dumps(payload)+"\n",
                            capture_output=True, text=True, env=env, timeout=15, check=True)
    if json.loads(seeded.stdout.splitlines()[-1])["device"] != 53:
        raise RuntimeError("Unexpected fixture")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    host = f"127.0.0.1:{port}"
    sessions = tmp / "sessions"
    sessions.mkdir(mode=0o700)
    ids = {}
    for actor in [1,2,3]:
        sid = secrets.token_hex(24)
        csrf = secrets.token_hex(32)
        (sessions / ("sess_"+sid)).write_text(f'panel|i:{actor};csrf|s:64:"{csrf}";',encoding="ascii")
        ids[actor] = (sid, csrf)
    public = ROOT/"pidoors-ui/dist-m54"
    settings = dict(env, M54_SESSIONS=str(sessions), M54_HOST=host, M54_PUBLIC=str(public), M54_PREVIEW="", M54_ADMIN="")
    if preview:
        if not (public/"index.html").is_file():
            raise RuntimeError("Generate the isolated web preview first")
        ticket = secrets.token_hex(24)
        file = tmp/"ticket"
        file.write_text(ticket, encoding="ascii")
        settings.update(M54_PREVIEW=str(file), M54_ADMIN=ids[1][0])
    doc = tmp/"empty"
    doc.mkdir()
    server = subprocess.Popen(cmd+["-d","display_errors=0",
        "-d","session.serialize_handler=php","-S",host,"-t",doc,HERE/"router.php"],
        env=settings,cwd=tmp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            if server.poll() is not None:
                raise RuntimeError("Private PHP server exited")
            with socket.socket() as sock:
                sock.settimeout(.1)
                if sock.connect_ex(("127.0.0.1",port)) == 0:
                    break
            time.sleep(.05)
        else:
            raise TimeoutError("PHP startup")
        if preview:
            print(f"Open http://{host}/lab\nOne-use local ticket {ticket}",flush=True)
        yield host, ids
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=10)


def validate(host, ids):
    base = "/api/v1/admin/"
    count = 0

    def call(path="employees", body=None, status=200, actor=1, key="action", rev=1,
             token=True, origin=True, method=None):
        nonlocal count
        headers = {"Content-Type":"application/json"}
        if origin:
            headers["Origin"] = "http://"+host
        if actor:
            sid, csrf = ids[actor]
            headers["Cookie"] = "M54LAB="+sid
            if token:
                headers["X-CSRF-Token"] = csrf
        if key:
            headers["Idempotency-Key"] = key
        if rev:
            headers["If-Match"] = f'"{rev}"'
        conn = http.client.HTTPConnection(host,timeout=10)
        try:
            conn.request(method or ("GET" if body is None else "POST"),
                path if path.startswith("/") else base+path,
                None if body is None else json.dumps(body),headers)
            response = conn.getresponse()
            data = json.loads(response.read())
            assert response.status == status, (path,status,response.status,data.get("error"))
            count += 1
            return data
        finally:
            conn.close()

    initial = call()
    assert initial["employees"][0]["activeCards"] == 1 and not initial["enforcement"]
    assert "verifier_digest" not in str(initial)
    route = "credentials/61/suspend"
    pause = dict(reasonCode="review")
    for user, result in [(0,401),(2,403),(3,403)]:
        call(actor=user,status=result)
        call(route,pause,actor=user,status=result)
    call(route,pause,status=403,token=False)
    call(route,pause,status=403,origin=False)
    call(route,pause,status=400,key=None)
    call(route,pause,status=428,rev=None)
    call(route,pause,status=412,rev=8)
    call(route,dict(reasonCode="retired"),status=422)
    for field in ["identity","actor","owner","binding","verified","fault","fixture","now","op","admin"]:
        call(route,dict(pause,**{field:True}),status=422)
    call(route, pause, method="DELETE",status=405)
    call("enrollments/43/accept",pause,status=404)
    call("/api/cards",pause,status=404)
    assert call() == initial
    print("PASS administrator checks, CSRF, strict command input and physical isolation")
    first = call(route,pause)
    assert first["historical"] and first["enforcement"] is False
    call("credentials/61/reinstate",dict(reasonCode="reviewed"),rev=2,key="resume")
    assert call(route,pause) == first
    assert call()["credentials"][0]["state"] == "active"
    call(route,dict(reasonCode="lost"),status=409)
    call("credentials/61/revoke",dict(reasonCode="retired"),rev=3,key="retire")
    replace = dict(reasonCode="replacement",deviceId=53,deviceRevision=4,expiresAt="2032-01-01T00:00:00Z")
    call("credentials/61/reissue",replace,status=412,rev=4,key="replace")
    replace["deviceRevision"] = 1
    successor = call("credentials/61/reissue",replace,201,rev=4,key="replace")["receipt"]
    assert successor["id"] != 61 and successor["replaces"] == 61
    assert call()["credentials"][0]["state"] == "revoked"
    print("PASS revision guard, lifecycle, historical receipt and successor-only reissue")
    call("devices/52/revoke",dict(reasonCode="lost"),key="lost")
    call("devices/51/credentials",dict(reasonCode="onboarding",expiresAt="2032-01-01T00:00:00Z"),201,key="issue")
    emp = call("employees",dict(label="Fictional Noor",reasonCode="onboarding"),201,key="create")["receipt"]["id"]
    target = f"employees/{emp}/enrollments"
    invite = dict(reasonCode="onboarding",expiresAt="2030-02-01T00:00:00Z")
    call(target,dict(invite,expiresAt="2030-02-31T00:00:00Z"),422,key="bad")
    invitation = call(target,invite,201,key="invite")["receipt"]["id"]
    call(target,invite,409,key="duplicate")
    call(f"enrollments/{invitation}/cancel",dict(reasonCode="withdrawn"),key="cancel")
    print("PASS device loss, issuance, employee, invitation and cancellation")
    off = dict(reasonCode="offboarding")
    receipt = call("employees/1/deactivate",off,key="off")
    assert receipt == call("employees/1/deactivate",off,key="off")
    assert call(route,pause) == first
    call(route,pause,403,actor=2)
    call(route,pause,409,key="new")
    current = call()
    assert current["employees"][0]["activeCards"] == 1 and not current["employees"][0]["enabled"]
    events = [e for e in current["events"] if e["correlation_id"] == receipt["receipt"]["correlation"]]
    assert len(events)>1 and all(e["reason_code"]=="offboarding" for e in events)
    call("employees/1/reactivate",dict(reasonCode="return"),rev=2,key="back")
    assert all(d["state"] == "revoked" for d in call()["devices"])
    call("/api/auth/logout",{})
    call(status=401)
    print(f"PASS correlated reasons, offboarding, authorized replay and logout ({count} HTTP responses)")


def main(cmd, env, tmp):
    preview = len(sys.argv)==4
    with portal(cmd, env, tmp, preview) as (host, ids):
        if preview:
            print("Press Ctrl+C to discard the fixture.",flush=True)
            while True:
                time.sleep(1)
        else:
            validate(host, ids)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3]!="--preview"):
        sys.exit("Provide MariaDB bin directory and PHP executable, optionally --preview")
    try:
        with tempfile.TemporaryDirectory(prefix="m54-") as tmp:
            run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(tmp),lab=main)
    except KeyboardInterrupt:
        pass
