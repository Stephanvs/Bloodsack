import * as T from "three";

export function bagSurfaces() {
  const bloodIOR = 1.36;
  return {
    chrome: new T.MeshStandardMaterial({
      name: "Polished stainless fittings",
      color: 0xbec4c6,
      metalness: 1,
      roughness: 0.21,
    }),
    port: new T.MeshPhysicalMaterial({
      name: "Clear PVC tubing",
      color: 0xa2bdc3,
      ior: 1.52,
      roughness: 0.18,
      transparent: true,
      opacity: 0.42,
      depthWrite: false,
    }),
    collar: new T.MeshPhysicalMaterial({
      name: "Frosted port sleeves",
      color: 0xb6b9ad,
      ior: 1.49,
      roughness: 0.37,
    }),
    tube: new T.MeshPhysicalMaterial({
      name: "Blood in infusion line",
      color: 0x560411,
      ior: bloodIOR,
      roughness: 0.26,
    }),
    meniscus: new T.MeshPhysicalMaterial({
      name: "Blood meniscus",
      color: 0x7d0610,
      ior: bloodIOR,
      roughness: 0.17,
      side: T.DoubleSide,
    }),
  };
}

// One repeating noise field, sampled at different scales and directions.
// Keeping surface grain independent of the ward's RNG fixes prop placement.
const size = 256;
function noiseField() {
  let seed = 173;
  const grid = Float32Array.from(
    { length: size * size },
    () => (seed = (seed * 16807) % 2147483647) / 2147483647,
  );
  function noise(u, v, w, h = w) {
    const x = u * w,
      y = v * h;
    const i = Math.floor(x),
      j = Math.floor(y);
    const next = (i + 1) % w;
    const a = j * size,
      b = ((j + 1) % h) * size;
    const tx = T.MathUtils.smoothstep(x - i, 0, 1);
    const ty = T.MathUtils.smoothstep(y - j, 0, 1);
    return T.MathUtils.lerp(
      T.MathUtils.lerp(grid[a + i], grid[a + next], tx),
      T.MathUtils.lerp(grid[b + i], grid[b + next], tx),
      ty,
    );
  }
  // Sample the shared frequencies once when the ward is built. Each material
  // combines them with its own directional detail.
  const mottling = new Float32Array(grid.length);
  for (let i = 0; i < grid.length; i++) {
    const u = (i % size) / size,
      v = Math.floor(i / size) / size;
    mottling[i] =
      0.5 * noise(u, v, 5) + 0.32 * noise(u, v, 16) + 0.18 * noise(u, v, 48);
  }
  return { noise, grain: grid, mottling };
}

function texture(data, colorSpace = T.NoColorSpace) {
  const t = new T.DataTexture(data, size, size);
  t.colorSpace = colorSpace;
  t.wrapS = t.wrapT = T.RepeatWrapping;
  t.minFilter = T.LinearMipmapLinearFilter;
  t.magFilter = T.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return t;
}

// Red is height, green modulates perceptual roughness, blue masks bare metal.
// Only the separate albedo texture gets decoded from sRGB.
function finish({ grain, mottling }, sample) {
  const albedo = new Uint8ClampedArray(size * size * 4);
  const data = new Uint8ClampedArray(albedo.length);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size,
        v = y / size;
      const index = y * size + x;
      const [value, stain, height, roughness, metal = 0] = sample(
        u,
        v,
        grain[index],
        mottling[index],
      );
      const i = 4 * index;
      albedo[i] = 255 * value;
      albedo[i + 1] = 255 * value * (1 - 0.44 * stain);
      albedo[i + 2] = 255 * value * (1 - 0.7 * stain);
      data[i] = 255 * height;
      data[i + 1] = 255 * roughness;
      data[i + 2] = 255 * metal;
      albedo[i + 3] = data[i + 3] = 255;
    }
  }
  const channels = texture(new Uint8Array(data.buffer));
  return {
    map: texture(new Uint8Array(albedo.buffer), T.SRGBColorSpace),
    roughnessMap: channels,
    bumpMap: channels,
  };
}

export function wardSurfaces() {
  const detail = noiseField();
  const { noise } = detail;
  const smooth = T.MathUtils.smoothstep;
  const steel = finish(detail, (u, v, g, m) => {
    const line = noise(u, v, 4, 256);
    const oxide = smooth(m + 0.17 * g, 0.81, 0.89);
    return [
      0.9 + 0.07 * line - 0.46 * oxide,
      oxide,
      0.36 * line + 0.4 * oxide,
      0.23 + 0.13 * line + 0.57 * oxide,
      1 - oxide,
    ];
  });
  const enamel = finish(detail, (u, v, g, m) => {
    const chips = smooth(m + 0.2 * g, 0.83, 0.925);
    return [
      0.67 + 0.33 * m - 0.42 * chips,
      chips,
      0.6 + 0.19 * g - 0.52 * chips,
      0.48 + 0.39 * m + 0.2 * chips,
    ];
  });
  const plastic = finish(detail, (u, v, g, m) => {
    const yellowing = smooth(m, 0.32, 0.78);
    const scuff = smooth(noise(u, v, 8, 144) + 0.22 * g, 0.98, 1.16);
    return [
      0.86 + 0.08 * g - 0.14 * yellowing - 0.12 * scuff,
      0.25 * yellowing,
      0.37 + 0.29 * g - 0.25 * scuff,
      0.55 + 0.12 * g + 0.12 * yellowing + 0.21 * scuff,
    ];
  });
  const plaster = finish(detail, (u, v, g, m) => {
    const seep = smooth(m + 0.32 * noise(u, v, 83, 4), 0.68, 0.99);
    return [
      0.6 + 0.32 * g - 0.37 * seep,
      0.63 * seep,
      0.62 * g + 0.34 * m,
      0.85 + 0.15 * g,
    ];
  });
  const cotton = finish(detail, (u, v, g, m) => {
    const weave = Math.cos(128 * Math.PI * u) * Math.cos(128 * Math.PI * v);
    const soil = smooth(m, 0.46, 0.85);
    return [
      0.84 + 0.06 * weave - 0.36 * soil + 0.08 * g,
      0.46 * soil,
      0.48 + 0.4 * weave,
      0.91 + 0.08 * g,
    ];
  });
  const tile = finish(detail, (u, v, g, m) => {
    const wet = smooth(m + 0.045 * g, 0.5, 0.55);
    const speck = 0.23 * g + 0.22 * noise(u, v, 120);
    return [
      0.49 + speck - 0.15 * wet,
      0.32 * m,
      (1 - wet) * speck + 0.28 * wet,
      0.67 + 0.23 * g - 0.55 * wet,
    ];
  });
  for (const map of [tile.map, tile.bumpMap]) map.repeat.set(10 / 3, 4);
  const rubber = finish(detail, (u, v, g, m) => {
    // Abrasion polishes the raised stipple on tyres and cable jackets.
    const wear = smooth(m + 0.16 * noise(u, v, 9, 124), 0.54, 0.8);
    return [
      0.74 + 0.11 * g + 0.14 * wear,
      0.1 * m,
      (0.25 + 0.58 * g) * (1 - 0.62 * wear),
      0.88 + 0.12 * g - 0.3 * wear,
    ];
  });
  const paper = finish(detail, (u, v, g, m) => {
    const fibre = noise(u, v, 34, 212);
    const damp = smooth(m + 0.09 * g, 0.56, 0.73);
    const fold =
      1 -
      smooth(Math.abs(v - 0.5 - 0.01 * Math.sin(2 * Math.PI * u)), 0, 0.021);
    return [
      0.86 + 0.1 * fibre - 0.28 * damp - 0.11 * fold,
      0.45 * damp,
      0.36 * fibre + 0.17 * g + 0.43 * fold,
      0.91 + 0.09 * g - 0.25 * damp,
    ];
  });
  const glass = finish(detail, (u, v, g, m) => {
    // The clean patches keep sharp reflections. Dust collects at the bezel
    // and leaves vertical streaks where condensation has run down the pane.
    const edge = 1 - smooth(Math.min(u, v, 1 - u, 1 - v), 0, 0.14);
    const runs = noise(u, v, 94, 4);
    const dust = smooth(
      0.58 * m + 0.16 * runs + 0.09 * g + 0.28 * edge,
      0.29,
      0.89,
    );
    return [
      0.6 + 0.31 * dust + 0.09 * g,
      0.14 * dust,
      0.16 * runs + 0.32 * dust + 0.14 * g,
      0.24 + 0.66 * dust + 0.1 * g,
    ];
  });
  const diffuser = finish(detail, (u, v, g, m) => {
    const film = smooth(m + 0.22 * noise(u, v, 73, 5), 0.61, 0.92);
    return [
      0.99 + 0.01 * g - 0.21 * film,
      0.13 * film,
      0.18 * film + 0.36 * g,
      0.55 + 0.13 * g + 0.32 * film,
    ];
  });
  const residue = finish(detail, (u, v, g, m) => {
    // Thin, dried edges scatter more light than the pooled centre.
    const radius = Math.hypot(u - 0.5, v - 0.5);
    const pool = 1 - smooth(radius + 0.19 * (m - 0.5), 0.035, 0.31);
    return [
      0.72 + 0.24 * m - 0.18 * pool,
      0.12 * m,
      0.29 * g + 0.56 * pool,
      0.8 + 0.2 * g - 0.45 * pool,
    ];
  });
  const standard = (name, color, roughness, properties = {}) =>
    new T.MeshStandardMaterial({ name, color, roughness, ...properties });
  const fabric = (name, color) =>
    new T.MeshPhysicalMaterial({
      name,
      color,
      ...cotton,
      side: T.DoubleSide,
      roughness: 0.94,
      bumpScale: 0.13,
      sheen: 0.34,
      sheenColor: 0xbfc6bf,
      sheenRoughness: 0.73,
    });
  const lamp = (name, color, power, roughness) =>
    standard(name, 0x354042, roughness, {
      ...diffuser,
      bumpScale: 0.045,
      emissive: color,
      emissiveIntensity: power,
      emissiveMap: diffuser.map,
    });
  return {
    metal: standard("Pitted stainless steel", 0xc6cacc, 1, {
      ...steel,
      metalness: 1,
      metalnessMap: steel.roughnessMap,
      bumpScale: 0.09,
    }),
    dark: standard("Painted steel", 0x293737, 0.66, {
      ...enamel,
      bumpScale: 0.16,
    }),
    black: standard("Rubber", 0x1c2022, 0.9, { ...rubber, bumpScale: 0.16 }),
    white: standard("Aged ABS", 0xc4bcaa, 0.68, {
      ...plastic,
      bumpScale: 0.08,
    }),
    rust: standard("Iron oxide", 0x954a2f, 0.96, {
      ...plaster,
      bumpScale: 0.42,
    }),
    green: standard("Institutional enamel", 0x537a74, 0.59, {
      ...enamel,
      bumpScale: 0.2,
    }),
    wall: standard("Water-damaged plaster", 0x98998a, 0.95, {
      ...plaster,
      bumpScale: 0.33,
    }),
    panel: standard("Acoustic ceiling board", 0x888c81, 0.93, {
      ...plaster,
      bumpScale: 0.23,
    }),
    tile: standard("Powder coating", 0x79918b, 0.54, {
      ...enamel,
      bumpScale: 0.15,
    }),
    paper: standard("Paper", 0xd7cfb6, 0.96, { ...paper, bumpScale: 0.18 }),
    glass: standard("Monitor and door glass", 0x19282b, 0.42, {
      ...glass,
      bumpScale: 0.045,
    }),
    cloth: fabric("Bed linen", 0xa9aea0),
    linen: fabric("Privacy curtain", 0x9caea6),
    floor: standard("Wet terrazzo", 0x526460, 0.83, {
      ...tile,
      bumpScale: 0.18,
    }),
    dirt: standard("Dried splashes", 0x591e17, 0.8, {
      ...residue,
      bumpScale: 0.1,
      alphaTest: 0.45,
    }),
    red: lamp("Alarm and indicators", 0xff220f, 4.5, 0.39),
    fluor: lamp("Fluorescent tubes", 0xdeffff, 8, 0.45),
    pale: lamp("Frosted daylight panes", 0xbce7ff, 2.4, 0.73),
    screen: lamp("CRT phosphor", 0x64ffcd, 1.85, 0.32),
  };
}
