export default function SurfaceEvidence({ inventory }) {
  if (!inventory) return null;
  const { mapped, proxies, screens, source } = inventory;
  const number = (value, unit) => Number.isFinite(value)
    ? `${value.toLocaleString('en-IN', { maximumFractionDigits: 2 })} ${unit}` : 'Unknown';
  return <details>
    <summary>Surface inventory and field checks</summary>
    <p>{source ? `Mapped ways © ${source.provider} · ${source.license}` : 'Mapped infrastructure unavailable for this grid.'}</p>
    {source && <ul>
      <li>Building footprints · {number(mapped.building, 'm²')}</li>
      <li>Road centreline · {number(mapped.road, 'm')}</li>
      <li>Parks and gardens · {number(mapped.park, 'm²')}</li>
      <li>Mapped water · {number(mapped.water, 'm²')}</li>
    </ul>}
    <p>Optical proxies · vegetation {number(proxies.frac_vegetation == null ? null : 100 * proxies.frac_vegetation, '%')}
      {' · '}water {number(proxies.frac_water == null ? null : 100 * proxies.frac_water, '%')}</p>
    <ul>{Object.entries(screens).map(([name, item]) => <li key={name}>
      <strong>{name.replaceAll('_', ' ')}</strong> · {item.status.replaceAll('_', ' ')}
      {item.support && ` · ${item.support}: ${number(item.candidate_area_m2, 'm²')}`}
      {item.known_constraints?.length > 0 && ` · ${item.known_constraints.join(', ')}`}
      <br />Field checks · {item.field_verification}
    </li>)}</ul>
    {inventory.limitations.map(note => <p key={note}>{note}</p>)}
  </details>;
}
