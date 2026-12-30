import { test } from "node:test";
import assert from "node:assert/strict";
import { Vector3 } from "three";
import { pouch, COLS, ROWS, POUCH_STEP } from "./pouch.js";
import { pouchGeometry } from "./pouch-geometry.js";

const middle = (COLS * ROWS - 1) / 2;
const pin = (COLS - 1) / 2;

test("the grabbed patch moves before the filled bottom and rebounds on release", () => {
  const bag = pouch();
  const grip = bag.front[middle],
    bottom = bag.front[middle + COLS * ((ROWS - 1) / 2)];
  bag.grip(0.5, 0.5);
  for (let i = 0; i < 6; i++) bag.step(0.085, 0.075, 1, 17, 0);
  assert.ok(grip.p.x - grip.rest.x > 0.03);
  assert.ok(grip.p.y - grip.rest.y > 0.025);
  assert.ok(grip.p.z - grip.rest.z < -0.025);
  assert.ok(bottom.p.x < bottom.rest.x);
  assert.ok(bag.compression() > 0.005);
  for (let i = 0; i < 90; i++) bag.step(0.085, 0.075, 1, 0, 0);
  assert.ok(bottom.p.x > bottom.rest.x + 0.01);
  bag.step(0, 0, 0, 0, 0);
  assert.ok(grip.p.distanceTo(grip.rest) > 0.02);
  for (let i = 0; i < 2 / POUCH_STEP; i++) bag.step(0, 0, 0, 0, 0);
  for (const node of [...bag.front, ...bag.back])
    assert.ok(node.p.distanceTo(node.rest) < 0.0001);
});

test("reversals keep the hanger fixed, the panels apart and the seam sealed", () => {
  const bag = pouch();
  assert.ok(bag.restVolume > 0);
  const eye = bag.front[pin];
  const ports = bag.front.filter((n) => n.v === 0 && n.u >= 0.3 && n.u <= 0.7);
  const span = ports[0].rest.distanceTo(ports.at(-1).rest);
  for (let i = 0; i < 720; i++) {
    if (i % 60 === 0)
      bag.grip(0.5 + 0.47 * Math.sin(i), 0.5 + 0.45 * Math.cos(1.2 * i));
    bag.step(
      Math.sin(i * 0.18) > 0 ? 0.1 : -0.1,
      0.1 * Math.cos(i * 0.28),
      1.25,
      44 * Math.cos(i * 0.5),
      14 * Math.sin(i * 0.3),
    );
    assert.deepEqual(eye.p, eye.rest);
    assert.ok(Math.abs(bag.volume() / bag.restVolume - 1) < 0.01);
    assert.ok(Math.abs(ports[0].p.distanceTo(ports.at(-1).p) - span) < 0.0001);
    for (let k = 0; k < bag.front.length; k++) {
      const a = bag.front[k],
        b = bag.back[k];
      if (a.u === 0 || a.v === 0 || a.u === 1 || a.v === 1) assert.equal(a, b);
      else assert.ok(a.p.z > b.p.z);
    }
  }
});

test("the rendered film and liquid boundary follow the deformed cage", () => {
  const bag = pouch(),
    geo = pouchGeometry(bag);
  bag.grip(0.5, 0.5);
  for (let i = 0; i < 24; i++) bag.step(-0.07, 0.06, 1, 0, 0);
  geo.update();
  const p = new Vector3();
  for (const [grid, sheet, layer] of [
    [bag.front, geo.front, 1],
    [bag.back, geo.back, 0],
  ]) {
    assert.ok(geo.sample(0.5, 0.5, layer, p).distanceTo(grid[middle].p) < 1e-6);
    const { position, normal, sheetDepth } = sheet.attributes;
    for (let i = 0; i < position.count; i++) {
      assert.ok(geo.bounds.containsPoint(p.fromBufferAttribute(position, i)));
      assert.ok(p.fromBufferAttribute(normal, i).lengthSq() > 0);
      assert.ok(sheetDepth.getX(i) * (layer === 1 ? 1 : -1) > 0.003);
    }
  }
  const mid = bag.front[middle].p.clone().lerp(bag.back[middle].p, 0.5);
  assert.ok(geo.sample(0.5, 0.5, 0.5, p).distanceTo(mid) < 1e-6);
});

test("the heat seal stays joined under an off-centre pull", () => {
  const bag = pouch(),
    geo = pouchGeometry(bag);
  bag.grip(0.92, 0.69);
  for (let i = 0; i < 20; i++) bag.step(0.1, 0.08, 1.25, 28, -10);
  geo.update();
  const { position: front, uv } = geo.front.attributes;
  const back = geo.back.attributes.position;
  for (let i = 0; i < front.count; i++) {
    const u = uv.getX(i),
      v = uv.getY(i);
    const inset = Math.min(u, v, 1 - u, 1 - v);
    if (inset > 0.04) continue;
    assert.equal(front.getX(i), back.getX(i));
    assert.equal(front.getY(i), back.getY(i));
    if (inset === 0) assert.equal(front.getZ(i), back.getZ(i));
    else assert.ok(front.getZ(i) > back.getZ(i));
  }
});
