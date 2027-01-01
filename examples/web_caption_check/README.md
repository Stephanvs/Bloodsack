# Caption pictures

This silent fixture starts on the ordinary title page with sound descriptions and twice-sized letters. Enter starts Play. C stops or resumes new descriptions, and existing words expire after three seconds. B chooses the saved reserved band. Escape opens Pause. Its explicit touch layout has both sticks and four bound action buttons.

The four-colour game picture makes scaling and margins visible. It plays no sound. `blood test examples/web_caption_check` enters Play by page state, checks the band choice and waits for caption expiry.

`blood run web_caption_check.native.main` captures empty, plate and band pictures at desktop, portrait and landscape sizes through Direct3D12 without a window or audio device. Doubled caption text and physical thumb clearances are shared with the browser. Output is `.scratch/caption-native`.

Build the browser delivery normally:

```sh
sack build examples/web_caption_check --web --out build/web/web_caption_check
```

Run `node tools/web/phone-prove.mjs CASES.json OUTPUT` with these cases, replacing the delivery path if needed:

```json
[
  {"name":"caption_desktop","delivery":"build/web/web_caption_check","captions":true,"width":1280,"height":720,"density":1},
  {"name":"caption_portrait","delivery":"build/web/web_caption_check","captions":true,"width":390,"height":844,"density":3},
  {"name":"caption_landscape","delivery":"build/web/web_caption_check","captions":true,"width":844,"height":390,"density":3}
]
```

Each uses an isolated muted Edge profile, inspects actual submitted caption quads and saves title/plate/quiet/band/pause pictures. The report names native safe-area emulation or its CSS fallback. Phone emulation does not prove a physical phone.
