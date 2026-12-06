import { describe, expect, it } from 'vitest';
import { buildFilteredCsv } from './api';
import type { Observation } from './types';

const observation: Observation = {
  country_code: 'ARD',
  country_name: 'Ardinia "North"',
  reporting_year: 2024,
  pathogen: 'Escherichia coli (E. coli)',
  antibiotic: 'Ciprofloxacin',
  infection_type: 'Bloodstream infection',
  tested_count: 100,
  resistant_count: 27,
  resistance_percentage: 27,
  observation_type: 'reported',
  source_name: 'Source, release 1',
};

describe('filtered CSV export', () => {
  it('labels the synthetic fixture and escapes row values', () => {
    const csv = buildFilteredCsv([observation], { dataMode: 'synthetic_demo', datasetName: 'Synthetic demo' });
    expect(csv.startsWith('# SYNTHETIC DEMO DATA — NOT OFFICIAL WHO SURVEILLANCE DATA')).toBe(true);
    expect(csv).toContain('"Ardinia ""North"""');
    expect(csv).toContain('"Source, release 1"');
  });

  it('uses imported source metadata without the synthetic label', () => {
    const csv = buildFilteredCsv([observation], { dataMode: 'official', datasetName: 'WHO GLASS\nRelease 2026', sourceUrl: 'https://example.org/glass', licenseAttribution: 'Data source terms' });
    expect(csv.startsWith('# Imported reported source dataset: WHO GLASS Release 2026; source URL: https://example.org/glass; attribution: Data source terms;')).toBe(true);
    expect(csv).not.toContain('SYNTHETIC DEMO DATA');
  });
});
