import { followGravity } from "./gravity.js";
import * as T from "three";
import { ward } from "./ward.js";
import { bloodBag } from "./bag.js";
import { optics } from "./optics.js";
import { canvasPixelRatio } from "./antialias.js";

const canvas = document.querySelector("canvas");

if (!canvas.getContext("webgl2", { antialias: true })) {
  document.body.classList.add("fallback");
} else start();

function start() {
  const renderer = new T.WebGLRenderer({ canvas, antialias: true });
  renderer.autoClear = false;
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.92;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const room = new T.Scene(),
    subject = new T.Scene();
  const camera = new T.PerspectiveCamera(60, 1, 0.04, 30);
  camera.position.set(0, 1.58, 4);
  const eye = camera.position.clone();
  const world = ward(room);
  const key = new T.PointLight(0xffeddb, 2.4, 3);
  key.position.set(-0.6, 2.4, 3.54);
  room.add(key);
  subject.add(key.clone(), new T.HemisphereLight(0xd5efff, 0x535960, 1.1));
  const rim = new T.PointLight(0xa6eaff, 4, 4);
  rim.position.set(1.7, 2.6, 2.3);
  subject.add(rim);

  const lens = optics(renderer, room, camera, world.floor);
  subject.environment = room.environment;
  const bag = bloodBag(subject, lens, key, rim);

  lens.prepare(subject);

  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let reduced = motion.matches;
  let visible = false,
    last = 0,
    time = 0,
    filmTime = 0,
    nextExposure = 0,
    settle = 0;
  let width = 0,
    height = 0;
  let gravity = { roll: 0, pitch: 0, push: 0 };
  // Follow the steady tilt only. Keep the centre of the pouch's depth
  // plane in frame while the nearer and farther parts of the ward shift.
  const viewTarget = new T.Vector3();
  function moveCamera(dt) {
    viewTarget.set(
      eye.x - 0.14 * gravity.roll,
      eye.y + 0.125 * gravity.pitch,
      eye.z,
    );
    if (camera.position.equals(viewTarget)) return false;
    camera.position.lerp(viewTarget, 1 - Math.exp(-7 * dt));
    if (camera.position.distanceToSquared(viewTarget) < 1e-9)
      camera.position.copy(viewTarget);
    camera.lookAt(eye.x, eye.y, bag.hanger.position.z);
    return true;
  }
  function resize() {
    // Safari can report temporary window dimensions during a gesture.
    // Use the layout box for projection, rendering and hit testing.
    const rect = hero.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const ratio = canvasPixelRatio(rect.width, rect.height, devicePixelRatio);
    if (
      width === rect.width &&
      height === rect.height &&
      renderer.getPixelRatio() === ratio
    )
      return;
    width = rect.width;
    height = rect.height;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    const portrait = camera.aspect <= 0.8;
    const distance = portrait
      ? Math.max(1.58, 0.85 / camera.aspect)
      : Math.max(1.16, 1.55 / camera.aspect);
    const x = portrait
      ? 0
      : Math.min(0.62, camera.aspect * (camera.aspect < 1.34 ? 0.258 : 0.222)) *
        distance;
    bag.hanger.position.set(
      x,
      3.8 - (portrait ? 0.123 * distance : 0),
      eye.z - distance,
    );
    camera.lookAt(eye.x, eye.y, bag.hanger.position.z);

    renderer.setDrawingBufferSize(width, height, ratio);
    renderer.getDrawingBufferSize(bag.resolution);
    // Three rounds the viewport but floors the buffer at fractional scales.
    renderer.setViewport(
      0,
      0,
      bag.resolution.x / ratio,
      bag.resolution.y / ratio,
    );
    lens.resize(width, height, distance);
    bag.update(0);
    lens.expose();
    lens.draw(subject);
    trackZone();
  }
  let pointer = null;
  let grabDepth = 0;
  const startPoint = new T.Vector2();
  const hero = canvas.parentElement;
  // Reserve only the projected pouch for direct manipulation. Safari decides
  // whether it owns a pan at touch start, before pointer capture can help.
  const touchZone = document.createElement("div");
  touchZone.className = "touch-zone";
  hero.append(touchZone);
  const bounds = new T.Box3(),
    corner = new T.Vector3();
  function trackZone() {
    bounds.makeEmpty();
    const { min: lo, max: hi } = bag.bounds;
    for (const x of [lo.x, hi.x])
      for (const y of [lo.y, hi.y])
        for (const z of [lo.z, hi.z]) {
          corner
            .set(x, y, z)
            .applyMatrix4(bag.pivot.matrixWorld)
            .project(camera);
          bounds.expandByPoint(corner);
        }
    const { min, max } = bounds;
    touchZone.style.transform = `translate(${((min.x + 1) * width) / 2}px,${((1 - max.y) * height) / 2}px)`;
    touchZone.style.width = ((max.x - min.x) * width) / 2 + "px";
    touchZone.style.height = ((max.y - min.y) * height) / 2 + "px";
  }
  resize();
  // Mobile browsers can evict offscreen WebGL resources while backgrounded.
  canvas.addEventListener("webglcontextrestored", () => {
    renderer.shadowMap.needsUpdate = true;
    lens.refreshProbe();
    subject.environment = room.environment;
    lens.prepare(subject);
    width = 0;
    resize();
  });
  new ResizeObserver(resize).observe(hero);
  addEventListener("resize", resize);
  const resetGravity = followGravity(touchZone, motion, (target) => {
    gravity = target;
    settle = Math.max(settle, 3);
  });
  touchZone.addEventListener("contextmenu", (e) => e.preventDefault());
  hero.addEventListener("pointerdown", (e) => {
    if (
      pointer !== null ||
      e.button !== 0 ||
      (e.target !== touchZone && e.target !== canvas)
    )
      return;
    const hit = bag.intersect(e, camera);
    if (!hit) return;
    pointer = e.pointerId;
    grabDepth = -camera.worldToLocal(hit.point).z;
    startPoint.set(e.clientX, e.clientY);
    touchZone.setPointerCapture(pointer);
    bag.press(hit.uv);
  });
  touchZone.addEventListener("pointermove", (e) => {
    if (e.pointerId !== pointer) return;
    const scale =
      (height * camera.projectionMatrix.elements[5]) / (2 * grabDepth);
    bag.move(
      (e.clientX - startPoint.x) / scale,
      (startPoint.y - e.clientY) / scale,
      e.pressure > 0 ? 0.75 + 0.5 * e.pressure : 1,
    );
  });
  function release(e) {
    if (
      pointer === null ||
      (e.pointerId !== undefined && e.pointerId !== pointer)
    )
      return;
    const id = pointer;
    pointer = null;
    if (touchZone.hasPointerCapture(id)) touchZone.releasePointerCapture(id);
    bag.release();
    settle = 5;
  }
  for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
    touchZone.addEventListener(name, release);
  window.addEventListener("blur", release);
  document.addEventListener("visibilitychange", (e) => {
    if (document.hidden) release(e);
  });

  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
  }).observe(canvas);
  renderer.setAnimationLoop((now) => {
    const dt = Math.min(0.08, (now - last) / 1000);
    last = now;
    if (!visible) return;
    // Sample the preference with the frame. The browser may already
    // report the new value before it dispatches a media change event.
    const motionChanged = reduced !== motion.matches;
    if (motionChanged) {
      reduced = motion.matches;
      resetGravity?.();
      camera.position.copy(eye);
      camera.quaternion.identity();
    }
    // The slow-moving room can run independently from the impact simulation.
    if (!reduced) time += dt;
    const simulate = pointer !== null || settle > 0;
    const tracking = simulate && !reduced && moveCamera(dt);
    const expose = motionChanged || (!reduced && now >= nextExposure);
    if (expose) {
      nextExposure = now + (tracking ? 40 : 80);
      world.update(time);
      lens.expose();
    }
    if (!reduced || simulate) filmTime += dt;
    if (!expose && !simulate) return;
    if (simulate) {
      bag.update(
        dt,
        gravity.roll,
        T.MathUtils.clamp(gravity.pitch + gravity.push, -0.26, 0.26),
      );
      settle -= dt;
    }
    bag.updateFilm(filmTime);
    filmTime = 0;
    lens.draw(subject);
    if (simulate) trackZone();
  });
}
