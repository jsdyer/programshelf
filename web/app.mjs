import {prepare, matching, issuer} from './model.mjs';

const $ = id => document.getElementById(id);
const edition = $('edition'), query = $('q'), provider = $('org'), language = $('lang'), records = $('records');
const buttons = [...document.querySelectorAll('button[data-topic]')];
const editions = new Map([...edition.options].map(o => [o.value, o]));
const cache = new Map();
const pageSize = 16;
let entries = [], hits = [], shown = 0, selected = '', version = 0;
const topic = new URLSearchParams(location.search).get('topic');
if (buttons.some(b => b.dataset.topic === topic)) selected = topic;

function element(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function card(row) {
  const lang = language.value;
  const record = row[lang];
  const article = element('article', '', 'record');
  const title = element('h3', record.title);
  const org = element('p', record.org, 'provider');
  const description = element('p', record.description || record.short, 'summary');
  for (const child of [title, org, description]) child.lang = lang;
  article.append(title, org, description);
  const link = issuer(row, lang);
  if (link.url) {
    const a = element('a', 'Visit organization' + (link.language !== lang ? (link.language === 'en' ? ' (English)' : ' (français)') : '') + ' ↗');
    a.href = link.url; a.hreflang = link.language; a.rel = 'noreferrer'; article.append(a);
  } else article.append(element('p', 'The workbook supplies no organization link for this listing.', 'meta'));
  return article;
}

function appendPage() {
  const next = Math.min(hits.length, shown + pageSize);
  const fragment = document.createDocumentFragment();
  for (const row of hits.slice(shown, next)) fragment.append(card(row));
  records.append(fragment);
  shown = next;
  const label = editions.get(edition.value).textContent;
  $('status').textContent = hits.length ? `${label} · Showing ${shown.toLocaleString()} of ${hits.length.toLocaleString()} matching listings` :
    `${label} · No matches. Try a shorter phrase or clear the filters.`;
  $('more').hidden = shown >= hits.length;
}

function search() {
  const active = buttons.find(b => b.dataset.topic === selected);
  for (const b of buttons) b.setAttribute('aria-pressed', String(b === active));
  $('scope').textContent = active ? 'Saved search matches “' + active.dataset.term + '” in the English title. Keywords and organization can narrow these results.' :
    'Keywords match both languages. Choose a saved search to match words in the English title.';
  hits = matching(entries, query.value, provider.value, active?.dataset.term);
  records.replaceChildren(); shown = 0;
  appendPage();
}

async function load() {
  const call = ++version;
  const item = editions.get(edition.value);
  $('status').textContent = 'Loading ' + item.textContent + '…';
  $('more').hidden = true; entries = [];
  if (cache.size) records.replaceChildren();
  try {
    if (!cache.has(item.value)) {
      const response = await fetch(new URL('./data/' + item.dataset.file, import.meta.url));
      if (!response.ok) throw new Error('unavailable');
      cache.set(item.value, prepare(await response.json()));
    }
    if (call !== version) return;
    entries = cache.get(item.value);
    const providers = [...new Set(entries.map(r => r.row[language.value].org))].sort((a,b) => a.localeCompare(b, language.value));
    $('providers').replaceChildren(...providers.map(p => new Option(p, p)));
    search();
  } catch {
    if (call !== version) return;
    records.replaceChildren();
    $('status').textContent = 'This edition could not be loaded. Choose another edition or open a saved search below.';
  }
}

for (const field of [query, provider]) field.addEventListener('input', () => { if (entries.length) search(); });
edition.addEventListener('change', load);
language.addEventListener('change', load);
buttons.forEach(b => b.addEventListener('click', () => { selected = selected === b.dataset.topic ? '' : b.dataset.topic; query.value = ''; provider.value = ''; if (entries.length) search(); }));
$('clear').addEventListener('click', () => { selected = ''; query.value = ''; provider.value = ''; if (entries.length) search(); query.focus(); });
$('more').addEventListener('click', appendPage);
load();
