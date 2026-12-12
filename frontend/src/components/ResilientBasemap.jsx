import { useState } from 'react';
import Map from 'react-map-gl/maplibre';

const emptyStyle = color => ({
  version: 8,
  sources: {},
  layers: [{ id: 'background', type: 'background', paint: { 'background-color': color } }],
});
const light = emptyStyle('#e8eced');
const dark = emptyStyle('#202b32');

export default function ResilientBasemap({ mapStyle, theme, offline = false, onFallback, viewState, style }) {
  const [failedStyle, setFailedStyle] = useState(null);
  return <Map viewState={viewState} style={style}
    mapStyle={offline || failedStyle === mapStyle ? (theme === 'light' ? light : dark) : mapStyle}
    onError={() => {
      if (!offline && failedStyle !== mapStyle) {
        setFailedStyle(mapStyle);
        onFallback?.();
      }
    }} />;
}
