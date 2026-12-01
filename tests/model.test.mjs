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
