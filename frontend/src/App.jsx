import { useState, useEffect, useCallback } from 'react';
import { Routes, Route, NavLink } from 'react-router-dom';
import { Map, ChartNoAxesCombined, LayoutDashboard, Wind, SlidersHorizontal, FileText, ShieldCheck, Flame, Search, ChevronDown, Sun, Moon, Info, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import './App.css';
import { API_BASE } from './api';
import { useTheme } from './useTheme';
import AboutModal from './components/AboutModal';
import ServerWakingNotice from './components/ServerWakingNotice';

import MapView from './pages/MapView';
import DriversView from './pages/DriversView';
import ScenarioView from './pages/ScenarioView';
import OptimizationLab from './pages/OptimizationLab';
import { Overview, Reliability, PlanningReport } from './pages/ProductPages';
import { blankPlan, updatePlan } from './planningContext';

const NAVIGATION = [
  ['Analytics', [['/', 'Overview', LayoutDashboard], ['/hotspots', 'Hotspot Explorer', Map], ['/drivers', 'AI Heat Drivers', ChartNoAxesCombined]]],
  ['Planning', [['/scenarios', 'Cooling Simulator', Wind], ['/optimization', 'Optimisation Lab', SlidersHorizontal], ['/reports', 'Planning Reports', FileText]]],
  ['System', [['/reliability', 'Data & Model Reliability', ShieldCheck]]],
];

function App() {
  const { theme, toggleTheme } = useTheme();
  const [showAbout, setShowAbout] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(
    () => localStorage.getItem('urban-heat-sidebar-collapsed') === 'true'
  );

  const toggleSidebar = () => {
    setSidebarCollapsed((c) => {
      localStorage.setItem('urban-heat-sidebar-collapsed', String(!c));
      return !c;
    });
  };

  const [citySearch, setCitySearch] = useState('');
  const [reliability, setReliability] = useState([]);
  const [cities, setCities] = useState([]);
  const [selectedCity, setSelectedCity] = useState(null);
  const [plan, setPlan] = useState(() => blankPlan(null));
  const changeCity = useCallback(city => {
    localStorage.setItem('tapas-city', city);
    setSelectedCity(city);
    setPlan(blankPlan(city));
  }, []);
  const recordPlanning = (observed, kind, payload) =>
    setPlan(current => updatePlan(current, selectedCity, observed, kind, payload));
  const [loadingCities, setLoadingCities] = useState(true);
  const [citiesError, setCitiesError] = useState(null);

  const fetchCities = useCallback(() => {
    return fetch(`${API_BASE}/api/v1/cities`, { signal: AbortSignal.timeout(API_BASE ? 60000 : 12000) })
      .then((res) => {
        if (!res.ok) throw new Error(`City list request failed (${res.status})`);
        return res.json();
      })
      .then((data) => {
        setCities(data.cities || []);
        const stored = localStorage.getItem('tapas-city');
        const city = data.cities?.some(item => item.id === stored) ? stored : data.default_city || data.cities?.[0]?.id;
        if (city) changeCity(city);
      })
      .catch((err) => {
        console.error('Failed to load city list:', err);
        setCitiesError(err.name === 'TimeoutError'
          ? 'The city list request timed out. Check that the TAPAS API is running on port 8000.'
          : err.message || 'Could not reach the server.');
      })
      .finally(() => setLoadingCities(false));
  }, [changeCity]);

  const retryCities = () => {
    setLoadingCities(true);
    setCitiesError(null);
    return fetchCities();
  };

  useEffect(() => {
    fetchCities();
  }, [fetchCities]);

  useEffect(() => {
    const request = new AbortController();
    fetch(`${API_BASE}/api/v1/reliability/cities`, { signal: request.signal })
      .then(response => response.ok ? response.json() : null)
      .then(data => { if (data) setReliability(data.cities); })
      .catch(() => {});
    return () => request.abort();
  }, []);
  const cityStatus = reliability.find(row => row.city === selectedCity);
  const matchingCities = cities.filter(city => city.id === selectedCity || city.name.toLowerCase().includes(citySearch.trim().toLowerCase()));

  const activeCity = cities.find((c) => c.id === selectedCity);

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className={`sidebar glass-panel${sidebarCollapsed ? ' collapsed' : ''}`}>
        <div className="sidebar-header">
          <div className="logo-icon" aria-hidden="true"><Flame size={22} /></div>
          <div className="logo-text">
            <h2>TAPAS</h2>
            <p>Thermal Analysis &amp; Planning for Adaptive Sustainability</p>
          </div>
          <button
            className="sidebar-collapse-btn"
            onClick={toggleSidebar}
            aria-label="Collapse sidebar"
          >
            <PanelLeftClose size={16} />
          </button>
        </div>

        <div className="city-selector-wrap">
          <label htmlFor="city-select" className="city-selector-label">City</label>
          <label className="city-search"><Search size={14} /><input aria-label="Search cities" placeholder="Search cities" value={citySearch}
            onChange={event => setCitySearch(event.target.value)} /></label>
          <div className="city-selector">
            <select
              id="city-select"
              value={selectedCity || ''}
              onChange={(e) => { changeCity(e.target.value); setCitySearch(''); }}
              disabled={loadingCities || cities.length === 0}
            >
              {loadingCities && <option>Loading cities…</option>}
              {!loadingCities && cities.length === 0 && <option>No cities available</option>}
              {matchingCities.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}{c.id !== selectedCity && reliability.find(row => row.city === c.id)?.real_model_available ? ' · Real-data AI' : ''}
                </option>
              ))}
            </select>
            <ChevronDown size={16} className="city-selector-chevron" />
          </div>
          {cityStatus && <span className={`city-status ${cityStatus.real_model_available ? 'verified' : ''}`}>
            {cityStatus.real_model_available ? 'Real-data AI' : cityStatus.availability.observations}
          </span>}
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {NAVIGATION.map(([group, links]) => <div className="nav-group" key={group}>
            <p>{group}</p>
            {links.map(([to, title, Icon]) => <NavLink key={to} to={to} end title={title}
              className={({ isActive }) => isActive ? 'nav-item active' : 'nav-item'}>
              <Icon size={17} /><span>{title}</span>
            </NavLink>)}
          </div>)}
        </nav>

        <div className="sidebar-footer">
          <button className="instructions-row" onClick={() => setShowAbout(true)}>
            <span className="instructions-label">Instructions</span>
            <span className="info-trigger">
              <Info size={12} />
            </span>
          </button>

          <div className="theme-toggle-row">
            <span className="theme-toggle-label">
              {theme === 'light' ? <Sun size={14} /> : <Moon size={14} />}
              {theme === 'light' ? 'Light' : 'Dark'} mode
            </span>
            <button
              className={`theme-toggle-btn${theme === 'light' ? ' is-light' : ''}`}
              onClick={toggleTheme}
              aria-label="Toggle light and dark theme"
            >
              <span className="toggle-thumb">
                {theme === 'light' ? <Sun size={11} /> : <Moon size={11} />}
              </span>
            </button>
          </div>
        </div>
      </aside>

      {sidebarCollapsed && (
        <button
          className="sidebar-restore-btn"
          onClick={toggleSidebar}
          aria-label="Expand sidebar"
        >
          <PanelLeftOpen size={18} />
        </button>
      )}

      {/* Main Content Area */}
      <main className="main-content">
        {selectedCity && (
          <Routes>
            <Route path="/" element={<Overview key={selectedCity} city={selectedCity} cityInfo={activeCity} plan={plan} recordPlanning={recordPlanning} />} />
            <Route path="/hotspots" element={<MapView key={selectedCity} city={selectedCity} cityInfo={activeCity}
              plan={plan} recordPlanning={recordPlanning} />} />
            <Route path="/drivers" element={<DriversView key={selectedCity} city={selectedCity} cityInfo={activeCity} plan={plan} realModelAvailable={cityStatus?.real_model_available ?? ['pune', 'new_delhi'].includes(selectedCity)} />} />
            <Route path="/scenarios" element={<ScenarioView key={selectedCity} city={selectedCity} cityInfo={activeCity}
              plan={plan} recordPlanning={recordPlanning} />} />
            <Route path="/optimization" element={<OptimizationLab key={selectedCity} city={selectedCity} cityInfo={activeCity}
              plan={plan} recordPlanning={recordPlanning} />} />
            <Route path="/reports" element={<PlanningReport key={selectedCity} city={selectedCity} plan={plan} />} />
            <Route path="/reliability" element={<Reliability city={selectedCity} />} />
          </Routes>
        )}

        {!selectedCity && (
          <ServerWakingNotice onRetry={retryCities} error={citiesError} />
        )}
      </main>

      {showAbout && <AboutModal onClose={() => setShowAbout(false)} />}
    </div>
  );
}

export default App;
