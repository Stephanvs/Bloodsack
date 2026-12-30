import * as T from "three";
import { COLS, ROWS, filmPoint } from "./pouch.js";

const width = 161,
  height = 193;

// Each interior vertex has four known neighbours. Differentiate the two
// grid directions directly, keeping the small ridges in the reflection.
function updateNormals({ position, normal }) {
  const p = position.array,
    n = normal.array;
  const stride = width * 3;
  for (let j = 0; j < height; j++)
    for (let i = 0; i < width; i++) {
      const k = j * stride + i * 3;
      const l = i ? k - 3 : k,
        r = i < width - 1 ? k + 3 : k;
      const b = j < height - 1 ? k + stride : k,
        t = j ? k - stride : k;
      const dx = p[r] - p[l],
        dy = p[r + 1] - p[l + 1],
        dz = p[r + 2] - p[l + 2];
      const ux = p[t] - p[b],
        uy = p[t + 1] - p[b + 1],
        uz = p[t + 2] - p[b + 2];
      n[k] = dy * uz - dz * uy;
      n[k + 1] = dz * ux - dx * uz;
      n[k + 2] = dx * uy - dy * ux;
    }
  normal.needsUpdate = true;
}

// Uniform Catmull-Rom interpolation through the control points. Keep the
// weights for each row and column so a drag doesn't allocate per vertex.
function spline(count, samples) {
  const weights = [];
  for (let i = 0; i < samples; i++) {
    const t = (i * (count - 1)) / (samples - 1);
    const j = Math.min(count - 2, Math.floor(t));
    const s = t - j,
      s2 = s * s,
      s3 = s2 * s;
    weights.push({
      a: Math.max(0, j - 1),
      b: j,
      c: j + 1,
      d: Math.min(count - 1, j + 2),
      wa: -0.5 * s + s2 - 0.5 * s3,
      wb: 1 - 2.5 * s2 + 1.5 * s3,
      wc: 0.5 * s + 2 * s2 - 1.5 * s3,
      wd: -0.5 * s2 + 0.5 * s3,
    });
  }
  return weights;
}
const across = spline(COLS, width),
  down = spline(ROWS, height);

function sheet(side, grid) {
  const geometry = new T.PlaneGeometry(1, 1, width - 1, height - 1);
  // A conservative bound covers the maximum reach of the grip.
  geometry.boundingSphere = new T.Sphere(new T.Vector3(0, -0.43, 0), 0.8);
  const { position, normal, uv } = geometry.attributes;
  const depth = new T.BufferAttribute(new Float32Array(position.count), 1);
  geometry.setAttribute("sheetDepth", depth);
  for (const a of [position, normal, depth]) a.setUsage(T.DynamicDrawUsage);
  const point = new T.Vector3();
  for (let i = 0; i < position.count; i++) {
    filmPoint(uv.getX(i), uv.getY(i), side, point).toArray(
      position.array,
      3 * i,
    );
  }
  const rest = position.array.slice();
  const columns = new Float32Array(COLS * 3),
    rows = new Float32Array(ROWS * width * 3);

  function deform() {
    for (let j = 0; j < ROWS; j++) {
      for (let i = 0; i < COLS; i++) {
        const n = grid[j * COLS + i];
        point.subVectors(n.p, n.rest).toArray(columns, 3 * i);
      }
      for (let i = 0; i < width; i++) {
        const { a, b, c, d, wa, wb, wc, wd } = across[i];
        const start = (j * width + i) * 3;
        for (let k = 0; k < 3; k++) {
          rows[start + k] =
            wa * columns[3 * a + k] +
            wb * columns[3 * b + k] +
            wc * columns[3 * c + k] +
            wd * columns[3 * d + k];
        }
      }
    }
    const stride = width * 3;
    for (let j = 0; j < height; j++) {
      const { a, b, c, d, wa, wb, wc, wd } = down[j];
      for (let k = 0; k < stride; k++) {
        position.array[j * stride + k] =
          rest[j * stride + k] +
          wa * rows[a * stride + k] +
          wb * rows[b * stride + k] +
          wc * rows[c * stride + k] +
          wd * rows[d * stride + k];
      }
    }
  }

  // Read the same moving surface for the meniscus and the lower fittings.
  function sample(u, v, out) {
    const x = u * (width - 1),
      y = (1 - v) * (height - 1);
    const i = Math.min(width - 2, Math.floor(x)),
      j = Math.min(height - 2, Math.floor(y));
    const start = (j * width + i) * 3;
    const p = position.array,
      tx = x - i,
      ty = y - j;
    for (let k = 0; k < 3; k++) {
      const a = start + k,
        b = a + width * 3;
      out.setComponent(
        k,
        (1 - ty) * ((1 - tx) * p[a] + tx * p[a + 3]) +
          ty * ((1 - tx) * p[b] + tx * p[b + 3]),
      );
    }
    return out;
  }

  return { geometry, position, rest, depth, deform, sample };
}

export function pouchGeometry(shell) {
  const front = sheet(1, shell.front),
    back = sheet(-1, shell.back);
  const faces = [back, front];
  const bounds = new T.Box3();
  const rear = new T.Vector3();
  // The control nodes meet at the perimeter, but the heat seal has width.
  // Ease both displacements together across it, keeping the embossed ribs.
  const weld = new Float32Array(front.position.count);
  const uv = front.geometry.attributes.uv;
  for (let i = 0; i < weld.length; i++) {
    const edge = Math.max(
      Math.abs(2 * uv.getX(i) - 1),
      Math.abs(2 * uv.getY(i) - 1),
    );
    weld[i] = T.MathUtils.smoothstep(edge, 0.8, 0.92);
  }
  function sample(u, v, t, out) {
    back.sample(u, v, rear);
    return front.sample(u, v, out).lerp(rear, 1 - t);
  }

  function update() {
    bounds.makeEmpty();
    for (const nodes of [shell.front, shell.back]) {
      for (const node of nodes) bounds.expandByPoint(node.p);
    }
    bounds.expandByScalar(0.012);
    front.deform();
    back.deform();
    const a = front.position.array,
      b = back.position.array;
    for (let i = 0; i < front.position.count; i++) {
      const z = 3 * i + 2;
      if (weld[i] > 0) {
        // The sheets have identical rest positions in X and Y.
        for (let j = z - 2; j < z; j++) {
          const correction = (a[j] - b[j]) * weld[i] * 0.5;
          a[j] -= correction;
          b[j] += correction;
        }
      }
      const mid = (a[z] + b[z]) * 0.5;
      const half = T.MathUtils.lerp(
        Math.max(0.0016, (a[z] - b[z]) * 0.5),
        front.rest[z],
        weld[i],
      );
      a[z] = mid + half;
      b[z] = mid - half;
      // The cut edge is closed. Keep a nonzero optical depth there
      // because its sign also identifies the sheet in the shader.
      const thickness = Math.max(0.0032, 2 * half);
      front.depth.array[i] = thickness;
      back.depth.array[i] = -thickness;
    }
    for (const face of faces) {
      face.depth.needsUpdate = face.position.needsUpdate = true;
      updateNormals(face.geometry.attributes);
    }
  }
  return { front: front.geometry, back: back.geometry, update, sample, bounds };
}
