const rad = Math.PI / 180;
const limit = (x, deadZone, gain, max) =>
  Math.sign(x) * Math.min(max, Math.max(0, Math.abs(x) - deadZone) * gain);

// Project gravity onto the current screen axes. Inclination is measured
// around the horizontal screen axis, even in landscape.
function project(x, y, z, angle) {
  const c = Math.cos(angle * rad),
    s = Math.sin(angle * rad);
  const up = y * c - x * s;
  return {
    roll: limit(x * c + y * s, 0.025, 0.55, 0.23),
    inclination: Math.hypot(up, z) > 0.2 ? Math.atan2(up, z) : null,
  };
}

export function screenGravity(beta, gamma, angle) {
  const c = Math.cos(beta * rad);
  return project(
    Math.sin(gamma * rad) * c,
    Math.sin(beta * rad),
    Math.cos(gamma * rad) * c,
    angle,
  );
}

export function depthTilt(neutral, inclination) {
  const delta = neutral - inclination;
  return limit(Math.atan2(Math.sin(delta), Math.cos(delta)), 0.035, 0.57, 0.22);
}

export function followGravity(canvas, motion, onChange) {
  const sensors = [window.DeviceOrientationEvent, window.DeviceMotionEvent];
  if (!window.isSecureContext || !sensors.some(Boolean)) return;

  let neutral = null,
    oriented = false,
    gravityZ = null,
    pushTimer;
  let previous = { roll: 0, pitch: 0, push: 0 };
  const angle = () => screen.orientation?.angle ?? window.orientation ?? 0;
  const changed = (a, b) => (b === 0 ? a !== 0 : Math.abs(a - b) >= 0.003);
  function send(roll, pitch, push) {
    if (
      !changed(previous.roll, roll) &&
      !changed(previous.pitch, pitch) &&
      !changed(previous.push, push)
    )
      return;
    previous = { roll, pitch, push };
    onChange(previous);
  }
  function reset() {
    clearTimeout(pushTimer);
    neutral = null;
    gravityZ = null;
    oriented = false;
    send(0, 0, 0);
  }
  function tilt({ roll, inclination }) {
    neutral ??= inclination;
    const pitch = inclination === null ? 0 : depthTilt(neutral, inclination);
    // Keep diagonal swings within the same cone as a single-axis tilt.
    const scale = Math.max(1, Math.hypot(roll, pitch) / 0.23);
    send(roll / scale, pitch / scale, previous.push);
  }
  function orient({ beta, gamma }) {
    if (
      motion.matches ||
      document.hidden ||
      !Number.isFinite(beta) ||
      !Number.isFinite(gamma)
    )
      return;
    if (!oriented) neutral = null;
    oriented = true;
    tilt(screenGravity(beta, gamma, angle()));
  }
  function accelerate({
    acceleration,
    accelerationIncludingGravity: total,
    interval,
  }) {
    if (motion.matches || document.hidden) return;
    let pushZ = acceleration?.z;
    if (!Number.isFinite(pushZ) && Number.isFinite(total?.z)) {
      // Some phones only send the combined reading. Filter out the
      // slowly changing gravity component, keeping a short push or pull.
      gravityZ ??= total.z;
      const dt = interval >= 1 ? interval / 1000 : 1 / 60;
      gravityZ += (total.z - gravityZ) * (1 - Math.exp(-7 * dt));
      pushZ = total.z - gravityZ;
    }
    // Accelerometer-only devices can also supply the static gravity vector.
    if (
      !oriented &&
      total &&
      [total.x, total.y, total.z].every(Number.isFinite)
    ) {
      const x = total.x - (acceleration?.x ?? 0);
      const y = total.y - (acceleration?.y ?? 0);
      const z = total.z - pushZ;
      const length = Math.hypot(x, y, z);
      if (length > 5)
        tilt(project(-x / length, y / length, z / length, angle()));
    }
    // Positive Z points at the viewer. The hanging mass lags a push.
    if (!Number.isFinite(pushZ)) return;
    const push = limit(pushZ, 0.32, 0.085, 0.23);
    send(previous.roll, previous.pitch, push);
    clearTimeout(pushTimer);
    // Some devices stop reporting without a final zero sample.
    if (push)
      pushTimer = setTimeout(() => send(previous.roll, previous.pitch, 0), 120);
  }
  function listen() {
    window.addEventListener("deviceorientation", orient);
    window.addEventListener("devicemotion", accelerate);
    screen.orientation?.addEventListener?.("change", reset);
    window.addEventListener("orientationchange", reset);
    document.addEventListener("visibilitychange", reset);
  }
  // WebKit shares the motion and orientation permission. Request it
  // once, from the existing gesture on the bag.
  const sensor = sensors.find(
    (s) => typeof s?.requestPermission === "function",
  );
  if (!sensor) listen();
  else
    canvas.addEventListener("click", async function enable() {
      if (motion.matches) return;
      canvas.removeEventListener("click", enable);
      try {
        if ((await sensor.requestPermission()) === "granted") listen();
      } catch {
        // Touch and mouse manipulation remain available without sensors.
      }
    });
  return reset;
}
