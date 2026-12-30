import { test } from "node:test";
import assert from "node:assert/strict";
import { NoColorSpace, SRGBColorSpace } from "three";
import { bagSurfaces, wardSurfaces } from "./surfaces.js";

const surfaces = wardSurfaces();

test("the PVC and liquid interfaces have distinct dielectric responses", () => {
  const { chrome, port, collar, tube, meniscus } = bagSurfaces();
  for (const surface of [port, collar, tube, meniscus]) {
    assert.equal(surface.metalness, 0);
    assert.ok(surface.ior > 1);
  }
  assert.equal(meniscus.ior, tube.ior);
  assert.ok(meniscus.ior < port.ior);
  assert.ok(port.roughness < collar.roughness);
  assert.equal(chrome.metalness, 1);
});

test("all physical ward surfaces have colour, roughness and relief maps", () => {
  for (const material of Object.values(surfaces)) {
    assert.ok(material.isMeshStandardMaterial, material.name);
    assert.equal(material.map?.colorSpace, SRGBColorSpace, material.name);
    assert.ok(material.bumpMap && material.bumpScale > 0, material.name);
    assert.ok(material.roughnessMap, material.name);
    if (material.emissive.getHex() !== 0)
      assert.equal(
        material.emissiveMap?.colorSpace,
        SRGBColorSpace,
        material.name,
      );
    for (const data of [
      material.roughnessMap,
      material.bumpMap,
      material.metalnessMap,
    ]) {
      if (!data) continue;
      assert.equal(data.colorSpace, NoColorSpace, material.name);
      assert.ok(data.repeat.equals(material.map.repeat), material.name);
    }
  }
});

function roughnessRange(material) {
  const { data } = material.roughnessMap.image;
  let min = 1,
    max = 0;
  for (let i = 1; i < data.length; i += 4) {
    const roughness = (material.roughness * data[i]) / 255;
    min = Math.min(min, roughness);
    max = Math.max(max, roughness);
  }
  return [min, max];
}

test("clean glass reflects more sharply than dust, rubber and paper", () => {
  const [clean, dusty] = roughnessRange(surfaces.glass);
  assert.ok(clean < 0.18 && dusty > 0.32);
  for (const surface of [surfaces.black, surfaces.paper]) {
    const [min, max] = roughnessRange(surface);
    assert.ok(min > dusty && max > min);
    assert.equal(surface.metalness, 0);
  }
});

test("exposed steel reflects as metal and oxide is rougher and dielectric", () => {
  const { metal, rust, green, dark } = surfaces;
  const { data } = metal.metalnessMap.image;
  let bare = 0,
    oxidized = 0;
  for (let i = 0; i < data.length; i += 4) {
    const metallic = (metal.metalness * data[i + 2]) / 255;
    const roughness =
      (metal.roughness * metal.roughnessMap.image.data[i + 1]) / 255;
    if (metallic === 1) {
      assert.ok(roughness < 0.4);
      bare++;
    } else if (metallic === 0) {
      assert.ok(roughness > 0.72);
      oxidized++;
    }
  }
  assert.ok(bare > oxidized && oxidized > 0);
  for (const coating of [rust, green, dark]) assert.equal(coating.metalness, 0);
});

test("floor has glossy puddles and dry patches while cloth stays matte", () => {
  const { floor, linen, cloth } = surfaces;
  const [min, max] = roughnessRange(floor);
  assert.ok(min > 0 && min < 0.2 && max > 0.6);
  for (const fabric of [linen, cloth]) {
    assert.ok(fabric.sheen > 0);
    assert.ok(roughnessRange(fabric)[0] > max);
  }
});
