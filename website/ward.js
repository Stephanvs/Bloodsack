import * as T from "three";
import { wardSurfaces } from "./surfaces.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

function monitorFlicker(line, halo) {
  const power = line.emissiveIntensity;
  const opacity = halo.material.opacity;
  let next = 1 + Math.random() * 3;
  let start = 0,
    duration = 1,
    dip = 0,
    paired = false;
  return (t) => {
    // A sudden voltage drop, occasionally followed by a second, then a long pause.
    while (t >= next) {
      start = next;
      duration = 0.18 + Math.random() * 0.16;
      dip = 0.16 + Math.random() * 0.3;
      paired = !paired && Math.random() < 0.22;
      const pause = paired
        ? 0.08 + Math.random() * 0.14
        : 1.4 + Math.random() * 4;
      next = start + duration + pause;
    }
    const recovery = T.MathUtils.smoothstep(t - start, 0.05, duration);
    const level = 1 - dip * (1 - recovery);
    line.emissiveIntensity = power * level;
    halo.material.opacity = opacity * level;
  };
}

export function ward(scene) {
  let seed = 845;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const pick = (a) => a[Math.floor(rand() * a.length)];
  function paint(size, draw) {
    const c = document.createElement("canvas");
    c.width = c.height = size;
    draw(c.getContext("2d"), size);
    const t = new T.CanvasTexture(c);
    t.colorSpace = T.SRGBColorSpace;
    t.wrapS = t.wrapT = T.RepeatWrapping;
    t.anisotropy = 4;
    return t;
  }
  const {
    metal,
    dark,
    black,
    white,
    rust,
    green,
    wall,
    panel,
    tile,
    paper,
    glass,
    cloth,
    linen,
    floor,
    dirt,
    red,
    fluor,
    pale,
    screen,
  } = wardSurfaces();
  // Width of one texture tile in ward units. Glass keeps the whole image
  // per pane so the dust follows the edges of the bezel.
  const fabricSpan = 1.25;
  const tileSize = new Map([
    [metal, 0.6],
    [black, 0.45],
    [dark, 0.85],
    [tile, 0.85],
    [green, 1.45],
    [white, 0.8],
    [rust, 0.75],
    [wall, 4.2],
    [panel, 1.7],
    [cloth, fabricSpan],
    [paper, 0.32],
    [pale, 1.2],
    [fluor, 0.65],
  ]);
  const groups = new Map();
  let localTransform = null;
  function put(geo, mat, x, y, z, rx = 0, ry = 0, rz = 0) {
    if (geo.index) geo = geo.toNonIndexed();
    geo.rotateX(rx);
    geo.rotateY(ry);
    geo.rotateZ(rz);
    geo.translate(x, y, z);
    if (localTransform) geo.applyMatrix4(localTransform);
    if (!groups.has(mat)) groups.set(mat, []);
    groups.get(mat).push(geo);
  }
  function box(m, x, y, z, w, h, d, rx = 0, ry = 0, rz = 0, bevel = 0) {
    const geo = bevel
      ? new RoundedBoxGeometry(w, h, d, 2, bevel)
      : new T.BoxGeometry(w, h, d);
    const { uv } = geo.attributes;
    const span = tileSize.get(m);
    if (span) {
      // Both box geometries lay out opposite face pairs in X, Y, Z order.
      // Keep the bevel UVs, scaling each face before rotation and batching.
      const pairs = [
        [d, h, z, y],
        [w, d, x, z],
        [w, h, x, y],
      ];
      for (let i = 0; i < uv.count; i++) {
        const [width, height, u, v] = pairs[Math.floor((3 * i) / uv.count)];
        const s = (u + (uv.getX(i) - 0.5) * width) / span;
        const t = (v + (uv.getY(i) - 0.5) * height) / span;
        // Brushed grain follows the long axis of each rail.
        if (m === metal && height > width) uv.setXY(i, t, -s);
        else uv.setXY(i, s, t);
      }
    } else if (m === glass && x < 0) {
      for (let i = 0; i < uv.count; i++) uv.setX(i, 1 - uv.getX(i));
    }
    put(geo, m, x, y, z, rx, ry, rz);
  }
  function wire(m, r, ...coords) {
    const curve = new T.CatmullRomCurve3(
      coords.map((p) => new T.Vector3(...p)),
    );
    const tube = new T.TubeGeometry(
      curve,
      Math.max(3, coords.length * 4),
      r,
      7,
      false,
    );
    // Keep a full wrap around the tube so the seam closes.
    const { uv } = tube.attributes;
    const repeats = curve.getLength() / (tileSize.get(m) ?? 1);
    for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * repeats);
    put(tube, m, 0, 0, 0);
  }
  const shadowFootprints = [];
  function light(c, power, x, y, z, range) {
    const l = new T.PointLight(c, power, range);
    l.position.set(x, y, z);
    scene.add(l);
    return l;
  }
  const haze = paint(128, (g) => {
    const gradient = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gradient.addColorStop(0, "white");
    gradient.addColorStop(0.28, "#ffffff50");
    gradient.addColorStop(1, "#ffffff00");
    g.fillStyle = gradient;
    g.fillRect(0, 0, 128, 128);
  });
  function glow(x, y, z, size, color, opacity) {
    const s = new T.Sprite(
      new T.SpriteMaterial({
        map: haze,
        color,
        blending: T.AdditiveBlending,
        transparent: true,
        opacity,
        depthWrite: false,
      }),
    );
    s.position.set(x, y, z);
    s.scale.set(size, size * 0.6, 1);
    scene.add(s);
    return s;
  }
  scene.background = new T.Color(0x080f12);
  scene.fog = new T.FogExp2(0x112025, 0.076);
  scene.add(new T.HemisphereLight(0xabc8ce, 0x546061, 0.35));
  box(floor, 0, -0.055, 0, 10, 0.1, 12);
  for (let i = -6; i <= 6; i += 0.75) {
    box(dark, 0, 0, i, 10, 0.002, 0.009);
    box(dark, i, 0, 0, 0.009, 0.002, 12);
  }
  box(black, 0, 4.21, 0, 10, 0.1, 12);
  for (let x = -4.5; x < 5; x++) {
    for (let z = -5.5; z < 6; z++) {
      if (rand() > 0.16)
        box(
          pick([panel, panel, wall, panel]),
          x,
          3.8,
          z,
          0.985,
          0.04,
          0.985,
          rand() < 0.05 ? 0.36 : 0,
        );
    }
    box(metal, x - 0.5, 3.76, 0, 0.025, 0.048, 12);
  }
  for (let z = -6; z <= 6; z++) box(metal, 0, 3.76, z, 10, 0.045, 0.02);
  for (const side of [-1, 1]) {
    box(wall, side * 5, 1.95, 0, 0.12, 4, 12);
    box(green, side * 4.92, 0.8, 0, 0.07, 1.6, 12);
    box(dark, side * 4.85, 1.04, 0, 0.1, 0.13, 12);
    box(wall, 0, 1.95, side * 6, 10, 4, 0.1);
    box(green, 0, 0.8, side * 5.91, 10, 1.6, 0.1);
    box(dark, 0, 1.04, side * 5.82, 10, 0.13, 0.09);
    for (let i = 0; i < 4; i++) {
      let x = side * (4.15 + i * 0.17);
      wire(i === 0 ? rust : metal, 0.055, [x, 3.5, -6], [x, 3.5, 6]);
    }
    for (let z of [-3.6, -0.6, 2.4]) {
      box(black, side * 4.87, 2.42, z, 0.1, 2.03, 2.54);
      for (let i = -1; i <= 1; i++)
        for (let j of [-1, 1]) {
          box(
            rand() < 0.18 ? dark : pale,
            side * 4.8,
            2.42 + j * 0.485,
            z + 0.821 * i,
            0.035,
            0.92,
            0.78,
          );
        }
      for (let i = 0; i < 15; i++)
        box(
          metal,
          side * 4.71,
          1.58 + 0.116 * i,
          z,
          0.14,
          0.026,
          2.48,
          rand() * 0.035,
          0,
          0.33,
        );
    }
  }
  for (let x of [-3.8, 0, 3.8]) {
    box(black, x, 1.43, -5.7, 2.24, 2.88, 0.18);
    for (const i of [-1, 1]) {
      const xx = x + i * 0.525;
      box(green, xx, 1.39, -5.56, 1.015, 2.73, 0.14);
      box(dark, xx, 1.89, -5.46, 0.65, 0.89, 0.06);
      box(glass, xx, 1.89, -5.42, 0.55, 0.78, 0.03);
      box(metal, xx, 0.32, -5.47, 1, 0.42, 0.04);
      box(metal, xx - i * 0.36, 1.16, -5.425, 0.054, 0.4, 0.066);
    }
  }
  for (let i = 0; i < 32; i++) {
    const x = rand() * 9 - 4.5,
      z = rand() * 9 - 5.8,
      h = rand() * 1.75 + 0.48;
    wire(
      black,
      0.012 + rand() * 0.013,
      [x, 3.83, z],
      [x + 0.26, 3.8 - h * 0.76, z - 0.1],
      [x + 0.5, 3.8 - h, z + 0.26],
      [x + rand() * 1.6, rand() < 0.6 ? 3.85 : 3.72 - h, z + 0.4],
    );
  }
  for (const [x, z, tilt] of [
    [-1.6, -2, 0.05],
    [1.35, -2.8, -0.08],
    [-3.4, 0.15, -0.31],
    [3.3, 0.24, 0.14],
    [0, 2.5, 0],
    [1, 5, 0],
  ]) {
    box(dark, x, 3.44, z, 2.06, 0.115, 0.49, 0, 0, tilt);
    for (const j of [-1, 1]) {
      box(
        x === -3.4 ? tile : fluor,
        x,
        3.365,
        z + j * 0.13,
        1.94,
        0.054,
        0.069,
        0,
        0,
        tilt,
        0.025,
      );
      wire(
        black,
        0.012,
        [x + j * 0.83, 3.47 + tilt * j * 0.83, z],
        [x + j * 0.83, 3.91, z],
      );
    }
  }
  const mainLight = light(0xc0faff, 19, 1.4, 3.03, -2.7, 8);
  mainLight.castShadow = true;
  mainLight.shadow.mapSize.set(1024, 1024);
  mainLight.shadow.bias = -0.0007;
  mainLight.shadow.normalBias = 0.018;
  light(0x94dce6, 12, -3.9, 2.65, 0.5, 6);
  light(0xc4faff, 10, 3.86, 2.7, 1.6, 6);
  light(0xff2712, 7, -0.1, 2.65, -5.06, 5);
  box(red, 0, 2.98, -5.65, 0.63, 0.094, 0.1);
  glow(0, 2.97, -5.45, 2.4, 0xff230d, 0.68);
  function bed(x, z) {
    box(dark, x, 0.61, z, 1.24, 0.135, 2.43);
    box(cloth, x, 0.78, z, 1.18, 0.27, 2.36, 0, 0, 0, 0.105);
    box(cloth, x, 0.96, z - 0.78, 0.87, 0.19, 0.53, 0.1, 0.18, 0, 0.09);
    for (const i of [-1, 1]) {
      for (const j of [-1, 1]) {
        const xx = x + i * 0.52,
          zz = z + j * 1.04;
        box(metal, xx, 0.39, zz, 0.07, 0.45, 0.07);
        put(
          new T.TorusGeometry(0.093, 0.042, 8, 18),
          black,
          xx,
          0.14,
          zz,
          0,
          1.57,
        );
      }
      const railX = x + i * 0.625;
      box(metal, railX, 0.66, z, 0.055, 0.058, 1.94, 0, 0, 0, 0.017);
      for (const end of [-1, 1]) {
        box(
          dark,
          railX,
          0.65,
          z + end * 0.86,
          0.09,
          0.12,
          0.16,
          0,
          0,
          0,
          0.018,
        );
      }
      for (let k = 0; k < 8; k++)
        box(metal, railX, 0.95, z - 0.76 + k * 0.218, 0.028, 0.59, 0.028);
      wire(
        metal,
        0.035,
        [x + i * 0.625, 0.64, z - 0.94],
        [x + i * 0.625, 1.23, z - 0.94],
        [x + i * 0.625, 1.24, z],
        [x + i * 0.625, 1.23, z + 0.94],
        [x + i * 0.625, 0.64, z + 0.94],
      );
      box(tile, x, 0.89, z + i * 1.21, 1.22, 0.55, 0.065, 0, 0, 0, 0.03);
      box(metal, x, 1.2, z + i * 1.21, 1.28, 0.045, 0.06);
    }
    const sheet = new T.PlaneGeometry(1.86, 1.42, 48, 38),
      p = sheet.attributes.position;
    for (let i = 0; i < p.count; i++) {
      let u = p.getX(i),
        v = p.getY(i);
      sheet.attributes.uv.setXY(i, u / fabricSpan, v / fabricSpan);
      p.setXYZ(
        i,
        Math.tanh(u * 1.8) * 0.72,
        0.99 -
          Math.max(0, Math.abs(u) - 0.56) * 1.5 +
          0.033 * Math.sin(u * 29 + v * 5) +
          0.043 * Math.cos(v * 17 + u * 5),
        v + 0.27,
      );
    }
    sheet.computeVertexNormals();
    put(sheet, cloth, x, 0, z);
  }
  function placeBed(x, z, angle = 0) {
    shadowFootprints.push([x, z, 0.82, 1.44, angle]);
    localTransform = new T.Matrix4().makeRotationY(angle).setPosition(x, 0, z);
    bed(0, 0);
    localTransform = null;
  }
  placeBed(-2.38, -1.7);
  placeBed(2.64, -2.42);
  placeBed(-1.14, 1.94, 1.96);
  placeBed(3.82, 3.14);
  // A ceiling track with an unhooked end. Folds widen and twist below
  // the rings, where the fabric no longer follows the rail.
  const drapes = [];
  function curtain(side, start, z, width) {
    const top = 2.92;
    const rings = 10;
    const railX = (u) => side * (start + u * width);
    wire(
      metal,
      0.024,
      [railX(-0.2), top, z],
      [railX(0.55), top, z],
      [railX(1.22), top, z],
    );
    for (const u of [-0.15, 1.15])
      wire(metal, 0.013, [railX(u), top, z], [railX(u), 3.79, z]);
    for (let i = 1; i <= rings; i++)
      put(
        new T.TorusGeometry(0.049, 0.007, 7, 18),
        metal,
        railX(i / rings),
        top - 0.025,
        z,
        0,
        Math.PI / 2,
      );
    const panel = new T.PlaneGeometry(1, 1, 160, 52);
    const { position, uv } = panel.attributes;
    for (let i = 0; i < position.count; i++) {
      const u = uv.getX(i),
        drop = 1 - uv.getY(i);
      uv.setXY(
        i,
        (side * u * width) / fabricSpan,
        ((1 - drop) * 2.58) / fabricSpan,
      );
      const loose = Math.max(0, 1 - 10 * u);
      const phase =
        u * rings * Math.PI * 2 + drop * (1.6 * Math.sin(8 * u) + 1.2);
      const folds =
        Math.sin(phase) +
        0.23 * Math.sin(phase * 2 + 0.6) +
        0.14 * Math.sin(phase * 0.5);
      const tear =
        0.45 * Math.exp(-3500 * (u - 0.19) ** 2) +
        0.32 * Math.exp(-1600 * (u - 0.24) ** 2);
      const hem =
        0.26 * Math.sin(4 * u + 1.4) + tear + 0.028 * Math.sin(131 * u);
      const x =
        railX(u) + side * (0.24 * Math.sin(drop * 3.4) - 0.21 * drop * (1 - u));
      const y =
        top -
        0.068 -
        drop * (2.58 - hem) -
        0.51 * loose ** 2 * (1 - drop) -
        0.038 * (1 - Math.cos(phase));
      position.setXYZ(
        i,
        x,
        y,
        z + (0.062 + 0.056 * drop) * folds + 0.18 * drop * Math.sin(9 * u),
      );
    }
    panel.translate(0, -top, -z);
    panel.computeVertexNormals();
    const fabric = new T.Mesh(panel, linen);
    fabric.position.set(0, top, z);
    fabric.castShadow = true;
    fabric.receiveShadow = true;
    scene.add(fabric);
    drapes.push(fabric);
  }
  curtain(1, 1.84, 1.32, 1.74);
  light(0xbde1e0, 3.9, 2.83, 2.35, 2.77, 3.6);
  light(0xc5e7ee, 4.7, -1.3, 2.13, 2.34, 3.5);
  curtain(-1, 1.63, 1.06, 1.74);
  const monitors = [];
  function cart(x, z, tilt) {
    shadowFootprints.push([x, z, 0.56, 0.52]);
    box(metal, x, 0.61, z, 0.78, 1.04, 0.63);
    for (let j = 0; j < 5; j++) {
      const offset = rand() * 0.39;
      box(tile, x, 0.24 + 0.19 * j, z + 0.06 + offset, 0.74, 0.165, 0.59);
      box(black, x, 0.25 + 0.19 * j, z + 0.37 + offset, 0.31, 0.033, 0.047);
    }
    box(dark, x, 1.17, z, 0.86, 0.06, 0.71);
    box(white, x, 1.55, z, 0.76, 0.62, 0.44, 0, 0, tilt, 0.055);
    box(black, x, 1.56, z + 0.213, 0.7, 0.53, 0.024, 0, 0, tilt);
    box(glass, x, 1.56, z + 0.224, 0.65, 0.48, 0.019, 0, 0, tilt, 0.008);
    for (let i = 0; i < 12; i++) {
      let u = x + rand() * 0.56 - 0.28;
      wire(
        metal,
        0.003,
        [x + 0.07, 1.58, z + 0.24],
        [u, 1.5 + rand() * 0.2, z + 0.24],
        [u + 0.04, 1.34 + rand() * 0.44, z + 0.24],
      );
    }
    box(red, x + 0.25, 1.295, z + 0.245, 0.035, 0.014, 0.01);
    if (x > 0) {
      const line = screen.clone();
      box(line, x, 1.51, z + 0.249, 0.58, 0.006, 0.003);
      const halo = glow(x, 1.52, z + 0.25, 0.84, 0x5affdf, 0.19);
      monitors.push(monitorFlicker(line, halo));
    }
    wire(
      black,
      0.017,
      [x + 0.34, 1.49, z],
      [x + 0.56, 0.61, z + 0.3],
      [x + 0.68, 0.035, z + 0.53],
      [x + 1, 0.03, z + 0.3],
    );
  }
  cart(-1.19, -0.22, 0.05);
  cart(2.42, 0.4, -0.067);
  cart(3.9, -4.7, 0.04);
  for (let i = 0; i < 550; i++) {
    const x = rand() * 9.7 - 4.85,
      z = rand() * 10 - 5.4,
      s = rand() ** 3;
    box(
      pick([dark, wall, metal, paper, paper, green]),
      x,
      0.015 + i * 0.000023,
      z,
      0.03 + 0.22 * s,
      0.004 + rand() ** 5 * 0.09,
      0.03 + 0.29 * s,
      0.12 * rand(),
      rand() * 6,
      0.11 * rand(),
    );
  }
  for (let i = 0; i < 24; i++) {
    const x = rand() * 7 - 3.5,
      z = rand() * 7 - 4;
    wire(
      black,
      0.012,
      ...Array.from({ length: 7 }, () => [
        x + rand() * 2,
        0.046,
        z + rand() * 2,
      ]),
    );
  }
  for (let i = 0; i < 9; i++) {
    const x = rand() * 8 - 4,
      z = rand() * 7 - 5;
    box(
      pick([white, rust, green]),
      x,
      0.14,
      z,
      1.35,
      0.034,
      0.53,
      rand() * 0.34,
      rand() * 6,
      rand() * 0.3,
    );
  }
  // Storage along the wall behind the visitor, with doors torn off their hinges.
  for (const x of [-4, -2.9, -1.8, 2.4, 3.5]) {
    shadowFootprints.push([x, 5.48, 0.67, 0.59]);
    box(dark, x, 1.16, 5.78, 1.04, 2.32, 0.08);
    for (const side of [-1, 1])
      box(tile, x + side * 0.51, 1.16, 5.53, 0.04, 2.32, 0.56);
    for (let row = 0; row < 6; row++) {
      const y = 0.18 + 0.41 * row;
      box(metal, x, y, 5.5, 1.06, 0.044, 0.58);
      for (let j = 0; j < 6; j++) {
        const h = 0.085 + rand() * 0.16,
          u = x + rand() * 0.84 - 0.42;
        put(
          new T.CylinderGeometry(0.048, 0.051, h, 12),
          pick([white, green, rust]),
          u,
          y + 0.025 + h / 2,
          5.32 + rand() * 0.3,
        );
      }
    }
    box(green, x - 0.21, 1.14, 5.09, 0.5, 2.27, 0.04, 0, 0.92, 0.035);
  }
  // Inspection lights on the rear cabinets are visible in curved surfaces,
  // even when the light sources themselves are outside the camera frustum.
  for (const x of [-1.88, 2.38]) {
    box(dark, x, 1.96, 4.96, 0.41, 2.18, 0.08);
    for (const dx of [-0.094, 0.094]) {
      box(fluor, x + dx, 1.96, 4.89, 0.104, 2.09, 0.065, 0, 0, 0, 0.03);
    }
    for (const y of [1.32, 2.19, 2.77])
      box(metal, x, y, 4.84, 0.39, 0.042, 0.043);
  }
  light(0x9caebe, 6, 0, 3.1, 4.78, 5);
  // Bent infusion stands and tubing by the beds.
  for (const [x, z] of [
    [-1.42, -2.7],
    [1.68, -3.45],
    [3.1, 2.05],
    [-2.8, 2.3],
  ]) {
    wire(metal, 0.022, [x, 0.14, z], [x, 2.22, z]);
    wire(
      metal,
      0.014,
      [x - 0.31, 2.19, z],
      [x - 0.25, 2.28, z],
      [x + 0.25, 2.28, z],
      [x + 0.31, 2.19, z],
    );
    for (let i = 0; i < 5; i++) {
      const a = i * 1.257,
        xx = x + Math.sin(a) * 0.32,
        zz = z + Math.cos(a) * 0.32;
      wire(metal, 0.018, [x, 0.14, z], [xx, 0.064, zz]);
      put(new T.TorusGeometry(0.042, 0.018, 6, 12), black, xx, 0.057, zz, 0, a);
    }
    wire(
      black,
      0.008,
      [x + 0.22, 2.25, z],
      [x + 0.1, 0.63, z + 0.1],
      [x - 0.14, 0.51, z - 0.22],
      [x - 0.23, 1.3, z - 0.32],
    );
  }
  // Pooling grime and contact shadows underneath the heavier equipment.
  dirt.alphaMap = paint(256, (g, n) => {
    g.fillStyle = "#fff";
    for (let i = 0; i < 1350; i++) {
      const a = rand() * 6.28,
        r = rand() ** 3 * 118;
      g.beginPath();
      g.ellipse(
        128 + Math.cos(a) * r,
        128 + Math.sin(a) * r,
        0.6 + rand() * Math.max(1, 28 - r),
        1 + rand() * 3,
        a,
        0,
        6.29,
      );
      g.fill();
    }
  });
  dirt.alphaMap.colorSpace = T.NoColorSpace;
  for (let i = 0; i < 18; i++)
    put(
      new T.PlaneGeometry(rand() * 2 + 0.7, rand() * 3),
      dirt,
      rand() * 8 - 4,
      0.004 + i * 0.0002,
      rand() * 9 - 4.5,
      -Math.PI / 2,
      rand() * 6,
    );
  const shade = new T.MeshBasicMaterial({
    name: "Equipment contact shadows",
    map: haze,
    color: 0x000000,
    transparent: true,
    opacity: 0.88,
    depthWrite: false,
  });
  for (const [x, z, w, d, angle = 0] of shadowFootprints)
    put(
      new T.PlaneGeometry(w * 4.4, d * 4.5),
      shade,
      x,
      0.009,
      z,
      -Math.PI / 2,
      angle,
    );
  const motes = new T.BufferGeometry(),
    dust = [];
  for (let i = 0; i < 750; i++)
    dust.push(rand() * 9 - 4.5, rand() * 3.5, rand() * 11 - 5.5);
  motes.setAttribute("position", new T.Float32BufferAttribute(dust, 3));
  const particles = new T.Points(
    motes,
    new T.PointsMaterial({
      color: 0xb8ceca,
      transparent: true,
      opacity: 0.23,
      size: 0.008,
      depthWrite: false,
    }),
  );
  scene.add(particles);

  let floorMesh;
  for (const [m, parts] of groups) {
    const mesh = new T.Mesh(mergeGeometries(parts), m);
    parts.length = 0;
    if (m === floor) floorMesh = mesh;
    mesh.castShadow =
      m !== shade && m !== floor && m !== dirt && m.emissive.getHex() === 0;
    mesh.receiveShadow = true;
    scene.add(mesh);
  }
  return {
    floor: floorMesh,
    update(t) {
      // Let the loose hem move in the draft while the rings stay fixed.
      for (const [index, drape] of drapes.entries()) {
        const angle =
          0.018 * Math.sin(0.94 * t + index * 2) + 0.007 * Math.sin(1.7 * t);
        drape.rotation.x = angle;
      }
      particles.position.set(
        0.13 * Math.sin(t * 0.25),
        0.11 * Math.sin(t * 0.48),
        0,
      );
      const f = Math.sin(1.74 * t) > 0.97 && Math.sin(16 * t) > 0.2 ? 0.65 : 1;
      mainLight.intensity = 19 * f;
      fluor.emissiveIntensity = 8 * f;
      for (const flicker of monitors) flicker(t);
    },
  };
}
