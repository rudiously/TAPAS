import { test } from 'node:test';
import assert from 'node:assert/strict';
import { blankPlan, updatePlan, seedOptimizer } from '../src/planningContext.js';

test('switching cities isolates planning selections and late responses', () => {
  const pune = updatePlan(blankPlan('pune'), 'pune', { cluster_id: 'pune-001' }, 'scenario', { mode: 'assumption_based' });
  assert.equal(pune.scenario.city, 'pune');
  const mumbai = blankPlan('mumbai');
  assert.strictEqual(updatePlan(mumbai, 'pune', { cluster_id: 'pune-001' }, 'scenario', {}), mumbai);
  assert.deepEqual(mumbai.area, {});
});

test('same observed location preserves scenario, a changed grid or date clears both records', () => {
  const area = { grid_id: 'cell_1', observation_date: '2026-04-14' };
  const input = { mode: 'assumption_based' };
  const scenario = updatePlan(blankPlan('pune'), 'pune', area, 'scenario', input);
  const complete = updatePlan(scenario, 'pune', area, 'optimization', { inputs: {}, solutionId: 'S0001' });
  assert.strictEqual(complete.scenario.inputs, input);
  assert.equal(complete.optimization.solutionId, 'S0001');
  for (const selection of [{ grid_id: 'cell_2' }, { ...area, observation_date: '2026-04-15' }]) {
    const changed = updatePlan(complete, 'pune', selection);
    assert.equal(changed.scenario, null);
    assert.equal(changed.optimization, null);
  }
});

test('scenario transfer keeps physical parameters and limits without authorising independent effects', () => {
  const example = { limits: { installation_budget_inr: 80000, water_budget_l: 140 },
    interventions: {
      cool_roofs: { min_area_m2: 0, max_area_m2: 50, physical: { solar_w_m2: 400 } },
      green_roofs: { min_area_m2: 0, max_area_m2: 90, physical: { evaporation_mm: 1 } },
    } };
  const result = seedOptimizer(example, { mode: 'assumption_based', analysis_area_m2: 200,
    period_hours: 6, interventions: [
      { type: 'cool_roofs', parameters: { available_area_m2: 120, solar_w_m2: 600, installation_cost_inr_m2: 900 } },
      { type: 'green_roofs', parameters: { available_area_m2: 160, available_water_l: 25 } },
    ] });
  assert.equal(result.limits.roof_area_m2, 160);
  assert.equal(result.limits.water_budget_l, 25);
  assert.equal(result.limits.installation_budget_inr, 80000);
  assert.equal(result.interventions.cool_roofs.physical.solar_w_m2, 600);
  assert.equal(result.interventions.cool_roofs.installation_cost_inr_m2, 900);
  assert.equal(result.assume_disjoint_independent, false);
});

test('optimizer defaults its optional energy threshold to zero', () => {
  assert.equal(seedOptimizer({}).min_energy_reduction_w_m2, 0);
  assert.equal(seedOptimizer({ min_energy_reduction_w_m2: 3 }).min_energy_reduction_w_m2, 3);
});
