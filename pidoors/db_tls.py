"""Verified MariaDB connections for the controller, installer and updater."""

import ssl

import pymysql
from pymysql.constants import CLIENT


class _TLSConnection(pymysql.connections.Connection):
    def _request_authentication(self):
        # PyMySQL 1.1.1 otherwise skips socket wrapping when CLIENT.SSL is
        # absent. Refuse before the parent sends any authentication data.
        if not self.ssl or not (self.server_capabilities & CLIENT.SSL):
            raise ssl.SSLError('MariaDB connection requires TLS')
        return super()._request_authentication()


def connect_verified(ca_path, *, host, user, password, database, connect_timeout):
    if not ca_path or not host:
        raise ValueError('A provisioned CA and database host are required')
    # Use one option family. PyMySQL rebuilds ssl from the ssl_* arguments.
    return _TLSConnection(
        host=host, user=user, password=password, database=database,
        connect_timeout=connect_timeout, ssl_ca=ca_path,
        ssl_verify_cert=True, ssl_verify_identity=True,
    )
