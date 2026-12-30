import { droplets } from "./droplets.js";
import { test } from "node:test";
import assert from "node:assert/strict";
import { bloodViscosity, fluid, STEP, WIDTH, DEPTH } from "./fluid.js";

const volume = (pool) => pool.height.reduce((a, b) => a + b, 0);
const deviation = (pool) =>
  Math.max(...pool.height.map((h) => Math.abs(h - 0.16)));

test("the blood model shear-thins within measured whole-blood intervals", () => {
  // Yoon et al., table 1, all 438 adults. Rate (s⁻¹), lower and upper
  // reference limits (mPa·s). doi:10.3343/alm.2025.0495
  const intervals = [
    [1, 20.83, 38.5],
    [5, 8.18, 13.74],
    [10, 6.03, 9.65],
    [50, 3.89, 5.9],
    [100, 3.82, 5.68],
    [150, 3.79, 5.6],
    [300, 3.74, 5.5],
    [1000, 3.69, 5.38],
  ];
  let previous = 1000 * bloodViscosity(0);
  assert.ok(Number.isFinite(previous));
  for (const [rate, low, high] of intervals) {
    const mu = 1000 * bloodViscosity(rate);
    assert.ok(mu >= low && mu <= high, `${mu} mPa·s at ${rate} s⁻¹`);
    assert.ok(mu < previous);
    previous = mu;
  }
});

test("a small wave crosses the 450 mL pouch and decays after release", () => {
  const pool = fluid();
  // Start the first standing-wave mode with its crest at the left wall.
  for (let i = 0; i < pool.height.length; i++) {
    const x = ((i % WIDTH) + 0.5) / WIDTH;
    pool.height[i] += 0.02 * Math.cos(Math.PI * x);
  }
  // At ~11 cm across and ~3.5 cm effective depth, L / sqrt(g h) ≈ 0.18 s.
  const slope = () => pool.height[0] - pool.height[WIDTH - 1];
  const initial = slope();
  for (let i = 0; i < 0.18 / STEP; i++) pool.step(0, 0, 0.5, 0.5, 0);
  assert.ok(slope() < -0.5 * initial && slope() > -initial);
  for (let i = 0; i < 2 / STEP; i++) pool.step(0, 0, 0.5, 0.5, 0);
  assert.ok(deviation(pool) < 0.001);
});

test("a sustained tilt settles to the slope set by gravity", () => {
  const pool = fluid();
  const acceleration = 1;
  for (let i = 0; i < 5 / STEP; i++) pool.step(acceleration, 0, 0.5, 0.5, 0);
  const span = (0.49 * (WIDTH - 1)) / WIDTH;
  const slope = (pool.height[WIDTH - 1] - pool.height[0]) / span;
  assert.ok(Math.abs(slope - acceleration / 9.81) < 0.001);
});

test("a squeeze displaces the surface and releasing it restores equilibrium", () => {
  const pool = fluid();
  const initial = volume(pool);
  const front = (DEPTH - 1) * WIDTH + Math.floor(WIDTH / 2);
  const rest = pool.surface(front);
  for (let i = 0; i < 2 / STEP; i++) pool.step(0, 0, 0.5, 0.5, 1);
  assert.ok(pool.surface(front) > rest + 0.01);
  assert.ok(pool.height[front] < 0.1);
  for (let i = 0; i < 5 / STEP; i++) pool.step(0, 0, 0.5, 0.5, 0);
  assert.ok(deviation(pool) < 0.0001);
  assert.ok(Math.abs(volume(pool) - initial) < 1e-9);
});

test("impacts produce waves across width and depth and combine with prior motion", () => {
  const pool = fluid();
  pool.impulse(0.28, 0.65, 0.86);
  for (let i = 0; i < 20; i++) pool.step(0, 0, 0.28, 0.65, 0);
  const back = pool.height[10],
    front = pool.height[(DEPTH - 1) * WIDTH + 10];
  assert.ok(Math.abs(front - back) > 0.001);
  assert.ok(Math.abs(back - pool.height[WIDTH - 10]) > 0.001);
  const other = fluid();
  for (const p of [pool, other]) {
    p.impulse(0.7, 0.5, 0.86);
    for (let i = 0; i < 24; i++) p.step(0, 0, 0.7, 0.5, 0);
  }
  assert.ok(Math.abs(pool.height[8] - other.height[8]) > 0.001);
});

test("repeated hits, drags and reversals conserve volume without drying cells", () => {
  const pool = fluid(),
    initial = volume(pool);
  for (let i = 0; i < 12 / STEP; i++) {
    const t = i * STEP,
      x = 0.5 + 0.46 * Math.sin(13 * t);
    if (i % 34 === 0) pool.impulse(x, 0.5, 0.86);
    pool.step(
      4 * Math.sin(8 * t),
      2 * Math.cos(17 * t),
      x,
      0.37,
      (i % 105) / 105,
    );
    if (i % 30 === 0) {
      assert.ok(Math.min(...pool.height) > 0);
      assert.ok(Math.abs(volume(pool) - initial) < 1e-9);
    }
  }
});

test("splashes, coalescence and draining conserve the combined volume", () => {
  const pool = fluid(),
    initial = volume(pool),
    film = droplets(pool);
  const combined = () =>
    volume(pool) + film.beads.reduce((sum, b) => sum + b.volume, 0);
  const adhered = volume(pool);
  for (let i = 0; i < 1200; i++) {
    if (i > 400 && i % 60 === 0) film.splash(0.5 + 0.32 * Math.sin(i));
    for (let j = 0; j < 6; j++) pool.step(0, 0, 0.5, 0.5, 0);
    film.step(1 / 60, 0.18 * Math.sin(i / 50), () => {});
    assert.ok(Math.abs(combined() - initial) < 1e-9);
    if (i === 400) assert.ok(volume(pool) > adhered);
  }
});
