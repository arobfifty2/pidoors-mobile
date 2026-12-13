#!/bin/bash
#
# PiDoors Door Controller Entrypoint — replicates install.sh door controller path
# Sets up /opt/pidoors with config, TLS, and runs pidoors.py with mock GPIO.
#
# Source files are bind-mounted at /src/ (read-only) and copied
# into /opt/pidoors at startup, so code changes are picked up
# on container restart.
#

set -e
# Fail on unset variables too, so a missing secret can never silently default.
set -u
TLS_PROFILE=/etc/pidoors-tls.cnf
test -s "$TLS_PROFILE" || { echo "Missing TLS profile" >&2; exit 1; }

INSTALL_DIR="/opt/pidoors"
DOOR_NAME="docker_door"
DB_HOST="server"
DB_USER="pidoors"
DB_NAME="access"
LISTEN_PORT=8443

log() { echo "[door] $1"; }

# ──────────────────────────────────────────────
# Secret — REQUIRED from the environment, NO default.
# Door access-control: fail CLOSED (exit non-zero) rather than connecting to
# the DB with a guessable default password. Injected by docker-compose.yml.
# Must match the server's DB_PASS for the 'pidoors' DB user.
# ──────────────────────────────────────────────
DB_PASS="${DB_PASS:-}"
if [ -z "$DB_PASS" ]; then
    log "FATAL: required secret 'DB_PASS' is not set."
    log "       Set it in your environment / .env file (see .env.example)."
    log "       Refusing to start with a default credential."
    exit 1
fi

# Ensure directories exist (defensive — Dockerfile creates them,
# but brace expansion may fail in some Docker build shells)
mkdir -p "$INSTALL_DIR/conf" "$INSTALL_DIR/cache" "$INSTALL_DIR/readers" "$INSTALL_DIR/formats"

# Compose starts us after the server is healthy. Only the public CA is shared.
install -m 600 /run/pidoors-trust/ca.pem "$INSTALL_DIR/conf/ca.pem"
CA_PATH="$INSTALL_DIR/conf/ca.pem"
openssl verify -CAfile "$CA_PATH" -x509_strict -check_ss_sig "$CA_PATH"
cp /src/pidoors/db_tls.py "$INSTALL_DIR/"
log "Checking verified database connection..."
"$INSTALL_DIR/venv/bin/python3" -c "
import os, sys
sys.path.insert(0, '$INSTALL_DIR')
from db_tls import connect_verified
db = connect_verified('$INSTALL_DIR/conf/ca.pem', host='$DB_HOST', user='$DB_USER',
                      password=os.environ['DB_PASS'], database='$DB_NAME', connect_timeout=5)
db.close()
"
cp /src/pidoors/pidoors.py "$INSTALL_DIR/"
[ -d /src/pidoors/readers ] && cp -r /src/pidoors/readers/* "$INSTALL_DIR/readers/" 2>/dev/null || true
[ -d /src/pidoors/formats ] && cp -r /src/pidoors/formats/* "$INSTALL_DIR/formats/" 2>/dev/null || true
[ -f /src/VERSION ] && cp /src/VERSION "$INSTALL_DIR/"
[ -f /src/pidoors/pidoors-update.sh ] && cp /src/pidoors/pidoors-update.sh "$INSTALL_DIR/" && chmod +x "$INSTALL_DIR/pidoors-update.sh"
chmod +x "$INSTALL_DIR/pidoors.py"

# ──────────────────────────────────────────────
# Generate TLS certificate for push listener
# (mirrors install.sh lines 749–772)
# ──────────────────────────────────────────────
if true; then
    log "Generating TLS certificate for push listener..."
    openssl genrsa -out "$INSTALL_DIR/conf/listener.key" 2048 2>/dev/null
    openssl req -new -key "$INSTALL_DIR/conf/listener.key" \
        -out "$INSTALL_DIR/conf/listener.csr" \
        -subj "/CN=$DOOR_NAME" 2>/dev/null

    CONTROLLER_IP=$(hostname -i | awk '{print $1}')
    # An empty token explicitly selects polling. Never downgrade failed enrollment.
    if [ -n "${ENROLLMENT_TOKEN:-}" ]; then
        ENROLL_PASSWORD="$DB_PASS" ENROLL_SECRET="$ENROLLMENT_TOKEN" \
            "$INSTALL_DIR/venv/bin/python3" "/src/pidoors/enroll.py" "$DB_HOST" "$CA_PATH" "$DB_USER" "$DOOR_NAME" "$CONTROLLER_IP" \
            "$INSTALL_DIR/conf/listener.csr" "$INSTALL_DIR/conf/listener.crt"
        openssl verify -x509_strict -purpose sslserver -verify_ip "$CONTROLLER_IP" -trusted "$CA_PATH" "$INSTALL_DIR/conf/listener.crt"
        log "TLS certificate signed by PiDoors CA"
    else
        # Explicit polling-only setup
        openssl x509 -req -sha256 -signkey "$INSTALL_DIR/conf/listener.key" \
            -extensions server_leaf -extfile <(cat "$TLS_PROFILE"; echo "subjectAltName=DNS:$DOOR_NAME,IP:$CONTROLLER_IP") \
            -in "$INSTALL_DIR/conf/listener.csr" \
            -out "$INSTALL_DIR/conf/listener.crt" \
            -days 3650 > /dev/null 2>&1
        openssl verify -x509_strict -check_ss_sig -purpose sslserver -verify_ip "$CONTROLLER_IP" \
            -trusted "$INSTALL_DIR/conf/listener.crt" "$INSTALL_DIR/conf/listener.crt"
        log "TLS certificate generated (self-signed — polling only)"
    fi
    rm -f "$INSTALL_DIR/conf/listener.csr"
fi

# ──────────────────────────────────────────────
# Generate API key (mirrors install.sh line 744)
# ──────────────────────────────────────────────
API_KEY_FILE="$INSTALL_DIR/conf/.api_key"
if [ ! -f "$API_KEY_FILE" ]; then
    openssl rand -hex 32 > "$API_KEY_FILE"
    log "API key generated"
fi
API_KEY=$(cat "$API_KEY_FILE")

# ──────────────────────────────────────────────
# Write config.json (mirrors install.sh lines 775–790)
# ──────────────────────────────────────────────
log "Writing config.json..."
cat > "$INSTALL_DIR/conf/config.json" <<EOF
{
    "$DOOR_NAME": {
        "reader_type": "wiegand",
        "d0": 24,
        "d1": 23,
        "wiegand_format": "auto",
        "unlock_value": 1,
        "open_delay": 5,
        "latch_gpio": 18,
        "sqladdr": "$DB_HOST",
        "sqluser": "$DB_USER",
        "sqlpass": "$DB_PASS",
        "sqldb": "$DB_NAME",
        "api_key": "$API_KEY",
        "enrollment_token": "${ENROLLMENT_TOKEN:-}",
        "listen_port": $LISTEN_PORT
    }
}
EOF

# ──────────────────────────────────────────────
# Write zone.json (mirrors install.sh lines 794–799)
# ──────────────────────────────────────────────
cat > "$INSTALL_DIR/conf/zone.json" <<EOF
{
    "zone": "$DOOR_NAME"
}
EOF

# ──────────────────────────────────────────────
# Set permissions (mirrors install.sh lines 815–825)
# ──────────────────────────────────────────────
chmod 700 "$INSTALL_DIR/cache"
chmod 600 "$INSTALL_DIR/conf/config.json"
chmod 600 "$INSTALL_DIR/conf/listener.key" 2>/dev/null || true
chmod 644 "$INSTALL_DIR/conf/listener.crt" 2>/dev/null || true

# ──────────────────────────────────────────────
# Register door in database (mirrors install.sh lines 874–894)
# ──────────────────────────────────────────────
log "Registering door in database..."
"$INSTALL_DIR/venv/bin/python3" -c "
import os, sys
sys.path.insert(0, '$INSTALL_DIR')
from db_tls import connect_verified
db = connect_verified('$INSTALL_DIR/conf/ca.pem', host='$DB_HOST', user='$DB_USER',
                      password=os.environ['DB_PASS'], database='$DB_NAME', connect_timeout=5)
cur = db.cursor()
cur.execute('''
    INSERT IGNORE INTO doors (name, location, description)
    VALUES ('$DOOR_NAME', 'Docker Test', 'Simulated controller in Docker')
''')
cur.execute('UPDATE doors SET api_key = %s, listen_port = %s WHERE name = %s',
            ('$API_KEY', $LISTEN_PORT, '$DOOR_NAME'))
db.commit()
db.close()
print('[door] Door registered with push API key')
"

# ──────────────────────────────────────────────
# Launch pidoors.py with mock GPIO
# (mirrors install.sh systemd service, line 849)
# Uses mock_gpio.py instead of rpi-lgpio since there's no real GPIO
# ──────────────────────────────────────────────
log "================================================"
log "Starting door controller: $DOOR_NAME"
log "  DB host:    $DB_HOST"
log "  Reader:     wiegand (mock GPIO)"
log "  Listen:     :$LISTEN_PORT"
log "================================================"

cd "$INSTALL_DIR"
export PYTHONUNBUFFERED=1
exec "$INSTALL_DIR/venv/bin/python3" -u -c "
# Import mock GPIO before pidoors.py tries to import RPi.GPIO
import sys
sys.path.insert(0, '/opt/pidoors')
import mock_gpio  # registers RPi.GPIO in sys.modules
exec(open('/opt/pidoors/pidoors.py').read())
"
