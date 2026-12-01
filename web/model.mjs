export function normalize(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{Mark}/gu, '').toLocaleLowerCase('en-CA').trim();
}

export function prepare(rows) {
  return rows.map(row => {
    const org = normalize(row.en.org + ' ' + row.fr.org);
    const full = normalize([row.en, row.fr].flatMap(r => [r.title, r.short, r.description, r.org]).join(' '));
    return {row, org, full, enTitle: normalize(row.en.title)};
  });
}

export function matching(records, query, provider, titleTerm) {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  const organization = normalize(provider);
  return records.filter(r => (!titleTerm || r.enTitle.includes(normalize(titleTerm))) &&
    r.org.includes(organization) && words.every(word => r.full.includes(word))).map(r => r.row);
}

export function issuer(row, lang) {
  const alternate = lang === 'en' ? 'fr' : 'en';
  return {url: row[lang].url || row[alternate].url, language: row[lang].url ? lang : alternate};
}
