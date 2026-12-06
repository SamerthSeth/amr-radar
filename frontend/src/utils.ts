import type { Observation } from './types';

export function averageByYear(rows: Observation[]) {
  const grouped = new Map<number, Observation[]>();
  rows.forEach((row) => grouped.set(row.reporting_year, [...(grouped.get(row.reporting_year) ?? []), row]));
  return [...grouped.entries()].sort(([a], [b]) => a - b).map(([year, values]) => {
    const measured = values.filter((row) => row.resistance_percentage !== null);
    return {
      year,
      resistance: measured.length ? measured.reduce((sum, row) => sum + row.resistance_percentage!, 0) / measured.length : null,
      measurements: measured.length,
      tested: values.reduce((sum, row) => sum + (row.tested_count ?? 0), 0) || null,
    };
  });
}

export function distinctValues(rows: Observation[], field: 'country_code' | 'pathogen' | 'antibiotic' | 'infection_type') {
  return [...new Set(rows.map((row) => row[field]))].sort();
}

export function meanResistance(rows: Observation[]) {
  const values = rows.map((row) => row.resistance_percentage).filter((value): value is number => value !== null);
  return values.length ? values.reduce((sum, value) => sum + value, 0) / values.length : null;
}

export function wilsonInterval(successes: number | null, total: number | null, z = 1.96): [number, number] | null {
  if (successes === null || total === null || total <= 0 || successes < 0 || successes > total) return null;
  const p = successes / total;
  const denominator = 1 + z * z / total;
  const center = (p + z * z / (2 * total)) / denominator;
  const margin = z * Math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator;
  return [(center - margin) * 100, (center + margin) * 100];
}
