import { test } from "node:test";
import assert from "node:assert/strict";
import { canvasPixelRatio, roomSamples } from "./antialias.js";

test("extra samples fit the desktop budget and respect high-density displays", () => {
  assert.equal(canvasPixelRatio(1440, 900, 1), 1.5);
  const ratio = canvasPixelRatio(1920, 1080, 1);
  assert.ok(ratio > 1 && 1920 * 1080 * ratio ** 2 <= 3_000_001);
  assert.equal(canvasPixelRatio(3840, 2160, 1), 1);
  assert.equal(canvasPixelRatio(390, 844, 3), 1.65);
  assert.equal(canvasPixelRatio(844, 390, 3), 1.65);
});

test("MSAA requires a matching sample count for colour and depth", () => {
  const formats = {
    hdr: [8, 4, 2],
    srgb: [8, 2],
    depth: [8, 4, 2],
  };
  const gl = {
    RGBA16F: "hdr",
    SRGB8_ALPHA8: "srgb",
    DEPTH_COMPONENT24: "depth",
    getInternalformatParameter: (_, format) => Int32Array.from(formats[format]),
  };
  assert.equal(roomSamples(gl, true), 4);
  assert.equal(roomSamples(gl, false), 2);
  formats.depth = [4];
  assert.equal(roomSamples(gl, false), 0);
  formats.hdr = [];
  assert.equal(roomSamples(gl, true), 0);
});
