import {
  WIDTH,
  DEPTH,
  METRES_PER_UNIT,
  BLOOD_DENSITY,
  bloodViscosity,
} from "./fluid.js";

const wall = (DEPTH - 1) * WIDTH;
const column = (x) => Math.round(((x - 0.045) / 0.91) * (WIDTH - 1));
const clamp = (x, a, b) => Math.max(a, Math.min(x, b));

// Approximate the mobile part of a bead as a gravity-driven thin film.
// The contact threshold and film thickness are visual estimates. Evaluate
// the apparent viscosity at the wall shear rate from the last velocity.
const filmWidth = 0.54 * METRES_PER_UNIT,
  filmHeight = 0.824 * METRES_PER_UNIT;
function drainage(bead) {
  if (bead.delay > 0 || bead.r <= 0.009) return 0;
  const mobile = Math.min(1, (bead.r - 0.009) / 0.009);
  const thickness = 0.065 * bead.r * filmWidth;
  const speed = Math.hypot(bead.vx * filmWidth, bead.vy * filmHeight);
  const nu = bloodViscosity((3 * speed) / thickness) / BLOOD_DENSITY;
  const fall = (mobile * 9.81 * thickness ** 2) / (3 * nu);
  return Math.min(0.09, fall / filmHeight);
}

// Wall particles exchange volume with the front row of the shallow-water grid.
// Express each bead's volume as the equivalent column height in mesh units.
export function droplets(pool) {
  const beads = [];
  let seed = 812;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const previous = Array.from({ length: WIDTH }, (_, i) =>
    pool.surface(wall + i),
  );
  function deposit(x, y, r, delay = 0) {
    const i = wall + column(x);
    const volume = 850 * r ** 3;
    if (
      beads.length >= 70 ||
      pool.height[i] < volume + 0.025 ||
      y <= pool.surface(i) ||
      y > 0.942
    )
      return;
    pool.height[i] -= volume;
    beads.push({ x, y, r, volume, delay, vx: 0, vy: 0 });
  }
  for (let i = 0; i < 32; i++)
    deposit(
      0.09 + 0.82 * random(),
      0.785 + 0.14 * random(),
      0.003 + 0.006 * random(),
      random() * 3,
    );
  deposit(0.31, 0.91, 0.016, 0.25);
  deposit(0.706, 0.871, 0.013, 1.3);
  deposit(0.577, 0.917, 0.014, 3.8);

  function splash(x) {
    for (const bead of beads) {
      const push = bead.x - x;
      bead.vx += push * 0.43;
      bead.vy -= 0.052 * (1 - Math.abs(push));
      bead.delay = 0;
    }
    for (let i = 0; i < 9; i++) {
      const u = clamp(x + (random() - 0.5) * 0.62, 0.08, 0.92);
      deposit(
        u,
        pool.surface(wall + column(u)) + 0.022 + random() * 0.133,
        0.004 + random() * 0.011,
        random() * 0.6,
      );
    }
  }

  function step(dt, lateral, trail) {
    // A receding crest leaves part of its volume on the inner plastic.
    for (let i = 2; i < WIDTH - 2; i++) {
      const h = pool.surface(wall + i);
      if (
        previous[i] - h > 0.003 &&
        random() < Math.min(0.4, (previous[i] - h) * 3)
      )
        deposit(
          0.045 + (0.91 * i) / (WIDTH - 1),
          previous[i],
          0.004 + 0.008 * random(),
        );
      previous[i] = h;
    }
    for (let i = beads.length - 1; i >= 0; i--) {
      const b = beads[i];
      b.delay -= dt;
      // Surface tension pins small beads. Coalescence can overcome it.
      const slip = drainage(b);
      const oldX = b.x,
        oldY = b.y;
      const response = 1 - Math.exp(-11 * dt);
      b.vx +=
        (slip * (1.55 * lateral + 0.055 * Math.sin(179 * b.y + 65 * b.x)) -
          b.vx) *
        response;
      b.vy += (slip - b.vy) * response;
      b.x = clamp(b.x + b.vx * dt, 0.066, 0.934);
      b.y = Math.min(0.94, b.y - b.vy * dt);
      if (b.vy > 0.003) trail(oldX, oldY, b.x, b.y, b.r);
      const cell = wall + column(b.x);
      if (b.y - b.r * 0.38 <= pool.surface(cell)) {
        pool.height[cell] += b.volume;
        beads.splice(i, 1);
        continue;
      }
      for (let j = 0; j < i; j++) {
        const a = beads[j];
        if ((a.x - b.x) ** 2 + ((a.y - b.y) * 1.53) ** 2 > (a.r + b.r) ** 2)
          continue;
        const ratio = b.volume / (a.volume + b.volume);
        for (const key of ["x", "y", "vx", "vy"])
          a[key] += (b[key] - a[key]) * ratio;
        a.volume += b.volume;
        a.r = Math.cbrt(a.volume / 850);
        a.delay = Math.min(a.delay, b.delay);
        beads.splice(i, 1);
        break;
      }
    }
  }
  return { beads, step, splash };
}

// A thickness map in pouch UV coordinates keeps streaks attached to the film
// as it twists. The shader lights the curved edges of the individual drops.
export function wetFilm(pool) {
  const particles = droplets(pool);
  const width = 512,
    height = 224;
  const data = new Uint8Array(width * height),
    residue = new Float32Array(data.length);
  function stamp(x, y, r, buffer, strength) {
    const cx = x * width,
      cy = ((y - 0.68) * height) / 0.28,
      radius = r * width;
    for (
      let j = Math.max(0, Math.floor(cy - radius));
      j <= Math.min(height - 1, cy + radius);
      j++
    ) {
      for (
        let i = Math.max(0, Math.floor(cx - radius));
        i <= Math.min(width - 1, cx + radius);
        i++
      ) {
        const f = 1 - ((i - cx) ** 2 + (j - cy) ** 2) / (radius * radius);
        if (f > 0)
          buffer[j * width + i] = Math.max(
            buffer[j * width + i],
            strength * Math.sqrt(f),
          );
      }
    }
  }
  function trail(x, y, u, v, r) {
    const n = Math.ceil(Math.hypot(u - x, (v - y) * 1.53) * width);
    for (let i = 0; i < n; i++)
      stamp(
        x + ((u - x) * i) / n,
        y + ((v - y) * i) / n,
        r * 0.53,
        residue,
        110,
      );
  }
  function update(dt, tilt) {
    const decay = Math.exp(-dt * 0.44);
    particles.step(dt, tilt, trail);
    for (let i = 0; i < data.length; i++) data[i] = residue[i] *= decay;
    for (const b of particles.beads) stamp(b.x, b.y, b.r, data, 255);
  }
  update(0, 0);
  return { data, width, height, update, splash: particles.splash };
}
