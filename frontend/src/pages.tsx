import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight, BarChart3, CircleAlert, Database, Download, FileQuestion, Filter, Globe2, Info, MapPin, Search, ShieldCheck, Signal, SlidersHorizontal, TrendingUp } from 'lucide-react';
import { exportFiltered, filterObservations, getSignals, type Signal as CandidateSignal } from './api';
import type { CountrySummary, Observation } from './types';
import { averageByYear, distinctValues, meanResistance, wilsonInterval } from './utils';
import { ChartCaption, CountryMap, DataBadge, DownloadAction, EmptyState, PageHeading, Panel, SelectField, StatCard, TrendChart } from './components';
import { useDataset } from './app';

function useRows() {
  const { rows, loading, error, source, dataMode, datasetName, importedAt, datasetVersion, originalFilename, retrievedAt, sourceUrl, licenseAttribution, dataPeriodStart, dataPeriodEnd } = useDataset();
  return { rows, loading, error, source, dataMode, datasetName, importedAt, datasetVersion, originalFilename, retrievedAt, sourceUrl, licenseAttribution, dataPeriodStart, dataPeriodEnd };
}

function LoadingBlock() { return <div className="loading-block"><span className="spinner" />Loading surveillance records…</div>; }
function ErrorBlock({ message }: { message: string }) { return <div className="error-block"><CircleAlert size={18} /><div><strong>Data could not be loaded</strong><p>{message}</p><span>Check the data bundle or API connection, then refresh.</span></div></div>; }
function useCountrySummaries(rows: Observation[]): CountrySummary[] {
  return useMemo(() => [...new Set(rows.map((row) => row.country_code))].map((code) => {
    const matched = rows.filter((row) => row.country_code === code);
    return { code, name: matched[0]?.country_name ?? code, observations: matched.length, first_year: Math.min(...matched.map((row) => row.reporting_year)), last_year: Math.max(...matched.map((row) => row.reporting_year)) };
  }), [rows]);
}

export function DashboardPage() {
  const { rows, loading, error, dataMode } = useRows();
  const navigate = useNavigate();
  const countries = useCountrySummaries(rows);
  const series = useMemo(() => averageByYear(rows), [rows]);
  const [signals, setSignals] = useState<CandidateSignal[]>([]);
  useEffect(() => { getSignals(rows).then(setSignals).catch(() => setSignals([])); }, [rows]);
  if (loading) return <LoadingBlock />;
  if (error) return <ErrorBlock message={error} />;
  const years = [...new Set(rows.map((row) => row.reporting_year))].sort();
  const singleYear = years.length === 1;
  const measured = rows.filter((row) => row.resistance_percentage !== null).length;
  return <>
    <PageHeading title="Antibiotic resistance at a glance" subtitle={singleYear ? `Explore country reports from ${years[0]} and see where data are available.` : 'See where reports are available and how resistance changes over time.'} action={<Link className="secondary-button" to="/explore">Explore the data <ArrowRight size={14} /></Link>} />
    <div className="stat-grid">
      <StatCard label="Countries with reports" value={countries.length} note="Countries in this dataset" icon={Globe2} />
      <StatCard label="Years covered" value={years.length ? `${years[0]}–${years.at(-1)}` : '—'} note={`${years.length} years with reports`} icon={Activity} accent="blue" />
      <StatCard label="Reports with a result" value={rows.length ? `${Math.round(measured / rows.length * 100)}%` : '0%'} note={`${measured.toLocaleString()} of ${rows.length.toLocaleString()} reports`} icon={Database} accent="violet" />
    </div>
    <div className="dashboard-grid dashboard-top-grid">
      <Panel title="Where reports are available" subtitle="Choose a marked country to see its reports" action={<Link className="text-action" to="/countries">Browse countries <ArrowRight size={14} /></Link>} className="map-panel">
        <CountryMap rows={rows} dataMode={dataMode} onCountry={(code) => navigate(`/countries/${code}`)} />
      </Panel>
      <Panel title="Are results included?" subtitle="Some reports may not include a resistance result">
        <div className="quality-score"><div className="score-ring"><strong>{rows.length ? Math.round((measured / rows.length) * 100) : 0}<small>%</small></strong></div><div><strong>Reports with a result</strong><span>{measured.toLocaleString()} out of {rows.length.toLocaleString()} reports include a percentage.</span></div></div>
        <details className="inline-details"><summary>What does this mean?</summary><p>A missing result is not the same as zero resistance. This check only shows whether a percentage was reported.</p></details>
        <Link to="/data-quality" className="panel-bottom-link">See more about the data <ArrowRight size={14} /></Link>
      </Panel>
    </div>
    <div className="dashboard-grid dashboard-bottom-grid">
      <Panel title="Resistance over time" subtitle="Average result for each year" action={<Link className="text-action" to="/explore">Explore the data <ArrowRight size={14} /></Link>}>
        <TrendChart rows={series} height={250} color="var(--chart-blue)" /><ChartCaption>{singleYear ? `Only ${years[0]} data are available; this is not a trend.` : 'Some years have no reports, so the line has gaps.'}</ChartCaption>
      </Panel>
      <Panel title="Changes to review" subtitle="Unusual changes can be worth checking" action={<Link className="text-action" to="/signals">See changes <ArrowRight size={14} /></Link>}>
        {signals.length === 0 ? <div className="signal-empty"><span><ShieldCheck size={19} /></span><strong>No changes to review</strong><p>{singleYear ? `Only ${years[0]} reports are available, so changes between years cannot be checked yet.` : 'There may not be enough reports, or the data may not show a large change.'}</p></div> : signals.slice(0, 3).map((signal) => <SignalRow key={`${signal.country_code}-${signal.pathogen}-${signal.antibiotic}-${signal.infection_type}`} signal={signal} />)}
      </Panel>
    </div>
    <div className="dashboard-bottomline"><Info size={14} /><span>No reports does not mean low resistance. It means no data are available here.</span></div>
  </>;
}

function SignalRow({ signal }: { signal: CandidateSignal }) {
  return <Link to="/signals" className="signal-row"><span className={signal.change_pp > 0 ? 'signal-arrow up' : 'signal-arrow down'}>{signal.change_pp > 0 ? <TrendingUp size={15} /> : <ArrowDownRight size={15} />}</span><span className="signal-info"><strong>{signal.country_name} · {signal.pathogen}</strong><small>{signal.antibiotic} <i>·</i> {signal.latest_year}</small></span><span className={signal.change_pp > 0 ? 'signal-change up-text' : 'signal-change down-text'}>{signal.change_pp > 0 ? '+' : ''}{signal.change_pp} points</span></Link>;
}

export function ExplorePage() {
  const { rows, loading, error, dataMode, datasetName, sourceUrl, licenseAttribution } = useRows();
  const [searchParams] = useSearchParams();
  const [country, setCountry] = useState(searchParams.get('country') ?? ''); const [pathogen, setPathogen] = useState(''); const [antibiotic, setAntibiotic] = useState(''); const [infection, setInfection] = useState(''); const [availability, setAvailability] = useState(''); const [yearFrom, setYearFrom] = useState(''); const [yearTo, setYearTo] = useState(''); const [minimum, setMinimum] = useState('');
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const filters = { country_code: country, pathogen, antibiotic, infection_type: infection, year_from: yearFrom ? Number(yearFrom) : undefined, year_to: yearTo ? Number(yearTo) : undefined, minimum_sample_size: minimum ? Number(minimum) : undefined };
  const filtered = filterObservations(rows, filters).filter((row) => !availability || (availability === 'measured' ? row.resistance_percentage !== null : row.resistance_percentage === null));
  const series = averageByYear(filtered);
  const countryMeans = [...new Set(filtered.map((row) => row.country_code))].map((code) => { const group = filtered.filter((row) => row.country_code === code); return { code, name: group[0].country_name, mean: meanResistance(group), n: group.filter((row) => row.resistance_percentage !== null).length }; }).filter((item) => item.mean !== null).sort((a, b) => b.mean! - a.mean!);
  const pathogens = distinctValues(rows, 'pathogen');
  const antibiotics = distinctValues(filtered.filter((row) => !pathogen || row.pathogen === pathogen), 'antibiotic');
  const years = [...new Set(rows.map((row) => row.reporting_year))].sort();
  const reset = () => { setCountry(''); setPathogen(''); setAntibiotic(''); setInfection(''); setAvailability(''); setYearFrom(''); setYearTo(''); setMinimum(''); };
  const countryLabels = Object.fromEntries([...new Set(rows.map((row) => row.country_code))].map((code) => [code, `${code} · ${rows.find((row) => row.country_code === code)?.country_name ?? code}`]));
  return <>
    <PageHeading title="Explore data" subtitle="Choose a country, bacteria, or antibiotic to see the available results." action={<DownloadAction onClick={() => exportFiltered(filtered, { dataMode, datasetName, sourceUrl, licenseAttribution })} />} />
    <Panel className="filter-panel">
      <div className="filter-panel-heading"><span className="filter-icon"><SlidersHorizontal size={16} /></span><div><strong>Choose what to see</strong><small>Your results update as you choose.</small></div><button className="clear-filters" onClick={reset}><Filter size={13} />Reset</button></div>
      <div className="filter-grid">
        <SelectField label="Country" value={country} values={distinctValues(rows, 'country_code')} labels={countryLabels} onChange={setCountry} />
        <SelectField label="Bacteria" value={pathogen} values={pathogens} onChange={(value) => { setPathogen(value); setAntibiotic(''); }} />
        <SelectField label="Antibiotic" value={antibiotic} values={antibiotics} onChange={setAntibiotic} />
      </div>
      <details className="inline-details advanced-filter-details"><summary>More filters</summary>
        <div className="filter-grid">
          <SelectField label="Infection type" value={infection} values={distinctValues(rows, 'infection_type')} onChange={setInfection} />
          <SelectField label="Result" value={availability} values={['measured', 'missing']} labels={{ measured: 'Available', missing: 'Missing' }} allLabel="Any" onChange={setAvailability} />
          <label className="filter-field"><span>Year from</span><span className="select-wrap"><select value={yearFrom} aria-label="Year from" onChange={(e) => setYearFrom(e.target.value)}><option value="">Any</option>{years.map((year) => <option key={year} value={year}>{year}</option>)}</select></span></label>
          <label className="filter-field"><span>Year to</span><span className="select-wrap"><select value={yearTo} aria-label="Year to" onChange={(e) => setYearTo(e.target.value)}><option value="">Any</option>{years.map((year) => <option key={year} value={year}>{year}</option>)}</select></span></label>
          <label className="filter-field"><span>At least this many samples</span><input aria-label="At least this many samples" type="number" min="0" placeholder="Any" value={minimum} onChange={(e) => setMinimum(e.target.value)} /></label>
        </div>
      </details>
    </Panel>
    <div className="explorer-summary"><span><strong>{filtered.length.toLocaleString()}</strong> {filtered.length === 1 ? 'report' : 'reports'} across <strong>{new Set(filtered.map((row) => row.country_code)).size}</strong> {new Set(filtered.map((row) => row.country_code)).size === 1 ? 'country' : 'countries'}</span></div>
    {filtered.length === 0 ? <EmptyState title="No results found" message="Try removing a filter or choosing another option." /> : <>
      <div className="dashboard-grid explorer-chart-grid">
        <Panel title="Resistance over time" subtitle="Average result for each year" action={<span className="chart-unit">Percent</span>}><TrendChart rows={series} height={300} /><ChartCaption>Gaps mean there were no reports for those years.</ChartCaption></Panel>
        <Panel title="Compare countries" subtitle="Average resistance in the selected data"><div className="comparison-list">{countryMeans.map((item) => <div className="comparison-row" key={item.code}><span className="comparison-name">{item.name}</span><span className="comparison-track"><i style={{ width: `${item.mean}%` }} /></span><strong>{item.mean?.toFixed(1)}%</strong><small>{item.n} reports</small></div>)}</div><ChartCaption>Countries may have different reports, so this is only a rough comparison.</ChartCaption></Panel>
      </div>
      <details className="inline-details detail-disclosure"><summary>See more details</summary><div className="detail-disclosure-content">
        <Panel title="Sample counts by year" subtitle="Number of samples tested in each report"><SampleCountChart rows={filtered} /></Panel>
        <Panel title="Results by bacteria and antibiotic"><Matrix rows={filtered} /></Panel>
        <Panel title="All reports" subtitle="The table includes the original reported values" action={<button className="table-export" onClick={() => exportFiltered(filtered, { dataMode, datasetName, sourceUrl, licenseAttribution })}><Download size={14} />Download table</button>}><ObservationTable rows={filtered.slice(0, 100)} total={filtered.length} /></Panel>
      </div></details>
    </>}
    <div className="method-note"><Info size={15} /><span>Missing data does not mean zero resistance.</span></div>
  </>;
}

function Matrix({ rows }: { rows: Observation[] }) {
  const pathogens = distinctValues(rows, 'pathogen'); const antibiotics = distinctValues(rows, 'antibiotic');
  if (!pathogens.length) return <EmptyState title="No matrix values" message="Choose dimensions with available observations." />;
  return <div className="matrix-scroll"><table className="matrix-table"><thead><tr><th>Pathogen</th>{antibiotics.map((antibiotic) => <th key={antibiotic}>{antibiotic}</th>)}</tr></thead><tbody>{pathogens.map((pathogen) => <tr key={pathogen}><th>{pathogen}</th>{antibiotics.map((antibiotic) => { const group = rows.filter((row) => row.pathogen === pathogen && row.antibiotic === antibiotic); const value = meanResistance(group); return <td key={antibiotic}>{value === null ? <span className="matrix-missing">—</span> : <span className="matrix-value" style={{ background: `rgba(55, 214, 187, ${0.08 + value / 210})` }}>{value.toFixed(0)}%</span>}</td>; })}</tr>)}</tbody></table></div>;
}

function SampleCountChart({ rows }: { rows: Observation[] }) {
  const years = [...new Set(rows.map((row) => row.reporting_year))].sort();
  const summary = years.map((year) => {
    const counts = rows.filter((row) => row.reporting_year === year && row.tested_count !== null).map((row) => row.tested_count!).sort((a, b) => a - b);
    const mid = Math.floor(counts.length / 2);
    return { year, count: counts.length, min: counts[0] ?? null, median: counts.length ? counts.length % 2 ? counts[mid] : (counts[mid - 1] + counts[mid]) / 2 : null, max: counts.at(-1) ?? null };
  });
  const maximum = Math.max(1, ...summary.map((item) => item.max ?? 0));
  if (!rows.length) return <EmptyState title="No sample counts in this selection" message="Sample sizes are not available for the filtered observations." />;
  return <div className="sample-range-chart">{summary.map((item) => <div className="sample-range-row" key={item.year}><span>{item.year}</span>{item.count === 0 ? <div className="sample-range-missing">No tested count reported</div> : <><div className="sample-range-track"><i style={{ left: `${(item.min! / maximum) * 100}%`, width: `${Math.max(1, ((item.max! - item.min!) / maximum) * 100)}%` }} /><b style={{ left: `${(item.median! / maximum) * 100}%` }} /></div><strong>{Math.round(item.median!)} median</strong><small>{item.count} records</small></>}</div>)}</div>;
}

function ObservationTable({ rows, total }: { rows: Observation[]; total: number }) {
  return <div className="table-scroll"><table className="data-table"><thead><tr><th>Country</th><th>Year</th><th>Pathogen</th><th>Antibiotic</th><th>Infection type</th><th>Resistant</th><th>Tested</th><th>Reported %</th><th>95% interval</th></tr></thead><tbody>{rows.map((row, index) => { const interval = row.confidence_interval_95 ?? wilsonInterval(row.resistant_count ?? null, row.denominator ?? row.tested_count); return <tr key={`${row.source_row_id}-${index}`}><td><span className="country-cell"><i />{row.country_name}</span></td><td>{row.reporting_year}</td><td>{row.pathogen}</td><td>{row.antibiotic}</td><td>{row.infection_type}</td><td>{row.resistant_count ?? '—'}</td><td>{row.tested_count ?? '—'}</td><td>{row.resistance_percentage === null ? <span className="missing-pill">Missing</span> : <strong>{row.resistance_percentage.toFixed(1)}%</strong>}</td><td>{interval ? <span title={row.confidence_interval_method === 'source' ? 'Interval supplied by source' : 'Wilson score interval calculated from resistant and tested counts'}>{interval[0].toFixed(1)}–{interval[1].toFixed(1)}%</span> : '—'}</td></tr>; })}</tbody></table>{total > rows.length && <div className="table-foot">Showing first {rows.length} of {total.toLocaleString()} filtered observations. Use CSV export to retrieve the complete filtered set. Intervals appear only when source bounds or valid counts are available.</div>}</div>;
}

export function PathogensPage() {
  const { rows, loading, error } = useRows(); const [selected, setSelected] = useState(''); const [antibiotic, setAntibiotic] = useState(''); const [signals, setSignals] = useState<CandidateSignal[]>([]);
  useEffect(() => { getSignals(rows).then(setSignals).catch(() => setSignals([])); }, [rows]);
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const pathogens = distinctValues(rows, 'pathogen'); const pathogen = selected || pathogens[0] || ''; const subset = rows.filter((row) => row.pathogen === pathogen && (!antibiotic || row.antibiotic === antibiotic));
  const options = distinctValues(rows.filter((row) => row.pathogen === pathogen), 'antibiotic'); const countries = new Set(subset.map((row) => row.country_code)); const years = [...new Set(subset.map((row) => row.reporting_year))].sort();
  return <><PageHeading title="Explore bacteria" subtitle="See which antibiotics have data and how results change over time." />
    <Panel className="pathogen-select-panel"><SelectField label="Bacteria" value={pathogen} values={pathogens} onChange={(value) => { setSelected(value); setAntibiotic(''); }} /><SelectField label="Antibiotic" value={antibiotic} values={options} onChange={setAntibiotic} /><span className="pathogen-note"><Info size={14} />This information does not tell you which medicine to use.</span></Panel>
    <div className="stat-grid three-stat-grid"><StatCard label="Countries with data" value={countries.size} note="Countries" icon={Globe2} /><StatCard label="Antibiotics" value={options.length} note="Medicines in these reports" icon={Activity} accent="blue" /><StatCard label="Years covered" value={years.length ? `${years[0]}–${years.at(-1)}` : '—'} note={`${years.length} years`} icon={Database} accent="violet" /></div>
    <div className="dashboard-grid"><Panel title="Resistance over time" subtitle="Average result for each year"><TrendChart rows={averageByYear(subset)} height={310} /><ChartCaption>Gaps mean there were no reports for those years.</ChartCaption></Panel><Panel title="Choose an antibiotic" subtitle="Select one to focus the results"><div className="pathogen-antibiotics">{options.map((name) => { const group = rows.filter((row) => row.pathogen === pathogen && row.antibiotic === name); return <button className={`antibiotic-item ${antibiotic === name ? 'selected' : ''}`} key={name} onClick={() => setAntibiotic(antibiotic === name ? '' : name)}><span className="antibiotic-icon"><Activity size={15} /></span><span><strong>{name}</strong><small>Data from {new Set(group.map((row) => row.country_code)).size} countries</small></span><ArrowRight size={14} /></button>; })}</div></Panel></div>
    <details className="inline-details detail-disclosure"><summary>See more details</summary><div className="detail-disclosure-content">
      <Panel title="Changes to review" action={<Link className="text-action" to={`/signals?pathogen=${encodeURIComponent(pathogen)}`}>See all <ArrowRight size={14} /></Link>}><div className="pathogen-signal-summary">{signals.filter((signal) => signal.pathogen === pathogen).length ? signals.filter((signal) => signal.pathogen === pathogen).map((signal) => <SignalRow key={`${signal.country_code}-${signal.antibiotic}-${signal.infection_type}`} signal={signal} />) : <span>No unusual changes were found in these reports.</span>}</div></Panel>
      <Panel title="All reports"><ObservationTable rows={subset.slice(0, 60)} total={subset.length} /></Panel>
    </div></details>
  </>;
}

export function CountriesPage() {
  const { rows, loading, error } = useRows(); const countries = useCountrySummaries(rows); const [search, setSearch] = useState(''); const [compare, setCompare] = useState<string[]>([]);
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const visible = countries.filter((country) => `${country.name} ${country.code}`.toLowerCase().includes(search.toLowerCase()));
  function toggleCompare(code: string) { setCompare((current) => current.includes(code) ? current.filter((item) => item !== code) : current.length >= 5 ? current : [...current, code]); }
  return <><PageHeading title="Countries" subtitle="Choose a country to see what data is available. More reports do not mean more resistance." />
    <div className="country-toolbar"><label className="search-field"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search countries" aria-label="Search countries" /></label><span className="compare-counter">{compare.length ? `${compare.length} selected` : 'Optional: compare countries'}</span></div>
    <div className="country-grid">{visible.map((country) => { const selected = compare.includes(country.code); return <div className={`country-card ${selected ? 'country-selected' : ''}`} key={country.code}><div className="country-card-top"><span className="country-pin"><MapPin size={16} /></span><label className="compare-check"><input type="checkbox" checked={selected} onChange={() => toggleCompare(country.code)} aria-label={`Compare ${country.name}`} disabled={!selected && compare.length >= 5} />Compare</label></div><div className="country-title"><h2>{country.name}</h2></div><div className="country-period"><span>Data available</span><strong>{country.first_year}–{country.last_year}</strong></div><Link to={`/countries/${country.code}`} className="country-open">View country data <ArrowRight size={15} /></Link></div>; })}</div>
    {visible.length === 0 && <EmptyState title="No matching country" message="Try another country name or fictional demo code." />}
    {compare.length > 0 && <Panel className="compare-panel" title="Reports by country" subtitle="More reports do not mean more resistance" action={<button className="clear-filters" onClick={() => setCompare([])}>Clear</button>}><div className="comparison-list">{compare.map((code) => { const item = countries.find((country) => country.code === code)!; const max = Math.max(...compare.map((id) => countries.find((country) => country.code === id)?.observations ?? 0)); return <div className="comparison-row" key={code}><span className="comparison-name">{item.name}</span><span className="comparison-track"><i style={{ width: `${max ? item.observations / max * 100 : 0}%` }} /></span><strong>{item.observations.toLocaleString()}</strong><small>reports</small></div>; })}</div></Panel>}
  </>;
}

export function CountryProfilePage() {
  const { code = '' } = useParams(); const { rows, loading, error, dataMode, datasetName } = useRows();
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const subset = rows.filter((row) => row.country_code.toLowerCase() === code.toLowerCase());
  if (!subset.length) return <><PageHeading title="Country not found" subtitle="There are no reports for this country in the current data." /><EmptyState title="No reports available" message="This does not mean resistance is low. The data may simply be missing." /><Link className="secondary-button" to="/countries">Back to countries</Link></>;
  const country = subset[0]; const years = [...new Set(subset.map((row) => row.reporting_year))].sort(); const allYears = [...new Set(rows.map((row) => row.reporting_year))].sort(); const missingYears = allYears.filter((year) => !years.includes(year)); const pathogens = distinctValues(subset, 'pathogen');
  return <><PageHeading title={country.country_name} subtitle={dataMode === 'synthetic_demo' ? 'Sample data shown. It does not describe a real country.' : `Reports from ${datasetName}.`} action={<Link className="secondary-button" to="/countries"><ArrowRight size={15} />All countries</Link>} />
    <div className="stat-grid three-stat-grid"><StatCard label="Reports" value={subset.length.toLocaleString()} note="Reports in this dataset" icon={Database} /><StatCard label="Years with data" value={`${years[0]}–${years.at(-1)}`} note={`${years.length} years`} icon={Activity} accent="blue" /><StatCard label="Bacteria" value={pathogens.length} note="In these reports" icon={BarChart3} accent="violet" /></div>
    <Panel title="Resistance over time" subtitle="Average result for each year"><TrendChart rows={averageByYear(subset)} height={300} /><ChartCaption>Gaps mean there were no reports for those years.</ChartCaption></Panel>
    <details className="inline-details detail-disclosure"><summary>See more details</summary><div className="detail-disclosure-content">
      <Panel title="What is included?"><div className="profile-list"><CoverageItem label="Bacteria" items={pathogens} /><CoverageItem label="Antibiotics" items={distinctValues(subset, 'antibiotic')} /><CoverageItem label="Infection types" items={distinctValues(subset, 'infection_type')} /><CoverageItem label="Years with no reports" items={missingYears.length ? missingYears.map(String) : ['None']} /><CoverageItem label="Missing information" items={[`${subset.filter((row) => row.resistance_percentage === null).length} missing results`, `${subset.filter((row) => row.tested_count === null).length} missing sample counts`]} /><CoverageItem label="Data source" items={[dataMode === 'synthetic_demo' ? 'Made-up sample data' : datasetName]} /></div><Link to={`/explore?country=${country.country_code}`} className="panel-bottom-link">Explore these reports <ArrowRight size={14} /></Link></Panel>
      <Panel title="All reports"><ObservationTable rows={subset.slice(0, 80)} total={subset.length} /></Panel>
    </div></details>
  </>;
}

function CoverageItem({ label, items }: { label: string; items: string[] }) { return <div className="coverage-item"><span>{label}</span><div>{items.map((item) => <span className="coverage-pill" key={item}>{item}</span>)}</div></div>; }

export function SignalsPage() {
  const { rows, loading, error } = useRows(); const [signals, setSignals] = useState<CandidateSignal[]>([]); const [selected, setSelected] = useState(0); const [searchParams] = useSearchParams(); const [pathogen, setPathogen] = useState(searchParams.get('pathogen') ?? '');
  useEffect(() => { getSignals(rows).then(setSignals).catch(() => setSignals([])); }, [rows]);
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const visible = signals.filter((signal) => !pathogen || signal.pathogen === pathogen);
  const insufficient = rows.length > 0 && signals.length === 0;
  const availableYears = [...new Set(rows.map((row) => row.reporting_year))].length;
  const current = visible[selected];
  return <><PageHeading title="Changes to review" subtitle="These are unusual changes in the reports. They are clues to check, not proof of a health problem." />
    <div className="signals-explainer"><span><Signal size={18} /></span><div><strong>Ask an expert to review changes</strong><p>Changes can happen when testing or reporting changes, too.</p></div><Link to="/methodology">How this works <ArrowUpRight size={14} /></Link></div>
    <div className="signal-filters"><SelectField label="Bacteria" value={pathogen} values={distinctValues(rows, 'pathogen')} onChange={(value) => { setPathogen(value); setSelected(0); }} /><span>{visible.length} change{visible.length === 1 ? '' : 's'}</span></div>
    {visible.length === 0 ? <EmptyState title="No changes to review" message={insufficient ? availableYears < 4 ? `Only ${availableYears} year${availableYears === 1 ? '' : 's'} of reports are available. More years are needed to compare changes.` : 'There may not be enough reports, or the data may not show a large change.' : 'Try another type of bacteria.'} /> : <div className="signal-detail-layout"><div className="signal-list">{visible.map((signal, index) => <button className={`signal-card ${selected === index ? 'selected' : ''}`} key={`${signal.country_code}-${signal.pathogen}-${signal.antibiotic}-${signal.infection_type}`} onClick={() => setSelected(index)}><div className="signal-card-meta"><span className={signal.change_pp > 0 ? 'signal-direction increase' : 'signal-direction decrease'}>{signal.change_pp > 0 ? <TrendingUp size={13} /> : <ArrowDownRight size={13} />}{signal.change_pp > 0 ? 'Went up' : 'Went down'}</span><span>{signal.latest_year}</span></div><strong>{signal.pathogen}</strong><span className="signal-card-country">{signal.country_name}</span><span className="signal-card-bottom"><span>{signal.antibiotic}</span><b className={signal.change_pp > 0 ? 'up-text' : 'down-text'}>{signal.change_pp > 0 ? '+' : ''}{signal.change_pp} points</b></span></button>)}</div>
      {current && <Panel className="evidence-panel" title="What changed?" subtitle={`${current.country_name} · ${current.pathogen} · ${current.antibiotic}`}><div className="evidence-stats"><div><span>Latest result</span><strong>{current.latest_value.toFixed(1)}%</strong><small>In {current.latest_year}</small></div><div><span>Change since last year</span><strong className={current.change_pp > 0 ? 'up-text' : 'down-text'}>{current.change_pp > 0 ? '+' : ''}{current.change_pp} points</strong><small>Compared with the previous report</small></div></div><TrendChart rows={(current.series ?? []).map((point) => ({ year: point.year, resistance: point.resistance_percentage ?? point.resistance ?? null, tested: point.tested_count ?? null }))} height={190} compact /><ChartCaption>Gaps mean no report was available. A change can have several explanations.</ChartCaption><details className="inline-details"><summary>Why is this shown?</summary><div className="evidence-block"><p>{current.reason}</p><p>{current.follow_up}</p><div className="config-chips"><i>At least {current.config.minimum_years} years of reports</i><i>At least {current.config.minimum_sample_size} samples</i></div></div></details><div className="evidence-disclaimer"><Info size={14} />This change alone does not confirm an outbreak or risk.</div></Panel>}</div>}
  </>;
}

export function QualityPage() {
  const { rows, loading, error, dataMode, datasetName, importedAt, datasetVersion, originalFilename, sourceUrl, licenseAttribution, dataPeriodStart, dataPeriodEnd } = useRows(); const countries = useCountrySummaries(rows); const years = [...new Set(rows.map((row) => row.reporting_year))].sort();
  if (loading) return <LoadingBlock />; if (error) return <ErrorBlock message={error} />;
  const measured = rows.filter((row) => row.resistance_percentage !== null).length; const samples = rows.filter((row) => row.tested_count !== null).length;
  const dimensionCounts = new Map<string, number>();
  rows.forEach((row) => {
    const key = [row.country_code, row.reporting_year, row.pathogen, row.antibiotic, row.infection_type].join('|');
    dimensionCounts.set(key, (dimensionCounts.get(key) ?? 0) + 1);
  });
  const duplicateGroups = [...dimensionCounts.values()].filter((count) => count > 1).length;
  const duplicateRows = [...dimensionCounts.values()].reduce((sum, count) => sum + Math.max(0, count - 1), 0);
  const duplicateFree = rows.length ? (rows.length - duplicateRows) / rows.length * 100 : 0;
  const components = [{ label: 'Reports with sample counts', value: rows.length ? samples / rows.length * 100 : 0, note: `${samples} of ${rows.length} reports` }, { label: 'Reports without repeats', value: duplicateFree, note: `${duplicateGroups} groups appear more than once` }];
  return <><PageHeading title="How complete is the data?" subtitle="See what information is included. Missing reports do not mean zero resistance." />
    <div className="quality-summary-grid"><div className="quality-total-card"><div><span>Reports with a resistance result</span><small>{measured.toLocaleString()} of {rows.length.toLocaleString()} reports</small></div><strong>{rows.length ? Math.round(measured / rows.length * 100) : 0}<small>%</small></strong><p>This only counts reports that include a result. It does not rate how reliable or complete the data are.</p><div className="quality-total-track"><i style={{ width: `${rows.length ? measured / rows.length * 100 : 0}%` }} /></div></div></div>
    <details className="inline-details"><summary>Check other data details</summary><div className="quality-component-grid">{components.map((item) => <div className="quality-component" key={item.label}><div><span>{item.label}</span><strong>{item.value.toFixed(0)}%</strong></div><div className="quality-track"><i style={{ width: `${item.value}%` }} /></div><small>{item.note}</small></div>)}</div></details>
    <details className="inline-details detail-disclosure"><summary>View report coverage and data source</summary><div className="detail-disclosure-content">
      <div className="dashboard-grid quality-grid"><Panel title="Reports by country and year" subtitle="A dot means at least one report was available"><div className="availability-scroll"><table className="availability-table"><thead><tr><th>Country</th>{years.map((year) => <th key={year}>{year}</th>)}</tr></thead><tbody>{countries.map((country) => <tr key={country.code}><th><Link to={`/countries/${country.code}`}>{country.name}</Link></th>{years.map((year) => { const present = rows.some((row) => row.country_code === country.code && row.reporting_year === year); return <td key={year} className={present ? 'available' : 'not-available'} title={present ? 'At least one report available' : 'No reports available'}>{present ? <i /> : <span>—</span>}</td>; })}</tr>)}</tbody></table></div><div className="matrix-key"><span><i className="available-key" />Reports available</span><span><i className="missing-key" />No reports</span></div></Panel>
        <Panel title="What may be missing"><div className="quality-issue-list"><QualityIssue icon={<CircleAlert size={16} />} title="Resistance result" detail={`${rows.length - measured} reports do not include a result.`} tone="amber" /><QualityIssue icon={<FileQuestion size={16} />} title="Sample count" detail={`${rows.length - samples} reports do not say how many samples were tested.`} tone="blue" /><QualityIssue icon={<Database size={16} />} title="Repeated reports" detail={`${duplicateRows} extra rows repeat the same details.`} tone="violet" /><QualityIssue icon={<Globe2 size={16} />} title="Country names" detail={dataMode === 'synthetic_demo' ? 'Sample country names are made up.' : 'Some country names may not match a map.'} tone="teal" /></div></Panel></div>
      <Panel title="Where this data came from"><div className="provenance-row"><span className="provenance-icon"><Database size={17} /></span><div><strong>{datasetName}</strong><span>{dataMode === 'synthetic_demo' ? `Made-up sample data · ${dataPeriodStart ?? 2016}–${dataPeriodEnd ?? 2024}` : `Imported reports${datasetVersion ? ` · version ${datasetVersion}` : ''}${importedAt ? ` · added ${new Date(importedAt).toLocaleDateString()}` : ''}`}</span></div><DataBadge>{dataMode === 'synthetic_demo' ? 'Sample data' : 'Imported data'}</DataBadge></div><div className="provenance-meta"><div><span>File</span><strong>{originalFilename ?? 'Not recorded'}</strong></div><div><span>Years covered</span><strong>{dataPeriodStart && dataPeriodEnd ? `${dataPeriodStart}–${dataPeriodEnd}` : 'Not recorded'}</strong></div><div><span>Source</span><strong>{sourceUrl && isSafeExternalUrl(sourceUrl) ? <a href={sourceUrl} target="_blank" rel="noreferrer">Open data source</a> : 'Not recorded'}<small>{licenseAttribution ?? (dataMode === 'synthetic_demo' ? 'Made-up sample data' : 'See the original source for reuse terms')}</small></strong></div></div></Panel>
    </div></details>
  </>;
}

function QualityIssue({ icon, title, detail, tone }: { icon: React.ReactNode; title: string; detail: string; tone: string }) { return <div className={`quality-issue issue-${tone}`}><span>{icon}</span><div><strong>{title}</strong><p>{detail}</p></div></div>; }

function isSafeExternalUrl(value: string): boolean {
  try { const url = new URL(value); return url.protocol === 'https:' || url.protocol === 'http:'; }
  catch { return false; }
}

export function MethodologyPage() {
  return <><PageHeading title="How it works" subtitle="A short guide to the data and charts." />
    <div className="methodology-intro"><span><Info size={20} /></span><div><strong>For learning and research</strong><p>This site cannot diagnose an illness or tell you which medicine to take.</p></div></div>
    <div className="methodology-grid simple-method-grid">
      <article className="method-card"><span className="method-number">01</span><h2>Where the data comes from</h2><p>The site shows reports from the selected data source. Sample data is made up for demonstration.</p><Link to="/about">About the data <ArrowRight size={13} /></Link></article>
      <article className="method-card"><span className="method-number">02</span><h2>What missing means</h2><p>A gap means no report was available. It does not mean resistance was zero.</p></article>
      <article className="method-card"><span className="method-number">03</span><h2>How to read the chart</h2><p>Each point is an average of the available reports for that year. Countries may test and report in different ways.</p></article>
      <article className="method-card"><span className="method-number">04</span><h2>Changes to review</h2><p>A large change is a reason to look closer. It is not proof of an outbreak or a health risk.</p><Link to="/signals">See changes to review <ArrowRight size={13} /></Link></article>
    </div>
    <details className="inline-details detail-disclosure"><summary>More about the calculations</summary><div className="detail-disclosure-content">
      <div className="methodology-grid">
        <article className="method-card"><h2>Reported values</h2><p>Source percentages and counts are preserved. Missing sample counts or confidence ranges are not invented.</p><a href="https://worldhealthorg.shinyapps.io/glass-dashboard/" target="_blank" rel="noreferrer">WHO GLASS dashboard <ArrowUpRight size={13} /></a></article>
        <article className="method-card"><h2>Yearly averages</h2><p>Charts average the available reported percentages. They are descriptive and are not a population estimate.</p><span className="method-inline">A result is calculated from resistant samples divided by tested samples only when the source provides suitable counts.</span></article>
        <article className="method-card"><h2>Changes to review</h2><p>A change is shown only when enough years and tested samples are available and a configured threshold is reached. These rules are AMR Radar settings, not official WHO criteria.</p><span className="method-inline">Every change still needs human review.</span></article>
        <article className="method-card"><h2>Quality checks</h2><p>Checks show whether results, sample counts, and distinct records are present. They do not prove that the data represent every person or place.</p><Link to="/data-quality">See data quality <ArrowRight size={13} /></Link></article>
      </div>
      <Panel title="Official references"><div className="reference-list"><Reference href="https://worldhealthorg.shinyapps.io/glass-dashboard/" title="WHO GLASS dashboard" text="Reported surveillance data" /><Reference href="https://www.who.int/initiatives/glass/glass-routine-data-surveillance" title="WHO GLASS routine-data surveillance" text="How routine reports are collected" /><Reference href="https://www.who.int/publications/i/item/9789240116337" title="WHO resistance report" text="Global antibiotic resistance surveillance" /><Reference href="https://data.who.int/dashboards/amr" title="WHO AMR data" text="Reported surveillance data" /></div></Panel>
    </div></details>
  </>;
}

function Reference({ href, title, text }: { href: string; title: string; text: string }) { return <a className="reference-row" href={href} target="_blank" rel="noreferrer"><span><strong>{title}</strong><small>{text}</small></span><ArrowUpRight size={15} /></a>; }

export function AboutPage() {
  const { dataMode, datasetName, dataPeriodStart, dataPeriodEnd } = useRows();
  return <><PageHeading title="Why AMR Radar exists" subtitle="A simple guide to the project." />
    <Panel className="about-hero"><div className="about-hero-mark"><span className="brand-mark"><span /></span></div><div><h2>What is antibiotic resistance?</h2><p>It happens when bacteria stop responding to medicines that used to treat them. AMR Radar makes public reports about this easier to explore.</p></div></Panel>
    <div className="project-guide-grid">
      <Panel title="The objective" className="project-guide-card"><p className="project-guide-text">Make antibiotic resistance reports easier for anyone to find and understand.</p></Panel>
      <Panel title="How it works" className="project-guide-card"><p className="project-guide-text">Choose a country, bacteria, medicine, or year. AMR Radar shows the available reports in simple charts and tables. Missing data stays blank.</p></Panel>
      <Panel title="Why it matters" className="project-guide-card"><p className="project-guide-text">Resistance can make infections harder to treat. Clear reports help people see what is known and where more information is needed.</p></Panel>
    </div>
    <div className="source-note"><Database size={17} /><div><strong>About the data</strong><p>{dataMode === 'synthetic_demo' ? 'Sample numbers are made up and do not describe real countries.' : dataMode === 'empty' ? 'No data has been added yet.' : `${datasetName}${dataPeriodStart && dataPeriodEnd ? ` · ${dataPeriodStart}–${dataPeriodEnd}` : ''}.`}</p></div><Link to="/data-quality">See data details <ArrowRight size={14} /></Link></div>
    {dataMode === 'official' && <p className="about-data-range-note">This copy contains comparable trend reports from 2018–2024. WHO’s wider dashboard includes reports dating back to 2016, but those earlier years are not part of this export set. The latest published observations here are for 2024; 2025–2026 values are not available in this release. <a href="https://worldhealthorg.shinyapps.io/glass-dashboard/" target="_blank" rel="noreferrer">Open WHO’s dashboard</a>.</p>}
    <div className="about-disclaimer"><strong>For learning and research</strong><p>This site cannot diagnose an illness or tell anyone which medicine to take.</p></div>
  </>;
}
