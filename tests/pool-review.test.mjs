import test from "node:test";
import assert from "node:assert/strict";
import {poolReview} from "../src/pool-review.mjs";
import {leadsFrom} from "../src/rewards-radar.mjs";
test("restrictive requirements override a wallet-only headline",()=>{
 const items=[{title:"SOL faucet wallet address only",html_url:"https://example.org",body:"minimum rent-exempt balance and hCaptcha"}];
 assert.deepEqual(leadsFrom("githubissues",{items})[0].poolReview.blockers,["funds_required","human_check"]);
});
test("no reward claim grants any transaction capability",()=>{
 for(const [text,block] of [["point your miner to stratum","miner_required"],["need gas to operate","gas_only"],["devnet","testnet"],["sign a message","wallet_access"],["wallet address only",null]]){
 const report=poolReview(text);
 assert.equal(report.autoClaim,false);
 assert.equal(report.credited,false);
 if(block)assert.ok(report.blockers.includes(block));
 else assert.equal(report.status,"address_claim_unverified");
 }
});
