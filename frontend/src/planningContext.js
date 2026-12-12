export function blankPlan(city) {
  return { city, area: {}, scenario: null, optimization: null };
}

export function areaFrom(observed) {
  return Object.fromEntries(['grid_id', 'cluster_id', 'observation_date']
    .filter(key => observed?.[key]).map(key => [key, observed[key]]));
}

export function updatePlan(plan, city, observed, kind, payload) {
  if (plan.city !== city) return plan;
  const area = areaFrom(observed);
  const same = ['grid_id', 'cluster_id', 'observation_date'].every(key => area[key] === plan.area[key]);
  const base = same ? plan : blankPlan(city);
  if (kind === 'scenario') return { ...base, area, scenario: { city, inputs: payload }, optimization: null };
  if (kind === 'optimization') return { ...base, area, optimization: { city, ...payload } };
  return { ...base, area };
}

export function seedOptimizer(example, scenario) {
  const defaults = { min_energy_reduction_w_m2: 0, ...example, assume_disjoint_independent: false };
  if (scenario?.mode !== 'assumption_based' || !scenario.analysis_area_m2) return defaults;
  const area = scenario.analysis_area_m2;
  const limits = { ...example.limits, total_area_m2: area, roof_area_m2: 0, ground_area_m2: 0,
    planting_area_m2: 0, pavement_area_m2: 0, water_site_area_m2: 0 };
  const entries = Object.fromEntries(Object.entries(example.interventions).map(([name, spec]) =>
    [name, { ...spec, max_area_m2: 0 }]));
  const water = [];
  const pools = { tree_cover: 'planting_area_m2', cool_roofs: 'roof_area_m2', green_roofs: 'roof_area_m2',
    reflective_pavements: 'pavement_area_m2', water_cooling: 'water_site_area_m2' };
  for (const item of scenario.interventions) {
    const current = entries[item.type];
    if (!current) continue;
    const params = item.parameters;
    const limit = Math.min(area, params.available_area_m2 || 0);
    entries[item.type] = {
      ...current, max_area_m2: limit,
      installation_cost_inr_m2: params.installation_cost_inr_m2 ?? current.installation_cost_inr_m2,
      maintenance_cost_inr_m2_year: params.maintenance_cost_inr_m2_year ?? current.maintenance_cost_inr_m2_year,
      physical: Object.fromEntries(Object.entries(current.physical).map(([key, value]) => [key, params[key] ?? value])),
    };
    const pool = pools[item.type];
    limits[pool] = Math.max(limits[pool], limit);
    if (Number.isFinite(params.available_water_l)) water.push(params.available_water_l);
  }
  limits.ground_area_m2 = Math.max(limits.planting_area_m2, limits.water_site_area_m2);
  if (water.length) limits.water_budget_l = Math.min(...water);
  return { ...defaults, mapped_limits: scenario.mapped_limits === true, reference_area_m2: area, period_hours: scenario.period_hours,
    heat_transfer_w_m2_k: scenario.heat_transfer_w_m2_k ?? '', limits, interventions: entries,
    min_treated_area_m2: 0 };
}
