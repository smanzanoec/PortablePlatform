import { MantineThemeOverride, createTheme } from '@mantine/core';

export const theme: MantineThemeOverride = createTheme({
  colors: {
    primary: [
      '#e7ebee',
      '#c4cdd4',
      '#9eadb9',
      '#798e9f',
      '#546e84',
      '#2f4e6a',
      '#0a283f',
      '#092439',
      '#071c2c',
      '#05141f',
    ],
    secondary: [
      '#e4f0f7',
      '#d6e8f3',
      '#bbd9ec',
      '#add1e8',
      '#a0cae4',
      '#85bbdc',
      '#77b3d8',
      '#5f8fad',
      '#476b82',
      '#3c5a6c',
    ],
    dark: [
      '#b3bcc5',
      '#99a5b1',
      '#808f9e',
      '#4d6277',
      '#334b63',
      '#1a3550',
      '#001e3c',
      '#001b36',
      '#001830',
      '#001224',
    ],
  },
  primaryColor: 'primary',
  primaryShade: 6,
  fontFamily: "'Manrope', sans-serif",
  headings: {
    fontFamily: "'Manrope', sans-serif",
    fontWeight: '200',
    sizes: {
      h1: { fontSize: '32px', lineHeight: '1.5' },
      h2: { fontSize: '26px', lineHeight: '1.5' },
      h3: { fontSize: '22px', lineHeight: '1.5' },
    },
  },
});
