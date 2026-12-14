import React, { useSyncExternalStore } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Path, Rect } from 'react-native-svg';
import { EXPECTED, type Session } from './session';

const ink = '#10243E', muted = '#566C82', mint = '#55E4C1', teal = '#006B5E';
const icons = {
  bluetooth: 'M5 6l14 12-7 5V1l7 5L5 18',
  scan: 'M3 8V4h4M17 4h4v4M21 16v4h-4M7 20H3v-4M3 12h18',
  device: 'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',
  read: 'M20 11a8 8 0 1 0-2 6M20 5v6h-6',
  send: 'M3 3l18 9-18 9 4-9zM7 12h14',
  check: 'M4 12l5 5L20 6',
  arrow: 'M5 12h14m-5-5 5 5-5 5',
  close: 'M6 6l12 12M18 6L6 18',
};
function Icon({ name, color = ink, size = 20 }: { name: keyof typeof icons; color?: string; size?: number }) {
  return <Svg width={size} height={size} viewBox="0 0 24 24">
    <Path d={icons[name]} stroke={color} fill="none" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"/>
  </Svg>;
}
function Radar() {
  return <View style={{position:'absolute', right:-26, top:-9}} accessible={false}>
    <Svg width={184} height={184} viewBox="0 0 184 184">
      {[42,62,82].map(r => <Circle key={r} cx={92} cy={92} r={r} fill="none" stroke="#28516B"/>)}
      <Path d="M92 92L92 10A82 82 0 0 1 160 46Z" fill="#1C595F"/>
      <Path d="M92 92L160 46" stroke={mint} strokeWidth={1.5}/>
      <Circle cx={92} cy={92} r={31} fill="#164653" stroke="#38847D"/>
      <Path d="M82 83L102 101 92 109V75L102 83 82 101" stroke={mint} fill="none" strokeWidth={3} strokeLinejoin="round" strokeLinecap="round"/>
      <Circle cx={137} cy={50} r={4} fill={mint}/><Circle cx={48} cy={136} r={3} fill="#7CAEC8"/>
    </Svg>
  </View>;
}
function Action({ label, icon, onPress, disabled, secondary, busy }: {
  label:string; icon:keyof typeof icons; onPress:()=>void; disabled?:boolean; secondary?:boolean; busy?:boolean;
}) {
  return <Pressable accessibilityRole="button" accessibilityState={{ disabled: !!disabled, busy: !!busy }}
    disabled={disabled} onPress={onPress}
    style={({pressed})=>[s.button,secondary&&s.secondary,{opacity:pressed ? 0.7 : disabled && !busy ? 0.5 : 1}]}>
    {busy ? <ActivityIndicator color={ink}/> : <Icon name={icon} size={18}/>}
    <Text style={s.buttonText}>{label}</Text>
  </Pressable>;
}

export function Dashboard({ session }: { session: Session }) {
  const { phase, peer, peers, pending, history, error, attempt } = useSyncExternalStore(
    session.subscribe, session.snapshot, session.snapshot);
  const online = phase === 'connected';
  const scanning = phase === 'scanning';
  const inLink = online || phase === 'connecting' || phase === 'recovering';
  const last = history[0];
  const status = { idle:'Disconnected', scanning:'Scanning', connecting:'Connecting',
    connected:'Connected', offline:'Offline', recovering:'Reconnecting' }[phase];
  return <ScrollView style={{flex:1, backgroundColor:'#F3F6FA'}} contentContainerStyle={s.scroll}>
    <View style={s.page}>
      <View style={[s.row,{marginBottom:26}]}>
        <Svg width={36} height={36} viewBox="0 0 36 36">
          <Rect width={36} height={36} rx={11} fill={ink}/>
          <Path d="M9 27V9h14v18M15 27V13l12-4v18" stroke={mint} strokeWidth={2.3} strokeLinejoin="round" fill="none"/>
          <Circle cx={20} cy={21} r={1.4} fill={mint}/>
        </Svg>
        <Text style={{fontSize:19, fontWeight:'800',color:ink,letterSpacing:-0.4,flex:1}}>PiDoors Mobile</Text>
        <View style={s.badge}><Text style={[s.label,{color:teal}]}>BLE LAB</Text></View>
      </View>
      <Text style={s.title}>{online ? 'Diagnostics' : 'Device discovery'}</Text>
      <View style={s.card}>
        <Radar/>
        <View style={{paddingRight:'35%',minHeight:120,gap:9}}>
          <View style={[s.row,{gap:7}]}>
            <View style={[s.dot,{backgroundColor:online ? mint : scanning || inLink ? '#FFCE76' : '#A2B4C7'}]}/>
            <Text accessibilityLiveRegion="polite" style={[s.label,{color:online?mint:'#D5E5F0',flexShrink:1}]}>{status.toUpperCase()}</Text>
          </View>
          <Text style={s.hero} numberOfLines={2}>{peer?.name || (scanning?'Looking nearby':peers.length?'Scan complete':'Find a device')}</Text>
          <Text style={s.light}>{online ? 'GATT channel ready' : phase==='recovering' ? 'Retry '+attempt+' of 2' :
            phase==='connecting' ? 'Checking GATT service…' : phase==='offline' ? 'Link interrupted' :
            scanning ? 'Searching for PD-Lab…' : peers.length ? 'Select a device below.' : 'Scan for a nearby lab peripheral.'}</Text>
        </View>
        {inLink ? <Action secondary label={online?'Disconnect':'Cancel connection'} icon="close" onPress={session.reset}/> :
          phase==='offline' && peer ? <Action label="Reconnect" icon="read" onPress={()=>void session.connect(peer)}/> :
          <Action busy={scanning} label={scanning?'Stop scan':'Scan for devices'} icon="scan"
            onPress={()=>scanning ? session.stopScan() : void session.scan()}/>}
      </View>
      {!!error && <View style={s.alert} accessibilityRole="alert">
        <Text style={{color:'#873C0B',fontSize:14,lineHeight:20}}>{error}</Text>
      </View>}
      {phase === 'offline' && <Action label="Scan again" icon="scan" secondary onPress={()=>void session.scan()}/>}
      {online ? <>
        <Text style={s.section}>Message console</Text>
        <View style={s.panel}>
          <View style={s.row}>
            <View style={{flex:1}}>
              <Text style={s.label}>LAST READ</Text>
              <Text accessibilityLiveRegion="polite" style={s.reply}>{last?.reply ?? '…'}</Text>
            </View>
            <Pressable accessibilityRole="button" accessibilityLabel="Read current value" disabled={!!pending}
              onPress={()=>void session.exchange('READ')} style={[s.row,s.read]}>
              {pending==='READ' ? <ActivityIndicator color={teal}/> : <Icon name="read" color={teal} size={17}/>}
              <Text style={{color:teal,fontWeight:'700'}}>Read</Text>
            </Pressable>
          </View>
          <View style={[s.row,{marginTop:18}]}>
            {(['HELLO','PING'] as const).map(op=><View style={{flex:1}} key={op}>
              <Action icon="send" label={op} disabled={!!pending} busy={pending===op}
                onPress={()=>void session.exchange(op)}/>
              <Text style={[s.note,{textAlign:'center',marginTop:7}]}>Expect {EXPECTED[op]}</Text>
            </View>)}
          </View>
        </View>
        <Text style={s.section}>Recent exchanges</Text>
        <View style={s.panel}>
          {history.length===0 && <Text style={s.body}>Reading the first value…</Text>}
          {history.map((item,i)=><View key={i} style={[s.row,s.line,i>0&&s.divider]}>
            <Icon name={item.ok?'check':'close'} size={17} color={item.ok?teal:'#AD462B'}/>
            <Text style={s.code}>{item.op}</Text><Icon name="arrow" size={16} color={muted}/>
            <Text style={[s.code,{flex:1}]}>{item.reply}</Text>
            <Text style={s.note}>{item.ms} ms</Text>
          </View>)}
        </View>
      </> : !inLink && phase!=='offline' ? <>
        <Text style={s.section}>Nearby devices · {peers.length}</Text>
        {peers.length===0 ? <View style={[s.panel,{alignItems:'center',paddingVertical:30,gap:12}]}>
          <View style={s.tile}><Icon name="bluetooth" color={teal} size={26}/></View>
          <Text style={s.name}>{scanning?'Scanning for devices':'No devices listed'}</Text>
          <Text style={[s.body,{textAlign:'center',maxWidth:255}]}>Only peripherals advertising the diagnostic service appear here.</Text>
        </View> : peers.map((p,i)=><Pressable key={p.id} accessibilityRole="button"
          accessibilityLabel={'Connect to '+p.name+', device '+(i+1)}
          onPress={()=>void session.connect(p)} style={({pressed})=>[s.panel,s.row,{marginBottom:9,opacity:pressed?0.65:1}]}>
          <View style={s.tile}><Icon name="device" color={teal} size={24}/></View>
          <View style={{flex:1,gap:4}}>
            <Text style={s.name} numberOfLines={1}>{p.name}</Text>
            <Text style={s.note}>{p.rssi===undefined?'Bluetooth LE':p.rssi+' dBm at scan'}</Text>
          </View>
          <Text style={{color:teal,fontWeight:'700'}}>Connect</Text><Icon name="arrow" size={16} color={teal}/>
        </Pressable>)}
      </> : null}
      <Text style={[s.note,{textAlign:'center',marginTop:24}]}>Synthetic messages only · No door control</Text>
    </View>
  </ScrollView>;
}

const s = StyleSheet.create({
  scroll:{alignItems:'center',padding:20,paddingTop:16,paddingBottom:36},
  page:{width:'100%',maxWidth:520},
  row:{flexDirection:'row',alignItems:'center',gap:10},
  badge:{paddingHorizontal:10,paddingVertical:7,backgroundColor:'#D6F4EB',borderRadius:9},
  label:{fontWeight:'800',letterSpacing:1.15,fontSize:11,color:muted},
  title:{fontSize:29,fontWeight:'800',letterSpacing:-0.9,color:ink,marginBottom:16},
  card:{overflow:'hidden',padding:20,borderRadius:23,backgroundColor:'#102942',gap:10},
  dot:{height:8,width:8,borderRadius:4},
  hero:{fontSize:25,fontWeight:'700',color:'white',letterSpacing:-0.6},
  light:{fontSize:14,lineHeight:20,color:'#BED1E2'},
  button:{minHeight:48,borderRadius:14,backgroundColor:mint,flexDirection:'row',alignItems:'center',justifyContent:'center',gap:8,padding:10},
  secondary:{backgroundColor:'#DFEAF4'},
  buttonText:{fontSize:15,color:ink,fontWeight:'700'},
  section:{fontSize:18,fontWeight:'700',letterSpacing:-0.3,color:ink,marginTop:24,marginBottom:12},
  panel:{backgroundColor:'white',borderRadius:19,borderWidth:1,borderColor:'#DFE7EE',padding:16},
  name:{fontSize:17,fontWeight:'700',color:ink},
  body:{color:muted,fontSize:14,lineHeight:21},
  note:{color:muted,fontSize:13,lineHeight:18},
  tile:{width:44,height:44,alignItems:'center',justifyContent:'center',backgroundColor:'#DCF7EF',borderRadius:14},
  read:{padding:12,backgroundColor:'#DCF7EF',borderRadius:14,minHeight:44,gap:6},
  reply:{fontSize:26,color:ink,fontWeight:'800',letterSpacing:0.6,marginTop:3},
  code:{fontSize:14,color:ink,fontWeight:'700'},
  line:{minHeight:40,gap:8},
  divider:{borderTopWidth:1,borderColor:'#E5EAF0'},
  alert:{backgroundColor:'#FFF0DA',padding:15,borderRadius:16,marginVertical:12},
});
