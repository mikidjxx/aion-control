import test from "node:test";
import assert from "node:assert/strict";
import {ENGINE25D, validateEngineParams, normalizeEngineParams} from "../src/control-panel.mjs";

test("parametri dialoghi/TTS sulla pagina motore con default sicuri", () => {
  const ids = ENGINE25D.parameters.map(p => p.id);
  for (const id of ["dialogue_mode", "dialogue_language", "tts_backend", "speech_bubbles"])
    assert.ok(ids.includes(id), id);
  const p = validateEngineParams({});
  assert.equal(p.dialogue_mode, "blip");
  assert.equal(p.dialogue_language, "it-en");
  assert.equal(p.tts_backend, "auto");
  assert.equal(p.speech_bubbles, "si");
});

test("valori dialoghi validi passano, invalidi rifiutati, vecchi job normalizzati", () => {
  const p = validateEngineParams({dialogue_mode: "voci", dialogue_language: "en",
                                  tts_backend: "piper", speech_bubbles: "no"});
  assert.equal(p.dialogue_mode, "voci");
  assert.equal(p.tts_backend, "piper");
  assert.throws(() => validateEngineParams({tts_backend: "cloud-a-pagamento"}), /Invalid tts_backend/);
  assert.throws(() => validateEngineParams({dialogue_language: "fr"}), /Invalid dialogue_language/);
  const old = normalizeEngineParams({title: "Vecchio job"});
  assert.equal(old.dialogue_mode, "blip");
  assert.equal(old.tts_backend, "auto");
});
