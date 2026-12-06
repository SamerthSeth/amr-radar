// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DatasetContext, type DatasetContextValue } from './app';
import { ExplorePage } from './pages';
import { TrendChart } from './components';
import type { Observation } from './types';

class ResizeObserverStub {
  constructor(private callback: ResizeObserverCallback) {}
  observe(target: Element) {
    this.callback([{ target, contentRect: { width: 800, height: 320 } } as ResizeObserverEntry], this as unknown as ResizeObserver);
  }
  unobserve() {}
  disconnect() {}
}
globalThis.ResizeObserver = ResizeObserverStub;
afterEach(cleanup);

const fixture: Observation[] = [
  { country_code: 'ARD', country_name: 'Ardinia', reporting_year: 2022, pathogen: 'E. coli', antibiotic: 'Ciprofloxacin', infection_type: 'Bloodstream infection', tested_count: 80, resistant_count: 24, resistance_percentage: 30, observation_type: 'synthetic_demo', source_name: 'Fixture' },
  { country_code: 'BEL', country_name: 'Belvar', reporting_year: 2022, pathogen: 'E. coli', antibiotic: 'Ciprofloxacin', infection_type: 'Bloodstream infection', tested_count: 60, resistant_count: 12, resistance_percentage: 20, observation_type: 'synthetic_demo', source_name: 'Fixture' },
];

function renderExplorer(rows = fixture) {
  const value: DatasetContextValue = { rows, loading: false, error: null, source: 'bundled', dataMode: 'synthetic_demo', datasetName: 'Synthetic demonstration fixture', importedAt: null, datasetVersion: 'demo-1.0', originalFilename: 'synthetic_demo.json', retrievedAt: null, sourceUrl: null, licenseAttribution: 'Generated fictional aggregate data; not WHO data.', dataPeriodStart: 2016, dataPeriodEnd: 2024 };
  return render(<MemoryRouter><DatasetContext.Provider value={value}><ExplorePage /></DatasetContext.Provider></MemoryRouter>);
}

describe('Global explorer', () => {
  it('filters the displayed record count by country selection', () => {
    renderExplorer();
    expect(document.querySelector('.explorer-summary')?.textContent).toContain('2 reports across 2 countries');
    fireEvent.change(screen.getByLabelText('Country'), { target: { value: 'ARD' } });
    expect(document.querySelector('.explorer-summary')?.textContent).toContain('1 report across 1 country');
    expect(screen.getAllByText('Ardinia')).toHaveLength(2);
  });

  it('shows a helpful empty state when filters remove all records', () => {
    renderExplorer();
    fireEvent.click(screen.getByText('More filters'));
    fireEvent.change(screen.getByLabelText('At least this many samples'), { target: { value: '500' } });
    expect(screen.getByText('No results found')).toBeInTheDocument();
    expect(screen.getByText('Try removing a filter or choosing another option.')).toBeInTheDocument();
  });

  it('renders the responsive trend chart container', () => {
    render(<TrendChart rows={[{ year: 2022, resistance: 30, measurements: 1 }, { year: 2023, resistance: null, measurements: 0 }]} />);
    expect(document.querySelector('.recharts-responsive-container')).toBeInTheDocument();
  });
});
