import { Vector3 } from "three";

// Rows run down from the eye. Both faces share the welded perimeter.
export const COLS = 11,
  ROWS = 17;
export const POUCH_STEP = 1 / 120;
const lastX = COLS - 1,
  lastY = ROWS - 1;

// Rest shape of the already filled, hanging bag in the pivot's local frame.
export function filmPoint(u, v, side, out) {
  const x = u * 2 - 1,
    y = v * 2 - 1;
  const ax = Math.abs(x),
    ay = Math.abs(y);
  const corner = Math.max(0, ax + ay - 1.79);
  const puff =
    (Math.max(0, 1 - (ax / 0.92) ** 3) * Math.max(0, 1 - (ay / 0.91) ** 4)) **
    0.59;
  const wrinkles =
    0.0025 * Math.sin(x * 24 + y * 6 + Math.sin(y * 11 + x * 7)) +
    0.0013 * Math.sin(52 * x + 11 * y + 3 * Math.cos(y * 5)) +
    0.0018 * Math.cos(y * 34 + x * 8 + Math.sin(x * 14));
  const edge = Math.max(ax, ay);
  const rib =
    Math.exp(-(((edge - 0.925) / 0.012) ** 2)) +
    0.7 * Math.exp(-(((edge - 0.98) / 0.009) ** 2));
  const z = Math.max(
    0.0016,
    0.002 +
      puff * (0.087 - 0.023 * y) +
      wrinkles * (0.16 + ax ** 3 + ay ** 4) +
      0.0015 * Math.sin(82 * ax) * ax ** 8 +
      0.0017 * rib,
  );
  return out.set(
    0.27 * x * (1 - 0.058 * y - 0.018 * Math.sin(y * 3) - corner * 0.51) +
      0.003 * Math.sin(y * 15 + x * 4),
    0.412 * y - 0.428 - 0.19 * corner * y + 0.013 * (1 - ax * ax) * y,
    edge === 1 ? 0 : side * z,
  );
}

// The attachment and rest-volume examples in Physika inspired this
// real-time position-based solver. Only displacements are interpolated
// onto the finer plastic, preserving its ribs and creases.
export function pouch() {
  const nodes = [],
    links = [],
    triangles = [];
  function panel(side, other) {
    const grid = [];
    for (let j = 0; j < ROWS; j++)
      for (let i = 0; i < COLS; i++) {
        const index = j * COLS + i;
        const seam = i === 0 || i === lastX || j === 0 || j === lastY;
        if (other && seam) {
          grid.push(other[index]);
          continue;
        }
        const u = i / lastX,
          v = 1 - j / lastY;
        const rest = filmPoint(u, v, side, new Vector3());
        // The dry shoulders are easier to move than the fluid-filled belly.
        const pinned = j === 0 && i === lastX / 2;
        const node = {
          rest,
          p: rest.clone(),
          prev: rest.clone(),
          gradient: new Vector3(),
          u,
          v,
          weight: pinned ? 0 : v > 0.76 ? 1.4 : 0.78,
          grip: 0,
        };
        grid.push(node);
        nodes.push(node);
      }
    function link(a, b, stiffness) {
      links.push({
        a,
        b,
        length: a.rest.distanceTo(b.rest),
        scale: stiffness / (a.weight + b.weight),
      });
    }
    for (let j = 0; j < ROWS; j++)
      for (let i = 0; i < COLS; i++) {
        const k = j * COLS + i;
        const a = grid[k],
          b = grid[k + 1],
          c = grid[k + COLS],
          d = grid[k + COLS + 1];
        // Structural links, longer bending links and diagonal shear links.
        if (i < lastX) link(a, b, 0.72);
        if (j < lastY) link(a, c, 0.72);
        if (i + 2 < COLS) link(a, grid[k + 2], 0.18);
        if (j + 2 < ROWS) link(a, grid[k + 2 * COLS], 0.18);
        if (other && a !== other[k]) link(a, other[k], 0.018);
        if (i === lastX || j === lastY) continue;
        link(a, d, 0.34);
        link(b, c, 0.34);
        if (side > 0) triangles.push(a, c, b, b, c, d);
        else triangles.push(a, b, c, b, d, c);
      }
    return grid;
  }
  const front = panel(1),
    back = panel(-1, front);
  const delta = new Vector3(),
    normal = new Vector3();
  // Signed tetrahedral volumes. On a closed mesh the volume gradient
  // at a vertex is the sum of its adjacent oriented area vectors / 3.
  function volume() {
    for (const n of nodes) n.gradient.setScalar(0);
    let sum = 0;
    for (let i = 0; i < triangles.length; i += 3) {
      const a = triangles[i],
        b = triangles[i + 1],
        c = triangles[i + 2];
      normal
        .subVectors(b.p, a.p)
        .cross(delta.subVectors(c.p, a.p))
        .multiplyScalar(1 / 6);
      sum += a.p.dot(normal);
      a.gradient.add(normal);
      b.gradient.add(normal);
      c.gradient.add(normal);
    }
    return sum;
  }
  const restVolume = volume();

  // The three ports are moulded into a single reinforced section of the
  // weld. Fit the centre of the bottom edge to a rigid line that can tilt.
  const strip = front.filter((n) => n.v === 0 && n.u >= 0.3 && n.u <= 0.7);
  const stripX = strip.reduce((sum, n) => sum + n.rest.x, 0) / strip.length;
  const center = new Vector3(),
    tangent = new Vector3();
  function reinforceStrip() {
    center.setScalar(0);
    for (const n of strip) center.add(n.p).sub(n.rest);
    center.multiplyScalar(1 / strip.length);
    tangent.subVectors(strip[strip.length - 1].p, strip[0].p).normalize();
    tangent.x -= 1;
    for (const n of strip) {
      n.p
        .copy(n.rest)
        .add(center)
        .addScaledVector(tangent, n.rest.x - stripX);
    }
  }

  function separatePanels() {
    for (let i = 0; i < front.length; i++) {
      const a = front[i],
        b = back[i];
      if (a === b) continue;
      const gap = 0.24 * (a.rest.z - b.rest.z);
      const overlap = gap - (a.p.z - b.p.z);
      if (overlap > 0) {
        a.p.z += overlap * 0.5;
        b.p.z -= overlap * 0.5;
      }
    }
  }

  let contactWeight = 0;
  function grip(u, v) {
    contactWeight = 0;
    for (const n of front) {
      const r2 = ((n.u - u) * 0.54) ** 2 + ((n.v - v) * 0.824) ** 2;
      n.grip = Math.exp(-r2 / (2 * 0.079 ** 2));
      contactWeight += n.grip * n.grip;
    }
  }

  // Measure the change in wall spacing over the contact patch. Moving
  // both walls together should not pump blood into the free surface.
  function compression() {
    if (!contactWeight) return 0;
    let squeezed = 0;
    for (let i = 0; i < front.length; i++) {
      const a = front[i],
        b = back[i];
      squeezed += a.grip * a.grip * (a.rest.z - b.rest.z - (a.p.z - b.p.z));
    }
    return Math.max(0, squeezed / contactWeight);
  }

  function step(x, y, pressure, angularAcceleration, pitchAcceleration) {
    const dt2 = POUCH_STEP ** 2;
    for (const n of nodes) {
      if (n.weight === 0) continue;
      const { p, prev, rest } = n;
      // Integrate in the swinging frame. The preloaded film pulls back
      // towards its hanging shape as the heavier lower corners lag.
      delta.subVectors(p, prev).multiplyScalar(0.905);
      prev.copy(p);
      p.add(delta).lerp(rest, dt2 * 165 * n.weight);
      p.x += dt2 * angularAcceleration * rest.y * 0.68;
      p.z -= dt2 * pitchAcceleration * rest.y * 0.55;
      if (n.grip > 0) {
        const pull = n.grip * pressure * 0.22;
        p.x += pull * (rest.x + x - p.x);
        p.y += pull * (rest.y + y - p.y);
        p.z += pull * (rest.z - 0.054 - p.z);
      }
    }

    for (let pass = 0; pass < 3; pass++) {
      for (const { a, b, length, scale } of links) {
        delta.subVectors(b.p, a.p);
        const dist = Math.max(delta.length(), 1e-8);
        delta.multiplyScalar(((dist - length) * scale) / dist);
        a.p.addScaledVector(delta, a.weight);
        b.p.addScaledVector(delta, -b.weight);
      }
      // A squeeze under the finger displaces the rest of the sealed bag.
      const deficit = restVolume - volume();
      let resistance = 0;
      for (const n of nodes) resistance += n.weight * n.gradient.lengthSq();
      const pressureCorrection = (0.8 * deficit) / Math.max(resistance, 1e-9);
      for (const n of nodes)
        n.p.addScaledVector(n.gradient, n.weight * pressureCorrection);
      reinforceStrip();
      separatePanels();
    }
  }
  return { front, back, grip, step, volume, restVolume, compression };
}
