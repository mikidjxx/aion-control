import test from "node:test";
import assert from "node:assert/strict";
import { ENGINE25D, validateEngineParams, normalizeEngineParams } from "../src/control-panel.mjs";

test("visual_style 3D cartoon selezionabile dalla pagina engine, default 3d-cartoon", () => {
  const spec = ENGINE25D.parameters.find((p) => p.id === "visual_style");
  assert.ok(spec, "parametro visual_style presente");
  assert.equal(spec.type, "choice");
  assert.deepEqual(spec.options, ["aion-rubber-hose", "classico-animato-aion", "3d-cartoon", "3d-cartoon-blender", "2.5d-classico"]);
  assert.equal(spec.default, "aion-rubber-hose");
  assert.equal(validateEngineParams({}).visual_style, "aion-rubber-hose");
  assert.equal(validateEngineParams({ visual_style: "3d-cartoon-blender" }).visual_style,
    "3d-cartoon-blender");
  assert.equal(validateEngineParams({ visual_style: "2.5d-classico" }).visual_style,
    "2.5d-classico");
  assert.throws(() => validateEngineParams({ visual_style: "pixar" }), /Invalid visual_style/);
  // Job vecchi senza il campo: normalizzati al default, mai un crash in coda.
  assert.equal(normalizeEngineParams({ title: "vecchio" }).visual_style, "aion-rubber-hose");
  assert.equal(normalizeEngineParams({ visual_style: "rotto" }).visual_style, "aion-rubber-hose");
});
