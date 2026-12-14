import React, { useState, useSyncExternalStore } from 'react';
import { Pressable, Text, View } from 'react-native';
import { EnrollmentPanel } from './EnrollmentPanel';
import type { Management, Outcome } from './management';
import { themes, type Theme } from './theme';
import { Choices, Frame, Icon, Pass, pressedStyle, s, type Tab } from './Frame';
type Filter = 'All' | Outcome;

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
  const pass = state.current;
  const doors = management.doors();
  const home = tab === 'Home';
  const entries = management.history(home || filter === 'All' ? undefined : filter);
  const panel = [s.panel, { backgroundColor: c.surface }];
  const heading = [s.heading, { color: c.ink }];
  const label = [s.label, { color: c.ink }];
  const note = [s.note, { color: c.muted }];
  const passView = pass && <Pass pass={pass} home={home}/>;
  return <Frame tab={tab} theme={theme} lab={lab} setLab={setLab} diagnostics={diagnostics}
    select={target=>{setAdmin(false);setTab(target);}}
    title={admin ? 'Simulation Lab' : home && pass ? 'Welcome, ' + pass.holder.split(' ')[0] : tab}>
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
  </Frame>;
}
