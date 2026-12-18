import { useColorScheme } from 'react-native';

export type Theme = {
  dark: boolean;
  bg: string;
  card: string;
  text: string;
  sub: string;
  line: string;
  chip: string;
  chipOn: string;
  chipOnText: string;
  accent: string;
  accentText: string;
  danger: string;
  nav: string;
  shadow: string;
};

const light: Theme = {
  dark: false,
  bg: '#F2F2F7',
  card: '#FFFFFF',
  text: '#111114',
  sub: '#6B6B76',
  line: '#E4E4EA',
  chip: '#EFEFF4',
  chipOn: '#111114',
  chipOnText: '#FFFFFF',
  accent: '#0A84FF',
  accentText: '#FFFFFF',
  danger: '#FF3B30',
  nav: '#0B6E4F',
  shadow: '#000000',
};

const dark: Theme = {
  dark: true,
  bg: '#000000',
  card: '#1C1C1F',
  text: '#F5F5F7',
  sub: '#9A9AA3',
  line: '#2C2C31',
  chip: '#2A2A2F',
  chipOn: '#F5F5F7',
  chipOnText: '#111114',
  accent: '#0A84FF',
  accentText: '#FFFFFF',
  danger: '#FF453A',
  nav: '#0E7A57',
  shadow: '#000000',
};

export const useTheme = (): Theme => (useColorScheme() === 'dark' ? dark : light);
