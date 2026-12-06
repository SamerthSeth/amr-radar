import type { CountrySummary, DatasetResult, FilterOptions, Observation } from './types';

const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';
let bundledCache: Observation[] | null = null;
const BUNDLED_DATASET_NAME = 'WHO GLASS AMR (2018–2024 observations; 2026 dashboard refresh)';
const BUNDLED_SOURCE_URL = 'https://worldhealthorg.shinyapps.io/glass-dashboard/';
const BUNDLED_ATTRIBUTION = 'World Health Organization (WHO), GLASS, country-reported unadjusted observations for 2018–2024; latest observation year 2024; dashboard refreshed 30 November 2026. Credit WHO and reporting countries; no WHO endorsement is implied. Reuse is subject to WHO data policy and terms.';

async function request<T>(path: string): Promise<T> {
  const response = await fetch(`${API}/api/v1${path}`);
  if (!response.ok) throw new Error(`API request failed (${response.status})`);
  return response.json() as Promise<T>;
}

export async function getBundledData(): Promise<Observation[]> {
  if (bundledCache) return bundledCache;
  const response = await fetch('/glass_amr_2018_2024.json');
  if (!response.ok) throw new Error('The bundled WHO GLASS 2018–2024 data could not be loaded.');
  bundledCache = (await response.json()) as Observation[];
  return bundledCache;
}

export function filterObservations(rows: Observation[], filters: FilterOptions = {}): Observation[] {
  return rows.filter((row) =>
    (!filters.country_code || row.country_code === filters.country_code) &&
    (!filters.pathogen || row.pathogen === filters.pathogen) &&
    (!filters.antibiotic || row.antibiotic === filters.antibiotic) &&
    (!filters.infection_type || row.infection_type === filters.infection_type) &&
    (filters.year_from === undefined || row.reporting_year >= filters.year_from) &&
    (filters.year_to === undefined || row.reporting_year <= filters.year_to) &&
    (filters.minimum_sample_size === undefined || (row.tested_count !== null && row.tested_count >= filters.minimum_sample_size)),
  );
}

export async function getObservations(filters: FilterOptions = {}): Promise<DatasetResult> {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== '') params.set(key, String(value));
  });
  try {
    const first = await request<{ items: Observation[]; total: number; data_mode: 'official' | 'synthetic_demo' | 'empty'; dataset_name: string; imported_at: string | null; dataset_version: string | null; original_filename: string | null; retrieved_at: string | null; source_url: string | null; license_attribution: string | null; data_period_start: number | null; data_period_end: number | null }>(`/observations?${params}&page=1&page_size=500`);
    const items = [...first.items];
    for (let page = 2; items.length < first.total; page += 1) {
      const next = await request<{ items: Observation[] }>(`/observations?${params}&page=${page}&page_size=500`);
      if (!next.items.length) break;
      items.push(...next.items);
    }
    return { items, total: first.total, dataMode: first.data_mode, datasetName: first.dataset_name, importedAt: first.imported_at, datasetVersion: first.dataset_version, originalFilename: first.original_filename, retrievedAt: first.retrieved_at, sourceUrl: first.source_url, licenseAttribution: first.license_attribution, dataPeriodStart: first.data_period_start, dataPeriodEnd: first.data_period_end, source: 'api' };
  } catch {
    const items = filterObservations(await getBundledData(), filters);
    return { items, total: items.length, dataMode: 'official', datasetName: BUNDLED_DATASET_NAME, importedAt: null, datasetVersion: 'Dashboard refresh 2026-11-30; comparable trend exports 2018–2024', originalFilename: 'WHO GLASS dashboard exports (103 files)', retrievedAt: '2026-12-06', sourceUrl: BUNDLED_SOURCE_URL, licenseAttribution: BUNDLED_ATTRIBUTION, dataPeriodStart: 2018, dataPeriodEnd: 2024, source: 'bundled' };
  }
}

export async function getCountries(): Promise<CountrySummary[]> {
  try {
    const result = await request<{ items: CountrySummary[] }>('/countries');
    return result.items;
  } catch {
    const rows = await getBundledData();
    const codes = [...new Set(rows.map((row) => row.country_code))];
    return codes.map((code) => {
      const countryRows = rows.filter((row) => row.country_code === code);
      const years = countryRows.map((row) => row.reporting_year);
      return { code, name: countryRows[0].country_name, who_region: countryRows[0].who_region ?? null, observations: countryRows.length, first_year: Math.min(...years), last_year: Math.max(...years) };
    });
  }
}

export interface Signal {
  country_code: string;
  country_name: string;
  pathogen: string;
  antibiotic: string;
  infection_type: string;
  latest_year: number;
  latest_value: number;
  baseline_median: number;
  change_pp: number;
  tested_count: number | null;
  reason: string;
  follow_up: string;
  series?: { year: number; resistance?: number | null; resistance_percentage?: number | null; tested_count?: number | null }[];
  config: { minimum_sample_size: number; minimum_years: number; minimum_absolute_change: number; algorithm_version: string };
}

export async function getSignals(fallbackRows?: Observation[]): Promise<Signal[]> {
  try {
    const result = await request<{ items: Signal[] }>('/signals');
    return result.items;
  } catch {
    const rows = fallbackRows ?? await getBundledData();
    const groups = new Map<string, Observation[]>();
    rows.forEach((row) => {
      const key = [row.country_code, row.pathogen, row.antibiotic, row.infection_type].join('|');
      groups.set(key, [...(groups.get(key) ?? []), row]);
    });
    const signals: Signal[] = [];
    groups.forEach((series) => {
      const valid = series.filter((row) => row.resistance_percentage !== null).sort((a, b) => a.reporting_year - b.reporting_year);
      if (valid.length < 4) return;
      const recent = valid.at(-1)!;
      const previous = valid.slice(0, -1);
      if (recent.tested_count === null || recent.tested_count < 30) return;
      const baseline = previous.map((row) => row.resistance_percentage!).sort((a, b) => a - b);
      const middle = Math.floor(baseline.length / 2);
      const med = baseline.length % 2 ? baseline[middle] : (baseline[middle - 1] + baseline[middle]) / 2;
      const deviations = baseline.map((value) => Math.abs(value - med)).sort((a, b) => a - b);
      const mad = deviations.length % 2 ? deviations[middle] : (deviations[middle - 1] + deviations[middle]) / 2;
      const step = recent.resistance_percentage! - previous.at(-1)!.resistance_percentage!;
      const robust = mad === 0 ? (recent.resistance_percentage === med ? 0 : Number.POSITIVE_INFINITY) : Math.abs(recent.resistance_percentage! - med) / (1.4826 * mad);
      if (Math.abs(step) < 15 || robust < 2) return;
      signals.push({
        country_code: recent.country_code, country_name: recent.country_name, pathogen: recent.pathogen, antibiotic: recent.antibiotic,
        infection_type: recent.infection_type, latest_year: recent.reporting_year, latest_value: recent.resistance_percentage!,
        baseline_median: Math.round(med * 10) / 10, change_pp: Math.round(step * 10) / 10, tested_count: recent.tested_count,
        reason: 'Candidate signal for research review.',
        follow_up: 'Review source continuity, susceptibility testing methods, case mix, and sample counts with domain experts.',
        series: series.sort((a, b) => a.reporting_year - b.reporting_year).map((row) => ({ year: row.reporting_year, resistance: row.resistance_percentage, tested_count: row.tested_count })),
        config: { minimum_sample_size: 30, minimum_years: 4, minimum_absolute_change: 15, algorithm_version: 'robust-change-v1' },
      });
    });
    return signals;
  }
}

type ExportMetadata = { dataMode: 'synthetic_demo' | 'official' | 'empty'; datasetName: string; sourceUrl?: string | null; licenseAttribution?: string | null };

export function buildFilteredCsv(rows: Observation[], metadata: ExportMetadata): string {
  const columns: (keyof Observation)[] = ['country_code', 'country_name', 'reporting_year', 'pathogen', 'antibiotic', 'infection_type', 'tested_count', 'resistant_count', 'resistance_percentage', 'observation_type', 'source_name'];
  const escape = (value: unknown) => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const safeDatasetName = metadata.datasetName.replace(/[\r\n]+/g, ' ').trim();
  const safeSourceUrl = (metadata.sourceUrl ?? '').replace(/[\r\n]+/g, ' ').trim();
  const safeAttribution = (metadata.licenseAttribution ?? '').replace(/[\r\n]+/g, ' ').trim();
  const sourceHeader = metadata.dataMode === 'synthetic_demo'
    ? '# SYNTHETIC DEMO DATA — NOT OFFICIAL WHO SURVEILLANCE DATA'
    : metadata.dataMode === 'empty'
      ? '# NO ACTIVE DATASET — no surveillance observations are available'
      : `# Imported reported source dataset: ${safeDatasetName}; source URL: ${safeSourceUrl || 'not recorded'}; attribution: ${safeAttribution || 'not recorded'}; not modelled estimates; review source license before reuse`;
  return [
    sourceHeader,
    columns.join(','),
    ...rows.map((row) => columns.map((column) => escape(row[column])).join(',')),
  ].join('\r\n');
}

export function exportFiltered(rows: Observation[], metadata: ExportMetadata): void {
  const csv = buildFilteredCsv(rows, metadata);
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = metadata.dataMode === 'synthetic_demo' ? 'amr-radar-demo-observations.csv' : 'amr-radar-reported-observations.csv';
  anchor.click();
  URL.revokeObjectURL(url);
}
