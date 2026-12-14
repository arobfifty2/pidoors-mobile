import React, { useEffect, useRef, useState } from 'react';
import { AppState, Platform, Pressable, ScrollView, Text, TextInput, View, useColorScheme } from 'react-native';
import { client, type State } from './client';
import { themes } from './theme';

export default function Employee({ origin }: { origin: string }) {
  const c = themes[useColorScheme() === 'dark' ? 'Dark' : 'Light'];
  const [code, setCode] = useState('');
  const [session, setSession] = useState<ReturnType<typeof client>>();
  const [data, setData] = useState<State>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const sequence = useRef(0);

  async function sync(accept = false) {
    const seq = ++sequence.current;
    setBusy(true);
    setError('');
    try {
      const api = session ?? client(origin, code.trim(), Platform.OS === 'web');
      const result = accept && data?.invitation === 'pending' ? await api.accept(data.id) : await api.refresh();
      if (seq !== sequence.current) return;
      setSession(api);
      setCode('');
      setData(result);
    } catch (e) {
      if (seq !== sequence.current) return;
      setData(undefined);
      setError(e instanceof Error && !['TypeError','AbortError'].includes(e.name) ?
        e.message : 'Status unavailable. Check your connection and retry.');
    } finally {
      if (seq === sequence.current) setBusy(false);
    }
  }

  useEffect(() => {
    if (!session) return;
    const refresh = () => { if (AppState.currentState === 'active' && !busy) void sync(); };
    const subscription = AppState.addEventListener('change', state => { if (state === 'active') refresh(); });
    const timer = setInterval(refresh, 15000);
    return () => { subscription.remove(); clearInterval(timer); };
  }, [session, busy]);

  const card = data?.credential;
  const status = data?.deviceState === 'revoked' ? 'Device revoked' :
    card ? card.state[0].toUpperCase() + card.state.slice(1) :
    data?.invitation === 'accepted' ? 'Awaiting issuance' :
    data?.invitation === 'pending' ? 'Invitation ready' : 'Invitation ' + data?.invitation;
  const button = (title: string, action: () => void, quiet = false) =>
    <Pressable accessibilityRole="button" disabled={busy} onPress={action}
      style={{ minHeight: 50, justifyContent: 'center', borderRadius: 14,
        backgroundColor: quiet ? c.tint : c.accent, opacity: busy ? 0.65 : 1 }}>
      <Text style={{ color: quiet ? c.accent : c.bg, fontSize: 16, textAlign: 'center', fontWeight: '700' }}>{title}</Text>
    </Pressable>;
  return <ScrollView style={{ flex: 1, backgroundColor: c.bg }} keyboardShouldPersistTaps="handled"
    contentContainerStyle={{ paddingHorizontal: 22, paddingVertical: 34, gap: 20 }}>
    <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
      <Text style={{ fontSize: 23, fontWeight: '800', color: c.ink }}>PiDoors</Text>
      <Text style={{ color: c.accent, padding: 8, fontWeight: '700', borderRadius: 9, backgroundColor: c.tint }}>Simulation</Text>
    </View>
    <View style={{ gap: 6, marginTop: 12 }}>
      <Text style={{ color: c.muted, fontWeight: '600' }}>EMPLOYEE LAB</Text>
      <Text accessibilityRole="header" style={{ color: c.ink, fontSize: 30, fontWeight: '800' }}>
        {data?.invitation === 'accepted' ? 'My credential' : 'Enrollment'}
      </Text>
    </View>
    {!session && <View style={{ gap: 14 }}>
      <Text style={{ color: c.muted, fontSize: 16, lineHeight: 24 }}>Enter the temporary employee profile from your isolated lab.</Text>
      <TextInput accessibilityLabel="Lab profile" placeholder="Lab profile" secureTextEntry autoCorrect={false}
        autoCapitalize="none" autoComplete="off" value={code} onChangeText={setCode}
        style={{ padding: 16, borderRadius: 12, backgroundColor: c.surface, color:c.ink, borderWidth: 1, borderColor:c.line }}/>
      {button('View invitation', () => void sync())}
    </View>}
    {data && <>
      <View style={{ backgroundColor:'#10243E', borderRadius:22, padding:23, gap:18 }}>
        <Text style={{ color:'#59E5C5', fontWeight:'700', letterSpacing:1.5 }}>PiDoors   /   MOBILE</Text>
        <Text style={{ color:'#FFFFFF', fontSize:24, fontWeight:'700', marginTop:22 }}>{data.label}</Text>
        <Text accessibilityLiveRegion="polite" style={{ color: status==='Active' ? '#59E5C5' : '#FFFFFF',
          fontSize:19, fontWeight:'700' }}>{status}</Text>
        <View style={{ height:1, backgroundColor:'#41566D' }}/>
        <Text style={{ color:'#CDDFED', fontSize:14 }}>
          {card ? 'Credential '+card.id+'  ·  Revision '+card.revision :
           data.device ? 'Lab device '+data.device : 'Invitation '+data.id}
        </Text>
      </View>
      <Text style={{ color:c.muted, fontSize:16,lineHeight:24 }}>
        {data.invitation==='pending' ? 'Accept to register a simulated device. Your administrator issues credentials separately.' :
         data.deviceState==='revoked' ? 'This device was retired. Contact your administrator.' :
         card ? 'Device '+data.device+'  ·  Expires '+card.expires.slice(0,10)+' UTC' :
         data.device ? 'Enrollment complete. Waiting for your administrator.' : 'Contact your administrator for another invitation.'}
      </Text>
      {data.invitation==='pending' && button('Accept invitation',()=>void sync(true))}
    </>}
    {!!error && <Text accessibilityRole="alert" style={{ color:c.alert }}>{error}</Text>}
    {session && <>
      {button(busy ? 'Checking…' : 'Refresh status',()=>void sync(),true)}
      {button('Leave profile',()=>{ sequence.current++; setSession(undefined); setData(undefined); setError(''); },true)}
    </>}
    <Text style={{ color:c.muted, lineHeight:21 }}>Fictional data only. This app cannot open doors.</Text>
  </ScrollView>;
}
