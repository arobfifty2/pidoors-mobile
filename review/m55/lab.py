"""M5.5 disposable employee and administration listeners. No remote database option."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import http.client
import json
import os
import runpy
import secrets
import socket
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
LAB = runpy.run_path(str(HERE.parent/"m54/lab.py"))


@contextmanager
def phone(cmd, env, tmp):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port = sock.getsockname()[1]
    origin = f"127.0.0.1:{port}"
    context = tmp/"employee.json"

    def pair(owner):
        # Out-of-band synthetic identity provider, never an HTTP route.
        if not owner.isdecimal() or len(owner)>9:
            raise ValueError("Use a fictional employee number")
        result = subprocess.run(cmd+[HERE/"pair.php",owner],env=env,capture_output=True,
                                text=True,timeout=10)
        if result.returncode:
            raise ValueError("No pending invitation for that employee")
        profile = secrets.token_hex(24)
        state = json.loads(result.stdout)
        state.update(digest=hashlib.sha256(profile.encode()).hexdigest(),deadline=int(time.time())+1800)
        pending = tmp/"new.json"
        pending.write_text(json.dumps(state),encoding="ascii")
        pending.replace(context)
        return profile

    server = subprocess.Popen(cmd+["-d","display_errors=0","-S",origin,"-t",tmp/"empty",HERE/"employee.php"],
        cwd=tmp,env=dict(env,M55_CONTEXT=str(context),M55_HOST=origin),
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(120):
            if server.poll() is not None:
                raise RuntimeError("Employee server stopped")
            with socket.socket() as test:
                test.settimeout(.1)
                if test.connect_ex(("127.0.0.1",port)) == 0:
                    break
            time.sleep(.05)
        else:
            raise TimeoutError("Employee listener")
        yield origin, pair
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=15)


def exercise(admin, ids, employee, pair, secure_phone=None):
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    sid, csrf = ids[1]
    token = ""

    def request(host,path,status=200,body=None,post=False,rev=1):
        headers = {}
        if host==admin:
            headers.update({'Cookie':'M54LAB='+sid,'X-CSRF-Token':csrf,
                'Idempotency-Key':secrets.token_hex(12),'Origin':'http://'+host,
                'Content-Type':'application/json','If-Match':f'"{rev}"'})
        elif token:
            headers['Authorization']='Bearer '+token
        if secure_phone and host == employee:
            httpc = secure_phone()
            # The gateway refuses missing bearer, non-employee routes and bodies before PHP.
            if not token or not path.startswith('me/') or body is not None:
                status = 403
        else:
            httpc = http.client.HTTPConnection(host,timeout=15)
        try:
            httpc.request("POST" if post or body is not None else "GET", "/api/v1/"+path,
                          None if body is None else json.dumps(body),headers)
            response = httpc.getresponse()
            data = json.loads(response.read())
            assert status==response.status,(path,status,response.status,data.get("error"))
            return data
        finally:
            httpc.close()

    def change(path,reason,rev=1,status=200,**extra):
        return request(admin,"admin/"+path,status,dict(reasonCode=reason,**extra),rev=rev)["receipt"]

    def invite(name):
        owner = change("employees","onboarding",status=201,label="Fictional "+name)["id"]
        invitation = change(f"employees/{owner}/enrollments","onboarding",status=201,
                            expiresAt="2030-02-01T00:00:00Z")["id"]
        return owner, f"me/enrollments/{invitation}/accept"

    owner, accept = invite("Indigo")
    other, wrong = invite("Jordan")
    request(employee,"me/state",401)
    token = pair(str(owner))
    request(employee,"admin/employees",404)
    request(employee,wrong,404,post=True)
    request(employee,accept,400,body={"identity":True})
    state = request(employee,"me/state")
    assert state["label"]=="Fictional Indigo" and state["credential"] is None
    assert state["invitation"]=="pending" and not state["enforcement"]
    print("PASS scoped profile, wrong invitation, forbidden input, no panel access")
    accepted = request(employee,accept,post=True)
    assert accepted==request(employee,accept,post=True)
    assert accepted["invitation"]=="accepted" and accepted["credential"] is None
    device = accepted["device"]
    card = change(f"devices/{device}/credentials","onboarding",status=201,expiresAt="2031-01-01T00:00:00Z")["id"]
    assert request(employee,"me/state")["credential"]["id"]==card
    print("PASS create, invite, accept, duplicate acceptance and server issuance")
    for rev,(op,reason,expected) in enumerate([("suspend","review","suspended"),
            ("reinstate","reviewed","active"),("revoke","retired","revoked")],1):
        change(f"credentials/{card}/{op}",reason,rev=rev)
        view = request(employee,"me/state")
        assert view["credential"]["state"]==expected and view["credential"]["revision"]==rev+1
        assert view["enforcement"] is False
    print("PASS suspension, reinstatement, revocation with server revisions")
    change(f"employees/{owner}/deactivate","offboarding")
    request(employee,"me/state",403)
    old = token
    new = pair(str(other))
    request(employee,"me/state",401)
    token = new
    assert token!=old and request(employee,"me/state")["credential"] is None
    print("PASS disabled owner and rotated synthetic profile isolation")


def main(cmd,env,tmp,browser=HERE/'browser.cjs'):
    mode = sys.argv[3] if len(sys.argv)>3 else "test"
    with LAB["portal"](cmd,env,tmp,mode!="test") as (admin,ids), phone(cmd,env,tmp) as (employee,pair):
        if mode=="test":
            return exercise(admin,ids,employee,pair)
        if mode=="--browser":
            # Fresh fixtures allocate employee 3 to the first UI creation.
            payload=dict(host=admin,employee=employee,ticket=(tmp/"ticket").read_text())
            proc=subprocess.Popen(["node",browser],stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE,text=True)
            try:
                proc.stdin.write(json.dumps(payload)+"\n")
                proc.stdin.flush()
                if proc.stdout.readline().strip()!="profile":
                    raise RuntimeError("Browser did not reach enrollment")
                proc.stdin.write(pair("3")+"\n")
                proc.stdin.flush()
                out,_=proc.communicate(timeout=85)
                print(out)
                if proc.returncode:
                    raise RuntimeError("Browser checks failed")
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            return
        print(f"Employee preview http://{employee}/ in a different browser profile")
        while True:
            owner = input("Enter a fictional employee number after inviting, or q to stop: ").strip()
            if owner=="q":
                return
            try:
                print("Private 30-minute simulation profile",pair(owner))
            except ValueError as error:
                print(error)


if __name__=="__main__":
    if len(sys.argv) not in (3,4) or (len(sys.argv)==4 and sys.argv[3] not in ("--browser","--preview")):
        sys.exit("Pass MariaDB bin directory and PHP executable, optionally --preview or --browser")
    try:
        with tempfile.TemporaryDirectory(prefix="m55-") as folder:
            LAB["run"](Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),Path(folder),lab=main)
    except KeyboardInterrupt:
        pass
