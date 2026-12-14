export const themes = {
  Light: {
    bg: '#F2F6F9', surface: '#FFFFFF', ink: '#10243E', muted: '#50657A',
    line: '#DFE7ED', accent: '#00695F', tint: '#D9F6EF', alert: '#A43330', blush: '#FFEBE8',
  },
  Dark: {
    bg: '#091421', surface: '#122339', ink: '#F0F7FB', muted: '#AEC1D3',
    line: '#263B50', accent: '#59E5C5', tint: '#103D40', alert: '#FFB8AF', blush: '#462832',
  },
};
export type Theme = keyof typeof themes;

