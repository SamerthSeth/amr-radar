import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { getObservations } from './api';
import type { Observation } from './types';
import { AppShell } from './components';
import { AboutPage, CountriesPage, CountryProfilePage, DashboardPage, ExplorePage, MethodologyPage, PathogensPage, QualityPage, SignalsPage } from './pages';

export interface DatasetContextValue {
  rows: Observation[];
  loading: boolean;
  error: string | null;
  source: 'api' | 'bundled';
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
}

export const DatasetContext = createContext<DatasetContextValue>({ rows: [], loading: true, error: null, source: 'bundled', dataMode: 'synthetic_demo', datasetName: 'Synthetic demonstration fixture', importedAt: null, datasetVersion: 'demo-1.0', originalFilename: 'synthetic_demo.json', retrievedAt: null, sourceUrl: null, licenseAttribution: 'Generated fictional aggregate data; not WHO data.', dataPeriodStart: 2016, dataPeriodEnd: 2024 });
export const useDataset = () => useContext(DatasetContext);

function DatasetProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<DatasetContextValue>({ rows: [], loading: true, error: null, source: 'bundled', dataMode: 'synthetic_demo', datasetName: 'Synthetic demonstration fixture', importedAt: null, datasetVersion: 'demo-1.0', originalFilename: 'synthetic_demo.json', retrievedAt: null, sourceUrl: null, licenseAttribution: 'Generated fictional aggregate data; not WHO data.', dataPeriodStart: 2016, dataPeriodEnd: 2024 });
  useEffect(() => {
    let alive = true;
    getObservations().then((result) => {
      if (alive) setState({ rows: result.items, loading: false, error: null, source: result.source, dataMode: result.dataMode, datasetName: result.datasetName, importedAt: result.importedAt, datasetVersion: result.datasetVersion, originalFilename: result.originalFilename, retrievedAt: result.retrievedAt, sourceUrl: result.sourceUrl, licenseAttribution: result.licenseAttribution, dataPeriodStart: result.dataPeriodStart, dataPeriodEnd: result.dataPeriodEnd });
    }).catch((error: unknown) => {
      if (alive) setState({ rows: [], loading: false, error: error instanceof Error ? error.message : 'Unknown data loading error', source: 'bundled', dataMode: 'empty', datasetName: 'No active dataset', importedAt: null, datasetVersion: null, originalFilename: null, retrievedAt: null, sourceUrl: null, licenseAttribution: null, dataPeriodStart: null, dataPeriodEnd: null });
    });
    return () => { alive = false; };
  }, []);
  const value = useMemo(() => state, [state]);
  return <DatasetContext.Provider value={value}>{children}</DatasetContext.Provider>;
}

function ShellRoute() {
  const { dataMode, datasetName } = useDataset();
  return <AppShell dataMode={dataMode} datasetName={datasetName} />;
}

function NotFoundPage() {
  return <div className="not-found"><span>404</span><h1>Page not found</h1><p>This route is not part of the AMR Radar workspace.</p><a href="/">Return to overview</a></div>;
}

export default function App() {
  return <BrowserRouter><DatasetProvider><Routes><Route element={<ShellRoute />}>
    <Route index element={<DashboardPage />} />
    <Route path="explore" element={<ExplorePage />} />
    <Route path="pathogens" element={<PathogensPage />} />
    <Route path="countries" element={<CountriesPage />} />
    <Route path="countries/:code" element={<CountryProfilePage />} />
    <Route path="signals" element={<SignalsPage />} />
    <Route path="data-quality" element={<QualityPage />} />
    <Route path="methodology" element={<MethodologyPage />} />
    <Route path="about" element={<AboutPage />} />
    <Route path="*" element={<NotFoundPage />} />
  </Route></Routes></DatasetProvider></BrowserRouter>;
}
