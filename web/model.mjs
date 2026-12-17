export function normalize(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{Mark}/gu, '').toLocaleLowerCase('en-CA').trim();
}

// Match words and their endings (e.g. grant/grants, apprentice/apprenticeship).
// A word start keeps "grant" from matching "immigrant".
const phrase = value => normalize(value).replace(/[^a-z0-9]+/g, ' ').trim();
export function mentioned(text, terms) {
  const words = ' ' + phrase(text);
  return terms.filter(t => words.includes(' ' + phrase(t)));
}

// Match both official-language abbreviations for the same incentive.
const searchTerms = text => normalize(text).replace(/\b(?:sr\s*(?:&|and)?\s*ed|rs\s*(?:&|et)?\s*de)\b/g,'sred');
export function prepare(rows, groups = []) {
  return rows.map(row => {
    const org = normalize(row.en.org + ' ' + row.fr.org);
    const full = searchTerms([row.en, row.fr].flatMap(r => [r.title, r.short, r.description, r.org]).join(' '));
    const matches = new Map(), extended = new Map();
    for (const g of groups) {
      const title = mentioned(row.en.title, g.terms);
      const terms = title.length ? title : mentioned(row.en.short, g.terms);
      if (terms.length) matches.set(g.id, {title:!!title.length});
      else if (mentioned(row.en.description,g.terms).length) extended.set(g.id,{description:true});
    }
    const research = /scientific research and experimental development/i.test(row.en.title);
    const enTitle = searchTerms(row.en.title) + (research ? ' sred' : '');
    return {row, org, full:full + (research ? ' sred' : ''), matches, extended, enTitle, frTitle:searchTerms(row.fr.title)};
  });
}

export function find(records, query, provider, titleTerm, goal, help, expand=false) {
  const words = searchTerms(query).split(/\s+/).filter(Boolean);
  const organization = normalize(provider), term = normalize(titleTerm);
  const candidates = expand ? records.map(r => ({...r,matches:new Map([...r.matches,...r.extended])})) : records;
  const score = r => 2 * words.filter(w => r.enTitle.includes(w) || r.frTitle.includes(w)).length +
    Number(!!r.matches.get(goal)?.title) + Number(!!r.matches.get(help)?.title) -
    Number(!!r.matches.get(goal)?.description) - Number(!!r.matches.get(help)?.description);
  const broad = candidates.filter(r => (!term || normalize(r.row.en.title).includes(term)) &&
    (!goal || r.matches.has(goal)) && r.org.includes(organization) &&
    words.every(word => r.full.includes(word)));
  const counts = new Map();
  for (const r of broad) for (const key of r.matches.keys()) counts.set(key, (counts.get(key) || 0) + 1);
  const hits = broad.filter(r => !help || r.matches.has(help)).sort((a,b) => score(b)-score(a));
  return {hits, counts, total:broad.length};
}

export function matching(records, query, provider, titleTerm) {
  return find(records, query, provider, titleTerm).hits.map(r => r.row);
}

export function issuer(row, lang) {
  const alternate = lang === 'en' ? 'fr' : 'en';
  return {url: row[lang].url || row[alternate].url, language: row[lang].url ? lang : alternate};
}
