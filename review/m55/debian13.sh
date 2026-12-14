#!/bin/bash
# Run via bash on a disposable Debian 13 VM, from the repository root.
set -euo pipefail
. /etc/os-release
[[ "$ID" == debian && "$VERSION_ID" == 13 && "$EUID" != 0 ]]
[[ "${M54_DISPOSABLE:-}" == YES && -f review/m54/lab.py ]]
export PATH="/usr/sbin:/usr/bin:/sbin:/bin"
umask 077
scratch=$(mktemp -d /tmp/m54-debian.XXXXXXXX)
trap 'rm -f -- "$scratch/mariadbd" "$scratch/mariadb-install-db"; rmdir -- "$scratch"' EXIT
export TMPDIR="$scratch"
for bin in mariadbd mariadb-install-db; do
  ln -s "$(command -v "$bin")" "$scratch/$bin"
done
python3 --version
php -v
php -r 'exit(extension_loaded("pdo_mysql") ? 0 : 1);'
mariadbd --no-defaults --version
python3 -B review/m52/test_contract.py
php -n review/m52/legacy.php
python3 -B review/m52/lab.py "$scratch"
python3 -B review/m53/run.py "$scratch" "$(command -v php)"
python3 -B review/m54/lab.py "$scratch" "$(command -v php)"
python3 -B review/m54/physical.py "$scratch" "$(command -v php)"
python3 -B review/m55/lab.py "$scratch" "$(command -v php)"
echo 'Completed disposable migration, recovery, concurrency and HTTP checks.'
