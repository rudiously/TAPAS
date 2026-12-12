import { Trees, House, Sprout, Route, Droplets, Wind } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import DeckGL from '@deck.gl/react';
import { GeoJsonLayer } from '@deck.gl/layers';
import ResilientBasemap from '../components/ResilientBasemap';
import { API_BASE } from '../api';
import { useTheme } from '../useTheme';
import SurfaceEvidence from '../components/SurfaceEvidence';

const INTERVENTION_UI = {
  tree_cover: [Trees, 'Shade and vegetation cooling'], cool_roofs: [House, 'Reflective roof surfaces'],
  green_roofs: [Sprout, 'Vegetated roof surfaces'], reflective_pavements: [Route, 'Reflective ground surfaces'],
  water_cooling: [Droplets, 'Evaporative cooling'],
};
const API = `${API_BASE}/api/v1/scenarios`;
const format = (value, unit) => Number.isFinite(value)
  ? `${Number(value.toFixed(2)).toLocaleString('en-IN')} ${unit}`
  : '—';
const humanize = value => value?.replaceAll('_', ' ');
const OPTIONAL_FIELDS = new Set(['installation_cost_inr_m2', 'maintenance_cost_inr_m2_year', 'maintenance_water_l']);
const EMPTY_EFFECTS = [];

function useJson(url) {
  const [response, setResponse] = useState(null);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then(result => {
        if (!result.ok) throw new Error(`Request failed (${result.status}).`);
        return result.json();
      })
      .then(data => setResponse({ url, data }))
      .catch(error => {
        if (error.name !== 'AbortError') setResponse({ url, error: error.message });
      });
  }, [url]);
  return response?.url === url ? response : null;
}

function makeRequest(form, specs, interventions, location) {
  const optionalNumber = key => form[key] === '' ? undefined : Number(form[key]);
  return {
    mode: form.mode, ...location,
    mapped_limits: Boolean(form.mapped_limits && location.grid_id && form.mode === 'assumption_based'),
    analysis_area_m2: form.mode === 'assumption_based' ? Number(form.area) : undefined,
    period_hours: Number(form.hours),
    heat_transfer_w_m2_k: optionalNumber('heat'),
    low_heat_transfer_w_m2_k: optionalNumber('heatLow'),
    high_heat_transfer_w_m2_k: optionalNumber('heatHigh'),
    interventions: Object.entries(interventions).map(([type, values]) => ({
      type,
      parameters: Object.fromEntries(Object.entries(values)
        .filter(([key, value]) => value !== '' && (form.mode !== 'data_supported' || !specs[type][key].verified_column))
        .map(([key, value]) => [key, Number(value)])),
    })),
  };
}

function NumberField({ label, value, min, max, step = 'any', onChange, optional = false }) {
  return (
    <label>
      {label}
      <input type="number" value={value} min={min} max={max} step={step} required={!optional}
        onChange={event => onChange(event.target.value)} />
    </label>
  );
}

function SurfaceMap({ city, cityInfo, features, valueKey, low, high, mapStyle, title, onCellClick }) {
  const { theme } = useTheme();
  const [longitude, latitude] = cityInfo?.center || [77.20, 28.61];
  const layer = new GeoJsonLayer({
    id: `${city}-${valueKey}`,
    data: { type: 'FeatureCollection', features },
    pickable: true,
    onClick: ({ object }) => {
      if (object && onCellClick) onCellClick(object.properties.grid_id);
    },
    stroked: true,
    lineWidthMinPixels: 1,
    getLineColor: [20, 30, 45, 100],
    getFillColor: ({ properties }) => {
      const value = properties[valueKey];
      const fraction = high > low ? Math.min(1, Math.max(0, (value - low) / (high - low))) : 0.5;
      return [Math.round(50 + 175 * fraction), Math.round(110 - 70 * fraction),
        Math.round(220 - 185 * fraction), 205];
    },
    updateTriggers: { getFillColor: [valueKey, low, high] },
  });
  return (
    <div className="cooling-map">
      <div className="map-label">{title}</div>
      <DeckGL key={`${city}-${valueKey}`} initialViewState={{ longitude, latitude, zoom: 10, pitch: 0 }}
        layers={[layer]} controller getTooltip={({ object }) => object
          ? `${object.properties.grid_id}\n${format(object.properties[valueKey], '°C')}` : null}>
        <ResilientBasemap theme={theme} mapStyle={mapStyle} />
      </DeckGL>
    </div>
  );
}

function EffectCard({ effect, catalogue }) {
  const metrics = [
    ['Treated area', effect.treated_area_m2, 'm²'],
    ...(Number.isFinite(effect.effective_canopy_area_m2) ? [['Effective canopy area', effect.effective_canopy_area_m2, 'm²']] : []),
    ['Absorbed shortwave change', effect.delta_absorbed_shortwave_w_m2, 'W/m²'],
    ['Additional latent heat flux', effect.delta_latent_heat_w_m2, 'W/m²'],
    ['Net surface energy change', effect.delta_surface_energy_w_m2, 'W/m²'],
    ['Conditional surface ΔT', effect.conditional_surface_temperature_change_c, '°C'],
    ['Conditional post-intervention LST', effect.estimated_post_intervention_lst_celsius, '°C'],
    ['Installation cost assumption', effect.installation_cost_inr, '₹'],
    ['Annual maintenance assumption', effect.maintenance_cost_inr_year, '₹/year'],
    ['Water demand per period', effect.water_demand_l_per_period, 'L'],
  ];
  const fields = { ...catalogue.common_parameters, ...catalogue.interventions[effect.intervention].parameters };
  return (
    <article className="cooling-effect">
      <h4>{catalogue.interventions[effect.intervention].label}</h4>
      <p>Feasibility: {humanize(effect.feasibility_status)}</p>
      {effect.constraints.map(reason => <p key={reason}>{reason}</p>)}
      <dl className="cooling-metrics">
        {metrics.filter(([label, value]) => value !== null || label !== 'Conditional post-intervention LST')
          .map(([label, value, unit]) => <div key={label}><dt>{label}</dt><dd>{format(value, unit)}</dd></div>)}
      </dl>
      {effect.sensitivity && <p>Coefficient sensitivity, least to most cooling: {[
        effect.sensitivity.low_cooling_c, effect.sensitivity.central_cooling_c, effect.sensitivity.high_cooling_c,
      ].map(value => format(value, '°C')).join(' / ')}.</p>}
      <details>
        <summary>Intervention inputs</summary>
        <dl>{Object.entries(effect.assumptions).map(([key, value]) => (
          <div key={key}><dt>{fields[key]?.label}</dt><dd>{value}</dd></div>
        ))}</dl>
      </details>
    </article>
  );
}

export default function CoolingScenario({ city, cityInfo, themeStyles, plan, recordPlanning }) {
  const { theme } = useTheme();
  const [form, setForm] = useState({ mode: 'assumption_based', area: 1000, hours: 6, heat: 20, heatLow: '', heatHigh: '' });
  const [interventions, setInterventions] = useState(null);
  const [date, setDate] = useState(plan?.area.observation_date || '');
  const [targetKind, setTargetKind] = useState(plan?.area.cluster_id ? 'cluster' : plan?.area.grid_id ? 'grid' : 'none');
  const [cluster, setCluster] = useState(plan?.area.cluster_id || '');
  const [grid, setGrid] = useState(plan?.area.grid_id || '');
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const params = new URLSearchParams({ city });
  if (date) params.set('observation_date', date);
  const inventoryResult = useJson(`${API}/feasibility?${params}`);
  const context = inventoryResult?.data;
  const day = date || context?.observation_date || '';
  const gridId = targetKind === 'grid' && context?.grid_ids.includes(grid) ? grid : '';
  const clusterId = targetKind === 'cluster' ? cluster : '';
  const location = { grid_id: gridId || undefined, cluster_id: clusterId || undefined, observation_date: day || undefined };
  const catalogResult = useJson(`${API}/interventions`);
  const catalogue = catalogResult?.data;
  const specs = catalogue ? Object.fromEntries(Object.entries(catalogue.interventions).map(([key, entry]) => (
    [key, { ...catalogue.common_parameters, ...entry.parameters }]
  ))) : {};
  const examples = type => Object.fromEntries(Object.entries(specs[type]).map(([key, spec]) => [key, spec.example]));
  const chosen = interventions ?? (catalogue ? { cool_roofs: examples('cool_roofs') } : {});
  const selectedParams = new URLSearchParams(params);
  if (gridId) selectedParams.set('grid_id', gridId);
  if (clusterId) selectedParams.set('cluster_id', clusterId);
  if (Number(form.hours) >= 0.25 && Number(form.hours) <= 24) selectedParams.set('period_hours', form.hours);
  const selectedResult = useJson(gridId || clusterId ? `${API}/feasibility?${selectedParams}` : null);
  const selected = selectedResult?.data;
  const mapParams = new URLSearchParams({ city });
  if (day) mapParams.set('observation_date', day);
  const mapData = useJson(context?.grid_ids.length
    ? `${API_BASE}/api/v1/hotspots/observed?${mapParams}` : null)?.data;
  const spatial = result?.location_bound ? result.spatial_results?.features : null;
  const baseline = selected?.observed_baseline_lst_celsius;
  const beforeFeatures = spatial?.length ? spatial : mapData?.features ?? [];
  const effects = result?.effects?.length ? result.effects : EMPTY_EFFECTS;
  const samples = beforeFeatures.flatMap(({ properties }) => [
    properties.observed_lst_celsius, properties.conditional_post_lst_celsius,
  ]).filter(Number.isFinite);
  const [low, high] = samples.reduce(([left, right], value) => [Math.min(left, value), Math.max(right, value)], [Infinity, -Infinity]);
  const mapStyle = themeStyles[theme === 'light' ? 'light' : 'dark'];

  const edit = callback => {
    setResult(null);
    setError('');
    callback();
  };

  const run = async event => {
    event.preventDefault();
    setPending(true);
    setResult(null);
    setError('');
    try {
      const request = makeRequest(form, specs, chosen, location);
      const response = await fetch(`${API}/tapas/simulate?city=${encodeURIComponent(city)}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(Array.isArray(data.detail) ? data.detail.map(issue => issue.msg).join(' ') : data.detail || 'Scenario failed.');
      }
      setResult(data);
      recordPlanning?.(data.observed_context, 'scenario', request);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="scenario-layout cooling-layout">
      <section className="glass-panel cooling-picker"><h2>Interventions</h2>
        <div className="cooling-intervention-picks">
              {Object.entries(catalogue?.interventions ?? {}).map(([type, entry]) => {
                const [Icon, description] = INTERVENTION_UI[type] || [Wind, entry.label];
                return (
                <label key={type}>
                  <input type="checkbox" disabled={pending} checked={!!chosen[type]} onChange={event => edit(() => {
                    const next = { ...chosen };
                    if (event.target.checked) next[type] = examples(type);
                    else delete next[type];
                    setInterventions(next);
                  })} />
                  <Icon size={20} /><span><strong>{entry.label}</strong><small>{description}</small><small className="pick-evidence">
                    {selected?.surface_inventory?.screens?.[type]?.candidate_area_m2 != null ? 'Mapped candidate area' : 'Hypothetical inputs available'}
                  </small></span>
                </label>
              ); })}
            </div>
      </section>
      <div className="builder-panel glass-panel">
        <div className="panel-header">
          <h2>Cooling Simulator</h2>
          <p>{cityInfo?.name || context?.city_name || city}</p>
        </div>
        <form onSubmit={run} className="cooling-form">
          <fieldset disabled={pending} className="cooling-fields">
            <label>Simulation mode
              <select value={form.mode} onChange={event => edit(() => setForm({ ...form, mode: event.target.value }))}>
                <option value="assumption_based">Assumption-based scenario</option>
                <option value="data_supported">Data-supported feasibility</option>
              </select>
            </label>
            {context?.acquisition_dates.length > 1 && (
              <label>Satellite acquisition
                <select value={day} onChange={event => edit(() => { setDate(event.target.value); setGrid(''); setCluster(''); })}>
                  {context.acquisition_dates.map(value => <option key={value}>{value}</option>)}
                </select>
              </label>
            )}
            <label>Observed baseline
              <select value={targetKind} onChange={event => edit(() => setTargetKind(event.target.value))}>
                <option value="none">No grid or cluster selected</option>
                <option value="cluster" disabled={!context?.clusters.some(item => item.observation_date === day)}>Hotspot cluster</option>
                <option value="grid" disabled={!context?.grid_ids.length}>Individual grid cell</option>
              </select>
            </label>
            {targetKind === 'cluster' && (
              <label>Cluster
                <select value={cluster} onChange={event => edit(() => setCluster(event.target.value))}>
                  <option value="">Select a hotspot cluster</option>
                  {context?.clusters.filter(item => item.observation_date === day).map(item => (
                    <option key={item.cluster_id} value={item.cluster_id}>{item.cluster_id} · {item.cell_count} cells</option>
                  ))}
                </select>
              </label>
            )}
            {targetKind === 'grid' && (
              <label>Grid ID
                <input value={grid} list="cooling-grid-ids" onChange={event => edit(() => setGrid(event.target.value))} />
                <datalist id="cooling-grid-ids">
                  {context?.grid_ids.filter(id => id.startsWith(grid)).slice(0, 100).map(id => <option key={id} value={id} />)}
                </datalist>
              </label>
            )}
            {gridId && selected?.surface_inventory?.source && form.mode === 'assumption_based' && <label>
              <input type="checkbox" checked={Boolean(form.mapped_limits)}
                onChange={event => setForm(current => ({ ...current, mapped_limits: event.target.checked }))} />
              Apply mapped candidate surface limits
            </label>}
            {form.mode === 'assumption_based' && <NumberField label="Hypothetical analysis area (m²)"
              value={form.area} min={0.01} max={1e12} onChange={area => edit(() => setForm({ ...form, area }))} />}
            <NumberField label="Analysis period (hours)" value={form.hours} min={0.25} max={24}
              onChange={hours => edit(() => setForm({ ...form, hours }))} />
            <NumberField label="Effective heat transfer (W/m²/K)" value={form.heat} min={1} max={200} optional
              onChange={heat => edit(() => setForm({ ...form, heat }))} />
            <details>
              <summary>Coefficient sensitivity</summary>
              <NumberField label="Low coefficient (W/m²/K)" value={form.heatLow} min={1} max={200} optional
                onChange={heatLow => edit(() => setForm({ ...form, heatLow }))} />
              <NumberField label="High coefficient (W/m²/K)" value={form.heatHigh} min={1} max={200} optional
                onChange={heatHigh => edit(() => setForm({ ...form, heatHigh }))} />
            </details>
            {form.mode === 'assumption_based' && <p className="cooling-note">{catalogue?.assumption_notice} Edit the example inputs below.</p>}
            {Object.entries(chosen).map(([type, values]) => (
              <details key={type} open className="cooling-parameters">
                <summary>{catalogue.interventions[type].label}</summary>
                <label>Surface treated · {Math.round(values.treated_fraction * 100)}%
                  <input type="range" min={0} max={1} step={0.01} value={values.treated_fraction}
                    onChange={event => edit(() => setInterventions({ ...chosen, [type]: { ...values, treated_fraction: event.target.value } }))} />
                </label>
                {[false, true].map(advanced => {
                  const fields = Object.entries(specs[type]).filter(([key, spec]) => key !== 'treated_fraction'
                    && (form.mode !== 'data_supported' || !spec.verified_column)
                    && advanced === /albedo|solar|irradiance|latent|evaporation|flux/i.test(key));
                  const controls = fields.map(([key, spec]) =>
                    <NumberField key={key} label={spec.label} value={values[key]} min={spec.min} max={spec.max} step={spec.step}
                      optional={OPTIONAL_FIELDS.has(key)}
                      onChange={value => edit(() => setInterventions({ ...chosen, [type]: { ...values, [key]: value } }))} />);
                  return advanced && controls.length ? <details key="advanced"><summary>Advanced physical inputs</summary>{controls}</details>
                    : <div key="basic">{controls}</div>;
                })}
              </details>
            ))}
          </fieldset>
          <button className="btn-simulate" disabled={pending || !Object.keys(chosen).length
            || (targetKind === 'cluster' && !clusterId) || (targetKind === 'grid' && !gridId)}>
            {pending ? 'Calculating…' : 'Run simulation'}
          </button>
        </form>
      </div>
      <div className="results-panel cooling-results">
        {!result && <section className="glass-panel ui-empty"><Wind size={25} /><h3>Simulation results</h3>
          <p>Choose an intervention, review its inputs and run the simulation to compare conditional cooling and estimated costs.</p></section>}
        {(error || catalogResult?.error || inventoryResult?.error || selectedResult?.error) && (
          <p role="alert" className="cooling-note">{error || catalogResult?.error || inventoryResult?.error || selectedResult?.error}</p>
        )}
        <section className="glass-panel cooling-card">
          <h3>Observed Landsat baseline</h3>
          <p>{day || 'No acquisition available'} · {selected ? format(baseline, '°C') : 'Select a grid cell or cluster for its mean observed LST.'}</p>
          {context?.sources.length > 0 && <details><summary>Satellite provenance</summary>
            <ul>{context.sources.map(source => <li key={source.id}>{source.id} · {source.acquired_at}</li>)}</ul>
          </details>}
          <SurfaceEvidence inventory={result?.surface_inventory ?? selected?.surface_inventory} />
          {context?.notice && <p className="cooling-note">{context.notice}</p>}
          {context?.hotspot_unavailable_reason && <p>{context.hotspot_unavailable_reason}</p>}
          {form.mode === 'data_supported' && selected && Object.keys(chosen).map(type => {
            const feasibility = selected.data_supported_feasibility[type];
            return <p key={type}>{catalogue.interventions[type].label}: {feasibility.missing_required_inputs.length
              ? `verified inputs needed — ${feasibility.missing_required_inputs.map(humanize).join(', ')}`
              : humanize(feasibility.status)}.</p>;
          })}
          {beforeFeatures.length > 0 && (
            <div className="cooling-maps">
              <SurfaceMap city={city} cityInfo={cityInfo} features={beforeFeatures} valueKey="observed_lst_celsius"
                low={low} high={high} mapStyle={mapStyle} title="Observed surface temperature"
                onCellClick={pending ? undefined : id => edit(() => { setTargetKind('grid'); setGrid(id); })} />
              {spatial?.length > 0 && <SurfaceMap city={city} cityInfo={cityInfo} features={spatial}
                valueKey="conditional_post_lst_celsius" low={low} high={high} mapStyle={mapStyle}
                title="Conditional post-intervention LST" />}
            </div>
          )}
        </section>
        {result && <div className="plan-links">
          <Link to="/optimization">Optimise Cooling Plan</Link>
          <Link to="/reports">Generate Planning Report</Link>
        </div>}
        {result && (
          <section className="glass-panel cooling-card">
            <h3>Scenario results</h3>
            {Number.isFinite(baseline) && Number.isFinite(result.portfolio?.conditional_surface_temperature_change_c) &&
              <dl className="cooling-metrics">
                <div><dt>Observed baseline</dt><dd>{format(baseline, '°C')}</dd></div>
                <div><dt>Conditional change</dt><dd>{format(result.portfolio.conditional_surface_temperature_change_c, '°C')}</dd></div>
              </dl>}
            <p className="cooling-note">{result.label}</p>
            <p>Feasibility: {humanize(result.feasibility_status)}</p>
            {result.missing_required_inputs.length > 0 && <p>Missing inputs: {result.missing_required_inputs.map(humanize).join(', ')}.</p>}
            {effects.map(effect => <EffectCard key={effect.intervention} effect={effect} catalogue={catalogue} />)}
            {effects.length === 0 && result.cell_results?.length > 0 && (
              <details>
                <summary>{result.cell_results.length} cell-level scenarios</summary>
                {result.cell_results.map(cell => (
                  <details key={cell.grid_id}>
                    <summary>{cell.grid_id} · observed {format(cell.observed_baseline_lst_celsius, '°C')}</summary>
                    {cell.effects.map(effect => <EffectCard key={effect.intervention} effect={effect} catalogue={catalogue} />)}
                  </details>
                ))}
              </details>
            )}
            {result.portfolio && effects.length > 1 && (
              <div>
                <h4>Combined feasibility</h4>
                <p>{result.portfolio.method}</p>
                {result.portfolio.constraints.map(reason => <p key={reason}>{reason}</p>)}
              </div>
            )}
            <details>
              <summary>Assumptions and limitations</summary>
              <p>{result.scenario_input_provenance}. Effective heat transfer: {format(result.heat_transfer_assumptions.central_w_m2_k, 'W/m²/K')}.</p>
              <ul>{result.model_limitations.map(item => <li key={item}>{item}</li>)}</ul>
            </details>
          </section>
        )}
      </div>
    </div>
  );
}
