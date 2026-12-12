import { Link } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis, CartesianGrid } from 'recharts';
import { API_BASE } from '../api';
import './DriversView.css';

const ROOT = `${API_BASE}/api/v1/ml`;
const MODES = { observed_data: 'Observed-data analysis', real_data: 'Real-data model', synthetic_demo: 'Synthetic demo' };
const VARIANTS = { constrained: 'Physics-constrained XGBoost', unconstrained: 'Unconstrained XGBoost', ridge: 'Ridge regression' };
const METHODS = { spatial_block: 'Spatial block CV', temporal_holdout: 'Temporal holdout', joint_holdout: 'Joint spatial and temporal holdout', leave_one_city_out: 'Leave-one-city-out' };
const FEATURES = { ndvi_mean: 'Vegetation Index (NDVI)', ndbi_mean: 'Built-up Index (NDBI)', ndwi_mean: 'Water Index (NDWI)',
  estimated_albedo: 'Estimated Surface Albedo', frac_vegetation: 'Vegetation Fraction', frac_water: 'Water Fraction' };
const label = key => FEATURES[key] || key?.replaceAll('_', ' ');
const value = number => Number.isFinite(number) ? number.toFixed(3) : '—';

function useResource(url) {
  const [result, setResult] = useState(null);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error(`Request failed (${response.status})`);
        return response.json();
      })
      .then(data => setResult({ url, data }))
      .catch(error => {
        if (error.name !== 'AbortError') setResult({ url, error: error.message });
      });
    return () => controller.abort();
  }, [url]);
  return result?.url === url ? result : null;
}

function Evaluation({ metrics, city }) {
  return <section className="chart-card glass-panel">
    <h3>Validation results</h3>
    {metrics.mode === 'real_data' && <p>{metrics.training_sample_count} grid-date rows · {metrics.training_grid_count} grids · {metrics.settings.block_m} m spatial blocks. Temporal validation holds out later acquisitions.</p>}
    {Object.entries(metrics.evaluation).map(([method, item]) => (
      <div key={method} className="ml-validation">
        <h4>{METHODS[method]}</h4>
        {item.models ? <>
          <p>{item.folds.length} folds · {item.models.constrained.testing_sample_count} pooled test predictions</p>
          <div className="ml-table-scroll"><table>
            <thead><tr><th>Model</th><th>RMSE (°C)</th><th>MAE (°C)</th><th>R²</th><th>City RMSE (°C)</th></tr></thead>
            <tbody>{Object.entries(item.models).map(([variant, score]) => (
              <tr key={variant}><th>{VARIANTS[variant]}</th><td>{value(score.rmse)}</td><td>{value(score.mae)}</td>
                <td>{value(score.r2)}</td><td>{value(score.cities[city]?.rmse)}</td></tr>
            ))}</tbody>
          </table></div>
        </> : <p>{item.reason}</p>}
      </div>
    ))}
  </section>;
}

export default function DriversView({ city, cityInfo, plan, realModelAvailable }) {
  const [mode, setMode] = useState(() => realModelAvailable ? 'real_data' : 'observed_data');
  const [variant, setVariant] = useState(() => realModelAvailable ? 'unconstrained' : 'constrained');
  const [method, setMethod] = useState('spatial_block');
  const [scope, setScope] = useState('global_importance');
  const [grid, setGrid] = useState(plan?.area.grid_id || '');
  const [date, setDate] = useState(plan?.area.observation_date || '');
  const [selected, setSelected] = useState(null);
  const query = new URLSearchParams({ city, mode });
  const statusRequest = useResource(city ? `${ROOT}/status?${query}` : null);
  const status = statusRequest?.data;
  const metricsRequest = useResource(status?.available ? `${ROOT}/metrics?${query}` : null);
  const metrics = metricsRequest?.data;
  const views = new URLSearchParams({ city, mode, variant });
  const drivers = useResource(status?.explanations_available ? `${ROOT}/drivers?${views}` : null);
  const explanationQuery = new URLSearchParams(views);
  if (selected?.grid) explanationQuery.set('grid_id', selected.grid);
  if (mode === 'real_data' && selected?.date) explanationQuery.set('observation_date', selected.date);
  const explanation = useResource(status?.explanations_available && selected?.city === city && selected?.mode === mode
    ? `${ROOT}/explain?${explanationQuery}` : null);
  const changes = explanation?.data?.explanation;
  const bars = drivers?.data?.[scope]?.slice(0, 12) ?? [];
  const evaluated = Object.entries(metrics?.evaluation ?? {}).filter(([, item]) => item.models);
  const activeMethod = evaluated.some(([key]) => key === method) ? method : evaluated[0]?.[0];
  const comparison = Object.entries(metrics?.evaluation[activeMethod]?.models ?? {})
    .map(([key, score]) => ({ model: key === 'ridge' ? 'Ridge' : key === 'constrained' ? 'Constrained XGBoost' : 'XGBoost', RMSE: score.rmse }));
  const selectedScore = metrics?.evaluation[activeMethod]?.models?.[variant];
  const error = statusRequest?.error || metricsRequest?.error || drivers?.error || explanation?.error;
  return (
    <div className="page-container animate-fade-in">
      <div className="page-content ml-drivers">
        <div className="plan-links">
          {(plan?.area.grid_id || plan?.area.cluster_id) && (
            <p>Observed planning context · {plan.area.grid_id || plan.area.cluster_id}</p>
          )}
          <Link to="/scenarios">Simulate Intervention</Link>
        </div>
        <header className="page-header"><h1>AI Heat Drivers{cityInfo ? ` — ${cityInfo.name}` : ''}</h1></header>
        <section className="chart-card glass-panel">
          <div className="ml-controls">
            <label>Analysis mode<select value={mode} onChange={event => { setMode(event.target.value); setSelected(null);
              setVariant(event.target.value === 'real_data' ? 'unconstrained' : 'constrained');
              setGrid(event.target.value === 'synthetic_demo' ? '' : plan?.area.grid_id || ''); }}>
              {Object.entries(MODES).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
            </select></label>
            {status?.available && <label>Explanation model<select value={variant} onChange={event => setVariant(event.target.value)}>
              {['constrained', 'unconstrained'].map(key => <option key={key} value={key}>{VARIANTS[key]}</option>)}
            </select></label>}
          </div>
          {error && <p role="alert">{error}</p>}
          {!status && !error && <p role="status">Loading city model status…</p>}
          {status && <>
            {status.mode_notice && <p className="ml-notice">{status.mode_notice}</p>}
            <p>Observed LST: {status.observed_lst_available ? 'available' : 'unavailable'} · Gi* hotspots: {status.statistical_hotspots_available ? 'available' : 'unavailable'}</p>
            <p>Real-data model: {status.real_model_available ? 'available' : 'unavailable'} · Synthetic demo: {status.synthetic_demo_model_available ? 'available' : 'unavailable'}</p>
            {status.evaluation_scope && <p>Model scope · {status.evaluation_scope === city ? 'City-specific' : label(status.evaluation_scope)}</p>}
            {status.reason && <p>{status.reason}</p>}
            {status.requirements.length > 0 && <ul>{status.requirements.map(requirement => <li key={requirement}>{requirement}</li>)}</ul>}
            <p>Prediction uncertainty unavailable. {status.prediction_uncertainty.reason}</p>
            {status.provenance && <details>
              <summary>Data provenance</summary>
              {status.provenance.path && <p>{status.provenance.path} · {status.provenance.classification || 'Verified site predictors'}</p>}
              <ul>{(status.provenance.satellite_sources ?? []).map(source => <li key={source.id}>{source.id} · {source.acquired_at}</li>)}</ul>
            </details>}
          </>}
        </section>
        {selectedScore && <div className="driver-metrics">
          {[['RMSE', `${value(selectedScore.rmse)} °C`], ['MAE', `${value(selectedScore.mae)} °C`],
            ['R²', value(selectedScore.r2)], ['Validation scope', METHODS[activeMethod]]].map(([name, score]) =>
            <article className="glass-panel executive-kpi" key={name}><span>{name}</span><strong>{score}</strong></article>)}
        </div>}
        {comparison.length > 0 && <section className="chart-card glass-panel">
          <div className="executive-card-head"><h3>Model comparison</h3><label>Validation split<select value={activeMethod}
            onChange={event => setMethod(event.target.value)}>{evaluated.map(([key]) => <option key={key} value={key}>{METHODS[key]}</option>)}</select></label></div>
          <div className="driver-compact-chart"><ResponsiveContainer width="100%" height="100%">
            <BarChart data={comparison}><CartesianGrid vertical={false} stroke="var(--glass-border)" /><XAxis dataKey="model" />
              <YAxis unit="°C" /><Tooltip formatter={value} /><Bar dataKey="RMSE" fill="var(--accent-primary)" radius={[5, 5, 0, 0]} maxBarSize={54} /></BarChart>
          </ResponsiveContainer></div>
        </section>}
        {status?.explanations_available && <section className="chart-card glass-panel">
          <h3>Feature importance</h3>
          <p>Mean absolute TreeSHAP contribution to modelled LST (°C). Contributions describe the fitted model.</p>
          <label>Reference rows<select value={scope} onChange={event => setScope(event.target.value)}>
            <option value="global_importance">All training cities</option><option value="city_importance">Selected city</option>
          </select></label>
          {bars.length > 0 && <div className="ml-chart"><ResponsiveContainer width="100%" height="100%">
            <BarChart data={bars} layout="vertical" margin={{ right: 20 }}>
              <XAxis type="number" /><YAxis type="category" dataKey="feature" tickFormatter={label} width={179} />
              <Tooltip formatter={value} /><Bar dataKey="importance" fill="var(--heat-accent)" />
            </BarChart>
          </ResponsiveContainer></div>}
          {bars.some(bar => bar.positive != null) && <details><summary>Signed contributions across training rows</summary><div className="ml-table-scroll"><table>
            <thead><tr><th>Feature</th><th>Positive contribution</th><th>Negative contribution</th></tr></thead>
            <tbody>{bars.map(bar => <tr key={bar.feature}><th>{label(bar.feature)}</th>
              <td>{(100 * bar.positive).toFixed(1)}%</td><td>{(100 * bar.negative).toFixed(1)}%</td>
            </tr>)}</tbody>
          </table></div></details>}
          <form className="ml-controls" onSubmit={event => {
            event.preventDefault();
            if (grid.trim()) setSelected({ city, mode, grid: grid.trim(), date: date || metrics?.observation_dates.at(-1) });
          }}>
            <label>Grid ID<input required value={grid} placeholder="cell_0000" onChange={event => setGrid(event.target.value)} /></label>
            {mode === 'real_data' && <label>Acquisition date<select value={date || metrics?.observation_dates.at(-1) || ''} onChange={event => setDate(event.target.value)}>
              {(metrics?.observation_dates ?? []).map(day => <option key={day}>{day}</option>)}
            </select></label>}
            <button type="submit">Explain cell</button>
          </form>
          {explanation?.data?.reason && <p>{explanation.data.reason}</p>}
          {changes && <>
            <h4>{changes.grid_id} · modelled LST {value(changes.predicted_lst)}°C</h4>
            <p>Model baseline {value(changes.base_value)}°C</p>
            {changes.observed_lst != null && <p>{changes.observation_date} · observed {value(changes.observed_lst)}°C · residual (observed − modelled) {value(changes.residual_observed_minus_predicted)}°C · fitted-model explanation</p>}
            {changes.observed_lst != null && <div className="driver-compact-chart"><ResponsiveContainer width="100%" height="100%">
              <BarChart data={[{ label: 'Observed', LST: changes.observed_lst }, { label: 'Modelled', LST: changes.predicted_lst }]}>
                <XAxis dataKey="label"/><YAxis unit="°C"/><Tooltip formatter={value}/>
                <Bar dataKey="LST" fill="var(--accent-primary)" radius={[5, 5, 0, 0]} maxBarSize={65}/>
              </BarChart></ResponsiveContainer></div>}
            <div className="ml-table-scroll"><table>
              <thead><tr><th>Feature</th><th>Input value</th><th>Contribution (°C)</th></tr></thead>
              <tbody>{changes.contributions.map(row => <tr key={row.feature}>
                <th>{label(row.feature)}</th><td>{value(row.value)}</td><td>{value(row.shap)}</td>
              </tr>)}</tbody>
            </table></div>
          </>}
        </section>}
        {metrics && <details className="glass-panel tapas-panel"><summary>Detailed validation</summary><Evaluation metrics={metrics} city={city} /></details>}
      </div>
    </div>
  );
}
