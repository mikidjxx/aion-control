import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {recoverRateLimitedEngines} from "../manager/rate-limit-recovery.mjs";
const now=Date.parse("2026-12-28T13:00:00Z");
function fixture(){
 const sql=new DatabaseSync(":memory:");
 sql.exec(`CREATE TABLE ai_infrastructure(provider TEXT PRIMARY KEY,enabled INTEGER,zero_cost_verified INTEGER,status TEXT,last_error TEXT,last_check_at TEXT);
 CREATE TABLE ai_provider_diagnostics(provider TEXT PRIMARY KEY,status TEXT,error TEXT,attempted_at TEXT);
 CREATE TABLE ai_provider_backoff(provider TEXT PRIMARY KEY,cooldown_until INTEGER);
 CREATE TABLE ai_provider_limits(provider TEXT PRIMARY KEY,reviewed INTEGER,evidence_ref TEXT,reviewed_at TEXT);`);
 const db={prepare(q){const stmt=sql.prepare(q);return {bind(...args){return {async run(){return {meta:stmt.run(...args)}}}},async run(){return {meta:stmt.run()}}}},async batch(stmts){sql.exec("BEGIN");try{const results=[];for(const s of stmts)results.push(await s.run());sql.exec("COMMIT");return results}catch(e){sql.exec("ROLLBACK");throw e}}};
 const env={DB:db,AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_BLOCKRUN_ZERO_SPEND:"confirmed",AION_OVHCLOUD_ZERO_SPEND:"confirmed"};
 const providers=["blockrun","ovhcloud"].map(n=>({id:n+":model",enabled:true,zeroCostVerified:true}));
 for(const p of providers){let n=p.id.split(":")[0];sql.prepare("INSERT INTO ai_infrastructure VALUES(?,0,1,'disabled','http_429','2026-12-25T00:00:00Z')").run(n);sql.prepare("INSERT INTO ai_provider_limits VALUES(?,1,'official','2026-12-25')").run(n)}
 return {sql,env,providers};
}
test("only BlockRun recovered once; no override of later stop",async()=>{const {sql,env,providers}=fixture();assert.equal(await recoverRateLimitedEngines(env,providers,now),1);assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM ai_infrastructure WHERE enabled=1 AND status='diagnostic_pending'").get().n,1);sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='blockrun'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0);assert.equal(sql.prepare("SELECT enabled FROM ai_infrastructure WHERE provider='blockrun'").get().enabled,0)});
test("billing, current cooldown, credentials, unreviewed quota and recent failures never bypassed",async()=>{const {sql,env,providers}=fixture();sql.exec("UPDATE ai_infrastructure SET status='billing_blocked' WHERE provider='blockrun'");sql.prepare("INSERT INTO ai_provider_backoff VALUES('ovhcloud',?)").run(now+60000);assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("DELETE FROM ai_provider_backoff; UPDATE ai_provider_limits SET reviewed=0 WHERE provider='ovhcloud'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("UPDATE ai_provider_limits SET reviewed=1; UPDATE ai_infrastructure SET last_check_at='2026-12-28T12:50:00Z' WHERE provider='ovhcloud'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("UPDATE ai_infrastructure SET last_check_at='2026-12-25T00:00:00Z' WHERE provider='ovhcloud'");assert.equal(await recoverRateLimitedEngines({...env,AION_OVHCLOUD_ZERO_SPEND:"no"},providers,now),0);assert.equal(await recoverRateLimitedEngines(env,providers,now),0)});
test("permanent non-rate errors and zero-cost revoked are not recovered",async()=>{const {sql,env,providers}=fixture();sql.exec("UPDATE ai_infrastructure SET last_error='http_403' WHERE provider='blockrun'; UPDATE ai_infrastructure SET zero_cost_verified=0 WHERE provider='ovhcloud'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0)});
test("BlockRun respects active cooldown, unreviewed quota, recent errors and absent attestation",async()=>{const {sql,env,providers}=fixture();sql.prepare("INSERT INTO ai_provider_backoff VALUES('blockrun',?)").run(now+1);assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("DELETE FROM ai_provider_backoff; UPDATE ai_provider_limits SET reviewed=0 WHERE provider='blockrun'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("UPDATE ai_provider_limits SET reviewed=1; UPDATE ai_infrastructure SET last_check_at='2026-12-28T12:50:00Z' WHERE provider='blockrun'");assert.equal(await recoverRateLimitedEngines(env,providers,now),0);sql.exec("UPDATE ai_infrastructure SET last_check_at='2026-12-25T00:00:00Z' WHERE provider='blockrun'");assert.equal(await recoverRateLimitedEngines({...env,AION_BLOCKRUN_ZERO_SPEND:"no"},providers,now),0);assert.equal(await recoverRateLimitedEngines(env,providers,now),1)});

test("approved OVHcloud retest recovers stale rate limits once, honors suspension",async()=>{
 const {env,providers,sql}=fixture();env.AION_PUBLIC_MODEL_RETEST="true";
 sql.exec("UPDATE ai_infrastructure SET status='suspended' WHERE provider='blockrun'");
 assert.equal(await recoverRateLimitedEngines(env,providers,now),1);
 assert.equal(sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='ovhcloud'").get().status,"diagnostic_pending");
 assert.equal(await recoverRateLimitedEngines(env,providers,now),0);
});
