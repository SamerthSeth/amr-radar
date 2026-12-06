import { describe, expect, it } from 'vitest';
import { averageByYear, meanResistance } from './utils';
import { filterObservations } from './api';
import type { Observation } from './types';

const rows: Observation[] = [
  { country_code: 'ARD', country_name: 'Ardinia', reporting_year: 2020, pathogen: 'E. coli', antibiotic: 'Ciprofloxacin', infection_type: 'Bloodstream', tested_count: 50, resistant_count: 10, resistance_percentage: 20, observation_type: 'synthetic_demo', source_name: 'test' },
  { country_code: 'ARD', country_name: 'Ardinia', reporting_year: 2021, pathogen: 'E. coli', antibiotic: 'Ciprofloxacin', infection_type: 'Bloodstream', tested_count: null, resistant_count: null, resistance_percentage: null, observation_type: 'synthetic_demo', source_name: 'test' },
];

describe('observation summaries', () => {
  it('preserves a missing measurement as a chart gap', () => {
    expect(averageByYear(rows).map((row) => row.resistance)).toEqual([20, null]);
  });
  it('does not include missing values in the descriptive mean', () => {
    expect(meanResistance(rows)).toBe(20);
  });
  it('applies year and country filters together', () => {
    expect(filterObservations(rows, { country_code: 'ARD', year_from: 2021 })).toHaveLength(1);
  });
});
