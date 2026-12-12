import SurfaceEvidence from '../components/SurfaceEvidence';
import { Link } from 'react-router-dom';
import { seedOptimizer } from '../planningContext';
import { useEffect, useState } from 'react';
import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts';
import { API_BASE } from '../api';
import './OptimizationLab.css';

const ROOT = `${API_BASE}/api/v1/optimization`;
const LIMITS = {
  installation_budget_inr: ['Installation budget (₹)', 1e16],
  maintenance_budget_inr_year: ['Annual maintenance budget (₹/year)', 1e16],
  water_budget_l: ['Water budget (L/period)', 1e13],
  total_area_m2: ['Total available area (m²)', 1e12],
  roof_area_m2: ['Shared roof area (m²)', 1e12],
  ground_area_m2: ['Shared planting and water-site area (m²)', 1e12],
  planting_area_m2: ['Plantable area (m²)', 1e12],
  pavement_area_m2: ['Pavement area (m²)', 1e12],
  water_site_area_m2: ['Water-site area (m²)', 1e12],
};
const OPTIONS = {
  min_area_m2: ['Minimum area (m²)', 1e12], max_area_m2: ['Maximum area (m²)', 1e12],
  installation_cost_inr_m2: ['Installation (₹/m²)', 1e7],
  maintenance_cost_inr_m2_year: ['Maintenance (₹/m²/year)', 1e7],
};
const AXES = {
  installation_cost_inr: 'Installation (₹)', water_demand_l: 'Water (L/period)',
  annual_maintenance_inr: 'Annual maintenance (₹/year)', energy_reduction_w_m2: 'Energy reduction (W/m²)',
};
const STRATEGIES = {
  maximum_cooling: 'Maximum Cooling', lowest_cost: 'Lowest Cost', balanced: 'Balanced Plan',
  water_efficient: 'Water Efficient',
};
const format = value => Number.isFinite(value)
  ? value.toLocaleString('en-IN', { maximumFractionDigits: 3 }) : '—';

function useResource(url) {
  const [state, setState] = useState(null);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error(`Request failed (${response.status})`);
        return response.json();
      })
      .then(data => setState({ url, data }))
      .catch(error => {
        if (error.name !== 'AbortError') setState({ url, error: error.message });
      });
    return () => controller.abort();
  }, [url]);
  return state?.url === url ? state : null;
}

function Numeric({ label, value, update, min = 0, max, step = 'any', optional = false }) {
  return <label>{label}<input type="number" required={!optional} value={value ?? ''}
    min={min} max={max} step={step} onChange={event => update(event.target.value)} /></label>;
}

function download(filename, value, type) {
  const url = URL.createObjectURL(new Blob([value], { type }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function metadata(result) {
  return {
    city: result.city, mode: result.mode, label: result.label, location_bound: result.location_bound,
    units: result.units, assumptions: result.assumptions, limitations: result.limitations,
    observed_context: result.observed_context, balance_weights: result.balance_weights,
  };
}

function csv(result) {
  const fields = ['solution_id', 'treated_area_m2', 'energy_reduction_w_m2', 'conditional_surface_cooling_c',
    'installation_cost_inr', 'annual_maintenance_inr', 'water_demand_l', 'installation_budget_utilisation_pct',
    'constraints_satisfied', 'allocations_m2', 'constraint_slack'];
  const encode = value => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const header = [...fields, 'metadata_json'].join(',');
  const meta = encode(JSON.stringify(metadata(result)));
  return [header, ...result.solutions.map(solution => [
    ...fields.map(key => encode(typeof solution[key] === 'object' && solution[key] !== null
      ? JSON.stringify(solution[key]) : solution[key])), meta,
  ].join(','))].join('\n');
}

function Metrics({ solution, config }) {
  return <>
    <dl className="opt-metrics">
      <div><dt>Energy reduction</dt><dd>{format(solution.energy_reduction_w_m2)} W/m²</dd></div>
      <div><dt>Installation</dt><dd>₹{format(solution.installation_cost_inr)}</dd></div>
      <div><dt>Annual maintenance</dt><dd>₹{format(solution.annual_maintenance_inr)}</dd></div>
      <div><dt>Water demand</dt><dd>{format(solution.water_demand_l)} L</dd></div>
      <div><dt>Budget used</dt><dd>{format(solution.installation_budget_utilisation_pct)}%</dd></div>
      <div><dt>Conditional surface cooling</dt><dd>{solution.conditional_surface_cooling_c === null
        ? 'Unavailable' : `${format(solution.conditional_surface_cooling_c)}°C`}</dd></div>
    </dl>
    <ul className="opt-allocations">{Object.entries(solution.allocations_m2).filter(([, area]) => area > 0.000001)
      .map(([name, area]) => <li key={name}>{config.interventions[name].label} · {format(area)} m²</li>)}</ul>
  </>;
}

function Results({ result, config, onPortfolio }) {
  const [x, setX] = useState('installation_cost_inr');
  const [y, setY] = useState('energy_reduction_w_m2');
  const [selected, setSelected] = useState('');
  const picked = result.solutions.find(solution => solution.solution_id === selected) || result.solutions[0];
  if (result.status !== 'ok') return <section className="glass-panel opt-panel" role="status">
    <h3>{result.status === 'infeasible' ? 'No feasible portfolio' : 'Site-specific optimisation unavailable'}</h3>
    <p>{result.reason}</p>
  </section>;
  const select = item => {
    const id = item?.payload?.solution_id || item?.solution_id;
    if (id) setSelected(id);
  };
  const strategy = Object.entries(result.recommendations).find(([, entry]) => entry.solution_id === picked.solution_id);
  return (
    <>
      <section className="glass-panel opt-panel">
        <h3>Pareto frontier</h3>
        <p>{result.pareto_solution_count} non-dominated portfolios from {result.feasible_solution_count} feasible allocations · {format(result.execution_seconds)} seconds</p>
        <div className="opt-inline">
          {[['Horizontal axis', x, setX], ['Vertical axis', y, setY]].map(([label, value, setter]) => (
            <label key={label}>{label}<select value={value} onChange={event => setter(event.target.value)}>
              {Object.entries(AXES).map(([key, title]) => <option key={key} value={key}>{title}</option>)}
            </select></label>
          ))}
          <button type="button" onClick={() => download('tapas-pareto.csv', csv(result), 'text/csv;charset=utf-8')}>Export frontier CSV</button>
        </div>
        <div className="opt-chart">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 10, right: 20, bottom: 22, left: 14 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis name={AXES[x]} dataKey={x} type="number" tickFormatter={format}
                label={{ value: AXES[x], position: 'insideBottom', offset: -12 }} />
              <YAxis name={AXES[y]} dataKey={y} type="number" tickFormatter={format}
                label={{ value: AXES[y], angle: -90, position: 'insideLeft' }} />
              <Tooltip formatter={format} cursor={{ strokeDasharray: '3 3' }} />
              <Scatter data={result.solutions} fill="var(--accent-primary)" onClick={select} />
              {picked && <Scatter data={[picked]} fill="var(--heat-accent)" onClick={select} />}
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      </section>
      <div className="opt-strategies">
        {Object.entries(STRATEGIES).filter(([key]) => result.recommendations[key]).map(([key, label]) => {
          const entry = result.recommendations[key];
          const solution = result.solutions.find(item => item.solution_id === entry?.solution_id);
          return <section key={key} className="glass-panel opt-panel">
            <h3>{label}</h3>
            {solution ? <>
              <p>{entry.selection_rule}</p>
              <Metrics solution={solution} config={config} />
              <button type="button" onClick={() => setSelected(solution.solution_id)}>Inspect {solution.solution_id}</button>
            </> : <p>No positive-cooling solution meeting the request is available.</p>}
          </section>;
        })}
      </div>
      <section className="glass-panel opt-panel">
        <h3>Inspect portfolio</h3>
        <div className="opt-inline">
          <label>Pareto solution<select value={picked.solution_id} onChange={event => setSelected(event.target.value)}>
            {result.solutions.map(solution => <option key={solution.solution_id}>{solution.solution_id}</option>)}
          </select></label>
          <button type="button" onClick={() => download('tapas-portfolio.json',
            JSON.stringify({ ...metadata(result), solution: picked }, null, 2), 'application/json')}>Export portfolio JSON</button>
          <button type="button" onClick={() => download('tapas-strategy-summary.json', JSON.stringify({
            ...metadata(result), strategy: strategy ? STRATEGIES[strategy[0]] : 'Selected Pareto solution',
            selection_rule: strategy?.[1].selection_rule, solution: picked,
          }, null, 2), 'application/json')}>Export strategy summary</button>
        </div>
        <Metrics solution={picked} config={config} />
        <div className="plan-links"><Link to="/reports" onClick={() => onPortfolio(picked.solution_id)}>Generate Planning Report</Link></div>
      </section>
    </>
  );
}

function Lab({ city, cityInfo, config, plan, recordPlanning }) {
  const [form, setForm] = useState(() => seedOptimizer(config.example, plan?.scenario?.inputs));
  const [date, setDate] = useState(plan?.area.observation_date || '');
  const [target, setTarget] = useState(plan?.area.cluster_id || plan?.area.grid_id || '');
  const [kind, setKind] = useState(plan?.area.cluster_id ? 'cluster' : plan?.area.grid_id ? 'grid' : 'standalone');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [run, setRun] = useState(0);
  const inventoryUrl = `${API_BASE}/api/v1/scenarios/feasibility?city=${encodeURIComponent(city)}`;
  const inventory = useResource(date ? `${inventoryUrl}&observation_date=${date}` : inventoryUrl);
  const info = inventory?.data;
  const valid = kind === 'standalone' || Boolean(kind === 'grid' ? info?.grid_ids.includes(target)
    : info?.clusters.some(cluster => cluster.cluster_id === target && cluster.observation_date === info.observation_date));
  const selection = valid && kind !== 'standalone' ? { [`${kind}_id`]: target, observation_date: info.observation_date } : {};
  const baseline = useResource(Object.keys(selection).length > 0
    ? `${inventoryUrl}&${new URLSearchParams(selection)}` : null)?.data;
  const number = (key, value) => setForm(current => ({ ...current, [key]: value === '' ? '' : Number(value) }));
  const option = (type, key, value, physical = false) => setForm(current => {
    const entry = current.interventions[type];
    const next = value === '' ? '' : Number(value);
    return { ...current, interventions: { ...current.interventions, [type]: physical
      ? { ...entry, physical: { ...entry.physical, [key]: next } } : { ...entry, [key]: next } } };
  });

  const submit = async event => {
    event.preventDefault();
    setPending(true);
    setResult(null);
    setError('');
    try {
      const response = await fetch(`${ROOT}/run?city=${encodeURIComponent(city)}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...form, ...selection, mapped_limits: Boolean(form.mapped_limits && selection.grid_id), heat_transfer_w_m2_k:
          form.heat_transfer_w_m2_k === '' ? null : form.heat_transfer_w_m2_k }),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(Array.isArray(payload.detail)
        ? payload.detail.map(issue => issue.msg).join(' ') : payload.detail || 'Optimisation request failed.');
      setResult(payload);
      setRun(previous => previous + 1);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setPending(false);
    }
  };

  return (
    <main className="opt-lab page-container">
      <header><h2>Optimisation Lab</h2><p>{cityInfo?.name || city}</p><p className="opt-notice">{config.notice}</p></header>
      <div className="opt-layout">
        <form className="glass-panel opt-panel opt-inputs" onSubmit={submit}>
          <fieldset disabled={pending}>
            <h3>Planning assumptions</h3>
            {plan?.scenario && <p>Review transferred surface areas, physics and unit costs. Unspecified fields use editable examples. The optimiser excludes fixed service water.</p>}
            <label>Observed comparison<select value={kind} onChange={event => { setKind(event.target.value); setTarget(''); }}>
              <option value="standalone">Standalone planning area</option>
              <option value="cluster" disabled={!info?.clusters.length}>Hotspot cluster</option>
              <option value="grid" disabled={!info?.grid_ids.length}>Observed grid cell</option>
            </select></label>
            {info?.acquisition_dates.length > 1 && kind !== 'standalone' && <label>Acquisition date
              <select value={date || info.observation_date} onChange={event => { setDate(event.target.value); setTarget(''); }}>
                {info.acquisition_dates.map(day => <option key={day}>{day}</option>)}
              </select></label>}
            {kind === 'cluster' && <label>Cluster<select value={target} onChange={event => setTarget(event.target.value)}>
              <option value="">Select a cluster</option>
              {info?.clusters.filter(cluster => cluster.observation_date === info.observation_date).map(cluster =>
                <option key={cluster.cluster_id}>{cluster.cluster_id}</option>)}
            </select></label>}
            {kind === 'grid' && <label>Grid cell<input value={target} list="opt-grid-ids" onChange={event => setTarget(event.target.value)} />
              <datalist id="opt-grid-ids">{info?.grid_ids.filter(id => id.startsWith(target)).slice(0, 100)
                .map(id => <option key={id} value={id} />)}</datalist></label>}
            {baseline && <p>Observed LST · {format(baseline.observed_baseline_lst_celsius)}°C · {baseline.observation_date}</p>}
            <SurfaceEvidence inventory={baseline?.surface_inventory} />
            {baseline?.surface_inventory?.source && <label className="opt-checkbox">
              <input type="checkbox" checked={Boolean(form.mapped_limits)}
                onChange={event => setForm(current => ({ ...current, mapped_limits: event.target.checked }))} />
              Apply mapped candidate surface limits
            </label>}
            {(inventory?.error || info?.hotspot_unavailable_reason) && <p>{inventory?.error || info.hotspot_unavailable_reason}</p>}
            <Numeric label="Reference area (m²)" value={form.reference_area_m2} min={0.001} max={1e12}
              update={value => number('reference_area_m2', value)} />
            <Numeric label="Analysis period (hours)" value={form.period_hours} min={0.25} max={24}
              update={value => number('period_hours', value)} />
            {Object.entries(LIMITS).slice(0, 4).map(([key, [label, max]]) => (
              <Numeric key={key} label={label} value={form.limits[key]} max={max}
                update={value => setForm(current => ({ ...current, limits: { ...current.limits,
                  [key]: value === '' ? '' : Number(value) } }))} />
            ))}
            <details><summary>Surface and portfolio constraints</summary>
              {Object.entries(LIMITS).slice(4).map(([key, [label, max]]) => (
                <Numeric key={key} label={label} value={form.limits[key]} max={max}
                  update={value => setForm(current => ({ ...current, limits: { ...current.limits,
                    [key]: value === '' ? '' : Number(value) } }))} />
              ))}
              <label className="opt-checkbox"><input type="checkbox" checked={form.assume_disjoint_independent}
                onChange={event => setForm(current => ({ ...current, assume_disjoint_independent: event.target.checked }))} />
                Assume all treated surfaces are disjoint and their energy effects are independent</label>
              {!form.assume_disjoint_independent && <p>Only single-intervention portfolios will be evaluated.</p>}
              <Numeric label="Minimum treated area (m²)" value={form.min_treated_area_m2} max={1e12}
                update={value => number('min_treated_area_m2', value)} />
              <Numeric label="Minimum energy reduction (W/m²)" value={form.min_energy_reduction_w_m2} max={1e8}
                update={value => number('min_energy_reduction_w_m2', value)} />
            </details>
            <details><summary>Intervention allocations and unit assumptions</summary>
              {Object.entries(form.interventions).map(([type, entry]) => (
                <details key={type}><summary>{config.interventions[type].label}</summary>
                  {Object.entries(OPTIONS).map(([key, [label, max]]) => <Numeric key={key}
                    label={label} value={entry[key]} max={max} update={value => option(type, key, value)} />)}
                  {Object.entries(entry.physical).map(([key, value]) => {
                    const spec = config.interventions[type].parameters[key];
                    return <Numeric key={key} label={spec.label} value={value} min={spec.min}
                      max={spec.max} step={spec.step} update={next => option(type, key, next, true)} />;
                  })}
                </details>
              ))}
            </details>
            <details><summary>Optimiser settings</summary>
              <Numeric label="Effective heat transfer (W/m²/K)" value={form.heat_transfer_w_m2_k}
                min={1} max={200} optional update={value => number('heat_transfer_w_m2_k', value)} />
              <Numeric label="Population" value={form.population_size} min={8} max={96} step={1}
                update={value => number('population_size', value)} />
              <Numeric label="Generations" value={form.generations} min={1} max={80} step={1}
                update={value => number('generations', value)} />
              <Numeric label="Random seed" value={form.seed} max={4294967295} step={1}
                update={value => number('seed', value)} />
            </details>
          </fieldset>
          <button type="submit" disabled={pending || !valid}>{pending ? 'Optimising…' : 'Generate Optimal Portfolios'}</button>
        </form>
        <div className="opt-results">
          {error && <p role="alert">{error}</p>}
          {pending && <p role="status">Evaluating candidate allocations…</p>}
          {!result && !pending && <section className="glass-panel ui-empty"><h3>Optimal portfolios</h3><p>Set your budget and resource limits, then generate portfolios to compare cooling, cost and water use.</p></section>}
          {result && <Results key={run} result={result} config={config} onPortfolio={id =>
            recordPlanning?.(result.observed_context, 'optimization', { inputs: result.assumptions, solutionId: id })} />}
        </div>
      </div>
    </main>
  );
}

export default function OptimizationLab({ city, cityInfo, plan, recordPlanning }) {
  const state = useResource(`${ROOT}/config`);
  if (!city || !state) return <p className="opt-panel" role="status">Loading optimisation settings…</p>;
  if (state.error) return <p className="opt-panel" role="alert">{state.error}</p>;
  return <Lab key={city} city={city} cityInfo={cityInfo} config={state.data} plan={plan} recordPlanning={recordPlanning} />;
}
