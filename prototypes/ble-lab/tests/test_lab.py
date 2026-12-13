"""No adapter, BlueZ daemon, system bus, network or PiDoors modules required."""

import asyncio
import inspect
import unittest

from dbus_next import DBusError, Message, Variant
from dbus_next.message_bus import BaseMessageBus

import ble_lab as lab
from lab_protocol import Mailbox, Rejected


def invoke(obj, name, *args):
    # dbus-next's @method wrapper discards the direct Python return value.
    return inspect.unwrap(getattr(type(obj), name))(obj, *args)


class ProtocolTests(unittest.TestCase):
    def test_exchange_and_restart(self):
        box = Mailbox()
        for request, result in [(b'PING', b'PONG'), (b'HELLO', b'WORLD'), (b'PING', b'PONG')]:
            box.write(request)
            self.assertEqual(box.read(), result)
        self.assertEqual(Mailbox().read(), b'READY')

    def test_no_echo_or_partial_changes(self):
        box = Mailbox()
        box.write(b'HELLO')
        for data in (b'', b'ping', b'PING\n', b'\xff' * 4, b'other', b'x' * 512):
            with self.subTest(data=data[:5]), self.assertRaises(Rejected):
                box.write(data)
            self.assertEqual(box.read(), b'WORLD')

    def test_offsets(self):
        box = Mailbox()
        self.assertEqual(box.read(2), b'ADY')
        self.assertEqual(box.read(5), b'')
        with self.assertRaises(Rejected):
            box.read(6)
        with self.assertRaises(Rejected):
            box.write(b'PING', 1)


class GattTests(unittest.TestCase):
    def test_request_then_read(self):
        obj = lab.Messages()
        invoke(obj, 'WriteValue', b'PING', {'type': Variant('s', 'request')})
        self.assertEqual(invoke(obj, 'ReadValue', {}), b'PONG')
        self.assertEqual(invoke(obj, 'ReadValue', {'offset': Variant('q', 1)}), b'ONG')
        invoke(obj, 'WriteValue', b'HELLO', {})
        self.assertEqual(invoke(obj, 'ReadValue', {}), b'WORLD')
        self.assertEqual((obj.writes, obj.reads), (2, 3))

    def test_rejections_and_no_payload_in_errors(self):
        obj = lab.Messages()
        cases = [(b'NOPE', {}, 'NotPermitted'),
                 (b'BAD', {}, 'InvalidValueLength'),
                 (b'PING', {'offset': Variant('q', 1)}, 'InvalidOffset'),
                 (b'PING', {'type': Variant('s', 'command')}, 'NotSupported'),
                 (b'PING', {'type': Variant('s', 'reliable')}, 'NotSupported'),
                 (b'PING', {'prepare-authorize': Variant('b', True)}, 'NotSupported')]
        for data, options, reason in cases:
            with self.assertRaises(DBusError) as err:
                invoke(obj, 'WriteValue', data, options)
            self.assertEqual(err.exception.type, 'org.bluez.Error.' + reason)
            self.assertNotIn(data.decode(), str(err.exception))
        self.assertEqual(obj.rejected, len(cases))
        self.assertEqual(invoke(obj, 'ReadValue', {}), b'READY')

    def test_discovery_and_wire_signatures(self):
        # Exercise the pinned library's actual ObjectManager serializer without a socket.
        bus = object.__new__(BaseMessageBus)
        obj = lab.Messages()
        ad = lab.Advertisement(asyncio.Event())
        bus._path_exports = {lab.SERVICE: [lab.Service()], lab.CHAR: [obj], lab.AD: [ad]}
        msg = Message(path=lab.ROOT, interface='org.freedesktop.DBus.ObjectManager',
                      member='GetManagedObjects', serial=1)
        replies = []
        bus._default_get_managed_objects_handler(msg, replies.append)
        self.assertTrue(replies[0]._marshall())
        objects = replies[0].body[0]
        self.assertEqual(set(objects), {lab.SERVICE, lab.CHAR})
        service = objects[lab.SERVICE]['org.bluez.GattService1']
        self.assertTrue(service['Primary'].value)
        self.assertEqual(ad.ServiceUUIDs, [service['UUID'].value])
        props = objects[lab.CHAR][obj.name]
        self.assertEqual(props['Service'].value, lab.SERVICE)
        self.assertEqual(props['UUID'].value, lab.MESSAGE_UUID)
        self.assertEqual(props['Flags'].value, ['read', 'write'])
        self.assertEqual({m.name: (m.in_signature, m.out_signature)
                          for m in obj.introspect().methods},
                         {'ReadValue': ('a{sv}', 'ay'), 'WriteValue': ('aya{sv}', '')})


class FakeBus:
    def __init__(self, stop, fail=None, release=False):
        self.stop, self.fail, self.release = stop, fail, release
        self.objects, self.calls = {}, []

    def export(self, path, obj):
        self.objects[path] = obj

    def unexport(self, path):
        del self.objects[path]

    async def call(self, msg):
        self.calls.append(msg.member)
        msg.serial = len(self.calls)
        msg._marshall()
        if msg.member == self.fail:
            return Message.new_error(msg, 'org.bluez.Error.Failed', 'synthetic')
        if msg.member == 'RegisterAdvertisement':
            if self.release:
                invoke(self.objects[lab.AD], 'Release')
            else:
                self.stop.set()
        return Message.new_method_return(msg)


class LifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_reverse_cleanup(self):
        bus = FakeBus(asyncio.Event())
        with self.assertLogs('ble-lab', level='INFO') as logs:
            await lab.serve(bus, 'hci0', bus.stop, 1)
        self.assertIn('reads=0 writes=0 rejected=0', logs.output[-1])
        self.assertEqual(bus.calls, ['RegisterApplication', 'RegisterAdvertisement',
                                     'UnregisterAdvertisement', 'UnregisterApplication'])
        self.assertFalse(bus.objects)

    async def test_partial_registration(self):
        for failed in ('RegisterApplication', 'RegisterAdvertisement'):
            bus = FakeBus(asyncio.Event(), fail=failed)
            with self.assertRaises(RuntimeError):
                await lab.serve(bus, 'hci0', bus.stop, 1)
            self.assertFalse(bus.objects)
            self.assertEqual(bus.calls[-1], 'UnregisterApplication'
                             if failed == 'RegisterAdvertisement' else 'RegisterApplication')

    async def test_release_avoids_duplicate_unregister(self):
        bus = FakeBus(asyncio.Event(), release=True)
        await lab.serve(bus, 'hci0', bus.stop, 1)
        self.assertNotIn('UnregisterAdvertisement', bus.calls)
        self.assertFalse(bus.objects)

    async def test_unregister_error_still_cleans_application(self):
        bus = FakeBus(asyncio.Event(), fail='UnregisterAdvertisement')
        with self.assertLogs('ble-lab', level='WARNING'):
            await lab.serve(bus, 'hci0', bus.stop, 1)
        self.assertEqual(bus.calls[-1], 'UnregisterApplication')
        self.assertFalse(bus.objects)

    async def test_expiry_without_phone(self):
        class IdleBus(FakeBus):
            async def call(self, msg):
                reply = await super().call(msg)
                self.stop.clear()
                return reply

        bus = IdleBus(asyncio.Event())
        with self.assertLogs('ble-lab', level='INFO') as logs:
            await lab.serve(bus, 'hci0', bus.stop, 0)
        self.assertTrue(any('expired' in line for line in logs.output))
        self.assertEqual(bus.calls[-2:], ['UnregisterAdvertisement', 'UnregisterApplication'])
        self.assertFalse(bus.objects)
