import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import type { Enrollment, Simulation } from './management';
import { themes, type Theme } from './theme';

type Props = { service: Simulation; state: Enrollment; theme: Theme; admin: boolean; done(): void };

export function EnrollmentPanel({ service, state, theme, admin, done }: Props) {
  const c = themes[theme];
  const { current, pending, day } = state;
  const [error, setError] = useState('');
  const [confirm, setConfirm] = useState(false);
  const [revoking, setRevoking] = useState(false);
  const title = [s.title, { color: c.ink }];
  const sub = [s.sub, { color: c.muted }];
  const surface = [s.box, { backgroundColor: c.surface }];
  function action(label: string, run: () => void, primary = false) {
    return <Pressable accessibilityRole="button" onPress={() => {
      setError('');
      try { run(); } catch (e) { setError(e instanceof Error ? e.message : 'Try again.'); }
    }} style={({ pressed }) => [s.action, { backgroundColor: primary ? '#55E4C1' : c.tint, opacity: pressed ? 0.7 : 1 }]}>
      <Text style={{ fontWeight: '700', color: primary ? '#10243E' : c.accent }}>{label}</Text>
    </Pressable>;
  }
  return <View style={{ gap: 14 }}>
    <View style={s.hero}>
      <Text style={s.kicker}>{admin ? 'SIMULATION LAB' : 'HARBOR STUDIO'}   /   DAY {day}</Text>
      <Text style={s.name}>{current?.holder ?? pending?.holder ?? 'Choose an invitation'}</Text>
      <Text style={s.meta}>{current?.status ?? (pending ? 'Pending confirmation' : 'Unenrolled')} · Fictional profile</Text>
    </View>
    {!!error && <Text accessibilityRole="alert" style={{ color: c.alert }}>{error}</Text>}
    {admin ? <>
      {current && !confirm && <View style={surface}>
        <Text style={title}>Card {current.serial} · {current.status}</Text>
        <Text style={sub}>Issued day {current.issued} · Expires day {current.expires}</Text>
        {revoking ? <>
          <Text style={[sub, { color: c.alert }]}>Revocation is permanent for this card.</Text>
          {action('Confirm revocation', () => { service.revoke(); setRevoking(false); })}
          {action('Cancel', () => setRevoking(false))}
        </> : current.status === 'Expired' || current.status === 'Revoked' ?
          action('Reissue credential', () => { service.reissue(); done(); }, true) : <>
          {current.status === 'Active' ? action('Suspend credential', service.suspend, true)
            : action('Reinstate credential', service.reinstate, true)}
          {action('Revoke credential', () => setRevoking(true))}
        </>}
      </View>}
      {!confirm && !revoking && <View style={surface}>
        <Text style={title}>Simulation clock</Text>
        <Text style={sub}>Day {day} · Changes apply only in this session.</Text>
        {action('Advance one day', () => service.advance(1))}
        {current && current.expires > day && current.status !== 'Revoked' &&
          action('Advance to expiration', () => service.advance(current.expires - day))}
      </View>}
      {!revoking && <View style={surface}>
        <Text style={title}>Enrollment scenario</Text>
        <Text style={sub}>Start with an empty wallet or restore Alex’s example. Both options reset the simulation to day 1.</Text>
        {confirm ? <>
          <Text style={title}>Clear this simulation?</Text>
          {action('Clear and enroll', () => { service.reset(); done(); }, true)}
          {action('Keep current state', () => setConfirm(false))}
        </> : <>
          {action('Start fresh enrollment', () => setConfirm(true), true)}
          {action('Restore Alex demo', () => { service.loadDemo(); done(); })}
        </>}
      </View>}
    </> : pending ? <View style={surface}>
      <Text style={title}>{pending.id === 'replacement' ? 'Review replacement' : 'Review invitation'}</Text>
      <Text style={sub}>{pending.organization} · {pending.group}</Text>
      {day < pending.expires ? <>
        <Text style={sub}>Your simulated card lasts 30 days. It has no access privileges.</Text>
        {action(pending.id === 'replacement' ? 'Confirm reissuance' : 'Confirm enrollment', () => { service.issue(); done(); }, true)}
      </> : <Text style={{ color: c.alert }}>Invitation expired. Cancel and start again.</Text>}
      {action('Cancel enrollment', service.cancel)}
    </View> : <>
      <Text style={sub}>Choose a fictional identity to preview a mobile credential. No personal information is needed.</Text>
      <View style={[surface, { gap: 0, paddingVertical: 4 }]}>
        {service.invitations().map((i, n) => {
          const expired = day >= i.expires;
          return <Pressable key={i.id} accessibilityRole="button" disabled={expired}
            accessibilityState={{ disabled: expired }} onPress={() => service.begin(i.id)}
            style={({ pressed }) => [s.person, { opacity: pressed ? 0.6 : 1, borderColor: c.line, borderTopWidth: n ? 1 : 0 }]}>
            <View style={[s.avatar, { backgroundColor: c.tint }]}>
              <Text style={{ color: c.accent, fontWeight: '800' }}>{i.holder.split(' ').map(x => x[0]).join('')}</Text>
            </View>
            <View style={{ flex: 1 }}><Text style={title}>{i.holder}</Text><Text style={sub}>{i.group}</Text></View>
            <Text style={{ color: expired ? c.alert : c.accent, fontSize: expired ? 13 : 24 }}>{expired ? 'Expired' : '›'}</Text>
          </Pressable>;
        })}
      </View>
      {day >= 31 && <Text style={sub}>Restore invitations in Settings → Simulation Lab.</Text>}
    </>}
  </View>;
}
const s = StyleSheet.create({
  hero: { backgroundColor: '#102945', borderRadius: 22, padding: 22 },
  kicker: { color: '#55E4C1', fontSize: 12, fontWeight: '800', letterSpacing: 1.1 },
  name: { color: 'white', fontSize: 24, fontWeight: '700', marginTop: 22 },
  meta: { color: '#C4D9E8', marginTop: 5 },
  box: { padding: 18, gap: 12, borderRadius: 18 },
  title: { fontWeight: '700', fontSize: 17 },
  sub: { fontSize: 15, lineHeight: 21 },
  person: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 17 },
  avatar: { alignItems: 'center', justifyContent: 'center', width: 44, height: 44, borderRadius: 22 },
  action: { minHeight: 48, alignItems: 'center', justifyContent: 'center', borderRadius: 14, padding: 10 },
});
