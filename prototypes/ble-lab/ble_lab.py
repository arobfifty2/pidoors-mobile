"""Foreground BlueZ peripheral for the isolated synthetic BLE lab."""

import argparse
import asyncio
import logging
import re
import signal

from dbus_next import BusType, DBusError, Message, MessageType, PropertyAccess
from dbus_next.aio import MessageBus
from dbus_next.service import ServiceInterface, dbus_property, method

from lab_protocol import Mailbox, Rejected, SERVICE_UUID, MESSAGE_UUID

ROOT = '/org/example/blelab/gatt'
SERVICE = ROOT + '/service0'
CHAR = SERVICE + '/char0'
AD = '/org/example/blelab/advertisement0'
GATT = 'org.bluez.GattManager1'
ADV = 'org.bluez.LEAdvertisingManager1'
LOG = logging.getLogger('ble-lab')


class Service(ServiceInterface):
    def __init__(self):
        super().__init__('org.bluez.GattService1')

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> 's':
        return SERVICE_UUID

    @dbus_property(access=PropertyAccess.READ)
    def Primary(self) -> 'b':
        return True


class Messages(ServiceInterface):
    def __init__(self):
        super().__init__('org.bluez.GattCharacteristic1')
        self.box = Mailbox()
        self.reads = self.writes = self.rejected = 0

    @dbus_property(access=PropertyAccess.READ)
    def UUID(self) -> 's':
        return MESSAGE_UUID

    @dbus_property(access=PropertyAccess.READ)
    def Service(self) -> 'o':
        return SERVICE

    @dbus_property(access=PropertyAccess.READ)
    def Flags(self) -> 'as':
        return ['read', 'write']

    def _reject(self, reason):
        self.rejected += 1
        raise DBusError('org.bluez.Error.' + reason, 'Synthetic message rejected')

    @method()
    def ReadValue(self, options: 'a{sv}') -> 'ay':
        try:
            result = self.box.read(options['offset'].value if 'offset' in options else 0)
        except Rejected as exc:
            self._reject(str(exc))
        self.reads += 1
        return result

    @method()
    def WriteValue(self, value: 'ay', options: 'a{sv}'):
        if (('type' in options and options['type'].value != 'request') or
                ('prepare-authorize' in options and options['prepare-authorize'].value)):
            self._reject('NotSupported')
        try:
            self.box.write(value, options['offset'].value if 'offset' in options else 0)
        except Rejected as exc:
            self._reject(str(exc))
        self.writes += 1


class Advertisement(ServiceInterface):
    def __init__(self, stop):
        super().__init__('org.bluez.LEAdvertisement1')
        self.stop = stop
        self.released = False

    @dbus_property(access=PropertyAccess.READ)
    def Type(self) -> 's':
        return 'peripheral'

    @dbus_property(access=PropertyAccess.READ)
    def ServiceUUIDs(self) -> 'as':
        return [SERVICE_UUID]

    @dbus_property(access=PropertyAccess.READ)
    def LocalName(self) -> 's':
        return 'PD-Lab'

    @method()
    def Release(self):
        self.released = True
        self.stop.set()


async def manager(bus, adapter, interface, member, path):
    register = member.startswith('Register')
    request = Message(destination='org.bluez', path='/org/bluez/' + adapter,
                      interface=interface, member=member,
                      signature='oa{sv}' if register else 'o',
                      body=[path, {}] if register else [path])
    reply = await asyncio.wait_for(bus.call(request), 10)
    if reply.message_type == MessageType.ERROR:
        raise RuntimeError(f'{member} failed: {reply.error_name}')


async def serve(bus, adapter, stop, seconds):
    messages = Messages()
    ad = Advertisement(stop)
    exported = []
    registered = []
    try:
        # dbus-next implements ObjectManager for the descendants of ROOT.
        # The advertisement must be outside that subtree.
        for path, obj in [(SERVICE, Service()), (CHAR, messages), (AD, ad)]:
            bus.export(path, obj)
            exported.append(path)
        for interface, kind, path in [(GATT, 'Application', ROOT), (ADV, 'Advertisement', AD)]:
            if stop.is_set():
                return
            await manager(bus, adapter, interface, 'Register' + kind, path)
            registered.append((interface, kind, path))
        LOG.info('Advertising PD-Lab on %s for up to %d seconds', adapter, seconds)
        try:
            await asyncio.wait_for(stop.wait(), seconds)
        except asyncio.TimeoutError:
            LOG.info('Session expired')
    finally:
        for interface, kind, path in reversed(registered):
            if path == AD and ad.released:
                continue
            try:
                await manager(bus, adapter, interface, 'Unregister' + kind, path)
            except Exception:
                LOG.warning('Could not unregister %s; closing bus connection', kind)
        for path in reversed(exported):
            bus.unexport(path)
        LOG.info('Stopped: reads=%d writes=%d rejected=%d',
                 messages.reads, messages.writes, messages.rejected)


async def run(adapter, seconds):
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    try:
        await serve(bus, adapter, stop, seconds)
    finally:
        bus.disconnect()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adapter', default='hci0')
    parser.add_argument('--seconds', type=int, default=300)
    args = parser.parse_args()
    if not re.fullmatch(r'hci[0-9]+', args.adapter) or not 1 <= args.seconds <= 900:
        parser.error('Use an hciN adapter and a duration from 1 to 900 seconds')
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    try:
        asyncio.run(run(args.adapter, args.seconds))
    except (OSError, RuntimeError, DBusError, asyncio.TimeoutError) as exc:
        parser.exit(1, f'BLE lab stopped: {type(exc).__name__}: {exc}\n')


if __name__ == '__main__':
    main()
