import React, { useEffect, useState, useSyncExternalStore } from 'react';
import { AppState, Platform, Pressable, Text, TextInput, View } from 'react-native';
import { Choices, Frame, Icon, Pass, pressedStyle, s, type Tab } from './Frame';
import { themes, type Theme } from './theme';
import { client } from './client';
import { connection, describe } from './connection';

export function Connected({ origin, diagnostics, transport }: { transport?:typeof fetch; origin:string; diagnostics:React.ReactNode }) {
  const [tab,setTab] = useState<Tab>('Home');
  const [theme,setTheme] = useState<Theme>('Light');
  const [lab,setLab] = useState(false);
  const [code,setCode] = useState('');
  const [error,setError] = useState('');
  const [service] = useState(connection);
  const state = useSyncExternalStore(service.subscribe,service.snapshot,service.snapshot);
  useEffect(()=>{
    let active = AppState.currentState === 'active';
    const events = AppState.addEventListener('change', phase=>{
      active = phase==='active';
      if (active) void service.refresh();
      else service.background();
    });
    const timer = setInterval(()=>{ if (active) void service.refresh(); },15000);
    const age = setInterval(service.age,1000);
    return ()=>{ clearInterval(timer); clearInterval(age); events.remove(); service.leave(); };
  },[service]);
  function connect() {
    try {
      const reader = client(origin, code.trim(), Platform.OS==='web',transport);
      setError('');
      setCode('');
      void service.attach(reader);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Cannot connect.');
    }
  }
  const c = themes[theme];
  const panel = [s.panel,{backgroundColor:c.surface}];
  const label = [s.label,{color:c.ink}];
  const heading = [s.heading,{color:c.ink}];
  const note = [s.note,{color:c.muted}];
  const home = tab==='Home';
  const data = state.data;
  const card = data?.credential;
  const current = state.freshness==='Current';
  const time = (at:number) => new Date(at).toLocaleTimeString();
  const status = data ? describe(data) : 'Unavailable';
  const pass = data && card ? {
    holder:data.label,organization:'PiDoors Lab',
    status:!current ? 'Stale' as const : data.deviceState==='revoked' ? 'Revoked' as const :
      ({active:'Active',suspended:'Suspended',expired:'Expired',revoked:'Revoked'} as const)[card.state],
  } : null;
  const action = (title:string,run:()=>void,primary=false) =>
    <Pressable accessibilityRole="button" disabled={state.busy} onPress={run}
      style={({pressed})=>[s.choice,{flexGrow:0,marginTop:12,backgroundColor:primary?c.accent:c.tint,
        opacity:state.busy || pressed ? 0.65 : 1}]}>
      <Text style={[s.label,{color:primary?c.bg:c.accent}]}>{title}</Text>
    </Pressable>;
  const freshness = <View style={[panel,s.item,{marginBottom:16}]}>
    <View style={[s.tile,{backgroundColor:current?c.tint:c.blush}]}>
      <Icon name={current?'check':'Activity'} color={current?c.accent:c.alert}/>
    </View>
    <View style={s.copy}>
      <Text accessibilityLiveRegion="polite" style={[s.label,{color:current?c.accent:c.alert}]}>{state.freshness}</Text>
      <Text style={note}>{state.busy?'Checking server…':state.notice}</Text>
      {state.at!==undefined && <Text style={note}>Last sync · {time(state.at)}</Text>}
    </View>
  </View>;
  const activity = <View style={panel}>
    {state.history.slice(0,home?2:20).map((entry,i)=>
      <View key={entry.at+'-'+i} style={[s.item,{borderTopWidth:i?1:0,borderColor:c.line}]}>
        <Icon name="Activity" color={c.accent}/>
        <View style={s.copy}><Text style={label}>{entry.change}</Text>
          <Text style={note}>Observed update</Text></View>
        <Text style={note}>{time(entry.at)}</Text>
      </View>)}
    {!state.history.length && <Text style={[note,{padding:16}]}>No profile updates in this session.</Text>}
  </View>;

  return <Frame tab={tab} select={setTab} theme={theme} lab={lab} setLab={setLab}
    diagnostics={diagnostics} title={home && data ? 'Welcome, '+data.label : tab}>
    {(home || tab==='Credential') && <>
      {freshness}
      {!state.paired && <View style={[panel,{padding:18}]}>
        <Text style={label}>Employee enrollment</Text>
        <Text style={note}>Use the temporary profile from your isolated lab.</Text>
        <TextInput accessibilityLabel="Lab profile" placeholder="Lab profile" placeholderTextColor={c.muted}
          autoComplete="off" secureTextEntry autoCapitalize="none" autoCorrect={false}
          value={code} onChangeText={setCode} style={{fontSize:16,marginTop:16,padding:14,borderRadius:12,
            backgroundColor:c.bg,color:c.ink,borderWidth:1,borderColor:c.line}}/>
        {!!error && <Text accessibilityRole="alert" style={[s.note,{color:c.alert}]}>{error}</Text>}
        {action('View invitation',connect,true)}
      </View>}
      {pass && card && <Pressable accessibilityRole="button" accessibilityLabel="View credential details"
        disabled={!home} onPress={()=>setTab('Credential')} style={pressedStyle}>
        <Pass pass={pass} home={home}/>
      </Pressable>}
      {data && !pass && <View style={[panel,{padding:18}]}>
        <Text style={label}>{current ? status : 'Enrollment status unconfirmed'}</Text>
        <Text style={note}>{data.label}</Text>
        <Text style={note}>{data.device ? 'Lab device '+data.device : 'Invitation '+data.id+' · '+data.deadline.slice(0,10)+' UTC'}</Text>
        {current && data.invitation==='pending' && action('Accept invitation',()=>void service.accept(),true)}
      </View>}
      {!home && card && data && <>
        <Text style={heading}>{current?'Credential details':'Last known details'}</Text>
        <View style={panel}>
          {[['Organization','PiDoors Lab'],['Status',current?status:'Unconfirmed'],['Card',String(card.id)],
            ['Device',String(data.device)],['Revision',String(card.revision)],['Valid until',card.expires.slice(0,10)+' UTC']].map(([key,value])=>
            <View key={key} style={s.item}><Text style={[note,{flex:1}]}>{key}</Text><Text style={label}>{value}</Text></View>)}
        </View>
      </>}
      {state.paired && action('Refresh status',()=>void service.refresh())}
      <Text style={[note,s.hint]}>Fictional profile only. This app cannot open doors.</Text>
      {home && data && <>
        <View style={s.row}>
          <Text style={[heading,{flex:1}]}>Recent activity</Text>
          <Pressable accessibilityRole="button" style={s.choice} onPress={()=>setTab('Activity')}>
            <Text style={{color:c.accent,fontWeight:'700'}}>View all</Text>
          </Pressable>
        </View>
        {activity}
      </>}
    </>}
    {tab==='Activity' && <>
      {freshness}
      <Text style={[note,{marginBottom:12}]}>Status changes observed on this device during this session. No door events are collected.</Text>
      {activity}
    </>}
    {tab==='Settings' && <>
      <Text style={label}>Appearance</Text><View style={{height:12}}/>
      <Choices<Theme> values={['Light','Dark']} value={theme} select={setTheme} theme={theme}/>
      <Text style={heading}>Employee profile</Text>
      {freshness}
      {state.paired && action('Leave profile',()=>{service.leave();setTab('Home');})}
      <Text style={heading}>Troubleshooting</Text>
      <Pressable accessibilityRole="button" style={pressedStyle} onPress={()=>setLab(true)}>
        <View style={[...panel,s.item]}>
          <Icon name="radio" color={c.accent}/>
          <View style={s.copy}><Text style={label}>BLE diagnostics</Text>
            <Text style={note}>Test a nearby lab peripheral</Text></View>
          <Icon name="next" color={c.muted} size={17}/>
        </View>
      </Pressable>
      <Text style={[note,s.hint]}>Diagnostic messages are independent of this profile. No credential is sent over Bluetooth.</Text>
    </>}
  </Frame>;
}
