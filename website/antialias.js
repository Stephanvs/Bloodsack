import * as T from "three";
import { FXAAPass } from "three/addons/postprocessing/FXAAPass.js";

// Extra shading samples on low-density screens smooth moving highlights as
// well as silhouettes. Limit the extra work to a three-megapixel canvas.
export function canvasPixelRatio(width, height, deviceRatio) {
  const supersample = Math.min(1.5, Math.sqrt(3_000_000 / (width * height)));
  return Math.min(1.65, Math.max(deviceRatio, supersample));
}

// MAX_SAMPLES alone doesn't guarantee that the colour and depth attachments
// support the same sample count, especially with half-float colour.
export function roomSamples(gl, hdr) {
  const counts = (format) =>
    gl.getInternalformatParameter(gl.RENDERBUFFER, format, gl.SAMPLES) ?? [];
  const color = counts(hdr ? gl.RGBA16F : gl.SRGB8_ALPHA8);
  const depth = counts(gl.DEPTH_COMPONENT24);
  return [4, 2].find((n) => color.includes(n) && depth.includes(n)) ?? 0;
}

// If either surface lacks MSAA, filter the combined, tone-mapped image.
// Blend in part of the result to retain the fine print on the pouch.
export function fallbackAA(renderer) {
  const pass = new FXAAPass();
  pass.renderToScreen = true;
  pass.material.setValues({
    depthTest: false,
    depthWrite: false,
    blending: T.CustomBlending,
    blendSrc: T.ConstantAlphaFactor,
    blendDst: T.OneMinusConstantAlphaFactor,
    blendAlpha: 0.5,
  });
  const frame = { texture: null };
  return {
    resize(width, height) {
      frame.texture?.dispose();
      frame.texture = new T.FramebufferTexture(width, height);
      frame.texture.minFilter = frame.texture.magFilter = T.LinearFilter;
      pass.setSize(width, height);
    },
    draw() {
      renderer.copyFramebufferToTexture(frame.texture);
      pass.render(renderer, null, frame);
    },
  };
}
