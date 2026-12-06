export interface Observation {
  id?: number;
  country_code: string;
  country_name: string;
  who_region?: string | null;
  reporting_year: number;
  pathogen: string;
  antibiotic: string;
  infection_type: string;
  tested_count: number | null;
  resistant_count: number | null;
  intermediate_count?: number | null;
  susceptible_count?: number | null;
  denominator?: number | null;
  resistance_percentage: number | null;
  confidence_interval_95?: [number, number] | null;
  confidence_interval_method?: 'source' | 'wilson' | null;
  observation_type: string;
  source_name: string;
  source_url?: string | null;
  source_row_id?: string;
}

export interface DatasetResult {
  items: Observation[];
  total: number;
  dataMode: 'synthetic_demo' | 'official' | 'empty';
  datasetName: string;
  importedAt: string | null;
  datasetVersion: string | null;
  originalFilename: string | null;
  retrievedAt: string | null;
  sourceUrl: string | null;
  licenseAttribution: string | null;
  dataPeriodStart: number | null;
  dataPeriodEnd: number | null;
  source: 'api' | 'bundled';
}

export interface FilterOptions {
  country_code?: string;
  pathogen?: string;
  antibiotic?: string;
  infection_type?: string;
  year_from?: number;
  year_to?: number;
  minimum_sample_size?: number;
}

export interface CountrySummary {
  code: string;
  name: string;
  who_region?: string | null;
  observations: number;
  first_year?: number | null;
  last_year?: number | null;
}
