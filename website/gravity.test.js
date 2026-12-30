import { test } from "node:test";
import assert from "node:assert/strict";
import { depthTilt, followGravity, screenGravity } from "./gravity.js";

test("portrait and both landscape orientations agree on which way the bag swings", () => {
  for (const [angle, beta, gamma] of [
    [0, 60, 0],
    [90, 0, -60],
    [270, 0, 60],
  ]) {
    const { roll, inclination } = screenGravity(beta, gamma, angle);
    assert.ok(Math.abs(roll) < 1e-8);
    assert.ok(Math.abs(inclination - Math.PI / 3) < 1e-8);
  }
  assert.ok(screenGravity(0, 30, 0).roll > 0);
  assert.ok(screenGravity(30, 0, 90).roll > 0);
  assert.ok(screenGravity(30, 0, 270).roll < 0);
});

test("depth tilt ignores hand tremor and takes the short path across the angle wrap", () => {
  const pitch = (from, to) =>
    depthTilt(
      screenGravity(from, 0, 0).inclination,
      screenGravity(to, 0, 0).inclination,
    );
  assert.ok(Math.abs(pitch(65, 66)) === 0);
  assert.ok(pitch(65, 40) > 0.15);
  assert.ok(pitch(65, 90) < -0.15);
  assert.ok(Math.abs(pitch(179, -179)) === 0);
  assert.ok(Math.abs(pitch(0, 140)) < 0.25);
});

test("depth impulses expire independently of tilt and the first pose after rotation is neutral", (t) => {
  globalThis.window = Object.assign(new EventTarget(), {
    isSecureContext: true,
    DeviceOrientationEvent: Event,
    DeviceMotionEvent: Event,
  });
  globalThis.screen = {
    orientation: Object.assign(new EventTarget(), { angle: 0 }),
  };
  globalThis.document = new EventTarget();
  t.after(() => {
    delete globalThis.window;
    delete globalThis.screen;
    delete globalThis.document;
  });
  t.mock.timers.enable({ apis: ["setTimeout"] });
  const motion = { matches: false };
  const rest = { roll: 0, pitch: 0, push: 0 };
  let target = rest;
  const reset = followGravity(new EventTarget(), motion, (value) => {
    target = value;
  });
  const orient = (beta, gamma) =>
    window.dispatchEvent(
      Object.assign(new Event("deviceorientation"), { beta, gamma }),
    );
  const push = (z) =>
    window.dispatchEvent(
      Object.assign(new Event("devicemotion"), { acceleration: { z } }),
    );

  const raw = (z) =>
    window.dispatchEvent(
      Object.assign(new Event("devicemotion"), {
        accelerationIncludingGravity: { x: 0, y: 0, z },
        interval: 16,
      }),
    );
  raw(9.81);
  assert.deepEqual(target, rest);
  raw(12.81);
  assert.ok(target.push > 0);
  reset();

  orient(60, 0);
  assert.deepEqual(target, rest);
  orient(35, 0);
  const tilted = target;
  assert.ok(tilted.pitch > 0);
  push(-4);
  assert.ok(target.push < 0);
  assert.equal(target.pitch, tilted.pitch);
  t.mock.timers.tick(150);
  assert.deepEqual(target, tilted);

  screen.orientation.angle = 90;
  screen.orientation.dispatchEvent(new Event("change"));
  orient(0, -38);
  assert.deepEqual(target, rest);
  orient(0, -63);
  assert.ok(target.pitch < 0);
  motion.matches = true;
  reset();
  orient(28, -74);
  push(6);
  assert.deepEqual(target, rest);
});
