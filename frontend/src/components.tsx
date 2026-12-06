import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { useState } from 'react';
import { Activity, ArrowDownToLine, ArrowRight, BarChart3, Bug, Check, ChevronDown, Database, Globe2, Menu, Microscope, Radio, ShieldAlert } from 'lucide-react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { geoEqualEarth, geoPath } from 'd3-geo';
import { feature } from 'topojson-client';
import worldTopology from 'world-atlas/countries-110m.json';
import { alpha3ToNumeric } from 'i18n-iso-countries';
import type { Observation } from './types';

const navigation = [
  { to: '/', label: 'Home', icon: Globe2, end: true },
  { to: '/explore', label: 'Explore data', icon: BarChart3 },
  { to: '/pathogens', label: 'Bacteria', icon: Bug },
  { to: '/countries', label: 'Countries', icon: Microscope },
  { to: '/signals', label: 'Changes to review', icon: Radio },
  { to: '/data-quality', label: 'Data details', icon: ShieldAlert },
];

export function AppShell({ dataMode, datasetName }: { dataMode: 'synthetic_demo' | 'official' | 'empty'; datasetName: string }) {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const active = navigation.find((item) => item.end ? location.pathname === item.to : location.pathname.startsWith(item.to));
  const breadcrumb = location.pathname.startsWith('/countries/') ? 'Country profile' : location.pathname === '/about' ? 'About this project' : location.pathname === '/methodology' ? 'How it works' : active?.label ?? 'AMR Radar';
  const synthetic = dataMode === 'synthetic_demo';
  const empty = dataMode === 'empty';
  return <div className="app-shell">
    {open && <button aria-label="Close navigation" className="mobile-scrim" onClick={() => setOpen(false)} />}
    <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <Link to="/" className="brand" onClick={() => setOpen(false)}><span className="brand-mark"><span /></span><span><strong>AMR <em>RADAR</em></strong><small>Antibiotic resistance data</small></span></Link>
      <div className="side-label">MENU</div>
      <nav className="side-nav" aria-label="Main navigation">
        {navigation.map(({ to, label, icon: Icon, end }) => <NavLink key={to} to={to} end={end} onClick={() => setOpen(false)} className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}><Icon size={17} strokeWidth={1.8} /><span>{label}</span>{label === 'Changes to review' && <span className="nav-indicator" />}</NavLink>)}
      </nav>
      <div className="side-label resources-label">LEARN MORE</div>
      <nav className="side-nav"><NavLink to="/methodology" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} onClick={() => setOpen(false)}><Activity size={17} /><span>How it works</span></NavLink><NavLink to="/about" className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`} onClick={() => setOpen(false)}><Globe2 size={17} /><span>About this project</span></NavLink></nav>
      <div className="sidebar-spacer" />
      <div className="sidebar-foot"><span className="status-dot" /> {synthetic ? 'Sample data' : empty ? 'No data loaded' : 'Imported data'}</div>
    </aside>
    <main className="main-shell">
      <header className="topbar"><button className="icon-button mobile-menu" aria-label="Open navigation" onClick={() => setOpen(true)}><Menu size={19} /></button><div className="breadcrumb"><span>AMR Radar</span><span className="crumb-slash">/</span><strong>{breadcrumb}</strong></div></header>
      <div className={`demo-banner ${synthetic ? '' : 'official-banner'}`}><span className="demo-symbol">{synthetic ? 'i' : empty ? '!' : '✓'}</span><div><strong>{synthetic ? 'Sample data' : empty ? 'No data loaded' : 'Imported data'}</strong><span>{synthetic ? ' This demo uses made-up numbers, not real health data.' : empty ? ' Add a data file before exploring.' : ` Showing reports from ${datasetName}.`}</span></div><Link to={synthetic || empty ? '/about' : '/data-quality'}>{synthetic || empty ? 'About the data' : 'Data source'} <ArrowRight size={13} /></Link></div>
      <div className="page-content"><Outlet /></div>
      <footer className="app-footer"><span>For learning and research only. Not medical advice.</span><Link to="/about">About this project</Link></footer>
    </main>
  </div>;
}

export function PageHeading({ title, subtitle, action }: { eyebrow?: string; title: string; subtitle?: string; action?: React.ReactNode }) {
  return <div className="page-heading"><div><h1>{title}</h1>{subtitle && <p>{subtitle}</p>}</div>{action && <div className="page-action">{action}</div>}</div>;
}

export function Panel({ title, subtitle, action, className = '', children }: { title?: string; subtitle?: string; action?: React.ReactNode; className?: string; children: React.ReactNode }) {
  return <section className={`panel ${className}`}>{(title || subtitle || action) && <div className="panel-heading"><div>{title && <h2>{title}</h2>}{subtitle && <p>{subtitle}</p>}</div>{action}</div>}{children}</section>;
}

export function StatCard({ label, value, note, icon: Icon, accent = 'teal' }: { label: string; value: string | number; note: string; icon: typeof Activity; accent?: string }) {
  return <div className={`stat-card accent-${accent}`}><div className="stat-top"><span>{label}</span><span className="stat-icon"><Icon size={17} /></span></div><strong className="stat-value">{value}</strong><span className="stat-note">{note}</span></div>;
}

export function TrendChart({ rows, height = 270, color = 'var(--chart-teal)', compact = false }: { rows: { year: number; resistance: number | null; measurements?: number; tested?: number | null }[]; height?: number; color?: string; compact?: boolean }) {
  return <div className="chart-wrap" style={{ height }}><ResponsiveContainer width="100%" height="100%"><LineChart data={rows} margin={{ top: 10, right: 18, bottom: 2, left: compact ? -20 : -8 }}>
    <CartesianGrid vertical={false} stroke="var(--chart-grid)" strokeDasharray="3 5" />
    <XAxis dataKey="year" tickLine={false} axisLine={false} tick={{ fill: 'var(--muted)', fontSize: 11 }} tickMargin={11} />
    {!compact && <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tickLine={false} axisLine={false} tick={{ fill: 'var(--muted)', fontSize: 11 }} width={42} />}
    <Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 9, color: 'var(--text)', fontSize: 12, boxShadow: '0 8px 24px #183b3518' }} formatter={(value) => [value === null ? 'No result' : `${Number(value).toFixed(1)}%`, 'Average result']} labelFormatter={(year) => `Year ${year}`} />
    <Line type="linear" dataKey="resistance" stroke={color} strokeWidth={2.7} dot={{ r: 3.5, fill: 'var(--panel)', stroke: color, strokeWidth: 2 }} activeDot={{ r: 5, fill: color }} connectNulls={false} name="Mean resistance" />
  </LineChart></ResponsiveContainer></div>;
}

export function DataBadge({ children = 'Sample data' }: { children?: React.ReactNode }) { return <span className="data-badge"><i />{children}</span>; }
export function SelectField({ label, value, values, onChange, allLabel = 'All', labels = {} }: { label: string; value: string; values: string[]; onChange: (value: string) => void; allLabel?: string; labels?: Record<string, string> }) {
  return <label className="filter-field"><span>{label}</span><span className="select-wrap"><select aria-label={label} value={value} onChange={(event) => onChange(event.target.value)}><option value="">{allLabel}</option>{values.map((item) => <option key={item} value={item}>{labels[item] ?? item}</option>)}</select><ChevronDown size={14} /></span></label>;
}

export function EmptyState({ title, message }: { title: string; message: string }) { return <div className="empty-state"><span><Database size={21} /></span><strong>{title}</strong><p>{message}</p></div>; }

export function CountryMap({ rows, dataMode = 'synthetic_demo', onCountry }: { rows: Observation[]; dataMode?: 'synthetic_demo' | 'official' | 'empty'; onCountry: (code: string) => void }) {
  // Fictional demo identifiers have illustrative marker positions, not geographic claims.
  const locations = [{ code: 'ARD', x: 250, y: 156 }, { code: 'BEL', x: 520, y: 124 }, { code: 'CYR', x: 610, y: 172 }, { code: 'DOV', x: 820, y: 250 }];
  const coverage = [...new Set(rows.map((row) => row.country_code))];
  const topology = worldTopology as unknown as Parameters<typeof feature>[0];
  const shapes = feature(topology, topology.objects['countries']) as unknown as { features: { id?: string | number; geometry: object; properties?: { name?: string } }[] };
  const projection = geoEqualEarth().fitSize([1000, 400], { type: 'Sphere' });
  const drawPath = geoPath(projection);
  const rowsByCode = new Map<string, Observation[]>();
  rows.forEach((row) => rowsByCode.set(row.country_code.toUpperCase(), [...(rowsByCode.get(row.country_code.toUpperCase()) ?? []), row]));
  const numericCoverage = new Map<string, { code: string; rows: Observation[] }>();
  if (dataMode === 'official') rowsByCode.forEach((countryRows, code) => {
    const numeric = /^\d{3}$/.test(code) ? code : alpha3ToNumeric(code);
    if (numeric) numericCoverage.set(numeric.padStart(3, '0'), { code, rows: countryRows });
  });
  const matchedCodes = new Set([...numericCoverage.values()].map((entry) => entry.code));
  const unmatchedCodes = dataMode === 'official' ? [...rowsByCode.keys()].filter((code) => !matchedCodes.has(code)) : [];
    return <div className={`map-frame map-frame-${dataMode}`}><svg viewBox="0 0 1000 400" role="img" aria-label={dataMode === 'official' ? 'Map of country boundaries with imported source reporting coverage' : dataMode === 'empty' ? 'World map without active surveillance coverage' : 'Illustrative global map of countries with synthetic surveillance records'}>
    <defs><pattern id="mapGrid" width="50" height="40" patternUnits="userSpaceOnUse"><path d="M 50 0 L 0 0 0 40" fill="none" stroke="var(--map-grid)" strokeWidth=".7" /></pattern></defs>
    <rect width="1000" height="400" rx="10" fill="url(#mapGrid)" />
    <g opacity=".95">{shapes.features.map((shape) => {
      const entry = dataMode === 'official' ? numericCoverage.get(String(shape.id).padStart(3, '0')) : undefined;
      const countryName = entry?.rows[0]?.country_name ?? shape.properties?.name ?? 'Country';
      const yearCount = entry ? new Set(entry.rows.map((row) => row.reporting_year)).size : 0;
        return <path key={shape.id} d={drawPath(shape as never) ?? ''} fill={entry ? 'var(--map-covered)' : 'var(--map-empty)'} stroke={entry ? 'var(--map-covered-outline)' : 'var(--map-empty-outline)'} strokeWidth={entry ? 1.2 : .8} role={entry ? 'button' : undefined} tabIndex={entry ? 0 : -1} aria-label={entry ? `${countryName}: ${entry.rows.length} observations, ${yearCount} reporting years` : undefined} onClick={entry ? () => onCountry(entry.code) : undefined} onKeyDown={entry ? (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onCountry(entry.code); } } : undefined}><title>{entry ? `${countryName}: ${entry.rows.length} observations · ${yearCount} reporting years` : `${countryName}: no active surveillance records`}</title></path>;
    })}</g>
    {dataMode === 'synthetic_demo' && locations.filter((location) => coverage.includes(location.code)).map((location) => {
      const countryRows = rows.filter((row) => row.country_code === location.code);
      const country = countryRows[0];
      const years = new Set(countryRows.map((row) => row.reporting_year)).size;
      return <g key={location.code} role="button" tabIndex={0} aria-label={`${country?.country_name ?? location.code}: ${countryRows.length} observations`} onClick={() => onCountry(location.code)} onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onCountry(location.code); } }} style={{ cursor: 'pointer' }}>
        <title>{country?.country_name}: {countryRows.length} synthetic observations · {years} reporting years</title>
          <circle cx={location.x} cy={location.y} r="18" fill="var(--coral)" opacity=".12" /><circle cx={location.x} cy={location.y} r="8" fill="var(--coral)" opacity=".28" /><circle cx={location.x} cy={location.y} r="4" fill="#c24f49" stroke="#fff8f0" strokeWidth="1.5" />
      </g>;
    })}
  </svg><div className="map-legend"><span><i />{dataMode === 'official' ? 'Reports available' : dataMode === 'empty' ? 'No data loaded' : 'Sample reports'}</span><span>{dataMode === 'official' ? 'No report shown' : 'No sample report shown'}</span></div><div className="map-caveat">{dataMode === 'synthetic_demo' ? 'Sample locations are for illustration only.' : dataMode === 'empty' ? 'Add a data file to see reports.' : unmatchedCodes.length ? 'Some country codes are not shown on the map. See the country list.' : 'Choose a marked country to view its reports.'}</div></div>;
}

export function IconButton({ label, onClick, children }: { label: string; onClick: () => void; children: React.ReactNode }) { return <button className="icon-button" aria-label={label} title={label} onClick={onClick}>{children}</button>; }
export function CheckTag({ children }: { children: React.ReactNode }) { return <span className="check-tag"><Check size={12} />{children}</span>; }
export function ChartCaption({ children }: { children: React.ReactNode }) { return <p className="chart-caption">{children}</p>; }
export function DownloadAction({ onClick }: { onClick: () => void }) { return <button className="secondary-button" onClick={onClick}><ArrowDownToLine size={15} />Download data</button>; }
