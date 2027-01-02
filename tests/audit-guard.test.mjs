import test from "node:test";
import assert from "node:assert/strict";
import { autorizzaChiamata, canonico, guardCommerciale }
  from "../src/audit-guard.mjs";

test("guard sito fail-closed: vietati, kaggle, sconosciuti", () => {
  assert.equal(canonico("hf-zerogpu-wan"), "hf-zerogpu");
  assert.equal(guardCommerciale("modal-starter").ok, false);
  assert.equal(guardCommerciale("oracle-arm").ok, false);
  assert.equal(guardCommerciale("kaggle-cpu").ok, false);
  assert.equal(guardCommerciale("kaggle-cpu", { uso: "test-interno" }).ok, true);
  assert.equal(guardCommerciale("nodo-mai-visto").ok, false);
  assert.equal(guardCommerciale("google-flow-manuale").ok, false);
  assert.equal(guardCommerciale("clod-free").ok, false);
  assert.equal(guardCommerciale("clod-free",
    { dirittiConfermati: true }).ok, true);
});

test("autorizzaChiamata: tetto pool ZeroGPU condiviso 300s", () => {
  assert.equal(autorizzaChiamata("hf-zerogpu", { quantita: 156 }).ok, true);
  assert.equal(autorizzaChiamata("hf-zerogpu", { quantita: 301 }).ok, false);
  assert.equal(autorizzaChiamata("hf-zerogpu", { quantita: 0 }).ok, false);
  assert.equal(autorizzaChiamata("groq", { quantita: 1 }).ok, true);
});

import { autorizzaUrl, fetchGuardato, nodoDaUrl } from "../src/audit-guard.mjs";

test("host esterni: modal/agnes/sconosciuti bloccati prima della rete", async () => {
  assert.equal(nodoDaUrl("https://mikidjxx--aion-studio.modal.run"), "modal");
  assert.equal(nodoDaUrl("https://apihub.agnes-ai.com/v1/videos"), "agnes");
  assert.equal(nodoDaUrl("https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space/x"), "hf-zerogpu");
  assert.equal(nodoDaUrl("https://huggingface.co/api/spaces/zero-gpu/quota"), "hf-zerogpu");
  assert.equal(autorizzaUrl("https://freeapi.pro/api/ptv").ok, false);
  assert.equal(autorizzaUrl("https://api.sogni.ai/v1").ok, false);
  assert.equal(autorizzaUrl("https://aihorde.net/api/v2/generate/").ok, false);
  assert.equal(autorizzaUrl("https://example.com/x").ok, false);
  assert.equal(autorizzaUrl("https://api.groq.com/openai/v1/chat").ok, true);
  let called = 0;
  const guarded = fetchGuardato(async () => { called++; return { ok: true }; });
  await assert.rejects(guarded("https://mikidjxx--aion-studio.modal.run", {}),
    /audit_guard_blocked/);
  await assert.rejects(guarded("https://apihub.agnes-ai.com/v1/videos", {}),
    /audit_guard_blocked/);
  await assert.rejects(guarded("https://sconosciuto.example/x", {}),
    /audit_guard_blocked/);
  assert.equal(called, 0);
  const ok = await guarded("https://huggingface.co/api/spaces/zero-gpu/quota", {});
  assert.equal(ok.ok, true);
  assert.equal(called, 1);
  assert.equal(fetchGuardato(guarded), guarded);
});
