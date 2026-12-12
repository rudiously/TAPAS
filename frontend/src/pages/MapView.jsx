import { Maximize, Minimize, RotateCcw, PanelRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useState, useEffect } from 'react';
import DeckGL from '@deck.gl/react';
import { GeoJsonLayer } from '@deck.gl/layers';
import ResilientBasemap from '../components/ResilientBasemap';
import { Info } from 'lucide-react';
import 'maplibre-gl/dist/maplibre-gl.css';
import { API_BASE } from '../api';
import SurfaceEvidence from '../components/SurfaceEvidence';
import { cityCamera, studyBoundary } from '../mapStudy';
import { useTheme } from '../useTheme';
import LstExplainerModal from '../components/LstExplainerModal';
import ServerWakingNotice from '../components/ServerWakingNotice';
import ValidationBadge from '../components/ValidationBadge';
import './MapView.css';

// Map basemap styles — switches with the app theme so the map matches
// the surrounding UI instead of always staying dark.
const MAP_STYLE_DARK = 'https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json';
const MAP_STYLE_LIGHT = 'https://basemaps.cartocdn.com/gl/positron-gl-style/style.json';

// Tier colors matching backend
const TIER_COLORS = {
  critical: [255, 23, 68],
  high: [255, 145, 0],
  moderate: [255, 214, 0],
  normal: [0, 200, 83],
  cool: [41, 121, 255]
};

function DemoMapView({ city, cityInfo }) {
  const { theme } = useTheme();
  const [gridData, setGridData] = useState(null);
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showLstInfo, setShowLstInfo] = useState(false);
  const [validation, setValidation] = useState(null);

  useEffect(() => {
    if (!city) return;

    let cancelled = false;

    const fetchData = async () => {
      try {
        const [gridRes, overviewRes, validationRes] = await Promise.all([
          fetch(`${API_BASE}/api/v1/grid?city=${city}`),
          fetch(`${API_BASE}/api/v1/overview?city=${city}`),
          fetch(`${API_BASE}/api/v1/validation?city=${city}`).catch(() => null),
        ]);

        if (cancelled) return;

        if (gridRes.ok) {
          const data = await gridRes.json();
          setGridData(data);
        }

        if (overviewRes.ok) {
          const data = await overviewRes.json();
          setOverview(data);
        }

        // Validation is best-effort — a missing/failed call just means
        // this city has no real-satellite comparison yet, not an error.
        if (validationRes && validationRes.ok) {
          const data = await validationRes.json();
          setValidation(data);
        } else {
          setValidation(null);
        }

        if (!gridRes.ok || !overviewRes.ok) {
          setError('Could not load data for this city.');
        }
      } catch (err) {
        if (!cancelled) {
          console.error('Failed to fetch data', err);
          setError('Could not reach the server. Is the backend running?');
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    fetchData();
    return () => { cancelled = true; };
  }, [city]);

  const layers = [
    new GeoJsonLayer({
      id: 'grid-layer',
      data: gridData,
      pickable: true,
      stroked: true,
      filled: true,
      extruded: true,
      wireframe: true,
      lineWidthMinPixels: 1,
      getLineColor: [255, 255, 255, 20],
      getFillColor: d => {
        const tier = d.properties.tier;
        const color = TIER_COLORS[tier] || [128, 128, 128];
        // Add alpha based on LST intensity to create a glowing effect
        return [...color, 180];
      },
      getElevation: d => {
        // Extrude based on LST (subtract base to exaggerate differences)
        return Math.max(0, (d.properties.lst_mean - 35) * 100);
      },
      transitions: {
        getFillColor: 500,
        getElevation: 500
      }
    })
  ];

  // Recenter the camera on this city. cityInfo.center is [lon, lat].
  const [centerLon, centerLat] = cityInfo?.center || [77.20, 28.61];
  const initialViewState = {
    longitude: centerLon,
    latitude: centerLat,
    zoom: 10.5,
    pitch: 45,
    bearing: 0
  };

  return (
    <div className="map-view-container animate-fade-in">
      <div className="map-wrapper">
        {loading && (
          <div className="loading-overlay">
            <ServerWakingNotice compact />
          </div>
        )}

        {!loading && error && (
          <div className="loading-overlay">
            <p>{error}</p>
          </div>
        )}

        {/* key={city} forces a clean remount (and camera reset) whenever
            the selected city changes, since DeckGL's initialViewState
            only applies once on mount otherwise. */}
        <DeckGL
          key={city}
          initialViewState={initialViewState}
          controller={true}
          layers={layers}
          getTooltip={({object}) => object && (
            `Cell: ${object.properties.grid_id}
LST: ${object.properties.lst_mean.toFixed(1)}°C
Tier: ${object.properties.tier.toUpperCase()}
Vegetation: ${(object.properties.frac_vegetation * 100).toFixed(1)}%`
          )}
        >
          <ResilientBasemap theme={theme} mapStyle={theme === 'light' ? MAP_STYLE_LIGHT : MAP_STYLE_DARK} />
        </DeckGL>
      </div>

      {/* KPI Overlay */}
      {overview && (
        <div className="kpi-overlay glass-panel">
          <div className="kpi-header">
            <h3>
              {overview.city}
              <button
                className="info-trigger"
                onClick={() => setShowLstInfo(true)}
                aria-label="What does LST mean?"
              >
                <Info size={12} />
              </button>
            </h3>
            <span className="badge">C1 demo</span>
          </div>

          <div className="kpi-grid">
            <div className="kpi-card">
              <span className="kpi-label">Mean LST</span>
              <span className="kpi-value">{overview.mean_lst_c.toFixed(1)}°C</span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">Max LST</span>
              <span className="kpi-value danger">{overview.max_lst_c.toFixed(1)}°C</span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">Hotspot Area</span>
              <span className="kpi-value warning">{overview.hotspot_area_km2.toFixed(1)} km²</span>
            </div>
            <div className="kpi-card">
              <span className="kpi-label">UHI Intensity</span>
              <span className="kpi-value">+{overview.uhi_intensity_c.toFixed(1)}°C</span>
            </div>
          </div>

          <div className="legend">
            <h4>Heat Tiers</h4>
            <div className="legend-items">
              <div className="legend-item"><span className="color-box" style={{background: 'rgb(255, 23, 68)'}}></span> Critical</div>
              <div className="legend-item"><span className="color-box" style={{background: 'rgb(255, 145, 0)'}}></span> High</div>
              <div className="legend-item"><span className="color-box" style={{background: 'rgb(255, 214, 0)'}}></span> Moderate</div>
              <div className="legend-item"><span className="color-box" style={{background: 'rgb(0, 200, 83)'}}></span> Normal</div>
              <div className="legend-item"><span className="color-box" style={{background: 'rgb(41, 121, 255)'}}></span> Cool</div>
            </div>
          </div>

          <ValidationBadge validation={validation} />
        </div>
      )}

      {showLstInfo && <LstExplainerModal onClose={() => setShowLstInfo(false)} />}
    </div>
  );
}

const SATELLITE_LAYERS = {
  observed: 'Observed surface temperature',
  'gi-star': 'Statistical hotspots (Gi*)',
  fdr: 'FDR-significant hotspots',
  clusters: 'Hotspot clusters',
  persistence: 'Persistent hotspots',
  demo: 'C1 demo heat tiers',
};

const PERSISTENCE_COLORS = {
  recurring_hotspot: [191, 39, 29, 220],
  occasional_hotspot: [244, 142, 51, 220],
  no_recurring_hotspot_detected: [91, 148, 194, 190],
  insufficient_observations: [118, 123, 132, 150],
};

const GI_LEGEND = {
  very_hot_hotspot: ['Very hot hotspot', [139, 0, 0]],
  hot_hotspot: ['Hot hotspot', [220, 38, 38]],
  moderate_hotspot: ['Moderate hotspot', [249, 115, 22]],
  not_significant: ['Not significant', [148, 153, 160]],
  moderate_coldspot: ['Moderate coldspot', [125, 211, 252]],
  cold_coldspot: ['Coldspot', [37, 99, 235]],
  very_cold_coldspot: ['Very cold coldspot', [16, 42, 113]],
  not_evaluated: ['Not evaluated', [93, 100, 110]],
};

const TEMPERATURE_COLORS = [
  [30, 64, 175], [96, 165, 250], [245, 223, 142], [245, 113, 51], [139, 0, 0],
];

const CLUSTER_COLORS = [
  [250, 92, 78], [168, 100, 244], [242, 178, 42],
  [14, 174, 164], [244, 112, 173], [72, 154, 250],
];

function useSatelliteData(url) {
  const [result, setResult] = useState(null);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then(data => setResult({ url, data }))
      .catch(error => {
        if (error.name !== 'AbortError') setResult({ url, error: 'Could not load satellite data.' });
      });
    return () => controller.abort();
  }, [url]);
  return result?.url === url ? result : null;
}

function Temperature({ value }) {
  return Number.isFinite(value) ? `${value.toFixed(1)}°C` : '—';
}

function SatelliteMap({ city, cityInfo, mode, plan, recordPlanning, setMode, preview = false }) {
  const { theme } = useTheme();
  const [reset, setReset] = useState(0);
  const [panelOpen, setPanelOpen] = useState(true);
  const [expanded, setExpanded] = useState(false);
  const [weights, setWeights] = useState(null);
  const [showInfrastructure, setShowInfrastructure] = useState(false);
  const selectedGrid = preview ? null : plan?.area.grid_id;
  const gridQuery = selectedGrid && new URLSearchParams({
    city, grid_id: selectedGrid, observation_date: plan.area.observation_date,
  });
  const scenarioRoot = `${API_BASE}/api/v1/scenarios`;
  const mappedGrids = useSatelliteData(`${scenarioRoot}/mapped-grids?city=${encodeURIComponent(city)}`)?.data?.grid_ids;
  const surface = useSatelliteData(gridQuery ? `${scenarioRoot}/feasibility?${gridQuery}` : null)?.data?.surface_inventory;
  const priorityQuery = gridQuery && new URLSearchParams(gridQuery);
  if (priorityQuery && weights) priorityQuery.set('weights', JSON.stringify(weights));
  const ranking = useSatelliteData(priorityQuery ? `${scenarioRoot}/priority?${priorityQuery}` : null)?.data;
  const [selectedDate, setSelectedDate] = useState(plan?.area.observation_date || '');
  const [offline, setOffline] = useState(false);
  const [baselineFailure, setBaselineFailure] = useState(false);
  const prefix = `${API_BASE}/api/v1/hotspots`;
  const statusResult = useSatelliteData(`${prefix}/gi-star/stats?city=${encodeURIComponent(city)}`);
  const status = statusResult?.data;
  const dates = status?.observation_acquisition_dates ?? [];
  const date = (preview ? null : selectedDate) || dates.at(-1);
  const daily = status?.date_stats.find(record => record.observation_date === date);
  const observedMode = mode === 'observed';
  const persistenceMode = mode === 'persistence';
  const analysisAvailable = status?.available && status.analysis_dates.includes(date);
  const mapAvailable = persistenceMode || (status && (observedMode ? status.observations_available : analysisAvailable));
  const params = new URLSearchParams({ city });
  if (date && !persistenceMode) params.set('observation_date', date);
  const mapResult = useSatelliteData(mapAvailable ? `${prefix}/${persistenceMode ? 'persistence' : observedMode ? 'observed' : 'gi-star'}?${params}` : null);
  const features = mapResult?.data?.features ?? [];
  const visibleFeatures = mode === 'fdr'
    ? features.filter(({ properties }) => properties.fdr_significant && properties.gi_z_score > 0)
    : mode === 'clusters' ? features.filter(({ properties }) => properties.cluster_id) : features;
  const temperatures = observedMode ? features.map(({ properties }) => properties.observed_lst_celsius) : [];
  const low = temperatures.length ? temperatures.reduce((a, b) => Math.min(a, b), Infinity) : null;
  const high = temperatures.length ? temperatures.reduce((a, b) => Math.max(a, b), -Infinity) : null;
  const mean = daily?.mean_observed_lst_celsius
    ?? (temperatures.length ? temperatures.reduce((sum, value) => sum + value, 0) / temperatures.length
      : dates.length === 1 ? status?.observed_lst_celsius?.mean : null);
  const max = daily?.max_observed_lst_celsius ?? high
    ?? (dates.length === 1 ? status?.observed_lst_celsius?.max : null);
  const coverage = daily?.observation_coverage_pct ?? (
    temperatures.length && status?.total_grid_cells ? 100 * temperatures.length / status.total_grid_cells
      : dates.length === 1 ? status?.observation_coverage_pct : null
  );
  const legend = Object.entries(GI_LEGEND).filter(([key]) => mode !== 'fdr' || key.endsWith('_hotspot'));
  const unavailableReason = !observedMode && !persistenceMode && status && !analysisAvailable
    ? status.reason || 'Hotspot analysis is unavailable for this acquisition.'
    : null;
  const error = statusResult?.error || mapResult?.error;
  const bounds = status?.study_bounds_wgs84;
  const boundary = studyBoundary(Array.isArray(bounds)
    ? { west: bounds[0], south: bounds[1], east: bounds[2], north: bounds[3] }
    : cityInfo?.bbox);
  const camera = cityCamera(cityInfo?.center, boundary);

  const layers = [new GeoJsonLayer({
    id: 'satellite-grid',
    onClick: ({ object }) => {
      const cell = object?.properties;
      if (!cell || persistenceMode) return;
      const cluster = mode === 'clusters' && cell.cluster_id;
      recordPlanning?.({ observation_date: date, ...(cluster ? { cluster_id: cluster } : { grid_id: cell.grid_id }) });
    },
    data: { type: 'FeatureCollection', features: visibleFeatures },
    pickable: true,
    filled: true,
    stroked: true,
    lineWidthMinPixels: 1,
    getLineColor: [40, 45, 55, 110],
    getFillColor: ({ properties }) => {
      if (persistenceMode) return PERSISTENCE_COLORS[properties.recurrence_class];
      if (observedMode) {
        const fraction = high === low ? 0.5 : (properties.observed_lst_celsius - low) / (high - low);
        return [...TEMPERATURE_COLORS[Math.min(4, Math.floor(fraction * 5))], 200];
      }
      if (mode === 'clusters') {
        const id = Number(properties.cluster_id?.split('-H').at(-1)) || 1;
        return [...CLUSTER_COLORS[(id - 1) % CLUSTER_COLORS.length], 220];
      }
      return [...(GI_LEGEND[properties.nominal_classification]?.[1] ?? GI_LEGEND.not_evaluated[1]), 205];
    },
    updateTriggers: { getFillColor: [mode, low, high] },
  })];

  if (showInfrastructure && surface?.features.length) {
    layers.push(new GeoJsonLayer({
      id: 'mapped-surfaces',
      data: { type: 'FeatureCollection', features: surface.features },
      getFillColor: ({ properties }) => ({building: [232, 189, 111, 220], park: [92, 180, 100, 210],
        water: [75, 144, 226, 220], pavement: [169, 174, 187, 215]})[properties.surface] ?? [175, 180, 192, 210],
      getLineColor: [225, 230, 237],
      lineWidthMinPixels: 1,
    }));
  }

  if (boundary) {
    layers.push(new GeoJsonLayer({
      id: 'study-boundary',
      data: boundary,
      filled: false,
      getLineColor: [80, 194, 246],
      lineWidthMinPixels: 2,
    }));
  }

  const tooltip = ({ object }) => {
    if (!object) return null;
    const properties = object.properties;
    if (persistenceMode) return [
      properties.grid_id, properties.recurrence_class.replaceAll('_', ' '),
      `${properties.significant_hot_dates} hot dates / ${properties.valid_dates} observed dates`,
    ].join('\n');
    const lst = properties.observed_lst_celsius;
    const lines = [`Cell ${properties.grid_id}`, `Observed LST ${Number.isFinite(lst) ? `${lst.toFixed(1)}°C` : 'unavailable'}`];
    if (!observedMode) {
      lines.push(GI_LEGEND[properties.nominal_classification]?.[0] || 'Not evaluated');
      if (Number.isFinite(properties.gi_z_score)) {
        lines.push(`Gi* z ${properties.gi_z_score.toFixed(2)}`, `BH-adjusted p ${properties.fdr_adjusted_p_value.toPrecision(3)}`);
      }
      if (properties.cluster_id) lines.push(`Cluster ${properties.cluster_id}`);
    }
    return lines.join('\n');
  };

  return (
    <div className={`map-view-container satellite-workspace${expanded ? ' map-expanded' : ''}${preview ? ' map-preview' : ''}`}>
      {!preview && <div className="geo-toolbar glass-panel">
        <strong>{cityInfo?.name || city}</strong>
        <label>Map layer <select value={mode} onChange={event => setMode(event.target.value)}>
          {Object.entries(SATELLITE_LAYERS).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
        </select></label>
        <button aria-label="Reset map view" title="Reset map view" onClick={() => setReset(value => value + 1)}><RotateCcw size={16} /></button>
        <button aria-label={expanded ? 'Exit full-screen map' : 'Full-screen map'} onClick={() => setExpanded(value => !value)}>
          {expanded ? <Minimize size={16} /> : <Maximize size={16} />}</button>
        <button aria-label="Toggle map information" aria-expanded={panelOpen} onClick={() => setPanelOpen(value => !value)}><PanelRight size={16} /></button>
      </div>}
      {!preview && !persistenceMode && dates.length > 0 && <div className="geo-timeline glass-panel" aria-label="Acquisition timeline">
        {dates.map(day => <button key={day} aria-pressed={day === date} onClick={() => {
          setSelectedDate(day); recordPlanning?.({ observation_date: day });
        }}>{day}</button>)}
      </div>}
      {preview && <div className="preview-caption">Observed LST · {date || 'Loading'} · Blue study boundary</div>}
      <div className="map-wrapper">
        <DeckGL key={`${city}-${reset}`} initialViewState={{ ...camera, zoom: preview ? 8.7 : 10.5, pitch: 0 }}
          controller layers={layers} getTooltip={tooltip}>
          <ResilientBasemap theme={theme} mapStyle={theme === 'light' ? MAP_STYLE_LIGHT : MAP_STYLE_DARK}
            offline={offline} onFallback={() => setBaselineFailure(true)} />
        </DeckGL>
      </div>
      <div className="kpi-overlay satellite-panel glass-panel" hidden={preview || !panelOpen}>
        <div className="kpi-header">
          <h3>{cityInfo?.name || status?.city_name || city}</h3>
          {date && !persistenceMode && <span className="badge">{date}</span>}
        </div>
        <label><input type="checkbox" checked={offline} onChange={event => setOffline(event.target.checked)} /> Hide online basemap</label>
        {baselineFailure && !offline && <p>Online basemap unavailable. Local thermal overlays remain available.</p>}
        {mode === 'clusters' && analysisAvailable && <label className="satellite-date">
          Select hotspot cluster
          <select value={plan?.area.cluster_id || ''} onChange={event => recordPlanning?.({
            observation_date: date, cluster_id: event.target.value || undefined,
          })}>
            <option value="">Choose a cluster</option>
            {status.clusters.filter(cluster => cluster.observation_date === date).map(cluster =>
              <option key={cluster.cluster_id}>{cluster.cluster_id}</option>)}
          </select>
        </label>}
        {!persistenceMode && dates.length > 1 && (
          <label className="satellite-date">
            Acquisition date
            <select value={date} onChange={event => {
              setSelectedDate(event.target.value);
              recordPlanning?.({ observation_date: event.target.value });
            }}>
              {dates.map(day => <option key={day}>{day}</option>)}
            </select>
          </label>
        )}
        {error && <p role="alert">{error}</p>}
        {!error && (!status || (mapAvailable && !mapResult)) && <p role="status">Loading satellite data…</p>}
        {unavailableReason && <p className="satellite-message" role="status">{unavailableReason}</p>}
        {observedMode && status && !status.observations_available && <p>No observed LST cells available.</p>}
        {mapResult?.data && !mapResult.data.available && <p>{mapResult.data.reason}</p>}
        {mapResult?.data?.available && visibleFeatures.length === 0 && <p>No cells meet this layer’s criteria.</p>}
        {status && !persistenceMode && (
          <div className="kpi-grid">
            <div className="kpi-card"><span className="kpi-label">Observed mean LST</span><span className="kpi-value"><Temperature value={mean} /></span></div>
            <div className="kpi-card"><span className="kpi-label">Observed max LST</span><span className="kpi-value"><Temperature value={max} /></span></div>
            <div className="kpi-card"><span className="kpi-label">FDR hot cells</span><span className="kpi-value">{analysisAvailable ? daily?.fdr_hotspot_count ?? '—' : '—'}</span></div>
            <div className="kpi-card"><span className="kpi-label">Hotspot clusters</span><span className="kpi-value">{analysisAvailable ? daily?.cluster_count ?? '—' : '—'}</span></div>
            <div className="kpi-card"><span className="kpi-label">Observation coverage</span><span className="kpi-value">{Number.isFinite(coverage) ? `${coverage.toFixed(2)}%` : '—'}</span></div>
          </div>
        )}
        {(mode === 'gi-star' || mode === 'fdr') && analysisAvailable && (
          <div className="legend">
            <h4>{mode === 'fdr' ? 'BH-adjusted p ≤ 0.05 · hot cells' : 'Nominal Gi* categories'}</h4>
            <div className="legend-items">
              {legend.map(([key, [label, color]]) => (
                <div key={key} className="legend-item"><span className="color-box" style={{ background: `rgb(${color.join(',')})` }} />{label}</div>
              ))}
            </div>
          </div>
        )}
        {observedMode && temperatures.length > 0 && (
          <div className="legend">
            <h4>Observed LST</h4>
            <div className="temperature-scale" aria-hidden="true">
              {TEMPERATURE_COLORS.map(color => <span key={color.join(',')} style={{ background: `rgb(${color.join(',')})` }} />)}
            </div>
            <div className="temperature-range"><span><Temperature value={low} /></span><span><Temperature value={high} /></span></div>
          </div>
        )}
        {mode === 'clusters' && analysisAvailable && <p className="satellite-message">Colours distinguish connected groups of FDR-significant hot cells.</p>}
        {(plan?.area.cluster_id || plan?.area.grid_id) && (
          <div className="plan-links">
            <p>Selected area · {plan.area.cluster_id || plan.area.grid_id}</p>
            {selectedGrid && <p className="selected-grid-evidence">
              {Number.isFinite(features.find(feature => feature.properties.grid_id === selectedGrid)?.properties.observed_lst_celsius)
                && `Observed ${features.find(feature => feature.properties.grid_id === selectedGrid).properties.observed_lst_celsius.toFixed(1)} °C · `}
              {ranking?.components.statistical == null ? 'Statistical status unavailable' : ranking.components.statistical ? 'Significant hot cell' : 'No significant hot-cell result'}
              {ranking?.components.recurrence != null && ` · ${Math.round(ranking.components.recurrence * 100)}% recurrence`}
            </p>}
            <Link to="/drivers">Explain Heat Drivers</Link>
            <Link to="/scenarios">Simulate Cooling</Link>
            <Link to="/optimization">Optimise Interventions</Link>
          </div>
        )}
        {mappedGrids?.length > 0 && !persistenceMode && <label>
          Mapped hotspot grid
          <select value={mappedGrids.includes(selectedGrid) ? selectedGrid : ''} onChange={event => {
            if (event.target.value) recordPlanning?.({ grid_id: event.target.value, observation_date: date });
          }}>
            <option value="">Select a mapped grid</option>
            {mappedGrids.map(id => <option key={id} value={id}
              disabled={!features.some(feature => feature.properties.grid_id === id)}>{id}</option>)}
          </select>
        </label>}
        <SurfaceEvidence inventory={surface} />
        {surface?.features.length > 0 && <label>
          <input type="checkbox" checked={showInfrastructure} onChange={event => setShowInfrastructure(event.target.checked)} />
          Show mapped ways © OpenStreetMap contributors
        </label>}
        {ranking && <details>
          <summary>Planning priority · {ranking.score == null ? 'Unavailable' : ranking.score.toFixed(3)}</summary>
          <p>{ranking.formula} The score ranks planning candidates.</p>
          {Object.entries(ranking.weights).map(([key, value]) => <label key={key}>
            {key} · {ranking.components[key]?.toFixed(2) ?? 'Unknown'}
            <input type="number" min="0" max="1" step="0.05" value={weights?.[key] ?? value}
              onChange={event => {
                const next = { ...ranking.weights, ...weights, [key]: Number(event.target.value) };
                if (Object.values(next).some(weight => weight > 0) && next[key] >= 0 && next[key] <= 1) setWeights(next);
              }} />
          </label>)}
        </details>}
        {persistenceMode && mapResult?.data?.available && (
          <div className="legend">
            <h4>{mapResult.data.quality.dates.length} QA-masked acquisitions</h4>
            {Object.entries(PERSISTENCE_COLORS).map(([id, color]) => (
              <div key={id} className="legend-item">
                <span className="color-box" style={{ background: `rgb(${color.slice(0, 3).join(',')})` }} />
                {id.replaceAll('_', ' ')}
              </div>
            ))}
            <h4>Recurring cells by neighbourhood radius</h4>
            {Object.entries(mapResult.data.quality.sensitivity).map(([radius, value]) => (
              <p key={radius}>{radius} m · {value.recurring_cells} cells
                {value.jaccard_vs_750m != null && ` · ${Math.round(value.jaccard_vs_750m * 100)}% overlap with 750 m`}
              </p>
            ))}
          </div>
        )}
        {status && !persistenceMode && <p className="satellite-message">
          Pixel QA · {status.observations_available
            ? (status.pixel_qa_verified ? (coverage < 100 ? 'Applied · partial grid coverage' : 'Applied') : 'Unverified for bundled observations')
            : 'No valid observations'} · {dates.length} acquisition{dates.length === 1 ? '' : 's'} recorded
        </p>}
        {boundary && <p className="satellite-message">Blue outline · study boundary</p>}
        {status?.notice && <p className="satellite-message quality-notice">{status.notice}</p>}
      </div>
    </div>
  );
}

export function HeatPreview(props) {
  return <SatelliteMap {...props} mode="observed" preview />;
}

export default function MapView({ city, cityInfo, plan, recordPlanning }) {
  const [mode, setMode] = useState('observed');
  if (!city) return null;
  if (mode !== 'demo') return <SatelliteMap key={city} city={city} cityInfo={cityInfo}
    mode={mode} setMode={setMode} plan={plan} recordPlanning={recordPlanning} />;
  return <div className="map-view-container">
    <label className="map-layer-control glass-panel">Map layer
      <select value={mode} onChange={event => setMode(event.target.value)}>
        {Object.entries(SATELLITE_LAYERS).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
      </select>
    </label>
    <DemoMapView city={city} cityInfo={cityInfo} />
  </div>;
}
