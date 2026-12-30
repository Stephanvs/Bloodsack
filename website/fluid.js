// A depth-averaged free surface. Each cell stores the liquid column above
// a moving floor (the volume displaced by the fingertip). Face velocities
// transport that volume; boundary faces stay at zero so the pouch is sealed.
export const WIDTH = 36,
  DEPTH = 12,
  STEP = 1 / 360;
// The enlarged mesh holds about 0.042 scene units³ up to the fill line.
// Scale it to the label's 450 mL. Height stays in mesh units for the film
// and droplets. All distances used for velocities and stresses are metres.
export const METRES_PER_UNIT = 0.22;
export const BLOOD_DENSITY = 1050; // kg/m³
const dx = (0.49 * METRES_PER_UNIT) / WIDTH,
  dz = (0.15 * METRES_PER_UNIT) / DEPTH;
const rest = 0.16, // active depth of the free-surface wave
  g = 9.81,
  dt = STEP / 2;
const waveSpeed = Math.sqrt(g * rest * METRES_PER_UNIT);
const angularFrequency = (Math.PI * waveSpeed) / (dx * WIDTH);
// Wetted area per unit volume parallel to each direction of flow.
const wallRatioX = 2 / (dz * DEPTH) + 1 / (rest * METRES_PER_UNIT),
  wallRatioZ = 2 / (dx * WIDTH) + 1 / (rest * METRES_PER_UNIT);
const clamp = (x, lo, hi) => Math.max(lo, Math.min(x, hi));

// Carreau whole-blood model, shear rate in s⁻¹, dynamic viscosity in Pa·s.
// Aali et al., eq. 4 and tables 1–2, doi:10.1016/j.heliyon.2024.e36930.
export function bloodViscosity(shearRate) {
  const low = 0.056,
    high = 0.00345,
    lambda = 3.313,
    n = 0.3568;
  return high + (low - high) * (1 + (lambda * shearRate) ** 2) ** ((n - 1) / 2);
}

export function fluid() {
  const size = WIDTH * DEPTH;
  const field = () => new Float64Array(size);
  const height = field().fill(rest),
    displaced = field(),
    level = field();
  let u = field(),
    w = field(),
    nextU = field(),
    nextW = field();
  const fluxX = field(),
    fluxZ = field();
  const xx = field(),
    zz = field(),
    xz = field();
  const viscosity = field(),
    wallSpeed = field();

  // On the staggered grid, normal strains live at cell centres and
  // tangential strain at corners. The symmetric strain rate excludes
  // rigid translation and rotation from the shear calculation.
  function stresses() {
    for (let i = 0; i < size; i++) {
      const right = i % WIDTH !== WIDTH - 1,
        front = i < size - WIDTH;
      xx[i] = ((right ? u[i + 1] : 0) - u[i]) / dx;
      zz[i] = ((front ? w[i + WIDTH] : 0) - w[i]) / dz;
      if (i % WIDTH !== 0 && i >= WIDTH) {
        xz[i] = (u[i] - u[i - WIDTH]) / dz + (w[i] - w[i - 1]) / dx;
      }
    }
    for (let i = 0; i < size; i++) {
      const right = i % WIDTH !== WIDTH - 1,
        front = i < size - WIDTH;
      const cross =
        0.25 *
        (xz[i] +
          (right ? xz[i + 1] : 0) +
          (front ? xz[i + WIDTH] : 0) +
          (right && front ? xz[i + WIDTH + 1] : 0));
      const rate = Math.sqrt(2 * (xx[i] ** 2 + zz[i] ** 2) + cross ** 2);
      const nu = bloodViscosity(rate) / BLOOD_DENSITY;
      viscosity[i] = nu;
      xx[i] *= 2 * nu;
      zz[i] *= 2 * nu;
      // Approximate the unresolved oscillating wall layer, ν/δ with
      // δ = sqrt(2ν/ω). Shear thinning reduces this loss during a strike.
      wallSpeed[i] = Math.sqrt(nu * angularFrequency * 0.5);
    }
    for (let i = WIDTH; i < size; i++) {
      if (i % WIDTH === 0) continue;
      xz[i] *=
        0.25 *
        (viscosity[i] +
          viscosity[i - 1] +
          viscosity[i - WIDTH] +
          viscosity[i - WIDTH - 1]);
    }
  }

  function accelerate(f, i, left, right, back, front, vx, vz, force, wallLoss) {
    const value = f[i];
    const advect =
      (vx * (vx > 0 ? value - f[left] : f[right] - value)) / dx +
      (vz * (vz > 0 ? value - f[back] : f[front] - value)) / dz;
    // The fitted linear and quadratic terms represent losses from the
    // flexible pouch and breaking waves, separate from viscous wall drag.
    const drag = (wallLoss + 1.65 + 6 * Math.abs(value)) * value;
    // Bound the outgoing flux even for simultaneous X and Z reversals.
    return clamp(value + dt * (force - advect - drag), -0.45, 0.45);
  }

  function step(ax, az, contactX, contactY, pressure) {
    const squeeze = 0.09 * pressure * clamp((0.88 - contactY) * 5, 0, 1);
    for (let i = 0; i < size; i++) {
      const x = ((i % WIDTH) + 0.5) / WIDTH - contactX;
      const z = 1 - (Math.floor(i / WIDTH) + 0.5) / DEPTH;
      displaced[i] = squeeze * Math.exp(-x * x * 39 - z * z * 3.2);
    }
    // Two fluid substeps resolve the smaller bag without changing the
    // time step of the hanger, grip or soft body.
    advance(ax, az);
    advance(ax, az);
  }

  function advance(ax, az) {
    for (let i = 0; i < size; i++)
      level[i] = (height[i] + displaced[i]) * METRES_PER_UNIT;
    stresses();
    for (let i = 0; i < size; i++) {
      const left = i % WIDTH === 0 ? i : i - 1,
        right = i % WIDTH === WIDTH - 1 ? i : i + 1;
      const back = i < WIDTH ? i : i - WIDTH,
        front = i >= size - WIDTH ? i : i + WIDTH;
      // u and w live on the left and rear faces of each cell.
      if (left !== i) {
        const cross =
          (w[i] + w[left] + (front === i ? 0 : w[front] + w[front - 1])) * 0.25;
        nextU[i] = accelerate(
          u,
          i,
          left,
          right,
          back,
          front,
          u[i],
          cross,
          ax -
            (g * (level[i] - level[left])) / dx +
            (xx[i] - xx[left]) / dx +
            ((front === i ? 0 : xz[front]) - xz[i]) / dz,
          0.5 * (wallSpeed[i] + wallSpeed[left]) * wallRatioX,
        );
        fluxX[i] = nextU[i] * height[nextU[i] > 0 ? left : i];
      }
      if (back !== i) {
        const cross =
          (u[i] + u[back] + (right === i ? 0 : u[right] + u[right - WIDTH])) *
          0.25;
        nextW[i] = accelerate(
          w,
          i,
          left,
          right,
          back,
          front,
          cross,
          w[i],
          az -
            (g * (level[i] - level[back])) / dz +
            (zz[i] - zz[back]) / dz +
            ((right === i ? 0 : xz[right]) - xz[i]) / dx,
          0.5 * (wallSpeed[i] + wallSpeed[back]) * wallRatioZ,
        );
        fluxZ[i] = nextW[i] * height[nextW[i] > 0 ? back : i];
      }
    }
    for (let i = 0; i < size; i++) {
      const outX = i % WIDTH === WIDTH - 1 ? 0 : fluxX[i + 1];
      const outZ = i >= size - WIDTH ? 0 : fluxZ[i + WIDTH];
      height[i] += dt * ((fluxX[i] - outX) / dx + (fluxZ[i] - outZ) / dz);
    }
    [u, nextU] = [nextU, u];
    [w, nextW] = [nextW, w];
  }

  function impulse(x, y, strength) {
    for (let i = 0; i < size; i++) {
      const lateral = (i % WIDTH) / WIDTH - x;
      const depth = Math.floor(i / WIDTH) / DEPTH;
      const speed =
        0.8 *
        waveSpeed *
        strength *
        Math.exp(-lateral * lateral * 19 - (1 - depth) ** 2 * 2.5);
      if (i % WIDTH !== 0) u[i] += speed * lateral * 4;
      if (i >= WIDTH) w[i] -= speed * (0.45 + 0.45 * y);
    }
  }

  function surface(i) {
    const x = ((2 * (i % WIDTH)) / (WIDTH - 1) - 1) * 0.91;
    return (
      0.753 +
      0.017 * x +
      0.026 * x ** 6 +
      (height[i] + displaced[i] - rest) / 0.824
    );
  }
  return { step, impulse, surface, height };
}
