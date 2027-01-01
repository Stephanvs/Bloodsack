// Lose a real device with pipeline tickets pending, then redraw the unchanged 3D scene to full light.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve, extname, sep } from 'node:path';
import { withEdge } from './edge.mjs';

const root = resolve(process.argv[2] || ''), destination = process.argv[3];
assert(process.argv[2] && destination, 'usage: node tools/web/async-recovery-prove.mjs 3D_DELIVERY REPORT.json');
const server = createServer((request, response) => {
  try {
    const path = resolve(root, new URL(request.url, 'http://localhost').pathname.slice(1) || 'index.html');
    if (!path.startsWith(root + sep)) { response.writeHead(403).end(); return; }
    const bytes = readFileSync(path);
    response.writeHead(200, { 'Content-Type': { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' }[extname(path)] || 'application/octet-stream', 'Cache-Control': 'no-store' }).end(bytes);
  } catch { response.writeHead(404).end(); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
try {
  await withEdge(async cdp => {
    cdp.timeoutMs = 65000;
    await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
    await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?manual&mute&seed=1` });
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+30000;const poll=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error('load timeout')):setTimeout(poll,20);poll()})`);
    const before = await cdp.evaluate(`(() => {
      window.rawTexts = []; const text = sack.text.bind(sack);
      sack.text = (p,n) => { const value = text(p,n); rawTexts.push(value); return value; };
      sack.step();
      window.lostRenderer = sack.renderer;
      window.oldTickets = [...lostRenderer.pipelineCache.values()].filter(ticket => ticket.state === 'pending');
      sack.inspect(); window.beforeLoss = rawTexts.at(-1);
      const pending = oldTickets.length;
      lostRenderer.device.destroy();
      return { pending, state: beforeLoss };
    })()`);
    assert(before.pending > 0, 'device loss must interrupt actual async pipeline requests');
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+30000;const poll=()=>sack.recoveries.length===1&&!sack.recovery?resolve(true):Date.now()>end?reject(Error('recovery timeout')):setTimeout(poll,20);poll()})`);
    const result = await cdp.evaluate(`(async () => {
      const end = Date.now()+30000;
      let full = false, firstAsyncGuarded = false;
      while (!full) {
        sack.exports.sack_web_redraw(sack.id);
        const frame = sack.renderer.lastSubmittedFrame;
        full = !!frame && [...frame.pipelines].some(p => /^direct(?:_rays)?(?:_panes)?_fs$/.test(p.fs?.entry || ''));
        if (full) firstAsyncGuarded = frame.guarded;
        await sack.renderer.flush();
        if (Date.now()>end) throw Error('recovered full light timeout');
        if (!full) await new Promise(requestAnimationFrame);
      }
      // Dynamic enters its still-world path after 120 unchanged frames (light/bounce.blood SETTLED).
      // Exercise and validate that first use before counting ordinary frames.
      const settlingFrames = 128, settlingGuards = [];
      for (let frame=0;frame<settlingFrames;frame++) {
        sack.exports.sack_web_redraw(sack.id);
        const picture = sack.renderer.lastSubmittedFrame;
        if (picture.guarded) settlingGuards.push({ frame, freshPipelines: [...picture.pipelines].filter(p=>!p.validated).map(p=>p.fs?.entry||p.vs.entry) });
        await sack.renderer.flush();
      }
      const stillWorldPathValidated = [...sack.renderer.objects.values()].some(p=>p.kind===6 && p.vs.entry==='field_back_cs' && p.validated);
      const guarded = sack.renderer.guardedFrames, ordinary = sack.renderer.ordinaryFrames, guards = [], created = [];
      const create = sack.renderer.create.bind(sack.renderer);
      sack.renderer.create = (kind, words, data) => { created.push({ kind, words: Array.from(words) }); return create(kind, words, data); };
      for (let frame=0;frame<200;frame++) {
        await new Promise(requestAnimationFrame);
        const from = created.length;
        sack.exports.sack_web_redraw(sack.id);
        const picture = sack.renderer.lastSubmittedFrame;
        if (picture.guarded) guards.push({ frame, validationNeeded: sack.renderer.validationNeeded, pending: sack.renderer.pending.size, freshPipelines: [...picture.pipelines].filter(p=>!p.validated).map(p=>p.fs?.entry||p.vs.entry), created: created.slice(from) });
        await sack.renderer.flush();
      }
      await sack.renderer.device.queue.onSubmittedWorkDone();
      await Promise.all(oldTickets.map(ticket => ticket.finished));
      return { pendingAtLoss: oldTickets.length, oldClosed: lostRenderer.closed, oldObjects: lostRenderer.objects.size,
        oldTicketsStayedUnpublished: oldTickets.every(ticket => ticket.state === 'pending' && !ticket.pipeline),
        firstAsyncGuarded, settlingFrames, settlingGuards, stillWorldPathValidated, guards, guarded: sack.renderer.guardedFrames-guarded, ordinary: sack.renderer.ordinaryFrames-ordinary,
        recoveries: sack.recoveries.length, state: (sack.inspect(), rawTexts.at(-1)), errors: sack.renderer.errors, problems: sack.problems };
    })()`);
    writeFileSync(destination, JSON.stringify({ status: 'CHECKING', ...result }, null, 2));
    console.log(JSON.stringify({ guarded: result.guarded, guards: result.guards }));
    assert.equal(result.oldClosed, true); assert.equal(result.oldObjects, 0);
    assert.equal(result.oldTicketsStayedUnpublished, true);
    assert.equal(result.firstAsyncGuarded, true, 'the first actual full-light picture must validate its async-arrived pipelines');
    assert.equal(result.stillWorldPathValidated, true);
    assert.equal(result.guarded, 0); assert.equal(result.ordinary, 200);
    assert.equal(result.recoveries, 1); assert.deepEqual(result.state, before.state);
    assert.deepEqual(result.errors, []); assert.deepEqual(result.problems, []); assert.deepEqual(cdp.errors, []);
    delete result.state;
    writeFileSync(destination, JSON.stringify({ status: 'PASS', method: 'Actual muted private Edge, real device.destroy with async tickets pending. Cached-scene redraws preserve the live world and clock; first full-light use must be guarded. Exercise the still-world path after its 120-frame settling boundary, then require 200 ordinary redraws without guards.', ...result }, null, 2));
    console.log(JSON.stringify(result));
    await cdp.evaluate('sack.close()');
  });
} finally { await new Promise(resolve => server.close(resolve)); }
