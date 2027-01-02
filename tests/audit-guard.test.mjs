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
