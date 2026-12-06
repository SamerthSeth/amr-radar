import { mkdir, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

const pathogens = [
  { name: 'Acinetobacter spp.', antibiotics: ['Meropenem', 'Imipenem', 'Amikacin'] },
  { name: 'Escherichia coli (E. coli)', antibiotics: ['Ciprofloxacin', 'Ceftriaxone', 'Gentamicin'] },
  { name: 'Klebsiella pneumoniae', antibiotics: ['Ciprofloxacin', 'Ceftriaxone', 'Meropenem'] },
  { name: 'Neisseria gonorrhoeae', antibiotics: ['Ceftriaxone', 'Azithromycin', 'Ciprofloxacin'] },
  { name: 'Salmonella spp.', antibiotics: ['Ciprofloxacin', 'Ceftriaxone', 'Azithromycin'] },
  { name: 'Shigella spp.', antibiotics: ['Ciprofloxacin', 'Azithromycin', 'Ceftriaxone'] },
  { name: 'Staphylococcus aureus', antibiotics: ['Methicillin', 'Vancomycin', 'Ciprofloxacin'] },
  { name: 'Streptococcus pneumoniae', antibiotics: ['Penicillin', 'Amoxicillin', 'Erythromycin'] },
];
const countries = [
  { code: 'ARD', name: 'Ardinia' },
  { code: 'BEL', name: 'Belvar' },
  { code: 'CYR', name: 'Cyrenia' },
  { code: 'DOV', name: 'Dovara' },
];
const infectionTypes = ['Bloodstream infection', 'Urinary tract infection', 'Gastrointestinal infection'];
const rows = [];
for (let ci = 0; ci < countries.length; ci += 1) {
  for (let pi = 0; pi < pathogens.length; pi += 1) {
    for (let ai = 0; ai < pathogens[pi].antibiotics.length; ai += 1) {
      for (let year = 2016; year <= 2024; year += 1) {
        if (ci === 1 && pi === 5 && year === 2020) continue; // A deliberately absent reporting year.
        const country = countries[ci];
        const pathogen = pathogens[pi].name;
        const antibiotic = pathogens[pi].antibiotics[ai];
        const tested = 70 + ((ci * 29 + pi * 17 + ai * 11 + year * 7) % 160);
        const baseline = 13 + ((ci * 9 + pi * 7 + ai * 5) % 31);
        let pct = baseline + (year - 2016) * 0.8 + (((year + pi + ai + ci) % 5) - 2) * 1.1;
        if (country.code === 'ARD' && pathogen.startsWith('Escherichia coli') && antibiotic === 'Ciprofloxacin' && year === 2024) pct = 68;
        pct = Math.round(Math.max(4, Math.min(88, pct)) * 10) / 10;
        const noSampleCount = country.code === 'CYR' && pathogen === 'Klebsiella pneumoniae' && antibiotic === 'Ceftriaxone' && year === 2022;
        const missingMeasure = country.code === 'DOV' && pathogen === 'Streptococcus pneumoniae' && antibiotic === 'Penicillin' && year === 2019;
        const resistant = Math.round((pct / 100) * tested);
        rows.push({
          country_code: country.code,
          country_name: country.name,
          reporting_year: year,
          pathogen,
          antibiotic,
          infection_type: infectionTypes[(ci + pi + ai) % infectionTypes.length],
          tested_count: noSampleCount || missingMeasure ? null : tested,
          resistant_count: noSampleCount || missingMeasure ? null : resistant,
          intermediate_count: null,
          susceptible_count: noSampleCount || missingMeasure ? null : tested - resistant,
          denominator: noSampleCount || missingMeasure ? null : tested,
          resistance_percentage: missingMeasure ? null : pct,
          observation_type: 'synthetic_demo',
          source_name: 'Synthetic demonstration fixture',
          source_url: null,
          source_row_id: `demo-${rows.length + 1}`,
        });
      }
    }
  }
}
const output = resolve('data/sample/synthetic_demo.json');
await mkdir(dirname(output), { recursive: true });
await writeFile(output, `${JSON.stringify(rows, null, 2)}\n`, 'utf8');
console.log(`Wrote ${rows.length} clearly labelled synthetic observations to ${output}`);
