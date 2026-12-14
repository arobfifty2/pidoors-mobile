import React from 'react';
import { Pressable, ScrollView, StatusBar, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import Svg, { Circle, Path } from 'react-native-svg';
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
export function Icon({ name, color, size = 22 }: { name: keyof typeof paths; color: string; size?: number }) {
  return <Svg width={size} height={size} viewBox="0 0 24 24">
    <Path d={paths[name]} stroke={color} fill="none" strokeWidth={1.9} strokeLinecap="round" strokeLinejoin="round"/>
  </Svg>;
}

const tabs = ['Home', 'Credential', 'Activity', 'Settings'] as const;
export type Tab = typeof tabs[number];
const mint = '#55E4C1';
export const pressedStyle = ({ pressed }: { pressed: boolean }) => ({ opacity: pressed ? 0.62 : 1 });

export function Choices<T extends string>({ values, value, select, theme }: {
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


export function Pass({pass,home}:{
  pass: { holder:string; organization:string; status:'Active'|'Suspended'|'Expired'|'Revoked'|'Stale' };
  home:boolean;
}) {
  const indicators = {
    Stale: ['◷', '#FFCF74'], Active: ['●', mint], Suspended: ['Ⅱ', '#FFCF74'],
    Revoked: ['×', '#FFB8AF'], Expired: ['◷', '#D3E3EF'],
  };
  return <View style={s.card}>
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

}

export function Frame({tab,select,theme,lab,setLab,diagnostics,title,children}:{
  tab:Tab; select:(tab:Tab)=>void; theme:Theme; lab:boolean; setLab:(on:boolean)=>void;
  diagnostics:React.ReactNode; title:string; children:React.ReactNode;
}) {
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

  return <SafeAreaView style={{ flex: 1, backgroundColor: c.bg }}>
    <StatusBar barStyle={theme === 'Light' ? 'dark-content' : 'light-content'}/>
    <View style={[s.row, s.header]}>
      <Icon name="logo" color={c.accent} size={24}/>
      <Text style={{ flex: 1, marginLeft: 8, fontSize: 20, fontWeight: '800', color: c.ink }}>PiDoors</Text>
      {badge}
    </View>
    <ScrollView key={tab} contentContainerStyle={s.content} showsVerticalScrollIndicator={false}>
      <Text accessibilityRole="header" style={[s.title, { color: c.ink }]}>{title}</Text>
      {children}
    </ScrollView>
    <View accessibilityRole="tablist" style={[s.row, { backgroundColor: c.surface, borderTopColor: c.line, borderTopWidth: 1 }]}>
      {tabs.map(name => {
        const selected = name === tab;
        const color = selected ? c.accent : c.muted;
        return <Pressable key={name} accessibilityRole="tab" accessibilityState={{ selected }}
          onPress={() => select(name)} style={s.tab}>
          <View style={[s.pill, selected && { backgroundColor: c.tint }]}><Icon name={name} color={color}/></View>
          <Text style={{ color, fontSize: 12, fontWeight: selected ? '700' : '500' }}>{name}</Text>
        </Pressable>;
      })}
    </View>
  </SafeAreaView>;
}

export const s = StyleSheet.create({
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
