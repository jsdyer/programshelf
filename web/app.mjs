import {prepare, find, issuer} from './model.mjs?v=4';

const $ = id => document.getElementById(id);
const edition = $('edition'), query = $('q'), provider = $('org'), language = $('lang'), records = $('records'), help = $('help');
const buttons = [...document.querySelectorAll('button[data-topic]')];
const goals = [...$('goals').querySelectorAll('button')];
const kinds = [...help.options];
const groups = [...goals, ...kinds.slice(1)].map(b => ({id:b.value, terms:JSON.parse(b.dataset.terms)}));
const labels = new Map(kinds.map(o => [o.value, o.textContent]));
const editions = new Map([...edition.options].map(o => [o.value, o]));
const cache = new Map(), saved = new Map();
const pageSize = 16;
let entries = [], hits = [], shown = 0, selected = '', goal = '', version = 0;
const expand = $('expand');
const params = new URLSearchParams(location.search);
if (buttons.some(b => b.dataset.topic === params.get('topic'))) selected = params.get('topic');
if (goals.some(b => b.value === params.get('goal'))) goal = params.get('goal');
expand.checked = params.get('full') === '1';
if (labels.has(params.get('help'))) help.value = params.get('help');
if (editions.has(params.get('edition'))) edition.value = params.get('edition');
if (params.get('lang') === 'fr') language.value = 'fr';
$('options').open = !!selected || language.value === 'fr' || edition.selectedIndex !== 0;

function rememberFilters() {
  // Only publish known options in the address. Free text stays in this tab.
  const url = new URL(location.href);
  for (const [key, value] of Object.entries({goal, help:help.value, topic:selected, full:expand.checked && (goal || help.value) ? '1' : '',
    edition:edition.selectedIndex ? edition.value : '', lang:language.value === 'fr' ? 'fr' : ''})) {
    if (value) url.searchParams.set(key,value);
    else url.searchParams.delete(key);
  }
  history.replaceState(null,'',url);
}

function element(tag, text, cls) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function updateSaved() {
  const n = saved.size;
  const label = 'Shortlist (' + n + ')';
  for (const id of ['shortlist','kept-link','bottom-list']) $(id).hidden = !n;
  $('kept-count').textContent = $('kept-link').textContent = label;
  $('kept').replaceChildren(...[...saved].map(([row,date]) => card({row},date)));
  for (const button of records.querySelectorAll('.keep')) {
    const kept=saved.has(button.listing);
    button.setAttribute('aria-pressed',String(kept));
    button.textContent=kept?'✓ On shortlist':'Add to shortlist';
  }
}
function card({row, matches}, savedDate='') {
  const lang = language.value;
  const record = row[lang];
  const article = element('article', '', 'record');
  const title = element('h3', record.title);
  const org = element('p', record.org, 'provider');
  const description = element('p', record.short || record.description, 'summary');
  for (const child of [title, org, description]) child.lang = lang;
  if (savedDate) article.append(element('small',savedDate));
  article.append(title, description, org);
  const keep=element('button',savedDate?'Remove':'Add to shortlist','keep');
  keep.type='button';
  keep.listing=row;
  keep.setAttribute('aria-label',(savedDate?'Remove ':'Shortlist ')+record.title);
  keep.onclick=()=>{
    if(saved.has(row)) saved.delete(row);
    else saved.set(row,editions.get(edition.value).textContent);
    updateSaved();
    if(savedDate) (saved.size?$('kept-count'):$('compact')).focus();
  };
  article.append(keep);
  if (record.description && record.short && record.description !== record.short) {
    const details = element('details','');
    const full = element('p',record.description);
    full.lang = lang;
    details.append(element('summary','Full program description'),full);
    article.append(details);
  }
  if (!savedDate && [goal,help.value].some(k => matches.get(k)?.description)) article.append(element('p','Matched in the full English description.','meta'));
  const tags = savedDate ? [] : kinds.slice(1).filter(o => matches.has(o.value)).map(o => labels.get(o.value));
  if (tags.length) article.append(element('p','Mentions · ' + tags.join(' · '),'meta'));
  const link = issuer(row,lang);
  if (link.url) {
    const a = element('a','Check with the organization' + (link.language !== lang ? (link.language === 'en' ? ' (English)' : ' (français)') : '') + ' ↗');
    a.href = link.url; a.hreflang = link.language; a.rel = 'noreferrer'; article.append(a);
  } else article.append(element('p','No link supplied. Look up the organization named above to check the current rules.','meta'));
  if(!savedDate){
    const show=element('button','Read listing','read');
    show.type='button';
    show.setAttribute('aria-expanded','false');
    show.onclick=()=>{
      const open=article.classList.toggle('expanded');
      show.setAttribute('aria-expanded',String(open));
      show.textContent=open?'Return to title':'Read listing';
    };
    article.insertBefore(show,keep);
  }
  return article;
}

function appendPage() {
  const next = Math.min(hits.length, shown + pageSize);
  const fragment = document.createDocumentFragment();
  for (const row of hits.slice(shown,next)) fragment.append(card(row));
  records.append(fragment);
  shown = next;
  updateSaved();
  const label = editions.get(edition.value).textContent;
  $('status').textContent = hits.length ? `${label} · Showing ${shown.toLocaleString()} of ${hits.length.toLocaleString()} matching listings` :
    `${label} · No matches. Try fewer words, choose Any kind or clear the filters.`;
  $('more').hidden = shown >= hits.length;
}

function search() {
  const active = buttons.find(b => b.dataset.topic === selected);
  const aim = goals.find(b => b.value === goal);
  for (const b of buttons) b.setAttribute('aria-pressed', String(b === active));
  for (const b of goals) b.setAttribute('aria-pressed', String(b === aim));
  for (const [id, note] of [['guide',aim?.dataset.note],['advice',help.selectedOptions[0]?.dataset.note]]) {
    $(id).hidden = !note; $(id).textContent = note || '';
  }
  const scope = [];
  $('wider').hidden = !aim && !help.value;
  if (aim || help.value) scope.push(expand.checked ? 'Checking English names, summaries and full descriptions.' : 'Checking English names and short summaries.');
  else scope.push('Search both languages. Try a place name to find mentions of it.');
  if (active) scope.push('English name contains “' + active.dataset.term + '”.');
  if (provider.value) scope.push('Organization includes “' + provider.value + '”.');
  $('scope').textContent = scope.join(' ');
  const result = find(entries,query.value,provider.value,active?.dataset.term,goal,help.value,!$('wider').hidden && expand.checked);
  hits = result.hits;
  $('sift').hidden=false;
  $('research-example').hidden=goal!=='research' || !!query.value || !hits.some(r=>r.full.includes('sred'));
  // Offer only organizations still present in the filtered list. Leave typing unrestricted.
  if(!provider.value){
    const providers = [...new Set(hits.map(r => r.row[language.value].org))].sort((a,b) => a.localeCompare(b,language.value));
    $('providers').replaceChildren(...providers.map(p => new Option(p,p)));
  }
  $('jump').textContent = hits.length ? 'See ' + hits.length.toLocaleString() + (hits.length === 1 ? ' listing ↓' : ' listings ↓') : 'No matches ↓';
  for (const o of kinds) {
    const count = o.value ? result.counts.get(o.value) || 0 : result.total;
    o.textContent = labels.get(o.value) + ' (' + count.toLocaleString() + ')';
  }
  records.replaceChildren(); shown = 0;
  appendPage();
}

async function load() {
  const call = ++version;
  const item = editions.get(edition.value);
  $('date').textContent = item.textContent;
  $('status').textContent = 'Loading ' + item.textContent + '…';
  $('more').hidden = true; entries = [];
  if (cache.size) records.replaceChildren();
  try {
    if (!cache.has(item.value)) {
      const response = await fetch(new URL('./data/' + item.dataset.file, import.meta.url));
      if (!response.ok) throw new Error('unavailable');
      cache.set(item.value, prepare(await response.json(),groups));
    }
    if (call !== version) return;
    entries = cache.get(item.value);
    search();
  } catch {
    if (call !== version) return;
    $('status').textContent = 'This directory could not be loaded. Choose another year or open a saved search below.';
  }
}

function update() { rememberFilters(); if (entries.length) search(); }
for (const field of [query,provider]) field.addEventListener('input', () => { if (entries.length) search(); });
for (const field of [edition,language]) field.addEventListener('change', () => { rememberFilters(); load(); });
help.addEventListener('change',update);
expand.addEventListener('change',update);
goals.forEach(b => b.addEventListener('click', () => { goal = goal === b.value ? '' : b.value; update(); }));
buttons.forEach(b => b.addEventListener('click', () => { selected = selected === b.dataset.topic ? '' : b.dataset.topic; update(); }));
$('clear').addEventListener('click', () => {
  expand.checked = false;
  goal = selected = help.value = query.value = provider.value = '';
  update(); query.focus();
});
$('sred').onclick=()=>{
  query.value='SR&ED';
  search();
  $('results').focus();
};
$('compact').onchange=()=>records.classList.toggle('compact',$('compact').checked);
for(const id of ['kept-link','bottom-list']) $(id).onclick=()=>{
  $('shortlist').open=true;
  $('kept-count').focus();
};
$('print').onclick=()=>window.print();
$('more').addEventListener('click',appendPage);
load();
