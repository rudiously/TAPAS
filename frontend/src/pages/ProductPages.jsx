import { Activity, Flame, Thermometer, ThermometerSun, ScanLine, ArrowUpRight, MapPin } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { HeatPreview } from './MapView';
import SurfaceEvidence from '../components/SurfaceEvidence';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { API_BASE } from '../api';
import './ProductPages.css';

const ROOT = `${API_BASE}/api/v1`;
const number = (value, unit = '') => Number.isFinite(value)
  ? value.toLocaleString('en-IN', { maximumFractionDigits: 2 }) + unit : 'Unavailable';
const words = value => value?.replaceAll('_', ' ') || 'Unavailable';

function useQuery(url) {
  const [state, setState] = useState(null);
  useEffect(() => {
    const controller = new AbortController();
    fetch(url, { signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error(`Request failed (${response.status})`);
      setState({ url, data: await response.json() });
    }).catch(error => {
      if (error.name !== 'AbortError') setState({ url, error: error.message });
    });
    return () => controller.abort();
  }, [url]);
  return state?.url === url ? state : null;
}

function QueryState({ state }) {
  return state?.error ? <p role="alert">{state.error}</p> : <div className="ui-skeleton" role="status">Loading data…</div>;
}

function Metrics({ entries }) {
  return <dl className="tapas-metrics">{entries.map(([name, value]) =>
    <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>;
}

function observations(data) {
  return [['Mean observed LST', number(data.mean_lst_c, ' °C')],
    ['Maximum observed LST', number(data.max_lst_c, ' °C')],
    ['Valid observations', number(data.valid_cells)], ['Coverage', number(data.observation_coverage_pct, '%')],
    ['Acquisition', data.observation_date || 'Unavailable'], ['Data quality', words(data.data_quality_status)]];
}

export function Overview({ city, cityInfo, plan, recordPlanning }) {
  const state = useQuery(`${ROOT}/overview?city=${encodeURIComponent(city)}&mode=observed_data`);
  const stats = useQuery(`${ROOT}/hotspots/gi-star/stats?city=${encodeURIComponent(city)}`)?.data;
  const persistence = useQuery(`${ROOT}/hotspots/persistence?city=${encodeURIComponent(city)}`)?.data;
  if (!state?.data) return <div className="tapas-page"><h1>Urban Heat Intelligence</h1><QueryState state={state} /></div>;
  const { platform, verified_coverage: verified, selected_city: local } = state.data;
  const trend = (stats?.date_stats ?? []).filter(row => Number.isFinite(row.mean_observed_lst_celsius))
    .map(row => ({ date: row.observation_date, mean: row.mean_observed_lst_celsius, max: row.max_observed_lst_celsius }));
  const dailyStatus = local.pixel_qa_verified && local.observation_coverage_pct === 100
    ? 'QA-verified' : local.availability.observations;
  const primary = [
    ['Mean surface temperature', number(local.mean_lst_c, ' °C'), Thermometer],
    ['Maximum surface temperature', number(local.max_lst_c, ' °C'), ThermometerSun],
    ['Significant hotspot cells', number(local.hot_cells), Flame],
    ['Observation coverage', number(local.observation_coverage_pct, '%'), ScanLine],
  ];
  return <div className="tapas-page executive">
    <header className="executive-header">
      <h1>Urban Heat Intelligence</h1>
      <div className="executive-context"><span><MapPin size={15} />{local.city_name}</span>
        <span>{local.observation_date || 'No acquisition'}</span>
        <span className={`city-status ${local.pixel_qa_verified ? 'verified' : ''}`}>{dailyStatus}</span></div>
    </header>
    <section className="executive-kpis" aria-label="Selected city indicators">
      {primary.map(([label, value, Icon]) => <article className="glass-panel executive-kpi" key={label}>
        <div><span>{label}</span><Icon size={17} /></div><strong>{value}</strong>
      </article>)}
    </section>
    <div className="executive-grid">
      <section className="glass-panel executive-map">
        <header className="executive-card-head"><div><h2>Surface temperature map</h2><p>{local.city_name} · {local.observation_date || 'No acquisition'}</p></div>
          <Link className="ui-button" to="/hotspots">View full map <ArrowUpRight size={15} /></Link></header>
        {local.valid_cells > 0 ? <HeatPreview city={city} cityInfo={cityInfo} plan={plan} recordPlanning={recordPlanning} />
          : <div className="ui-empty">No observed temperature map is available for this city.</div>}
      </section>
      <section className="glass-panel tapas-panel executive-summary">
        <h2>City heat summary</h2>
        <dl className="summary-list">{[
          ['Significant cold cells', number(local.cold_cells)], ['Hotspot clusters', number(local.cluster_count)],
          ['Recurring hotspot cells', number(persistence?.quality?.classification_counts?.recurring_hotspot)],
          ['Valid observations', number(local.valid_cells)], ['Acquisitions', local.acquisition_dates?.length ?? 0],
        ].map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
        <details><summary>Acquisition information</summary><p>{local.acquisition_dates?.join(', ') || 'Unavailable'}</p><SourceList sources={local.sources} /></details>
      </section>
    </div>
    <section className="glass-panel tapas-panel">
      <header className="executive-card-head"><div><h2><Activity size={17} /> Observed temperature trend</h2><p>Mean and maximum land surface temperature by acquisition</p></div></header>
      {trend.length ? <div className="executive-trend"><ResponsiveContainer width="100%" height="100%">
        <LineChart data={trend} margin={{ top: 14, right: 24, bottom: 8, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--glass-border)" />
          <XAxis dataKey="date" tickFormatter={day => day.slice(5)} /><YAxis unit="°C" domain={['dataMin - 2', 'dataMax + 2']} />
          <Tooltip formatter={val => number(val, ' °C')} />
          <Line name="Mean" dataKey="mean" stroke="var(--accent-primary)" strokeWidth={2} dot={{ r: 4 }} isAnimationActive={false} />
          <Line name="Maximum" dataKey="max" stroke="var(--heat-accent)" strokeWidth={2} dot={{ r: 4 }} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer></div> : <div className="ui-empty">No acquisition-level temperature series is available.</div>}
    </section>
    <section className="glass-panel tapas-panel compact-coverage"><h2>Platform coverage</h2>
      <Metrics entries={[
        ['Supported cities', number(platform.supported_cities)], ['QA-verified cities', number(verified?.qa_verified_cities)],
        ['QA-masked observations', number(verified?.qa_verified_observations)], ['Real-data AI cities', number(verified?.real_model_cities)],
      ]} />
      <details><summary>Scientific limitations and platform statistics</summary>
        {local.limitations.map(item => <p key={item}>{item}</p>)}
        <p>{number(platform.satellite_observations)} total observations · {number(platform.hotspot_eligible_cities)} hotspot-eligible cities · {number(platform.clusters)} clusters</p>
        <Link to="/reliability">Data &amp; Model Reliability</Link>
      </details>
    </section>
  </div>;
}

function SourceList({ sources }) {
  return sources?.length ? <ul>{sources.map((item, index) => (
    <li key={item.id || index}>{item.id} · {item.platform} · {item.acquired_at} · {item.source}</li>
  ))}</ul> : <p>Scene provenance unavailable.</p>;
}

export function Reliability({ city }) {
  const state = useQuery(`${ROOT}/reliability/cities`);
  const mapped = useQuery(`${ROOT}/scenarios/mapped-grids?city=${encodeURIComponent(city)}`)?.data;

  if (!state?.data) return <div className="tapas-page"><h1>Data and Model Reliability</h1><QueryState state={state} /></div>;
  return <div className="tapas-page"><header><h1>Data &amp; Model Reliability</h1>
    <p>Satellite coverage, model availability and planning evidence by city.</p></header>
    <section className="glass-panel tapas-panel"><h2>City availability</h2>
    <div className="tapas-table-wrap"><table className="reliability-table">
      <thead><tr>{['City', 'Observations', 'QA', 'Coverage', 'Real-data model', 'Prediction intervals'].map(name => <th key={name}>{name}</th>)}</tr></thead>
      <tbody>{state.data.cities.map(row => <tr key={row.city} className={row.city === city ? 'tapas-current' : ''}>
        <th><details><summary>{row.city_name}</summary>
          <p>{row.observation_date || 'No acquisition'} · {number(row.valid_cells)} observations</p>
          <p>Gi* {row.availability.hotspots} · Demo {row.synthetic_demo_model_available ? 'available' : 'unavailable'}</p>
          <p>Predictors · {row.verified_predictors.join(', ') || 'Unavailable'}</p>
          {row.missing_predictors?.length > 0 && <p>Missing predictors · {row.missing_predictors.join(', ')}</p>}
          {row.city === city && mapped && <p>Infrastructure evidence · {mapped.grid_ids.length ? `${mapped.grid_ids.length} mapped grid(s)` : 'Unavailable'}</p>}
          <p>SHAP · {row.shap_available.real_data ? 'Real data' : row.shap_available.synthetic_demo ? 'Synthetic demo' : 'Unavailable'}</p>
          <p>Site cooling · {row.availability.site_specific_cooling} · Site optimisation · {row.availability.site_specific_optimization}</p>
          <SourceList sources={row.sources} />
        </details></th>
        <td>{row.availability.observations}</td>
        <td><span className={`city-status ${row.pixel_qa_verified ? 'verified' : ''}`}>{row.pixel_qa_verified ? 'Verified' : 'Unverified'}</span></td>
        <td>{number(row.observation_coverage_pct, '%')}</td>
        <td>{row.real_model_available ? 'Available' : 'Unavailable'}</td>
        <td>{row.uncertainty_available ? 'Available' : 'Unavailable'}</td>
      </tr>)}</tbody>
    </table></div></section>
  </div>;
}

function saveFile(name, content, mediaType) {
  const url = URL.createObjectURL(new Blob([content], { type: mediaType }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

async function reportRequest(body, format = 'json') {
  const response = await fetch(`${ROOT}/reports/generate?format=${format}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(typeof payload.detail === 'string' ? payload.detail : `Report request failed (${response.status})`);
  }
  return format === 'csv' ? response.text() : response.json();
}

function Assumptions({ data, title }) {
  return <div className="print-assumptions"><h4>{title}</h4><pre>{JSON.stringify(data, null, 2)}</pre></div>;
}

function ReportBody({ report }) {
  const { area, observations: obs, hotspots, heat_drivers: heat, scenario, optimization: opt } = report;
  return <article className="tapas-report">
    <h1>TAPAS Planning Report</h1>
    <section><h2>Site overview</h2>
      <p>{report.city_name} · {area.cluster_id || area.grid_id || 'City-wide observations and standalone planning'}</p>
      <p>{new Date(report.generated_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST · {words(report.analysis_mode)}</p>
      <p>Observed mean {number(area.observed_baseline_lst_celsius ?? obs.mean_lst_c, ' °C')}. {hotspots.available
        ? `${hotspots.hot_cells} FDR-significant hot cells in the city acquisition.` : 'Gi* unavailable for this acquisition.'}</p>
      {opt.solution && <p>Selected portfolio estimates {number(opt.solution.energy_reduction_w_m2, ' W/m²')} conditional surface-energy reduction under supplied assumptions.</p>}
    </section>
    <section><h2>Satellite evidence</h2><Metrics entries={observations(obs)} /><SourceList sources={obs.sources} />
      {obs.limitations.map(item => <p key={item}>{item}</p>)}</section>
    <section><h2>Hotspot analysis</h2>
      <p>{hotspots.available ? `${hotspots.method}, ${hotspots.radius_m} m neighbourhood, BH-FDR α = ${hotspots.fdr_alpha}.`
        : hotspots.reason || 'Hotspot data unavailable.'}</p>
      {hotspots.available && <p>{hotspots.hot_cells} hot cells · {hotspots.cold_cells} cold cells · <Link to="/hotspots">Hotspot Explorer map reference</Link></p>}
      {hotspots.grid && <Metrics entries={[
        ['Grid', hotspots.grid.grid_id], ['Observed LST', number(hotspots.grid.observed_lst_celsius, ' °C')],
        ['Gi* z-score', number(hotspots.grid.gi_z_score)], ['Adjusted p-value', hotspots.grid.fdr_adjusted_p_value?.toPrecision(3) || 'Unavailable'],
        ['FDR significance', hotspots.grid.fdr_significant ? 'Significant' : words(hotspots.grid.statistical_status)],
      ]} />}
      {hotspots.cluster && <Metrics entries={[
        ['Cluster', hotspots.cluster.cluster_id], ['Area', number(hotspots.cluster.area_km2, ' km²')],
        ['Significant cells', number(hotspots.cluster.cell_count)], ['Mean observed LST', number(hotspots.cluster.mean_observed_lst_celsius, ' °C')],
        ['Max observed LST', number(hotspots.cluster.max_observed_lst_celsius, ' °C')],
        ['Statistical status', words(hotspots.cluster.statistical_significance)],
      ]} />}
    </section>
    <section><h2>AI findings</h2>
      <p>{heat.real_model_available ? 'Real model available for this city.' : 'Real-data model unavailable.'} Verified predictors: {heat.verified_predictors.join(', ') || 'Unavailable'}.</p>
      {heat.run_id && <p>Model release {heat.run_id} · {heat.provenance?.path}</p>}
      {heat.city_evaluation && <ul>{Object.entries(heat.city_evaluation).map(([method, variants]) =>
        variants.unconstrained && <li key={method}>{words(method)} · unconstrained XGBoost RMSE {number(variants.unconstrained.rmse, ' °C')}</li>)}</ul>}
      {report.hotspot_persistence && <p>Hotspot recurrence evaluated across {report.hotspot_persistence.dates.join(', ')}.
        {report.hotspot_persistence.selected_grid && ` Selected grid was hot on ${report.hotspot_persistence.selected_grid.significant_hot_dates} of ${report.hotspot_persistence.selected_grid.valid_dates} valid dates.`}</p>}
      {heat.cell_explanation && <Assumptions data={heat.cell_explanation} title="Compatible real model explanation" />}
      {report.synthetic_demo && <><h3>Separate synthetic demonstration</h3><p>{report.synthetic_demo.mode_notice}</p>
        <p>{report.synthetic_demo.provenance?.path}</p><ul>{report.synthetic_demo.global_importance.slice(0, 5).map(row =>
          <li key={row.feature}>{words(row.feature)} · mean |SHAP| {number(row.importance, ' °C')}</li>)}</ul></>}
    </section>
    {(scenario.surface_inventory || report.surface_inventory) && <section><h2>Infrastructure evidence</h2>
      <SurfaceEvidence inventory={scenario.surface_inventory ?? report.surface_inventory} /></section>}
    <section><h2>Conditional cooling benefit</h2>
      <p>{scenario.label || words(scenario.status)}</p>
      {scenario.effects?.[0] && <p>Reference area {number(scenario.effects[0].analysis_area_m2, ' m²')} ·
        Analysis period {number(scenario.effects[0].period_hours, ' hours')}</p>}
      {scenario.missing_required_inputs?.length > 0 && <p>Missing inputs · {scenario.missing_required_inputs.join(', ')}</p>}
      {scenario.heat_transfer_assumptions && <Assumptions title="Heat transfer assumptions" data={scenario.heat_transfer_assumptions} />}
      {scenario.effects?.map(item => <div key={item.intervention}>
        <h3>{words(item.intervention)} · {words(item.feasibility_status)}</h3>
        <Metrics entries={[
          ['Treated area', number(item.treated_area_m2, ' m²')], ['Net energy change', number(item.delta_surface_energy_w_m2, ' W/m²')],
          ['Conditional surface temperature change', number(item.conditional_surface_temperature_change_c, ' °C')],
          ['Installation', number(item.installation_cost_inr, ' INR')], ['Annual maintenance', number(item.maintenance_cost_inr_year, ' INR')],
          ['Water per scenario period', number(item.water_demand_l_per_period, ' L')],
        ]} /><Assumptions data={item.assumptions} title="Physical assumptions" />
      </div>)}
    </section>
    <section><h2>Selected intervention portfolio</h2>
      {opt.solution ? <>
        <p>{opt.solution.solution_id} · {Object.keys(opt.strategies).map(words).join(', ') || 'Selected Pareto solution'}</p>
        <Metrics entries={[
          ['Conditional energy reduction', number(opt.solution.energy_reduction_w_m2, ' W/m²')],
          ['Installation', number(opt.solution.installation_cost_inr, ' INR')], ['Maintenance', number(opt.solution.annual_maintenance_inr, ' INR/year')],
          ['Water per planning period', number(opt.solution.water_demand_l, ' L')],
          ['Constraint satisfaction', opt.solution.constraints_satisfied ? 'Satisfied under supplied assumptions' : 'Unavailable'],
          ...Object.entries(opt.solution.allocations_m2).map(([kind, area]) => [words(kind), number(area, ' m²')]),
        ]} /><Assumptions title="Optimisation assumptions and limits" data={opt.assumptions} />
      </> : <p>{words(opt.status)}</p>}
    </section>
    <section><h2>Scientific limitations and field verification</h2><ul>
      {report.limitations.map(item => <li key={item}>{item}</li>)}
    </ul></section>
  </article>;
}

export function PlanningReport({ city, plan }) {
  const [includeDemo, setIncludeDemo] = useState(false);
  const [rendered, setRendered] = useState(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const body = {
    city, area: plan.area, scenario: plan.scenario, include_synthetic_demo: includeDemo,
    optimization: plan.optimization ? { city: plan.optimization.city, inputs: plan.optimization.inputs,
      solution_id: plan.optimization.solutionId } : null,
  };
  const report = rendered?.report;
  const act = async action => {
    setError('');
    setPending(true);
    try { await action(); } catch (failure) { setError(failure.message); } finally { setPending(false); }
  };
  return <div className="tapas-page report-page">
    <div className="tapas-print-controls">
      <h1>Planning Reports</h1>
      <p>Area · {plan.area.cluster_id || plan.area.grid_id || 'City overview / standalone'} · {plan.scenario ? 'Scenario attached' : 'No scenario'} · {plan.optimization?.solutionId || 'No portfolio'}</p>
      <label><input type="checkbox" checked={includeDemo} onChange={event => setIncludeDemo(event.target.checked)} /> Include a separate synthetic-demo section</label>
      <div className="plan-links">
        <button disabled={pending} onClick={() => act(async () => setRendered({ body, report: await reportRequest(body) }))}>Generate Planning Report</button>
        {report && <>
          <button onClick={() => window.print()}>Print / Save as PDF</button>
          <button onClick={() => saveFile('tapas-report.json', JSON.stringify(report, null, 2), 'application/json')}>Export JSON</button>
          {(report.optimization.solution || report.scenario.effects?.length > 0) &&
            <button disabled={pending} onClick={() => act(async () => saveFile('tapas-allocation.csv',
              await reportRequest(rendered.body, 'csv'), 'text/csv'))}>Export allocation CSV</button>}
          {report.hotspots.geojson && <button disabled={pending} onClick={() => act(async () => {
            const response = await fetch(API_BASE + report.hotspots.geojson);
            if (!response.ok) throw new Error('Hotspot map export unavailable');
            const data = await response.json();
            if (!data.available) throw new Error(data.reason || 'Hotspot map export unavailable');
            saveFile('tapas-hotspots.geojson', JSON.stringify({ ...data, provenance: report.observations.sources,
              units: { observed_lst_celsius: '°C' }, methodology: {
                method: report.hotspots.method, radius_m: report.hotspots.radius_m, fdr_alpha: report.hotspots.fdr_alpha,
              }, limitations: report.limitations }), 'application/geo+json');
          })}>Download observed hotspot GeoJSON</button>}
        </>}
      </div>
      {pending && <p role="status">Preparing export…</p>}
      {error && <p role="alert">{error}</p>}
    </div>
    {report && <ReportBody report={report} />}
  </div>;
}
