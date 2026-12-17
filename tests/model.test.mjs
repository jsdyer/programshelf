import test from 'node:test';
import assert from 'node:assert/strict';
import {prepare,matching,issuer} from '../web/model.mjs';

const sample = {en:{title:'Trade advice',short:'Export markets',description:'Advisory support',org:'Example institution',url:''},fr:{title:'Conseils commerciaux',short:'Exportation',description:'Économie régionale',org:'Institution exemple',url:'https://example.ca/fr'}};
test('search spans languages and handles accents, organization and title scope independently',() => {
 const rows = prepare([sample]); assert.deepEqual(matching(rows,'conseils economie','EXAMPLE',''),[sample]);
 assert.deepEqual(matching(rows,'export','','export'),[]);assert.deepEqual(matching(rows,'','institution','trade'),[sample]);
 assert.deepEqual(matching(rows,'','absent',''),[]);assert.deepEqual(matching(rows,'','', 'new search'),[]);
});
test('issuer links identify their source language and preserve missing links',()=>{
 assert.deepEqual(issuer(sample,'en'),{url:'https://example.ca/fr',language:'fr'});
 assert.equal(issuer({...sample,fr:{...sample.fr,url:''}},'fr').url,'');
});

import {find,mentioned} from '../web/model.mjs';
test('goals, overlapping help counts and broader descriptions preserve evidence',()=>{
 const row = (title,short,description) => ({...sample,en:{...sample.en,title,short,description}});
 const rows=prepare([row('Immigrant services','Equipment','Loans for purchases'),row('Equipment grants','Loans and grants','')],[
   {id:'buy',terms:['equipment']},{id:'borrow',terms:['loan']},{id:'fund',terms:['grant']}]);
 assert.deepEqual(mentioned('Immigrant services',['grant']),[]);
 assert.deepEqual(mentioned('Start-up mentoring',['start up','mentor']),['start up','mentor']);
 const a=find(rows,'','','','buy','borrow');
 assert.equal(a.hits.length,1);assert.equal(a.counts.get('fund'),1);assert.equal(a.total,2);
 const b=find(rows,'','','','buy','borrow',true);
 assert.equal(b.hits.length,2);assert.ok(b.hits[1].matches.get('borrow').description);
 assert.equal(find(rows,'','','','buy','borrow').hits.length,1);
});

test('common SR&ED spellings find the full program title first',()=>{
 const main={...sample,en:{...sample.en,title:'Scientific Research and Experimental Development Tax Incentive Program'}};
 const other={...sample,en:{...sample.en,description:'Mentions SR&ED'}};
 const rows=prepare([other,main]);
 for(const q of ['SR&ED','sred','SR and ED','SR & ED'])assert.deepEqual(matching(rows,q,'',''),[main,other]);
});

test('French incentive shorthand resolves to the same bilingual listing and excludes generic terms',()=>{
  const main={...sample,en:{...sample.en,title:'Scientific Research and Experimental Development'}};
  const mention={...sample,fr:{...sample.fr,description:'Voir le crédit de RS&DE'}};
  const rows=prepare([sample,mention,main]);
  for(const q of ['RS&DE','rsde','RS & DE','RS et DE','SR&ED'])
    assert.deepEqual(matching(rows,q,'',''),[main,mention]);
});
