export function studyBoundary(bbox) {
  const { west, south, east, north } = bbox ?? {};
  if (![west, south, east, north].every(Number.isFinite)
    || west < -180 || east > 180 || south < -90 || north > 90
    || west >= east || south >= north) return null;

  return {
    type: 'Feature',
    properties: {},
    geometry: {
      type: 'Polygon',
      coordinates: [[[west, south], [east, south], [east, north], [west, north], [west, south]]],
    },
  };
}

export function cityCamera(center, boundary) {
  const [longitude, latitude] = Array.isArray(center) ? center : [];
  if (Number.isFinite(longitude) && Math.abs(longitude) <= 180
    && Number.isFinite(latitude) && Math.abs(latitude) <= 85) return { longitude, latitude };
  if (boundary) {
    const [[west, south], , [east, north]] = boundary.geometry.coordinates[0];
    return { longitude: (west + east) / 2, latitude: (south + north) / 2 };
  }
  return { longitude: 77.20, latitude: 28.61 };
}
