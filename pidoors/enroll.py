"""Enroll a new listener against the administrator-provisioned CA only."""

import http.client
import json
import os
import ssl
import sys
from pathlib import Path


def enroll(host, ca, user, name, ip, csr, output):
    context = ssl.create_default_context(cafile=ca)
    client = http.client.HTTPSConnection(host, context=context, timeout=10)
    try:
        body = dict(db_user=user, db_pass=os.environ['ENROLL_PASSWORD'],
                    enrollment_token=os.environ['ENROLL_SECRET'], csr=Path(csr).read_text(),
                    door_name=name, door_ip=ip)
        client.request('POST', '/api/certs/sign', json.dumps(body),
                       {'Content-Type': 'application/json'})
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f'Certificate enrollment failed (HTTP {response.status})')
        Path(output).write_text(json.load(response)['cert'])
    finally:
        client.close()


if __name__ == '__main__':
    enroll(*sys.argv[1:])
