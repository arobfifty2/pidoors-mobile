"""Disposable, networkless MariaDB exercises. No client, DSN or existing datadir."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(name):
    return (HERE / name).read_text(encoding="utf8")


def require(condition):
    return ("CREATE TEMPORARY TABLE IF NOT EXISTS proof(ok INT NOT NULL CHECK(ok=1));\n"
            "INSERT INTO proof SELECT IF((" + condition + "),1,0);\n")


def legacy():
    return require("""
      (SELECT COUNT(*) FROM users.users WHERE active AND admin AND id=1)=1 AND
      (SELECT COUNT(*) FROM users.users WHERE active AND admin)=1 AND
      (SELECT COUNT(*) FROM cards WHERE id=701 AND card_id='FAKE-A' AND
       active AND doors='Sim-A' AND group_id=901 AND schedule_id=902 AND card_type='wiegand')=1 AND
      (SELECT COUNT(*) FROM cards WHERE id=702 AND NOT active AND card_type='nfc')=1 AND
      (SELECT doors FROM access_groups WHERE id=901)='["Sim-B"]' AND
      (SELECT COUNT(*) FROM schedule_windows WHERE schedule_id=902)=2 AND
      (SELECT COUNT(*) FROM holidays WHERE name='Fixture Day' AND access_denied)=1
    """)


def run(binary_dir, tmp):
    exe = ".exe" if os.name == "nt" else ""
    data = tmp / "fresh"
    init = [binary_dir / ("mariadb-install-db" + exe)]
    init += ["--skip-networking"] if exe else ["--no-defaults", "--skip-test-db"]
    subprocess.run(init + [f"--datadir={data}"], cwd=tmp, check=True, timeout=90)

    def sql(folder, statements, expected=None):
        args = [binary_dir / ("mariadbd" + exe), "--no-defaults", "--bootstrap",
                "--skip-networking", f"--datadir={folder}", f"--tmpdir={tmp}"]
        if exe:
            args.append("--console")
        proc = subprocess.run(args, input=(statements + "\n").encode(), cwd=tmp,
                              capture_output=True, timeout=90)
        log = (proc.stdout + proc.stderr).decode(errors="replace")
        if expected is None and proc.returncode == 0:
            return
        if expected and proc.returncode and re.search(r"ERROR: " + expected + r"\b", log):
            return
        raise RuntimeError(f"Expected {expected or 'success'}\n{log[-1500:]}")

    install = (ROOT / "install.sh").read_text(encoding="utf8").replace("\\\x60", "\x60")
    panel = re.search(r"CREATE TABLE IF NOT EXISTS .users. \(.*?;", install, re.S).group()
    migration = (ROOT / "database_migration.sql").read_text(encoding="utf8")
    base = "CREATE DATABASE users;\nUSE users;\n" + panel + "\nCREATE DATABASE access;\nUSE access;\n"
    use = "USE access;\nSET sql_mode='STRICT_ALL_TABLES';\n"
    ddl = read("proposal.sql")
    sql(data, base + migration + "\n" + use)
    empty = tmp / "empty"
    shutil.copytree(data, empty)
    sql(empty, use + ddl + require("(SELECT COUNT(*) FROM cards)=0 AND "
        "(SELECT COUNT(*) FROM m52_employees)=0"))
    print("PASS fresh schema without fixture rows")
    sql(data, use + read("legacy.sql") + legacy())
    print("PASS 0.4.11 migration and populated physical baseline")
    snapshot = tmp / "cold"
    shutil.copytree(data, snapshot)
    sql(data, use + ddl + read("seed.sql") + ddl + legacy() +
        require("(SELECT COUNT(*) FROM m52_card_links WHERE employee_id=1)=2 AND "
                "(SELECT COUNT(*) FROM m52_devices WHERE employee_id=1)=2"))
    print("PASS additive migration and populated rerun")
    for case, query, error in [
        ("duplicate pending", "INSERT INTO m52_enrollments(id,employee_id,verifier_digest,expires_at,state) VALUES(44,1,UNHEX(SHA2('X',256)),'2031-01-01','pending');", "1062"),
        ("duplicate acceptance", "INSERT INTO m52_devices VALUES(53,1,41,'bound',1);", "1062"),
        ("wrong employee", "UPDATE m52_credentials SET employee_id=2 WHERE id=61;", "1452"),
        ("duplicate active", "INSERT INTO m52_credentials VALUES(63,1,51,'active','2032-01-01',1,NULL,DEFAULT);", "1062"),
        ("orphan permission", "UPDATE m52_policy SET group_id=99999 WHERE credential_id=61;", "1452"),
    ]:
        sql(data, use + query, error)
        print("PASS rejected", case)
    sql(data, use + read("transactions.sql") + legacy())
    print("PASS lifecycle isolation, rollback and legacy administration")
    # A duplicate event aborts this bootstrap session with a pending change.
    # Require an actual rollback on disconnect in addition to the explicit rollback.
    sql(data, use + """START TRANSACTION;
UPDATE m52_credentials SET state='suspended',revision=2 WHERE id=62;
INSERT INTO m52_events VALUES('req-a','panel',1,'credential',62,2,'suspend','active','suspended','2030-01-01','fixture');
""", "1062")
    sql(data, use + require("(SELECT COUNT(*) FROM m52_credentials WHERE id=62 "
        "AND state='active' AND revision=1)=1 AND (SELECT COUNT(*) FROM m52_events)=2"))
    print("PASS failed audit insert leaves no mutation after disconnect")
    recovered = tmp / "recovered"
    shutil.copytree(snapshot, recovered)
    sql(recovered, use + legacy() + require("NOT EXISTS (SELECT 1 FROM information_schema.tables "
        "WHERE table_schema='access' AND table_name LIKE 'm52%')"))
    print("PASS cold restore into separate directory")
    variant = """ALTER TABLE cards MODIFY card_id VARCHAR(32) NULL;
INSERT INTO cards(id,card_id,user_id,facility) VALUES(703,NULL,'F3','SIM');
"""
    sql(recovered, use + variant + ddl.split("CREATE TABLE IF NOT EXISTS m52_devices")[0])
    sql(recovered, use + ddl + read("seed.sql") +
        "INSERT INTO m52_card_links VALUES(703,2);\nUPDATE cards SET card_id='FAKE-C' WHERE id=703;\n" +
        require("(SELECT employee_id FROM m52_card_links WHERE card_pk=703)=2") + legacy())
    print("PASS partial DDL resume and nullable-card variant")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Pass a local MariaDB bin directory only")
    with TemporaryDirectory(prefix="pidoors-m52-") as folder:
        run(Path(sys.argv[1]).resolve(), Path(folder))
