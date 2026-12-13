"""Synthetic wire contract. No platform dependencies or persistent storage."""

SERVICE_UUID = '7ae40001-b6ec-4afb-95ce-a287f25e9e35'
MESSAGE_UUID = '7ae40002-b6ec-4afb-95ce-a287f25e9e35'
REPLIES = {b'PING': b'PONG', b'HELLO': b'WORLD'}


class Rejected(ValueError):
    """Fixed error category, never the submitted bytes."""


class Mailbox:
    def __init__(self):
        self._value = b'READY'

    def read(self, offset=0):
        if not 0 <= offset <= len(self._value):
            raise Rejected('InvalidOffset')
        return self._value[offset:]

    def write(self, data, offset=0):
        if offset:
            raise Rejected('InvalidOffset')
        if len(data) not in (4, 5):
            raise Rejected('InvalidValueLength')
        if data not in REPLIES:
            raise Rejected('NotPermitted')
        self._value = REPLIES[data]
