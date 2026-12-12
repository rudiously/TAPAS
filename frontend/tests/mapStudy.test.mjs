import assert from 'node:assert/strict';
import test from 'node:test';
import { cityCamera, studyBoundary } from '../src/mapStudy.js';

test('centers the camera on the active city', () => {
  assert.deepEqual(cityCamera([73.85, 18.55]), { longitude: 73.85, latitude: 18.55 });
  assert.deepEqual(cityCamera([77.2, 28.61]), { longitude: 77.2, latitude: 28.61 });
});

test('rejects invalid bounds and falls back to a valid boundary center', () => {
  assert.equal(studyBoundary({ west: 74, east: 73, south: 18, north: 19 }), null);
  assert.equal(studyBoundary({ west: 73, east: 74, south: 18, north: 91 }), null);
  const boundary = studyBoundary({ west: 73, east: 74, south: 18, north: 19 });
  assert.deepEqual(cityCamera([NaN, 18], boundary), { longitude: 73.5, latitude: 18.5 });
});
