"""Private lab launcher. Accept executable paths only, never a DSN."""
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
FIX = HERE.parent / "m52"
ROOT = HERE.parents[1]


def run(bin_dir, php, tmp, lab=None, *, temporary_cards=False, integration=False):
    ext = ".exe" if os.name == "nt" else ""
    data = tmp / "fixtures"
    init = [bin_dir / ("mariadb-install-db" + ext)]
    init += ["--skip-networking"] if ext else ["--no-defaults", "--skip-test-db"]
    subprocess.run(init + [f"--datadir={data}"], cwd=tmp, check=True, timeout=90)
    server = [bin_dir / ("mariadbd" + ext), "--no-defaults",
              f"--datadir={data}", f"--tmpdir={tmp}", "--skip-name-resolve"]
    if ext:
        server.append("--console")
    password = secrets.token_hex(24)
    marker = secrets.token_hex(24)
    install = (ROOT / "install.sh").read_text(encoding="utf8").replace("\\\x60", "\x60")
    panel = re.search(r"CREATE TABLE IF NOT EXISTS .users. \(.*?;", install, re.S).group()
    setup = ["CREATE DATABASE users;", "USE users;", panel, "CREATE DATABASE access;",
             "USE access;", (ROOT / "database_migration.sql").read_text(encoding="utf8"),
             "USE access;", "SET sql_mode='STRICT_ALL_TABLES';"]
    setup.extend((FIX / name).read_text(encoding="utf8")
                 for name in (("legacy.sql",) if integration else ("legacy.sql", "proposal.sql", "seed.sql")))
    account = "'m53'@'127.0.0.1'"
    setup += ["CREATE TABLE lab_marker (nonce CHAR(48));",
              f"INSERT INTO lab_marker VALUES ('{marker}');"]
    grants = [
              f"CREATE USER {account} IDENTIFIED BY '{password}';",
              f"GRANT SELECT(id,active,admin) ON users.users TO {account};",
              f"GRANT SELECT ON access.lab_marker TO {account};",
              f"GRANT SELECT ON access.cards TO {account};"]
    if temporary_cards:
        grants.append(f"GRANT CREATE TEMPORARY TABLES ON access.* TO {account};")
    if lab:
        grants.append(f"GRANT SELECT ON access.m52_card_links TO {account};")
    for table in ("employees", "devices", "credentials", "enrollments", "operations", "events"):
        rights = "SELECT,INSERT" if table in ("events", "operations") else "SELECT,INSERT,UPDATE"
        grants.append(f"GRANT {rights} ON access.m52_{table} TO {account};")
    if integration:
        # Separate migration and runtime privileges on the same loopback test runner.
        migrator = secrets.token_hex(24)
        grants = grants[:1] + [
            f"GRANT SELECT,INSERT,UPDATE,DELETE ON users.* TO {account};",
            f"GRANT SELECT,INSERT,UPDATE,DELETE ON access.* TO {account};",
            f"CREATE USER 'ddl'@'127.0.0.1' IDENTIFIED BY '{migrator}';",
            "GRANT SELECT,INSERT,UPDATE,CREATE,ALTER,DROP,REFERENCES ON access.* TO 'ddl'@'127.0.0.1';"]
        (tmp/'db.cnf').write_text(f"[client]\nuser=ddl\npassword={migrator}\n", encoding='ascii')
    grants.insert(0, "ALTER USER 'root'@'localhost' IDENTIFIED BY '" + secrets.token_hex(32) + "';")
    init_sql = tmp / "grants.sql"
    init_sql.write_text("\n".join(grants)+"\n", encoding="ascii")
    boot = subprocess.run(server + ["--bootstrap", "--skip-networking"], cwd=tmp,
                          input=("\n".join(setup)+"\n").encode(), capture_output=True, timeout=90)
    if boot.returncode:
        # Never print bootstrap statements containing random local passwords.
        errors = re.findall(rb"ERROR: (\d+)", boot.stderr)
        raise RuntimeError(f"Private bootstrap failed {errors}")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    cmd = [php]
    if ext:
        cmd += ["-n", "-d", f"extension_dir={php.parent / 'ext'}", "-d", "extension=pdo_mysql"]
    cmd += [HERE / "worker.php"]
    env = dict(os.environ, M53_PORT=str(port), M53_MARK=marker, M53_PASS=password)
    db = subprocess.Popen(server + [f"--init-file={init_sql}", "--bind-address=127.0.0.1", f"--port={port}",
                                    "--local-infile=0", f"--socket={tmp / 'db.sock'}"],
                          cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(600):  # Allow slow CPU-only Debian guests to finish startup.
            if db.poll() is not None:
                raise RuntimeError("Private server exited")
            with socket.socket() as sock:
                sock.settimeout(.12)
                if sock.connect_ex(("127.0.0.1", port)) == 0:
                    break
            time.sleep(.05)
        else:
            raise TimeoutError("Private server startup")
        if lab:
            return lab(cmd[:-1], env, tmp)
        import runpy
        runpy.run_path(str(HERE / "scenarios.py"))["exercise"](cmd, env)
    finally:
        if db.poll() is None:
            db.terminate()
            db.wait(timeout=20)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Pass portable MariaDB bin and PHP executable")
    with tempfile.TemporaryDirectory(prefix="m53-") as tmp:
        run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(tmp))
