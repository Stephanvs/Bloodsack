// Temporary 2D WebGPU painter for the browser-host experiment. Replace this module with engine/wgpu.
// It shows shapes and placeholder sprites; it does not pretend to implement gpu.Driver.
const shader = `
struct Item { rect: vec4f, color: vec4f, misc: vec4f }
@group(0) @binding(0) var<storage, read> items: array<Item>;
struct Out { @builtin(position) pos: vec4f, @location(0) uv: vec2f, @location(1) color: vec4f, @location(2) @interpolate(flat) round: f32 }
@vertex fn vertex(@builtin(vertex_index) v: u32, @builtin(instance_index) i: u32) -> Out {
  let corners = array<vec2f,6>(vec2f(-.5,-.5),vec2f(.5,-.5),vec2f(-.5,.5),vec2f(-.5,.5),vec2f(.5,-.5),vec2f(.5,.5));
  let a = items[i]; let uv = corners[v]; let p = uv * a.rect.zw;
  let c = cos(a.misc.x); let s = sin(a.misc.x);
  let pixel = a.rect.xy + vec2f(c*p.x-s*p.y,s*p.x+c*p.y);
  var out: Out; out.pos = vec4f(pixel.x/a.misc.z*2.-1.,1.-pixel.y/a.misc.w*2.,0.,1.);
  out.uv=uv; out.color=a.color; out.round=a.misc.y; return out;
}
@fragment fn fragment(in: Out) -> @location(0) vec4f {
  if in.round > .5 && dot(in.uv,in.uv) > .25 { discard; }
  return vec4f(pow(max(in.color.rgb,vec3f(0.)),vec3f(1./2.2)),in.color.a);
}`;

export class Simple2D {
  static async open(canvas) {
    if (!navigator.gpu) throw Error('This game needs a browser with WebGPU');
    const adapter = await navigator.gpu.requestAdapter();
    if (!adapter) throw Error('No WebGPU adapter is available');
    const device = await adapter.requestDevice();
    const module = device.createShaderModule({ code: shader });
    const info = await module.getCompilationInfo();
    const errors = info.messages.filter(x => x.type === 'error');
    if (errors.length) throw Error(errors.map(x => x.message).join('\n'));
    const format = navigator.gpu.getPreferredCanvasFormat();
    const context = canvas.getContext('webgpu');
    context.configure({ device, format, alphaMode: 'opaque' });
    const pipeline = device.createRenderPipeline({ layout: 'auto', vertex: { module, entryPoint: 'vertex' }, fragment: { module, entryPoint: 'fragment', targets: [{ format, blend: { color: { srcFactor: 'src-alpha', dstFactor: 'one-minus-src-alpha' }, alpha: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' } } }] }, primitive: { topology: 'triangle-list' } });
    const painter = new Simple2D();
    Object.assign(painter, { canvas, adapter, device, context, pipeline, capacity: 0, errors: [] });
    device.addEventListener('uncapturederror', e => painter.errors.push(e.error.message));
    device.lost.then(info => { if (!painter.closed) painter.errors.push(`device lost: ${info.message}`); });
    painter.hud = document.querySelector('#hud')?.getContext('2d');
    return painter;
  }
  draw(picture) {
    const count = picture.draws.length;
    if (!this.buffer || count > this.capacity) {
      this.buffer?.destroy(); this.capacity = Math.max(16, count * 2);
      this.buffer = this.device.createBuffer({ size: this.capacity * 48, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
      this.group = this.device.createBindGroup({ layout: this.pipeline.getBindGroupLayout(0), entries: [{ binding: 0, resource: { buffer: this.buffer } }] });
    }
    const data = new Float32Array(count * 12);
    picture.draws.forEach((d, i) => {
      let color = d.color, round = d.kind === 'circle';
      // Same game source, before its art is available. The final renderer owns image loading.
      if (d.kind === 'image') { round = true; const tint = /player/.test(d.image) ? [.2, .8, 1] : /enemy/.test(d.image) ? [1, .2, .35] : [1, .8, .15]; color = [...tint.map((c, i) => c * color[i]), color[3]]; }
      data.set([d.x, d.y, d.w, d.h, ...color, d.angle, round ? 1 : 0, this.canvas.width, this.canvas.height], i * 12);
    });
    if (data.length) this.device.queue.writeBuffer(this.buffer, 0, data);
    const encoder = this.device.createCommandEncoder();
    const c = picture.background;
    const pass = encoder.beginRenderPass({ colorAttachments: [{ view: this.context.getCurrentTexture().createView(), loadOp: 'clear', storeOp: 'store', clearValue: { r: c[0], g: c[1], b: c[2], a: c[3] } }] });
    if (count) { pass.setPipeline(this.pipeline); pass.setBindGroup(0, this.group); pass.draw(6, count); }
    pass.end(); this.device.queue.submit([encoder.finish()]);
    if (!this.firstPicture) this.firstPicture = this.device.queue.onSubmittedWorkDone().then(() => this.firstPictureMs = performance.now());
    this.labels(picture.labels);
  }
  labels(labels) {
    const h = this.hud; if (!h) return;
    const w = h.canvas.width, height = h.canvas.height, rows = new Map();
    h.clearRect(0, 0, w, height);
    for (const l of labels) {
      const row = rows.get(l.anchor) || 0; rows.set(l.anchor, row + 1);
      const middle = !/Left|Right/.test(l.anchor), right = /Right/.test(l.anchor), bottom = /Bottom/.test(l.anchor);
      h.textAlign = middle ? 'center' : right ? 'right' : 'left'; h.textBaseline = bottom ? 'bottom' : 'top';
      h.font = `${l.size}px system-ui`; h.fillStyle = `rgba(${l.color.slice(0, 3).map(c => Math.round(c * 255)).join(',')},${l.color[3]})`;
      const x = middle ? w / 2 : right ? w - 20 : 20;
      const y = bottom ? height - 20 - row * (l.size + 6) : /Top/.test(l.anchor) ? 20 + row * (l.size + 6) : height / 2 + row * (l.size + 6);
      h.fillText(l.text, x, y);
    }
  }
  close() { this.closed = true; this.buffer?.destroy(); this.context.unconfigure(); this.device.destroy(); }
}
