import { PermissionsAndroid, Platform } from 'react-native';
import { BleManager, State, type Subscription } from 'react-native-ble-plx';
import { CHARACTERISTIC, SERVICE, LabError } from './session';
import type { Adapter, Command, Peer, Reply } from './session';

// The native bridge transports Base64. Only these fixed diagnostic bytes cross it.
const commands = { HELLO: 'SEVMTE8=', PING: 'UElORw==' };
const replies = new Map<string, Reply>([['UkVBRFk=', 'READY'], ['V09STEQ=', 'WORLD'], ['UE9ORw==', 'PONG']]);

async function permissions() {
  if (Platform.OS !== 'android') return;
  const p = PermissionsAndroid.PERMISSIONS;
  const names = Number(Platform.Version) >= 31
    ? [p.BLUETOOTH_SCAN, p.BLUETOOTH_CONNECT] : [p.ACCESS_FINE_LOCATION];
  const status = await PermissionsAndroid.requestMultiple(names);
  if (names.some(name => status[name] !== PermissionsAndroid.RESULTS.GRANTED)) {
    throw new LabError('Allow Nearby devices or Bluetooth scanning in Settings, then scan again.');
  }
}

export class NativeAdapter implements Adapter {
  private manager?: BleManager;
  private current?: string;
  private sub?: Subscription;
  private scanning = 0;
  private link = 0;
  private closing: Promise<unknown> = Promise.resolve();

  private async ready() {
    await permissions();
    const manager = this.manager ??= new BleManager();
    for (let n = 0; n < 20; n++) {
      const state = await manager.state();
      if (state === State.PoweredOn) return manager;
      if (state === State.Unauthorized) throw new LabError('Allow Bluetooth for PiDoors Mobile in Settings.');
      if (state === State.PoweredOff) throw new LabError('Turn on Bluetooth and try again.');
      if (state === State.Unsupported) throw new LabError('This device does not support Bluetooth LE.');
      await new Promise(resolve => setTimeout(resolve, 250));
    }
    throw new LabError('Bluetooth is not ready. Check permissions and retry.');
  }

  async scan(found: (p: Peer) => void, failed: (e: Error) => void) {
    const token = ++this.scanning;
    const manager = await this.ready();
    if (token !== this.scanning) return;
    await manager.startDeviceScan([SERVICE], { allowDuplicates: false }, (err, device) => {
      if (token !== this.scanning) return;
      if (err) return failed(new LabError('Scan interrupted. Check Bluetooth and scan again.'));
      if (device) found({ id: device.id, name: device.localName || device.name || 'Lab peripheral',
        rssi: device.rssi ?? undefined });
    });
  }

  stopScan() {
    this.scanning++;
    void this.manager?.stopDeviceScan().catch(() => {});
  }

  async connect(id: string, dropped: () => void) {
    const token = ++this.link;
    await this.closing;
    const manager = await this.ready();
    if (token !== this.link) return;
    this.current = id;
    const device = await manager.connectToDevice(id, { timeout: 10000 });
    if (token !== this.link) return;
    this.sub = manager.onDeviceDisconnected(id, () => {
      if (token === this.link) dropped();
    });
    await device.discoverAllServicesAndCharacteristics();
    if (token !== this.link) return;
    const list = await device.characteristicsForService(SERVICE);
    const channel = list.find(c => c.uuid.toLowerCase() === CHARACTERISTIC);
    if (!channel?.isReadable || !channel.isWritableWithResponse) {
      throw new LabError('The diagnostic channel is missing. Verify the PD-Lab firmware.');
    }
  }

  disconnect() {
    this.link++;
    this.sub?.remove();
    this.sub = undefined;
    if (this.manager && this.current) {
      this.closing = this.manager.cancelDeviceConnection(this.current).catch(() => {});
    }
    this.current = undefined;
  }

  async read() {
    if (!this.manager || !this.current) throw new LabError('Reconnect before reading.');
    const result = await this.manager.readCharacteristicForDevice(this.current, SERVICE, CHARACTERISTIC);
    const reply = replies.get(result.value ?? '');
    if (!reply) throw new LabError('Unrecognized diagnostic value. Check the peripheral.');
    return reply;
  }

  async write(command: Command) {
    if (!this.manager || !this.current) throw new LabError('Reconnect before sending.');
    await this.manager.writeCharacteristicWithResponseForDevice(
      this.current, SERVICE, CHARACTERISTIC, commands[command]);
  }

  dispose() {
    this.stopScan();
    this.disconnect();
    void this.manager?.destroy().catch(() => {});
    this.manager = undefined;
  }
}
