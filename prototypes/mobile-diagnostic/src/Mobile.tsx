import React, { useState, useSyncExternalStore } from 'react';
import { Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Svg, { Circle, Path } from 'react-native-svg';
import { EnrollmentPanel } from './EnrollmentPanel';
import type { Management, Outcome } from './management';
import { themes, type Theme } from './theme';

const paths = {
  Home: 'M3 10L12 3L21 10V21H15V14H9V21H3Z',
  Credential: 'M2 5H22V19H2ZM2 10H22M6 15H10',
  Activity: 'M3 12H7L10 4L14 20L17 12H21',
  Settings: 'M3 7H7M11 7H21M3 17H13M17 17H21M7 7a2 2 0 1 0 4 0a2 2 0 1 0-4 0M13 17a2 2 0 1 0 4 0a2 2 0 1 0-4 0',
  logo: 'M3 21V3H17V21M8 21V8L21 3V21M14 14h.4',
  door: 'M3 21H21M5 21V3H19V21M14 13H15',
  next: 'M9 6L15 12L9 18', down: 'M6 9L12 15L18 9',
  check: 'M5 12L10 17L19 7', denied: 'M6 6L18 18M18 6L6 18',
  radio: 'M5 6L18 18L12 22V2L18 6L5 18',
};
function Icon({ name, color, size = 22 }: { name: keyof typeof paths; color: string; size?: number }) {
  return <Svg width={size} height={size} viewBox="0 0 24 24">
    <Path d={paths[name]} stroke={color} fill="none" strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round"/>
  </Svg>;
}

const tabs = ['Home', 'Credential', 'Activity', 'Settings'] as const;
type Tab = typeof tabs[number];
type Filter = 'All' | Outcome;
const mint = '#55E4C1';
const pressedStyle = ({ pressed }: { pressed: boolean }) => ({ opacity: pressed ? 0.62 : 1 });

function Choices<T extends string>({ values, value, select, theme }: {
  values: readonly T[]; value: T; select: (next: T) => void; theme: Theme;
}) {
  const c = themes[theme];
  return <View style={[s.row, s.panel, { backgroundColor: c.surface, padding: 4 }]}>
    {values.map(v => <Pressable key={v} accessibilityRole="button" accessibilityState={{ selected: v === value }}
      onPress={() => select(v)} style={[s.choice, { backgroundColor: v === value ? c.tint : c.surface }]}>
      <Text style={{ color: v === value ? c.accent : c.muted, fontWeight: '700' }}>{v}</Text>
    </Pressable>)}
  </View>;
}

export function Mobile({ management, diagnostics }: { management: Management; diagnostics: React.ReactNode }) {
  const [tab, setTab] = useState<Tab>('Home');
  const [theme, setTheme] = useState<Theme>('Light');
  const [admin, setAdmin] = useState(false);
  const service = management.simulation;
  const state = useSyncExternalStore(service.subscribe, service.snapshot, service.snapshot);
  const [lab, setLab] = useState(false);
  const [expanded, setExpanded] = useState('');
  const [filter, setFilter] = useState<Filter>('All');
  const c = themes[lab ? 'Light' : theme];
  const badge = <Text style={[s.tag, { color: c.accent, backgroundColor: c.tint }]}>SIMULATION</Text>;
  if (lab) return <SafeAreaView style={{ flex: 1, backgroundColor: c.bg }}>
    <StatusBar barStyle="dark-content"/>
    <View style={[s.row, s.header]}>
      <Pressable accessibilityRole="button" onPress={() => setLab(false)} style={s.choice}>
        <Text style={{ color: c.accent, fontWeight: '700' }}>‹ Settings</Text>
      </Pressable>
      <View style={{ flex: 1 }}/>{badge}
    </View>
    {diagnostics}
  </SafeAreaView>;

  const pass = state.current;
  const doors = management.doors();
  const home = tab === 'Home';
  const entries = management.history(home || filter === 'All' ? undefined : filter);
  const panel = [s.panel, { backgroundColor: c.surface }];
  const heading = [s.heading, { color: c.ink }];
  const label = [s.label, { color: c.ink }];
  const note = [s.note, { color: c.muted }];
  const indicators = {
    Active: ['●', mint], Suspended: ['Ⅱ', '#FFCF74'],
    Revoked: ['×', '#FFB8AF'], Expired: ['◷', '#D3E3EF'],
  };
  const passView = pass && <View style={s.card}>
    <View style={{ position: 'absolute', right: -65, bottom: -115 }} accessible={false}>
      <Svg width={300} height={340} viewBox="0 0 300 340">
        {Array.from({ length: 16 }, (_, i) => <Circle key={i} cx={190 + i * 2} cy={175}
          r={60 + i * 8} fill="none" stroke={i % 4 ? '#205365' : '#227473'} strokeWidth={1.2}/>)}
      </Svg>
    </View>
    <View style={s.row}>
      <Icon name="logo" color={mint} size={25}/>
      <Text style={[s.label, { color: 'white', flex: 1, marginLeft: 9 }]}>{pass.organization}</Text>
      <Text accessibilityLabel={'Status: ' + pass.status} accessibilityLiveRegion="polite"
        style={{ color: indicators[pass.status][1], fontWeight: '700', fontSize: 13 }}>
        {indicators[pass.status][0]}  {pass.status}
      </Text>
    </View>
    <Text style={s.owner}>{pass.holder}</Text>
    <View style={s.row}>
      <Text style={{ color: '#C4D9E8', flex: 1, fontSize: 14 }}>Mobile credential</Text>
      {home && <Icon name="next" color={mint} size={18}/>}
    </View>
  </View>;

  return <SafeAreaView style={{ flex: 1, backgroundColor: c.bg }}>
    <StatusBar barStyle={theme === 'Light' ? 'dark-content' : 'light-content'}/>
    <View style={[s.row, s.header]}>
      <Icon name="logo" color={c.accent} size={24}/>
      <Text style={{ flex: 1, marginLeft: 8, fontSize: 20, fontWeight: '800', color: c.ink }}>PiDoors</Text>
      {badge}
    </View>
    <ScrollView key={admin ? 'lab' : tab} contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <Text accessibilityRole="header" style={[s.title, { color: c.ink }]}>{admin ? 'Simulation Lab' : home && pass ? 'Welcome, ' + pass.holder.split(' ')[0] : tab}</Text>
      {(admin || (!pass && (home || tab === 'Credential'))) && <EnrollmentPanel
        key={admin ? 'admin' : 'enroll'} service={service} theme={theme} state={state} admin={admin}
        done={() => { setAdmin(false); setTab('Credential'); }} />}
      {home && pass && <>
        <Pressable accessibilityRole="button" accessibilityLabel="View simulated credential"
          onPress={() => setTab('Credential')} style={pressedStyle}>{passView}</Pressable>
        <Text style={heading}>Virtual doors</Text>
        <View style={panel}>
          {doors.map((door, i) => <Pressable key={door.id} accessibilityRole="button"
            accessibilityState={{ expanded: expanded === door.id }}
            onPress={() => setExpanded(expanded === door.id ? '' : door.id)} style={pressedStyle}>
            <View style={[s.item, { borderTopWidth: i ? 1 : 0, borderColor: c.line }]}>
              <View style={[s.tile, { backgroundColor: c.tint }]}><Icon name="door" color={c.accent}/></View>
              <View style={s.copy}>
                <Text style={label}>{door.name}</Text><Text style={note}>{door.location}</Text>
                {expanded === door.id && <Text style={note}>Group · {door.zone}</Text>}
              </View>
              <Icon name={expanded === door.id ? 'down' : 'next'} color={c.muted} size={17}/>
            </View>
          </Pressable>)}
        </View>
        <View style={s.row}>
          <Text style={[heading, { flex: 1 }]}>Recent activity</Text>
          <Pressable accessibilityRole="button" style={{ paddingTop: 24, paddingBottom: 12 }}
            onPress={() => { setFilter('All'); setTab('Activity'); }}>
            <Text style={{ color: c.accent, fontWeight: '700' }}>View all</Text>
          </Pressable>
        </View>
      </>}
      {tab === 'Credential' && pass && <>
        {passView}
        <Text style={heading}>Credential details</Text>
        <View style={panel}>
          {[['Organization', pass.organization], ['Group', pass.group], ['Status', pass.status], ['Card', String(pass.serial)], ['Valid until', 'Day ' + pass.expires]].map(([key, value]) =>
            <View key={key} style={s.item}><Text style={[note, { flex: 1 }]}>{key}</Text>
              <Text style={[label, { flexShrink: 1 }]}>{value}</Text></View>)}
        </View>
        {state.retired.length > 0 && <><Text style={heading}>Previous cards</Text>
          <View style={panel}>{state.retired.map(card => <Text key={card.serial} style={[note, s.item]}>
            Card {card.serial} · {card.status}
          </Text>)}</View></>}
        <Text style={[note, s.hint]}>Sample profile only. This card cannot open a door or transmit a credential.</Text>
      </>}
      {tab === 'Activity' && <>
        <Choices<Filter> values={['All', 'Granted', 'Denied']} value={filter} select={setFilter} theme={theme}/>
        <Text style={heading}>Sample day</Text>
      </>}
      {((home && !!pass) || tab === 'Activity') && <View style={panel}>
        {entries.slice(0, home ? 2 : entries.length).map((entry, i) => {
          const ok = entry.outcome === 'Granted';
          const color = ok ? c.accent : c.alert;
          return <View key={entry.id} style={[s.item, { borderTopWidth: i ? 1 : 0, borderColor: c.line }]}>
            <View style={[s.tile, { backgroundColor: ok ? c.tint : c.blush }]}>
              <Icon name={ok ? 'check' : 'denied'} color={color} size={19}/>
            </View>
            <View style={s.copy}>
              <Text style={label}>{doors.find(d => d.id === entry.doorId)?.name ?? 'Unknown door'}</Text>
              <Text style={[note, { color }]}>{entry.outcome}</Text>
              {!home && <Text style={note}>{entry.reason}</Text>}
            </View>
            <Text style={[note, { fontVariant: ['tabular-nums'] }]}>{entry.time}</Text>
          </View>;
        })}
        {!entries.length && <Text style={[note, s.item]}>No matching activity</Text>}
      </View>}
      {tab === 'Settings' && !admin && <>
        <Text style={label}>Appearance</Text>
        <View style={{ height: 12 }}/>
        <Choices<Theme> values={['Light', 'Dark']} value={theme} select={setTheme} theme={theme}/>
        <Pressable accessibilityRole="button" style={pressedStyle} onPress={() => setAdmin(true)}>
          <View style={[...panel, s.item, { marginTop: 18 }]}>
            <Icon name="Credential" color={c.accent}/>
            <View style={s.copy}><Text style={label}>Simulation Lab</Text>
              <Text style={note}>Manage fictional profiles and time</Text></View>
            <Icon name="next" color={c.muted} size={17}/>
          </View>
        </Pressable>
        <Text style={heading}>Troubleshooting</Text>
        <Pressable accessibilityRole="button" style={pressedStyle} onPress={() => setLab(true)}>
          <View style={[...panel, s.item]}>
            <Icon name="radio" color={c.accent}/>
            <View style={s.copy}><Text style={label}>BLE diagnostics</Text>
              <Text style={note}>Test a nearby lab peripheral</Text></View>
            <Icon name="next" color={c.muted} size={17}/>
          </View>
        </Pressable>
        <Text style={[note, s.hint]}>Diagnostics uses real Bluetooth for test messages only. It cannot read your simulated credential or change activity.</Text>
        <Text style={heading}>About this simulation</Text>
        <Text style={note}>Sample records stay in memory. Restarting the app restores the light theme and sample data.</Text>
      </>}
    </ScrollView>
    <View accessibilityRole="tablist" style={[s.row, { backgroundColor: c.surface, borderTopColor: c.line, borderTopWidth: 1 }]}>
      {tabs.map(name => {
        const selected = name === tab;
        const color = selected ? c.accent : c.muted;
        return <Pressable key={name} accessibilityRole="tab" accessibilityState={{ selected }}
          onPress={() => { setAdmin(false); setTab(name); }} style={s.tab}>
          <View style={[s.pill, selected && { backgroundColor: c.tint }]}><Icon name={name} color={color}/></View>
          <Text style={{ color, fontSize: 12, fontWeight: selected ? '700' : '500' }}>{name}</Text>
        </Pressable>;
      })}
    </View>
  </SafeAreaView>;
}

const s = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center' },
  header: { paddingHorizontal: 20, paddingVertical: 12 },
  tag: { fontSize: 11, letterSpacing: 1, fontWeight: '800', paddingHorizontal: 11, paddingVertical: 6, borderRadius: 20, overflow: 'hidden' },
  content: { paddingHorizontal: 20, paddingBottom: 26, maxWidth: 620, width: '100%', alignSelf: 'center' },
  title: { fontWeight: '800', fontSize: 30, letterSpacing: -0.8, marginTop: 10, marginBottom: 18 },
  heading: { fontWeight: '700', fontSize: 19, letterSpacing: -0.4, marginTop: 24, marginBottom: 12 },
  card: { backgroundColor: '#102945', padding: 21, borderRadius: 22, overflow: 'hidden' },
  owner: { color: 'white', fontSize: 25, letterSpacing: -0.5, fontWeight: '700', marginTop: 37, marginBottom: 4 },
  panel: { borderRadius: 18, overflow: 'hidden' },
  item: { flexDirection: 'row', alignItems: 'center', paddingVertical: 14, paddingHorizontal: 16 },
  tile: { alignItems: 'center', justifyContent: 'center', borderRadius: 13, width: 40, height: 40 },
  copy: { flex: 1, marginHorizontal: 12 },
  label: { fontSize: 16, fontWeight: '600' },
  note: { fontSize: 14, lineHeight: 19, marginTop: 3 },
  hint: { marginTop: 16, paddingHorizontal: 4 },
  choice: { flexGrow: 1, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: 14 },
  pill: { borderRadius: 20, paddingHorizontal: 15, paddingVertical: 5, marginBottom: 3 },
  tab: { flex: 1, alignItems: 'center', paddingVertical: 10 },
});
