import test from 'node:test';
import assert from 'node:assert/strict';
import {mine,verify,pool,challenge} from '../public/aion-miner.mjs';
const ledger={symbol:'AIONC',internalOnly:true,supplyMinor:5000000000,events:[{id:'genesis-aionc-v1',reason:'genesis',units:5000000000,created_at:'2026-12-23 00:00:00'}]};
test('local proof binds the register without issuing currency',()=>{
 const p=mine(ledger);
 assert.equal(verify(ledger,p),true);
 assert.equal(verify({...ledger,supplyMinor:1},p),false);
 assert.equal(verify(ledger,{...p,nonce:p.nonce+1}),false);
 assert.equal(verify(ledger,{...p,credited:true}),false);
});
test('reject invalid jobs and excessive budgets',()=>{
 assert.throws(()=>mine(ledger,1000001));
 assert.throws(()=>challenge({...ledger,events:ledger.events.concat(ledger.events)}));
 assert.throws(()=>challenge({...ledger,internalOnly:false}));
});
test('offline CKPool settings check address integrity',()=>{
 const example='bc1q28kkr5hk4gnqe3evma6runjrd2pvqyp8fpwfzu';
 assert.equal(pool(example).connected,false);
 assert.throws(()=>pool(example.slice(0,-1)+'a'));
 assert.throws(()=>pool(''));
});
