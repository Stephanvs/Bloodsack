// Compare default full-light pictures after progressive preparation at identical fixed game frames.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { resolve, join, basename, extname, sep } from 'node:path';
import { spawnSync } from 'node:child_process';
import { withEdge, decodePNG } from './edge.mjs';

const project = resolve(process.argv[2] || ''), basic = process.argv.includes('--omit-full'), progress = !process.argv.includes('--omit-picture-progress');
assert(process.argv[2], 'usage: node tools/web/progressive-prove.mjs SCRATCH_STARTER [--replay] [--omit-full | --omit-picture-progress]');
assert(!basic || progress, 'run one negative control at a time');
const delivery = join(project, 'build/web', basename(project)), output = join(project, '.scratch/progressive-browser');
mkdirSync(output, { recursive: true });
const server = createServer((request, response) => {
  try {
    const path = resolve(delivery, new URL(request.url, 'http://localhost').pathname.slice(1) || 'index.html');
    if (!path.startsWith(delivery + sep)) { response.writeHead(403).end(); return; }
    const bytes = readFileSync(path);
    response.writeHead(200, { 'Content-Type': { '.html': 'text/html', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json' }[extname(path)] || 'application/octet-stream', 'Cache-Control': 'no-store' }).end(bytes);
  } catch { response.writeHead(404).end(); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
let replay;
const checks = [], offsets = [0, 1, 2, 7, 15, 31];
if (process.argv.includes('--replay')) {
  replay = JSON.parse(readFileSync(join(project, '.scratch/progressive-replay.json'), 'utf8'));
  checks.push(...JSON.parse(readFileSync(join(output, 'checks.json'), 'utf8')));
  await new Promise(resolve => server.close(resolve));
} else try {
  await withEdge(async cdp => {
    cdp.timeoutMs = 65000;
    await cdp.call('Emulation.setDeviceMetricsOverride', { width: 480, height: 270, deviceScaleFactor: 1, mobile: false });
    await cdp.call('Page.addScriptToEvaluateOnNewDocument', { source: `
      window.progressiveRows=[];let current;
      Object.defineProperty(window,'sack',{configurable:true,get:()=>current,set(host){current=host;
        const imports=host.imports;
        host.imports=function(...args){const result=Reflect.apply(imports,this,args),message=result.env.sack_web_message;
          result.env.sack_web_message=(kind,p,n)=>{
            if(kind===60013){window.progressiveArrival=JSON.parse(this.text(p,n));return;}
            if(kind===60014){progressiveRows.push({arrival:progressiveArrival,...JSON.parse(this.text(p,n))});return;}
            if(kind===6)window.progressiveState=this.text(p,n);
            return message(kind,p,n);
          };return result;
        };
      }});
    ` });
    await cdp.call('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/?manual&mute&seed=1` });
    await cdp.evaluate(`new Promise((resolve,reject)=>{const end=Date.now()+30000;const poll=()=>window.sack?.ready?resolve(true):Date.now()>end?reject(Error('starter load timeout')):setTimeout(poll,20);poll()})`);
    await cdp.evaluate(`sack.pollPads=()=>{};const style=document.createElement('style');style.textContent='#page-menu,#controls,#status{display:none!important}';document.head.append(style);sack.canvas.focus();true`);
    let firstFull, enterAt, playingAt, previous;
    for (let frame = 0; frame < 900; frame++) {
      const front = previous?.world.resources.front;
      if (enterAt === undefined && front?.page === 'Title' && front.open_for > 0.2 && !front.covers) enterAt = frame;
      const enter = enterAt === frame, down = playingAt !== undefined && frame === playingAt + 3, up = playingAt !== undefined && frame === playingAt + 12;
      if (enter || down || up) {
        const key = enter ? 'Enter' : 'd', code = enter ? 'Enter' : 'KeyD';
        for (const type of enter ? ['keyDown', 'keyUp'] : [down ? 'keyDown' : 'keyUp']) await cdp.call('Input.dispatchKeyEvent', { type, key, code, windowsVirtualKeyCode: enter ? 13 : 68 });
      }
      const step = await cdp.evaluate(`(async()=>{
        const events=structuredClone(sack.queue);
        sack.step(16666667n);await sack.settled();
        if(sack.problems.length||sack.renderer.errors.length||sack.recovery)throw Error(JSON.stringify({problems:sack.problems,gpu:sack.renderer.errors}));
        const row=progressiveRows.at(-1);row.events=events;
        await sack.renderer.device.queue.onSubmittedWorkDone();
        sack.inspect();
        return {count:progressiveRows.length,full:row.full,drawn:row.drawn,actualGame:!!sack.renderer.lastSubmittedFrame?.basic,state:JSON.parse(progressiveState)};
      })()`);
      assert.equal(step.count, frame + 1, 'one trace row per fixed game frame');
      previous = step.state;
      const playing = previous.world.resources.front.page === 'Play' && !previous.engine.time.paused;
      if (playing && playingAt === undefined) playingAt = frame;
      if (firstFull === undefined && playing && frame >= playingAt + 20 && step.full && step.drawn && step.actualGame) firstFull = frame;
      if (firstFull !== undefined && offsets.includes(frame - firstFull)) {
        assert(playing && step.full && step.drawn && step.actualGame, 'every checkpoint needs a complete visible full-light game picture');
        const state = await cdp.evaluate('progressiveState');
        await cdp.evaluate('new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))');
        const bytes = Buffer.from((await cdp.call('Page.captureScreenshot', { format: 'png' })).data, 'base64');
        writeFileSync(join(output, `frame-${frame + 1}.png`), bytes);
        checks.push({ frame: frame + 1, state });
      }
      if (firstFull !== undefined && frame - firstFull === offsets.at(-1)) break;
      await cdp.evaluate('new Promise(requestAnimationFrame)');
    }
    assert.equal(checks.length, offsets.length, 'full light and six post-transition checkpoints required');
    assert(enterAt !== undefined && playingAt !== undefined, 'the real title menu must enter active gameplay');
    assert(JSON.parse(checks.at(-1).state).tick - JSON.parse(checks[0].state).tick >= 30, 'simulation must advance across the visible 3D checkpoints');
    replay = { rows: await cdp.evaluate('progressiveRows'), checks: checks.map(check => check.frame) };
    assert(replay.rows.some(row => row.drawn && !row.full), 'a basic game picture must precede full light');
    assert.deepEqual(cdp.errors, []);
    await cdp.evaluate('sack.close()');
  });
} finally { await new Promise(resolve => server.close(resolve)); }
assert.equal(checks.length, offsets.length, 'six visible-game checkpoints required, including on replay');
assert.deepEqual(replay.checks, checks.map(check => check.frame));
for (const check of checks) {
  const state = JSON.parse(check.state), row = replay.rows[check.frame - 1];
  assert(row.full && row.drawn, `frame ${check.frame}: recorded full-light draw required`);
  assert(state.world.resources.front.page === 'Play' && !state.engine.time.paused && state.tick >= 21, `frame ${check.frame}: active gameplay must clear the title`);
  assert.equal(state.engine.time.frame, check.frame);
}
assert(JSON.parse(checks.at(-1).state).tick - JSON.parse(checks[0].state).tick >= 30, 'replayed gameplay must advance');
writeFileSync(join(project, '.scratch/progressive-replay.json'), JSON.stringify(replay));
writeFileSync(join(output, 'checks.json'), JSON.stringify(checks));
const native = spawnSync(join(project, '.scratch/progressive-reference.exe'), basic ? ['--basic'] : progress ? [] : ['--omit-picture-progress'], { cwd: project, encoding: 'utf8', windowsHide: true });
assert.equal(native.status, 0, `native replay failed:\n${native.stdout}\n${native.stderr}`);
const baseline = join(project, basic ? '.scratch/progressive-native-basic' : progress ? '.scratch/progressive-native' : '.scratch/progressive-native-no-progress');
const nativeChecks = JSON.parse(readFileSync(join(baseline, 'checks.json'), 'utf8'));
const results = [];
for (const check of checks) {
  const expected = nativeChecks.find(row => row.frame === check.frame);
  assert(check.state === expected.state, `frame ${check.frame}: raw world/clock state differs`);
  const actual = decodePNG(readFileSync(join(output, `frame-${check.frame}.png`))), wanted = decodePNG(readFileSync(join(baseline, `frame-${check.frame}.png`)));
  assert.deepEqual([actual.width, actual.height], [wanted.width, wanted.height]);
  let mismatched = 0, maxDelta = 0;
  for (let pixel = 0; pixel < wanted.width * wanted.height; pixel++) {
    let delta = 0;
    for (let channel = 0; channel < 4; channel++) delta = Math.max(delta, Math.abs(actual.pixels[pixel * 4 + channel] - wanted.pixels[pixel * 4 + channel]));
    maxDelta = Math.max(maxDelta, delta); if (delta > 6) mismatched++;
  }
  results.push({ frame: check.frame, mismatched, maxDelta, pixels: wanted.width * wanted.height });
  console.log(JSON.stringify(results.at(-1)));
  assert(mismatched * 1000 <= wanted.width * wanted.height, `frame ${check.frame} exceeds the existing picture tolerance`);
}
const report = { status: 'PASS', method: 'Unchanged fresh starter, default rendering and jitter, fixed 16666667 ns game steps. Record actual incoming loading readiness and accepted shared pipeline inventory after every browser frame. Native replays those inputs and cache-acceptance states before drawing the same frames. Enter Play through the real menu, require unpaused gameplay, and clear the title for 20 gameplay frames. Compare six raw state strings and six complete visible full-light pictures across 31 further fixed frames. Browser page controls are hidden for game-picture comparison. No relaxed pixel tolerance.', frames: replay.rows.length, firstSubmittedGame: replay.rows.findIndex(row => row.drawn) + 1, firstVisibleFull: checks[0].frame, gameplayTicks: [JSON.parse(checks[0].state).tick, JSON.parse(checks.at(-1).state).tick], results };
writeFileSync(join(output, 'proof.json'), JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
