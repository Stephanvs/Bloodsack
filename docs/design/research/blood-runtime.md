> Raw research notes, written by a research agent on 2026-12-28 from the Blood repository at commit `a272ce95` (the v0.0.25 snapshot). They are unedited apart from removed local paths and replaced dashes. Nine of their claims were spot-checked against the source and held. File paths are relative to the Blood repository root. No builds or tests were run for these notes.

# Blood runtime, build, and packaging grounding

Research checkout: the Blood repository
Research HEAD: a272ce95e3f82947d0246e8a9d8460a6ff3cb5f8 (the supplied v0.0.25 snapshot; the shallow checkout describes itself as a272ce9).
Research date: 2026-12-28.

This is source research, not a build or platform certification. No repository scripts, builds, tests, or package fetches were run. The installed v0.0.22 CLI was not used as evidence for v0.0.25 behavior. File references below are relative to the checkout root and line numbers refer to this HEAD. “Not found” identifies the searched scope; it is not a promise about unpublished SDK work.

## 1. Audio

### What exists

- pkg/audio/package.blood:1-6 describes “pure-Blood zero-allocation studio DSP ... (zero C FFI)” and declares:
  ~~~blood
  Package {
      name: "audio"
      caps: []
  }
  ~~~
  pkg/audio/README.md:3-12 maps the actual subdirectories. Most of core/, dsp/, sample/, score/, and verify/ are parts of this ONE package/namespace audio, not five independently versioned packages. The nested pkg/audio/sfx/package.blood:3-6 is a separate package named audio.sfx, depending on audio.
- core/: buffers, WAV codecs, FFT, resampling, ring staging, clock conversions, pan, harmony/groove utilities.
  - pkg/audio/core/buffer.blood:6-9: SR = 48000, QUANTUM = 64.
  - :21-38: Buffer { sample_rate: u32, samples: Vec<f32> } is interleaved stereo PCM, with Buffer.silent allocating its storage.
  - :79-85: equal_power_pan(pan: f32) -> (f32, f32).
  - :354: decode_wav(data: [u8]) -> Buffer fails { Error }; :390: decode_wav_mono(data: [u8]) -> WavClip fails { Error }.
  - The file header (:1-3) and README :8 specify 8/16/24/32-bit PCM and 32-bit float input; stereo output or multichannel fold-down via decode_wav_mono. Encoders at :531-569 include 16-bit, 24-bit, float32, mono variants, and byte-preserving arbitrary-channel PCM16.
  - pkg/audio/core/resample.blood:195,211,353,391: MonoResampler.new, process(mut r, input: [f32], mut output: [f32]) -> ResampleCounts, flush; this is genuine incremental PCM resampling.
  - pkg/audio/core/ring.blood:1-3,17-35,88,103,130: fixed-capacity mono Ring, once-allocated storage, push_bounded/push_overwrite/drain_into. It uses ordinary mutable fields, not atomics: do not infer a lock-free cross-thread device ring.
- dsp/: real DSP and mixing primitives rather than merely encoded files.
  - pkg/audio/dsp/console.blood:1-12,38-85: Studio owns synth voice pools, drum rack, gain controls, reverb, delay, sidechain, automation, and scheduled events.
  - pkg/audio/dsp/kernel.blood:282-303:
    ~~~blood
    pub fn Studio.render_block(
        mut st: Studio,
        clips: [Buffer],
        clip_onsets: [u64],
        start_frame: u64,
        want_frames: u64,
        mut out_lr: [f32],
    )
    ~~~
    It renders into caller storage with zero allocations. The comment states the control clock advances on 64-frame boundaries, independent of caller block size. :287-292 documents seek behavior: backward seeks rewind; forward seeks keep existing voices/tails and skip intervening notes; reproducible full output requires rewind and rendering from zero. :310-320 adds stem rendering; :331-351 explicitly accumulates voices into stereo and effect-send buses.
  - README :9 lists filters, dynamics, convolution, reverb, delay, oversampling, speech/pitch processing and several synthesis families. These are studio-oriented racks; do not describe them as a complete engine audio graph.
- sample/: an actual sample voice player.
  - pkg/audio/sample/sfz.blood:24,48,98,106,602: SfzLoopMode, SfzRegion, SfzDef, SfzBank, parse_sfz.
  - pkg/audio/sample/voice.blood:1-11: deterministic predecoded-buffer playback, looping/crossfades, envelopes, filtering, choke groups and quietest-releasing/oldest voice stealing; 64 voices by default, hard cap 256.
  - :62-91: SfzPlayer.new(sample_rate: u32, max_voices: u64, seed: u64), preallocated voices and deterministic RNG.
  - :127,139,341: note_off, all_notes_off, note_on.
  - :633-643:
    ~~~blood
    pub fn SfzPlayer.render_stereo_add(
        mut p: SfzPlayer, bank: SfzBank, mut out: Vec<f32>,
        start_frame: u64, frames: u64,
    )
    ~~~
    It additively mixes into existing storage without allocation; convenience render_stereo at :702 returns a newly owned Buffer. “Streams” in this file's header means traversing ALREADY decoded PCM, not decoding a disk/network stream.
- score/: Score event DSL and Rack descriptions (pkg/audio/score/score.blood:6-25; rack.blood:7-18). pkg/audio/score/bounce.blood:1-7,48-61 has compile_studio, bounce_raw, bounce_stems, bounce, seamless-loop preparation/mastering. This is mostly authoring/offline rendering with a reusable block kernel beneath it.
- sfx/: deterministic procedural effect accumulator. pkg/audio/sfx/track.blood:1-35: Track stores an entire stereo sample vector for a selected duration; Track.new allocates it, with a 60,000,000-frame cap. :44-65 transfers into Buffer and masters it. pkg/audio/sfx/README.md:7-46 lists sampler, granular, modal, Foley and other generators. This is not a device callback host.
- FLAC is a separate pure package: pkg/flac/package.blood:1-6, caps: []; pkg/flac/README.md:3-4 explicitly leaves file I/O to callers.
  - pkg/flac/flac.blood:22,47,78,90-132: Format, Audio, reusable Decoder; Decoder.from_streaminfo, from_stream_header, from_dfla; probe and decode(data: [u8], max_bytes: u64) -> Audio fails { Error }.
  - pkg/flac/decode.blood:414: Decoder.decode_frame_into(mut d, packet: [u8], mut pcm: Vec<u8>) -> FrameInfo; :448: decode_into.
  - README :18-37: native fLaC, signed little-endian packed PCM, 4-32 bits, 1-8 channels; frame CRC/numbering and optional whole-stream sample-count/MD5 validation. :73-85: reusable single-packet decoder after container extraction, including Matroska/ISO-BMFF header adapters; single-packet calls do not verify whole-stream MD5. :87-101: streaming frame encoder and explicit exclusion of container parsing, seeking, sample-rate conversion.

### What is missing / platform verdict

No CoreAudio/AudioUnit/AudioQueue, WASAPI, ALSA, PipeWire, or WebAudio device service/backend was found in pkg/audio, pkg/flac, or the wider pkg/ and std/ implementation search. Neither manifest requests FFI or host capabilities. **The reusable audio packages do not open or drive an audio device on any OS.**

No OGG/Vorbis or MP3 decoder implementation was found in the package/source inventory. “Vorbis comments” in FLAC is metadata, not a Vorbis audio decoder. MP3 assets under site/vendor/... are assets, not decoder support.

There is stereo mixing, pan, convolution and room effects; no listener/emitter scene model, 3D attenuation/Doppler/HRTF spatializer, surround renderer, device negotiation, hot-plug, capture/playback callback lifecycle, or engine-wide voice handle/priority system was found. Streaming building blocks exist (PCM ring/resampler and frame-level FLAC decoder), but no integrated async file-decoder-to-device pipeline.

Important scope qualification: site/README.md:20-21 describes custom website Wasm AudioWorklet synths. site/seq/main.blood:1-2 describes a zero-import, zero-allocation-per-quantum worklet ABI; site/requiem/req_run.blood:304-307 calls worklet_start. This proves an application-specific browser host integration is contemplated/used, not that pkg/audio supplies a reusable WebAudio output backend. The JavaScript worklet itself is referenced as js/blood-worklet.js and was not present in the inspected tracked site inventory; it may come from the separate blood-web build dependency.

### Engine implication

Reuse the PCM/DSP/voice/FLAC code, but budget an engine audio platform layer for each device API (or an explicitly accepted third-party C library), thread-safe control transport, device buffering/underrun policy and asset streaming. To keep engine implementation in Blood, write typed bindings to OS C APIs and the scheduling/mixer logic in Blood; using the existing pkg/ui C/Objective-C hosts is already not literally an all-Blood implementation. The audio kernels are plausible callback components, not an end-to-end real-time audio subsystem.

## 2. Hot reload

### What exists and how the pieces connect

- docs/targets.md:45: “dylib ... is a hot-reload image paired with a native --export-rt host built by the same Blood version.”
- docs/guide/ffi.md:46-51 and docs/compiler-workflow.md:81 distinguish hot --emit dylib from independent C-callable --emit cdylib:
  ~~~sh
  blood build game.host.main --export-rt -o host
  blood build game.tick --dev --emit dylib --state-type game.State -o tick.dylib
  ~~~
  These are schematic commands using hypothetical game symbols. A reload entry must satisfy @export/library-root rules; this is not arbitrary replacement of any ordinary function.
- compiler/drive/build/targets.blood:358-368 explicitly maps modes:
  ~~~blood
  Executable => compiler.RtMode.Program
  HostExport => compiler.RtMode.HostExport
  Dylib => compiler.RtMode.Shared
  CDylib | StaticLib => compiler.RtMode.Library
  ~~~
  compiler/llvm/llvm_unit_rt.blood:356-358 refuses to emit a private runtime for Shared: “shared runtime is supplied by the host.”
- std/rt/mem.blood:113-121: one process runtime root, RtRoot, is shared by host and hot images. compiler/llvm/runtime/sigs.blood:644-665 describes runtime TLS models and Mach-O TLS accessors for shared images.
- compiler/drive_core/link_policy.blood:2091-2108: host exports runtime symbols with -export_dynamic (Mach-O) or --export-dynamic (ELF); hot image uses -dynamiclib with undefined,dynamic_lookup on Mach-O and -shared on ELF.
- compiler/drive/build/targets.blood:773-792 computes StateAbiHash by walking the selected state nominal and its transitive layouts. compiler/bir/layout_hash.blood:9-11 says state compatibility includes member names; :351 names the current internal domain blood.hot_state_abi.v13.
- compiler/drive_core/toolchain/link_publish.blood:483-509 publishes an adjacent .state-abi.json claim:
  ~~~json
  {"schema":"blood.hot_state_abi.v3","hash":"..."}
  ~~~
  The JSON container schema v3 and internal hash-domain v13 are DIFFERENT versions. No source was found automatically consuming this sidecar to migrate game state.

### Surviving state and restrictions

- std/hot.blood:1-46 is a checked owned-state handle facility, not a loader/watch service.
  - Opaque u64 tokens refer to the host's shared table; native table is a 4 MiB mapping of 65,536 slots including reserved header slot 0, so 65,535 ordinary slots. Freestanding Wasm fallback is 1,024 slots including header.
  - It validates generation/lifecycle, thread owner, size/alignment and nominal-plus-structural type identity before accessing data. :168-174: box_new<T: std.Storable>(move value: T) -> u64; :198: box_new_shared<T: std.Portable + std.Storable>(move value: T) -> u64.
  - :234-255: box_take / box_put transfer the checked-out value; :258 onward provides non-trapping try_* forms; :660-664: try_box_drop.
  - Shared means any thread may take one EXCLUSIVE lease at a time, not concurrent mutable access or ownership copied by copying the u64.
  - :168-172 explicitly requires keeping originating images loaded while a value can reference their constants or code. A persistent/static string or foreign pointer can still have an image-lifetime issue; the state type check is not an unload-lifetime proof.
- Stored state must be owned and borrow-free. compiler/check/call/type_rule.blood:498-506 explicitly rejects bare fn pointers, views and slices under Storable because a function address can point into an unloaded generation.
- Nuance: std/hot.blood:30-32 has an older broad “no linear” description, but compiler/check/call/type_rule.blood:172-180 explicitly allows borrow-free LINEAR state under Storable. The newer try_box_new<T: Storable + ?Discard> / try_box_new_shared and take/put/into_inner forms preserve linear obligations (std/hot.blood:188,213,234,248 and :39-46). The plain constructors require discardable T. Do not copy the header's no-linear statement without this qualification.
- std/hot.blood:667-697: FnToken<F> is a stable 256-bit name token derived from the qualified path; it is data, not a code pointer. A reloadable callback registry can keep tokens and reconstruct the active image's handler table. It does NOT automatically discover exports or implement dispatch/reload.
- State layout/name changes invalidate compatibility checks. No automatic field-by-field migration, stable executable ABI across compiler versions, or safe arbitrary stack replacement was found. Keep state types stable or serialize/explicitly migrate in host-owned code.

### What the host still has to do

No reusable public host loader/reload coordinator was found under std.hot or in pkg/ui/app: no API combining file watch, build invocation, dlopen/LoadLibrary, symbol lookup, ABI admission, safe-point synchronization, callback retirement and old-image reclamation. These are engine/tool responsibilities.

A plausible host sequence (architectural inference, not an existing API): compile a new uniquely named image; read/compare its ABI sidecar with retained state; pause/join any workers and callbacks executing old code; load it through the OS loader and resolve its C exports; switch the active entry/function-token table at a frame boundary; only release old image after all data/code/constant references and callbacks are retired. Raw dlsym-to-callable conversion requires local FFI/Unsafe (std/ffi/cfn.blood:12-18,36-39). Use typed C-ABI entrypoints and checked hot boxes to carry state, not an ordinary retained Blood function pointer.

### Platforms and pkg/ui use

- ELF and Mach-O native host/image pairing has explicit linker/runtime paths and test evidence: compiler/llvm/llvm_unit_rt_primitives_tests.blood:309-312 tests shared current_tid/root; compiler/llvm/llvm_hot_unwind_tests.blood:406 onward tests hot-unwind linkage against compatible/incompatible hosts.
- WebAssembly explicitly refuses Dylib and HostExport: compiler/drive/build/targets.blood:321-334. std.hot's Wasm handles are useful embedding handles, not Wasm dynamic native reload.
- Apple app targets permit only staticlib and ir (:318-319; docs/targets.md:44). Do not promise this desktop reload method on iOS or consoles.
- Windows target rows list dylib (docs/targets.md:17-18), and COFF code emits a DLL/import library (link_policy.blood:2103-2106); however CLI help explicitly describes --export-rt “On ELF and Mach-O” (compiler/drive/cli_parse.blood:1445), COFF HostExport adds no equivalent export-dynamic flag (link_policy:2094), and I did not find a complete Windows host-import-library/TLS hot-pair example/proof. **Windows hot reload remains unverified in this research; accepted output flags are insufficient evidence of an end-to-end working workflow.**
- pkg/ui DOES participate in generation handoff:
  - pkg/ui/window/shell.blood:65,152,379-389 uses std.hot boxes for C-ABI live-relayout callback state.
  - pkg/ui/motion/morph.blood:150-181, Scene.resume_morph, explicitly says no old message/timer/scratch reply survives dlclose while owners, confirmed geometry and editing seats do; it revokes old routing, clears transient input/probes/memo state and resumes morph samples.
  - pkg/ui/step.blood:937-950 clears scratch probes for hot-reload morph resume.
  These are state cleanup/handoff hooks, not evidence that ui.app owns a code loader.

### Engine implication / verdict

**Hot reload is a real low-level native facility, especially on Linux/macOS, but not a turnkey engine/editor feature.** Plan a persistent host with a deliberately small reload ABI, owned state and explicit quiescence. Test Windows separately before committing to parity; expect serialization/migration or a restart for incompatible changes.


## 3. FFI and capabilities

### Imports, exports, layout, and code generation

Primary compact reference: docs/guide/ffi.md:3-51.

- A foreign API is declared as a service whose operation has a C symbol:
  ~~~blood
  pub extern service VendorSys {
      fn process(mut samples: [f32]) = "vendor_process"
  }
  ~~~
  This signature intentionally uses the normal slice ABI: C receives float* and size_t. docs/guide/ffi.md:9-17 specifies:
  - normal [T]/mut [T] expands to pointer + target size_t;
  - @ptr [T] is a single pointer, and @ptr Option<[T]> permits NULL;
  - flat @repr(C) record borrowed parameters are pointers; move record is by value; returned record by value;
  - CStr is NUL terminated; static c"..." or Arena construction; embedded NUL can fail;
  - negative C results can map to fails { std.os.Errno };
  - opaque C handles use a transparent private u64 field and Option for nullable handles.
- std/ffi/ptr.blood:1-21,24-30,48-67 implements typed Ptr<T>/MutPtr<T>. Pointer construction/read/write/arithmetic requires std.Unsafe; the compiler cannot prove external pointer validity, lifetime, alignment or contents.
- std/ffi/cfn.blood:1-18,21-39 implements CFn<F>, typed C function-pointer data. @c_symbol resolves at link time with “zero lookup, zero allocation.” Converting a loader answer with CFn.from_raw requires Unsafe; @indirect service ops dispatch it. This supports SDK vtables/listener tables without handwritten C wrappers, subject to FFI/Unsafe rules.
- @export("c_name") makes a C entry. It must be non-generic, have no fails, and any needs must be non-indirect extern services. A needs-free export can wire providers itself at an authorized local root. Only same-package main/tests/needs-free exports may call the exported function as a Blood call; use a plain helper to share implementation (docs/guide/ffi.md:20-26).
- @c_fn generates a callback; signal_safe: true has a distinct trap/cleanup contract, not normal embedding recovery. Native exported entry traps generally return zero and write per-thread trap status; see section 5.
- @repr(C), @repr(transparent), C tagged enums and unions model data layout; all foreign-language structure layouts must still match. pkg/abi/bridge_derive.blood:1-19 defines the trait:
  ~~~blood
  @deriver(abi.derive_c)
  pub trait C { fn c_decl(probe: Option<Self>) -> str }
  ~~~
  @derive(abi.C) emits C11 declarations with size/alignment/offset assertions; the same package has shader/Swift emitters. For a type use abi.C.c_decl(Option<MyType>.None); abi.c_header joins declarations (docs/guide/ffi.md:30-42). On non-generic fn/extern service, it creates C_for_<name>() -> str.
- blood build PKG --emit cdylib --emit-header out.h writes the callable C surface and runtime hook declarations (ffi guide :47,51). staticlib also supports --emit-header. This is separate from using abi.C to render declarations from Blood values. --rt-prefix changes the embedding hook prefix and isolates runtime internals when combining libraries.
- This is not a general C/C++ header importer. The inspected path spells Blood declarations/ABI schemas explicitly; no automatic ingestion of an arbitrary SDK's C++ object model was found.

### A third-party C package: concrete manifest patterns

The following is an illustrative, unexecuted adaptation of examples/c-library/package.blood:1-8 and main.blood:12 onward. The C file/header names are placeholders, not files claimed to exist:

~~~blood
// engine/native/package.blood
Package {
    name: "engine.native"
    caps: []
    ffi: Ffi {
        symbols: ["vendor_process"]
        common: Link {
            c_sources: ["vendor/vendor.c"]
            include_dirs: ["vendor/include"]
            c_flags: ["-O2"]
        }
    }
}
~~~

~~~blood
// engine/native/native.blood
namespace engine.native

pub extern service VendorSys {
    // Corresponding C declaration:
    // void vendor_process(float *samples, size_t count);
    fn process(mut samples: [f32]) = "vendor_process"
}
~~~

C sources are compiled to objects and linked into the product; no runtime subprocess or source compilation is necessary. A caller can use needs { engine.native.VendorSys } and wire that service at main/test/export, preserving an explicit dependency boundary.

To link a prebuilt installed/vendor library instead, replace common.c_sources with, for example:

~~~blood
ffi: Ffi {
    symbols: ["vendor_process"]
    common: Link {
        lib_dirs: ["vendor/lib"]
        libs: ["vendor"]
    }
    macos: Link { ld_flags: ["-Wl,-rpath,@loader_path/lib"] }
}
~~~

examples/c-library/README.md:19 documents libs, lib_dirs, LIBRARY_PATH, LD_LIBRARY_PATH and DYLD_LIBRARY_PATH. libs delegates static-versus-shared selection to the platform linker/library supplied. Vendored C sources provide the clearest static-inclusion route. The runtime must locate a shared .dll/.so/.dylib separately.

LinkSpec's real fields are c_sources, include_dirs, c_flags, libs, lib_dirs, frameworks and ld_flags (compiler/drive_core/workspace/manifest/parse.blood:21-28). FfiSpec has only common/macos/linux/windows Link blocks (:116-122); there is no console-specific arbitrary Link block.

Flags are validated rather than arbitrary shell build commands. docs/guide/ffi.md:5 permits -pthread, confined/system -L and -Wl,-rpath paths, Windows subsystem and delayed DLL load forms; Linux literal $ORIGIN is refused. This can constrain ordinary native packaging conventions. A full third-party SDK build/install step remains external tooling.

**Archive restriction:** emitting Blood as staticlib refuses any reached package's libs/lib_dirs/frameworks/ld_flags (compiler/drive_core/toolchain/link_apple.blood:412-430, also applies to Linux archive policy). The linking application must supply those final link inputs. c_sources can be compiled into the archive. Keep an embed core free of link-only manifests, or place SDK linking in the outer app/toolchain. The mere ability to call C in an executable does not mean the same manifest can become a distributable static archive.

### Capability/approval graph

- Package caps enumerates Fs, Net, Process, Env, Stdio, Tty, Clock, Random, Db, Scheduler. caps: [] gives a local package a pure provisioning ceiling; omitted caps allows all. test_caps adds test authority. This is a compiler effect/provisioning policy, not an OS sandbox (docs/guide/packages.md:28-31).
- Critical qualification: caps does not block access already handed in via needs; a pure-ceiling library may consume caller-supplied Env etc. Every local workspace package must set its own caps if a ceiling is intended; omitted caps on a sibling is not restricted just by the root/edge saying [] (:29).
- ffi: Ffi { symbols: [...] } is required for extern service, @export, @c_fn and Libc; symbols allow exact names or trailing wildcard. "@indirect" is an explicit special grant, never implied by "*". Obj-C selectors/classes and blocks have their own named symbols (ffi guide :3).
- Direct fetched dependency:
  ~~~blood
  Dep { name: "native_lib", source: .Git {
      url: "https://example.invalid/team/native_lib.git",
      rev: "FULL_COMMIT_SHA"
  }, allow_ffi: true }
  ~~~
  The URL/SHA above are placeholders. Actual add syntax supports --allow-ffi. Fetched callbacks additionally require exact allow_callbacks names.
- Root Grant handles transitive authority. Example shape:
  ~~~blood
  Workspace {
      members: ["engine/**", "examples/*", "tools/*"]
      grants: [
          Grant {
              via: ["external_engine", "native_lib"]
              allow_ffi: true
          }
      ]
  }
  ~~~
  Only a true declared root-to-target chain works; this imports no package. Grant cannot invent a dependency. A direct dep cannot also have a Grant, and one target's fields should be merged in one Grant.
- compiler/drive_core/workspace/manifest/parse.blood:172-186: only checkout root workspace.blood or standalone package.blood approves; members' and fetched packages' grants confer no authority. package.lock records and checks these ceilings and exact callbacks; blood pkg lock updates the locked graph after manifest changes. blood pkg add --caps covers only direct Dep caps, not all transitive grants (packages guide :30-31,60).
- **Unsafe is narrower than allow_ffi.** std/ffi/ptr.blood:17-21 and cfn.blood:16-18 say only std/compiler or a LOCAL package declaring ffi can hold std.Unsafe. Fetched dependencies cannot declare those Unsafe needs even when allow_ffi is true. This materially affects distribution of raw vtable/pointer-heavy native backend packages: keep such code in the local workspace or expose typed safe extern/service boundaries that avoid raw access in fetched code. It is not safe to assume "--allow-ffi permits any unsafe binding package."
- Native C code still executes with process privileges; allow_ffi approves a trust boundary, not the memory safety of C. pkg/blas/cblas/package.blood:8-11 states this explicitly.

### Three actual integrations

1. **Objective-C, no C shim for basic interop.**
   - pkg/objc/package.blood:7-43 allowlists objc_*, sel_*, _Block_*, exact selectors/classes and memory/dispatch functions; macos links Foundation.
   - pkg/objc/objc.blood:4-8 defines transparent sealed handles; :18-23:
     ~~~blood
     pub extern service Runtime {
         priv fn pool_push() -> Option<PoolToken> = "objc_autoreleasePoolPush"
         priv fn pool_pop(token: PoolToken) = "objc_autoreleasePoolPop"
         fn sel_register(name: std.ffi.CStr) -> ObjcSel = "sel_registerName"
         fn get_class(name: std.ffi.CStr) -> Option<ObjcClass> = "objc_getClass"
     }
     ~~~
   - pkg/objc/README.md:43-49 shows @objc_class, @objc message-send and @objc_block declarations; :52-74 wires Runtime/ArcRuntime/block providers. The compiler emits exception guards (README :3; try.blood).
   - README :91 candidly documents external bare-check refusals from seven unused Unsafe helpers. This is an actual packaging rough edge, not hypothetical.
2. **JNI: typed vtable bindings written in Blood.**
   - pkg/jni/package.blood:1-9: zero C sources; symbols: ["@indirect"]; caps: [].
   - pkg/jni/jni.blood:251-256: pub shareable extern service JniCall with private @indirect typed operations.
   - pkg/jni/README.md:5-8: wrappers require both std.Unsafe and JniCall; 64-bit little-endian handles, linear owning local/global refs; caller checks/clears Java exceptions. There is no linked libjvm loader in the manifest; the host supplies JNIEnv/vtable.
3. **pkg/ui macOS host: Blood-facing service, native implementation.**
   - pkg/ui/package.blood:20-28: symbols ["blood_ui_*", "blood_mac_*", ...], macos c_sources ["linux/wayland_stubs.c", "mac/shell_mac.m", "mac/metal_mac.m", "mac/a11y_mac.m"], -std=c23/-fobjc-arc and AppKit/Metal/QuartzCore/CoreText/etc frameworks.
   - pkg/ui/host/abi.blood:386-397:
     ~~~blood
     @derive(abi.C)
     pub extern service WindowHost {
         fn capabilities() -> u64 = "blood_ui_capabilities"
         fn now_ns() -> u64 = "blood_ui_now_ns"
         fn open(w: u64, h: u64, title: [u8], kind: u64) -> u64 = "blood_ui_open"
         // ...
     }
     ~~~
     Thus ABI header declarations derive from the same Blood signature that calls the native code. This is relevant to integration, not an assessment of its rendering/windowing features.
   - package manifest :33-55 has equivalent Linux C and Windows C/platform-link sections. Existing platform UI implementations are not wholly Blood.

### Cost/restrictions in a hot loop

No blanket restriction forbids calling C per frame or from a sample/physics loop. Direct extern calls lower to native C call instructions, not a VM/RPC boundary: compiler/llvm/ffi/ccall.blood:832-861 and :996-1048 build arguments, emit a direct/indirect call, then validate results. Cap/FFI approval is compile-time.

Cost depends on ABI shape: scalar/pointer/borrowed slice calls can be small; ordinary str conversion can scan, NUL-copy, use stack/arena/heap temporaries (ccall.blood:21-28,88-136); aggregates/out params get layout/nullable/tag checks and staging; callbacks capture context and may need TLS restoration (compiler/llvm/ffi/cargs.blood:769-827). Reverse calls through native exports generally open a trap firewall except proven trap-free pure leaves (cdylib_embed.blood:20-36).

C/most std.os blocking calls keep the worker's runnable token rather than lending it (std/tasks.blood:562-565). Do not use blocking native calls on a CPU worker pool without an explicit scheduling policy. Use bulk buffer APIs, cache CStr/handles and measure. No numeric universal FFI overhead claim was found.

### Engine implication

A pure-Blood engine core can use typed services for platform dependencies and deterministic substitutes. Build a deliberately small local native-binding boundary, make its FFI/Unsafe requirements explicit, and plan outer native packaging. “Entirely in Blood” is viable as an engine-language goal; it does not eliminate OS/SDK libraries, a native compiler/linker, or host glue where the platform demands it.


## 4. Packages and workspaces

### Manifest model and source boundaries

- docs/guide/packages.md:3-44 is the user-facing contract. package.blood and workspace.blood contain one literal Package/Workspace data value, not executable build scripts or imported source modules. compiler/drive_core/workspace/manifest.blood:1-16 documents strict known-field parsing.
- Only name is required. PackageManifest's actual fields are in compiler/drive_core/workspace/manifest/parse.blood:196-217: name, trust, version, src, entry, caps/test_caps, ffi, windows, batches/unloaded, deps/test_deps, root grants and toolchain. There is NO separate binaries/examples/test-target array.
- Every public main can be run by qualified name; entry selects the default. Tests are inline test blocks or conventional sibling *_tests.blood / *_spec.blood / tests.blood. A package omitting batches automatically gets production and inferred [.Test, .Leaf] batches (compiler/drive_core/workspace/manifest.blood:2199-2228); normal build skips test batches and test_deps (manifest.blood:24-28). Explicit Batch include/exclude is available, with first matching batch claiming a file. Workspace batch paths start at workspace root (packages guide :44).
- File namespace is independent of package/directory. No import statements; use public qualified names (skills/blood/references/language.md:7-12). A package may hold multiple namespaces/files. Declaring the same namespace in another package does not confer access to its private definitions/fields; public names must be globally unambiguous (language reference :50-68). Package name can contain dots; this does not automatically make every similarly named namespace a separate dependency.
- WorkspaceManifest (manifest/parse.blood:220-228) has members, default, grants, toolchain. docs/guide/packages.md:42 says default has no effect yet: do not rely on it to exclude expensive examples from a bare command.
- Root source example, package.blood:1-7:
  ~~~blood
  Package {
      name: "blood"
      entry: "blood.drive.main"
      caps: [.Fs, .Net, .Process, .Env, .Stdio, .Tty,
             .Clock, .Random, .Db, .Scheduler]
      test_caps: [.Fs, .Net, .Process, .Env, .Stdio, .Tty,
                  .Clock, .Random, .Db, .Scheduler]
  }
  ~~~
- Root workspace.blood:1-5:
  ~~~blood
  Workspace {
      members: ["std", "compiler", "pkg/**", "docs", "apps/*",
                "bench/compress", "bench/everyday/etl",
                "bench/everyday/todobackend", "bench/everyday/webhook-hub",
                "bench/ui", "bench/wasm/resolver-probe"]
  }
  ~~~
  This is concrete evidence that libraries, compiler, apps, docs and selected benchmarks live together. Many root examples/ have standalone package manifests without being blanket members of this root workspace.
- Nested package source is not accidentally folded into its parent. compiler/drive_core/workspace/pkg_mount.blood:387-422,624-658 describes skipping nested package markers in package tree scans; manifest.blood:1643-1648 says recursive workspace expansion explicitly includes nested packages. Real example: audio.sfx nested under audio; ui.android and many ui.* packages nested under ui.
- Local .Path is not a general arbitrary external checkout dependency: compiler/drive_core/workspace/discover.blood:231-251 requires it resolve to a declared local workspace member, remain inside the checkout, and obey internal-package visibility. Use a common-ancestor workspace. Internal directories follow a Go-style visibility rule (:193-207): a/internal/sec may be depended on only from within a.

### Dependency sources, pinning and caches

- Exact DepSource enumeration (compiler/drive_core/workspace/manifest/parse.blood:135-143):
  ~~~blood
  pub enum DepSource {
      Workspace
      Blood
      Path { path: str }
      Git { url: str = "", rev: str = "", tag: str = "",
            branch: str = "", version: str = "", hash: str = "", path: str = "" }
  }
  ~~~
  Name-only Dep defaults to Workspace. .Blood fetches official libraries at the compiler's vX.Y.Z tag. .Git can select rev/tag/branch and a monorepo subfolder path. There is NO central registry (docs/guide/packages.md:27,62-64); publish by Git/tag.
- CLI (packages guide :48-60): pkg add csv; pkg add github:owner/repo@v1.0.0; pkg add ../local-lib; remove/update/lock/fetch/why/info; flags include --test, --path, --hash, --caps, --allow-ffi, --allow-callback.
- package.lock pins content and authority. compiler/drive_core/workspace/lock.blood:21-47 records name, remote URL, requested ref, resolved commit, path, tree hash, deps, test_only, caps, allow_ffi, allow_callbacks. It uses a canonical selected-package tree digest, not only a mutable Git branch name. :1-5 describes Go-style minimum-version folding for transitive requirements.
- Official packages track toolchain release, not arbitrary independently selected official versions. After upgrading compiler, run pkg update; for between-release compiler source builds, guide :62 recommends pinning direct official deps to the exact full Git SHA/path.
- toolchain: "0.0.25" goes on workspace.blood or standalone package.blood, never a member's manifest. The launcher checks current/parent directories and dispatches before load (packages guide :66-79). BLOOD_TOOLCHAIN can override; local disables the pin. Missing downloads need explicit interactive approval or BLOOD_TOOLCHAIN_AUTO=1; CI/agent/offline/frozen behavior is documented. Windows automated downloads/default switching do not work yet (:77): install pinned versions manually.
- Cache locations (packages guide :83-87): BLOOD_PKG_CACHE defaults ~/.cache/blood/v1/pkgs or %LOCALAPPDATA%\blood\cache\v1\pkgs; fetched trees live outside source checkout. BLOOD_STD_STORE points at the matching precompiled std-store beside blood. Disabling std-store requires local std/package.blood for the documented local fallback; there is not a universal source-std fallback.
- The language/compiler also maintains its workspace content store and object/test caches. skills/blood/SKILL.md:8 describes the user-cache store and --db/BLOOD_DB; --frozen is locked/offline and --read-only-store governs store mutation. These are development artifacts, not game save files or an asset pipeline.

### A monorepo layout

Illustrative proposed layout, not a checked/generated project:

~~~text
workspace.blood
engine/
  core/package.blood
  ecs/package.blood
  assets/package.blood
  audio/package.blood
  platform/package.blood
examples/
  platformer/package.blood
  scene3d/package.blood
tools/
  editor/package.blood
  pack/package.blood
website/
  package.json, source files, public assets
assets/
  source art, licenses, raw audio
~~~

~~~blood
// workspace.blood
Workspace {
    toolchain: "0.0.25"
    members: ["engine/**", "examples/*", "tools/*"]
}
~~~

~~~blood
// engine/core/package.blood
Package {
    name: "engine.core"
    caps: []
    test_deps: [Dep { name: "verify", source: .Blood }]
}
~~~

~~~blood
// engine/ecs/package.blood
Package {
    name: "engine.ecs"
    caps: []
    deps: [Dep { name: "engine.core" }]
}
~~~

~~~blood
// examples/platformer/package.blood
Package {
    name: "games.platformer"
    entry: "games.platformer.main"
    caps: [.Fs, .Env, .Stdio, .Clock, .Scheduler]
    deps: [
        Dep { name: "engine.core" }
        Dep { name: "engine.ecs" }
        Dep { name: "engine.platform", allow_ffi: true }
    ]
}
~~~

The example caps are illustrative; actual platform dep declarations and service provisioning determine the needed edge caps and transitive Grant list. Add explicit Dep.caps when the local dependency declares/passes on host capabilities. The platform package itself should have an explicit ceiling and ffi block; it can keep a caps: [] ceiling if it only exposes typed foreign services and consumes caller-provided effects.

Each example/tool has its own entry, dependency set and tests. A library can contain multiple pub main functions, but a separate example package avoids fetched-library main provisioning restrictions (packages guide :26,64). Use e.g. blood build games.platformer.main -o ...; target-specific distribution/assets/website builds are still external orchestration. Blood does not declare or build a website's npm targets just because they share Git.

### Does the workspace tolerate non-Blood directories?

**Yes.** compiler/drive_core/workspace/manifest.blood:1643-1648 and :1660-1725 explicitly expand * / ** to directories with package.blood, skipping ordinary non-package directories; the recursive case has a 65,536-directory traversal limit. Hidden directories are skipped and symlinks in member traversal are refused. Do not list website as an explicit member unless it actually has a Blood package; leave it out or use narrow globs. Broad "**" over node_modules is needlessly expensive and can hit symlink/traversal policy even though non-Blood files are not packages.

The repo itself has a mixed site directory: site/README.md:15-23 lists Blood app/worker/builders plus CSS/public/vendor/highlight.ts. site/workspace.blood:1-22 is a separate nested workspace, excluded from the compiler root workspace's members. This is stronger evidence than a guessed “non-Blood content is forbidden” rule.

### Missing pieces / engine implication

This is enough to organize the requested monorepo. It does not provide a general multi-language build graph, asset transformation declarations, OS store packaging/signing, npm/console SDK orchestration, package registry hosting, or an engine release-distribution format. Pin the pre-alpha compiler and package lock in CI, maintain per-platform jobs and keep website/assets outside member globs. Be cautious treating namespace hierarchy as a plug-in/package boundary: the manifest, not spelling alone, defines it.

## 5. Build targets, runtime environment, and consoles

### Current target matrix

docs/targets.md:9-30 is the published table; compiler/codegen/target_profile.blood:184-241,320-345 is the code backing it.

| Target family | Emissions documented today | Relevant qualification |
|---|---|---|
| macOS arm64 | exe, cdylib, staticlib, dylib, ir | CI; macOS 15 floor |
| macOS x86-64 | exe, cdylib, dylib, ir | Cross only, no staticlib, no CI |
| Linux GNU x86-64 / arm64 | exe, cdylib, staticlib, dylib, ir | x64 CI; arm64 cross-built/QEMU-smoked release CI |
| Linux musl x86-64 / arm64 | exe, staticlib, ir | Needs sysroot; table omits cdylib/dylib |
| Windows x86-64 / arm64 MSVC | exe, cdylib, dylib, ir | Experimental; ARM64 cross/ABI checks; no staticlib |
| wasm32 unknown / WASI Preview 1 | exe, cdylib, ir | No hot dylib or host export; wasm-ld required |
| iOS / simulator / Catalyst / tvOS / visionOS / watchOS arm64 | staticlib, ir | macOS/Xcode SDK slices; app performs final link/sign |
| Android arm64 API 28+ | exe, cdylib, dylib, ir | NDK; no staticlib |

- All are explicitly enumerated. TARGET_PROFILES has 18 machine rows; TargetSpec adds Linux libc choices for 20 logical supported targets. Do not conflate eighteen machine profiles with twenty environment combinations.
- TargetArch is Aarch64, X86_64, Wasm32 (:207-213); TargetOsKind has no console OS (:224-241); ObjFormat is MachO/Elf/Coff/Wasm (:244-250).
- TargetProfile (:320-332) describes architecture, OS, pointer width, C ABI, narrow/bool extension convention, object format, weak-symbol strategy, blame section, errno and endian. TargetSpec (:565-570) is CLOSED:
  ~~~blood
  Darwin(DarwinTarget)
  Linux { arch: NativeArch, libc: LinuxLibc }
  Windows(NativeArch)
  Android
  Wasm32(WasmEnv)
  ~~~
  parse_triple_checked (:965-1047) parses only known OS/vendor/env spellings and rejects unknown combinations. A new arbitrary LLVM triple is not passed through to Clang.
- Default CPU floor matters to game distribution: skills/blood/SKILL.md installation section and docs/guide/perf.md:38-39 describe x86-64-v3/AVX2 default and BLOOD_CPU overrides (generic or explicit CPU). Windows docs :18 suggests BLOOD_CPU=x86-64 without AVX2. Linux/SteamOS compatibility must include libc floor, CPU selection and actual runtime integration tests, not just “x64.”
- SteamOS has no dedicated profile; it is a candidate for Linux x86-64 output. This research establishes no Steam integration, Steam Runtime packaging, Steam Deck certification or console-specific services.

### Meaning of the outputs

- exe: a program with a Blood-owned runtime and process entry.
- cdylib: an independently embedded C-callable shared image, including a private/hidden runtime. @export roots and --emit-header produce its public ABI.
- staticlib: a C-callable archive with Blood runtime objects. Only supported Apple arm64/Linux ELF; no Windows/Android archive writer. Final SDK/system linking is the outer toolchain's job; reached Link-only manifest data is refused (section 3).
- dylib: hot code image borrowing the compatible host's exported runtime, not a self-contained plug-in library. Distinguish from the operating system's generic word dylib.
- ir: LLVM text modules, native-source staging and a manifest/bootstrap scripts rather than native machine code. compiler/emit/emit_ir.blood:186-244 writes numbered .ll files, MANIFEST.txt, bootstrap.sh and (for Windows) bootstrap.ps1/resources; :249-256 deliberately removes host-specific LTO/PGO and can use a portable target-only compiler identity when local Clang is absent. This is a compilation handoff artifact.

### What emitted native code requires at run time

There is no GC/managed VM required by ordinary native Blood game code, but **GC-free does not mean runtime-free or freestanding**.

- std/rt/mem.blood:1-12 explicitly identifies the runtime written in Blood. :113-121 defines process RtRoot. Runtime and allocation support are normally compiled/linked into the release image or embedded archive/library.
- compiler/llvm/llvm_unit_rt.blood:356-390 generates runtime IR and platform C references. Native Windows includes malloc/free/_aligned_malloc/_aligned_free, UCRT stdio/exit, thread/exception OS calls; POSIX includes malloc/posix_memalign/free, write, errno, sigaction/sigaltstack/sigprocmask and _longjmp.
- std/rt/libc.blood:31-58 defines allocator/page/time services; :122-145,394-406 uses mmap/VirtualAlloc paths. std/rt/win32.blood:1-7,122 onward is a Blood-native Win32/UCRT adapter, not a MinGW/POSIX emulation layer.
- Native task/thread facilities need threads, atomics and thread-local state. std/tasks.blood:2026-2063 uses a process worker pool; runtime/OS adapters provide pthreads on POSIX and Win32 threads/synchronization on Windows. Do not claim a pure arithmetic function necessarily invokes every OS service, but a typical engine build reaches allocation/TLS/task/trap support.
- compiler/llvm/runtime/sigs.blood:644-655 chooses initial-exec TLS for Program/HostExport on ELF/Mach-O and dynamic-compatible TLS for loaded libraries; COFF uses platform thread_local.
- Native library trap recovery is _setjmp/_longjmp firewall, not a requirement for generic C++ exception unwinding through arbitrary foreign frames. compiler/llvm/ffi/cdylib_embed.blood:20-36 specifies nested export/callback boundaries, mutex poisoning/runtime restoration, zero return and per-thread trap record. Traps skip ordinary defers and can leak owned memory (examples/c-host/README.md:35). Programs normally trap to exit(101); uncaught typed failures exit 1.
- Link defaults include libm and, for Linux GNU compatibility before glibc 2.34, libdl/libpthread (compiler/drive_core/link_policy.blood:1762-1773). Windows uses dynamic UCRT/MSVC system libraries (:1678-1687), including kernel32/synchronization/bcrypt/ws2_32/msvcrt/ucrt/vcruntime.
- Embedding threads are auto-adopted on first allocation; per-thread arenas/caches persist between calls and are released by pthread-key/Darwin TLS/Windows FLS exit hooks (cdylib_embed.blood:9-18,38-44,81-108). blood_thread_enter is not mandatory; blood_thread_leave is optional between calls (examples/c-host/README.md:32).
- Independent embedded libraries need unique --rt-prefix if linked together, especially static archives (c-host README :36). Their private roots mean std.hot handles from one are not valid in another.
- A dev-backend exception: compiler/emit/layer1.blood:1-3 builds a cached Linux-x64 shared resident development runtime, and compiler/emit/dev/x64.blood:5-9 selects a special executable Dev/Test route. Do not infer that every development launcher is a standalone shipping executable. Normal native release/embedding output is not dependent on installing the blood CLI on the player's machine.

### Web environment

docs/guide/ffi.md:53-60: freestanding wasm32-unknown-unknown and WASI Preview 1 outputs, SIMD128 on by default, optional -mno-simd128, memory export and allow-undefined imports. Single-threaded PoolTasks runs inline; no OS-thread parity.

compiler/llvm/llvm_unit_rt.blood:360-364 supports a truly freestanding page source only for Wasm32Unknown, otherwise errors “no freestanding page source for target ...”. compiler/llvm/runtime/freestanding.blood:61-104 builds a target page-source allocator; Wasm traps use unreachable, not the native zero-return firewall (cdylib_embed.blood:47-54).

WASI support documented here is Stdio only; browser clocks/files/network/audio are not magically supplied. std/sys.blood:5-7 says Clock.Live on freestanding wasm fails to link; import a host clock through shareable extern service and provide a layer. JS must handle memory growth/view refresh, BigInt u64 and alloc/free exports. Web needs an explicit host/runtime adapter.

### iOS and Android as embedding precedents

- iOS example: docs/guide/ffi.md:48-51 supports --target ios-arm64 --emit staticlib with SDK environment overrides; link_apple.blood:49-72 finds Xcode SDK through override or /usr/bin/xcrun. pkg/ui/ios/BloodViewController.h:3-4 tells the app to link its generated BloodApp.h/archive, the Objective-C controller and mac/metal_mac.m, on the main thread. The OS app's startup, bundle/signing/lifecycle and platform renderer still exist outside Blood.
- Android example: pkg/ui/android/README.md:3,14-19 describes one app cdylib combining Blood code with C23 ANativeActivity host and optional bootstrap/Vulkan/text adapters. :31-38 shows an @export("JNI_OnLoad") function forwarding to a foreign Bridge. :41-48 uses System.loadLibrary("app") in a Java Activity; an alternative zero-Java NativeActivity APK is documented (:16). The NDK/surface/app packaging supplies the environment.
- compiler/drive_core/toolchain/android_ndk.blood:4-10,38-50,150 onward supports NDK discovery for macOS/Linux/Windows host layouts, validates Clang/lld/sysroot/CRT files. These are real “embed into another toolchain's app” mechanisms; they are not a generic portable app packager.

### Cross-compiling from Windows and Windows host maturity

Windows is a native compiler host, not merely an output target. docs/windows-bootstrap.md:3-24: experimental, no C shims/POSIX layer; Clang 16+, lld-link, MSVC C++ Build Tools, Windows SDK; Windows uses external clang.exe rather than in-process LLVM-C.dll. :8-10 carefully distinguishes recent compiler self-reproduction/new-project success from full UI/tests that were last proven before the store rewrite.

--target can request supported foreign targets and --emit ir can export without a local target linker/SDK. Windows NDK discovery and wasm-ld hints explicitly exist (android_ndk.blood:10,44-45; link_toolchain.blood:1133). Windows ARM64 linking finds ARM64 MSVC/SDK libraries. Thus **some cross compilation from Windows is implemented; there is no justified blanket “Windows cannot cross-compile.”**

Equally, **there is no evidence all targets can be fully linked on Windows out of the box**. Linux native links require a target sysroot/cross Clang wrapper (docs/targets.md:42-43); macOS/iOS archive/link/sign support is documented on macOS/Xcode with xcrun. IR handoff lets a Windows developer delegate the native final compilation/link/package stage to the proper OS/SDK environment, without pretending a custom --target string alone supplies it. No Windows-host cross-build was run here.

Windows releases/install/bootstrap are documented in windows-bootstrap.md:32-106. Link uses UCRT with embedded UTF-8/long-path/per-monitor manifest. Automated toolchain download/default switching remains unsupported on Windows per packages guide :77. Treat the host as promising but explicitly experimental.

### Console feasibility: what would actually need adding?

**Verdict: no Xbox/PlayStation/Switch target or verified console deployment path exists in this snapshot. A console port is plausible engineering work for an SDK holder, not supported today and not established by “LLVM + C ABI.”**

For a console with x86-64 or AArch64 and a Clang-compatible SDK, likely work is:

1. Extend TargetSpec/LlvmTarget/TargetOsKind, parsing, profile and ABI classifications. Match the SDK's exact C ABI, data layout, target CPU/features, object/relocation rules, weak symbols and TLS conventions. Existing instruction set support only covers part of this.
2. Port/select runtime platform services: allocation/page mapping, thread creation/parking/atomics, TLS and foreign-thread cleanup, clock, errno, traps/fault handling and process/host-entry semantics. Avoid assuming a console OS is Linux/Windows just because it has ELF/COFF or a similar CPU.
3. Add compiler SDK/toolchain detection and compile/link/archive policy, sysroot/lib paths, restricted Link manifest options, and target pruning. Current FfiSpec has no generic per-console stanza and staticlib policy is closed to Apple/Linux.
4. Either integrate Blood IR/objects into the authorized SDK build, with its native app/packaging/signing process, or implement a native archive/library output route accepted by that SDK. --emit ir is useful as a host-independent handoff only AFTER Blood can generate the correct supported target/runtime ABI.
5. Bind platform device/services and validate on real dev hardware; SDK licensing/toolchain availability/requirements were not available to inspect. No claim is made about private console ABI details.

“Host-free” means producing IR need not have the final host compiler/SDK installed; it does NOT make IR target-independent, remove linked runtime/OS contracts, grant a new target, or satisfy console packaging/certification. LLVM version/IR compatibility with an SDK's Clang must also be tested. For Xbox, desktop Win32/MSVC output is evidence of related implementation experience, not proof it is accepted by the Xbox SDK.


## 6. Concurrency and determinism for a game loop

### Actual task/pool APIs

- docs/guide/concurrency.md:3-20 states the intended split: code needs std.tasks.Tasks; main/test provides std.tasks.PoolTasks for native OS-thread parallelism. A main that supplies it omits Tasks from its needs row. Scheduler capability gates external access.
- std/tasks.blood:520-566 declares Tasks operations and documents scope propagation:
  ~~~blood
  pub service Tasks {
      fn scope_enter(parent: CancelToken, max_concurrency: Option<u64>) -> ScopeFrame
      fn scope_exit(frame: ScopeFrame)
      fn fork(frame: ScopeFrame, job: || -> ()) -> Task<(), NoError>
      fn join(task_id: u64, cell: TaskCell)
      fn cancel(token: CancelToken)
      fn is_cancelled(token: CancelToken) -> bool
      fn width() -> u64
      fn carrier_limit() -> u64
      // token / scope_context / join_raw / yield_now also exist
  }
  ~~~
  This is a reduced quotation of the service, omitting from clauses; exact source is :526-566.
- PoolTasks implementation is std/tasks.blood:2043-2063; comments :2026-2042 describe work stealing and caller/scope-assisted joins, runnable tokens, carrier-thread limits and inline fallback.
- Scope syntax: scope joins children at exit; fork returns linear Task<T,E>; Task.join(move t) -> Result<T,E> / join_ok; all/race/race_ok cancel and join siblings according to result policy (guide :10-14; std/tasks.blood:397-492).
- Cancellation is cooperative. par_for and par_for_chunks_mut intentionally finish all items/chunks even after cancellation; with_timeout must still join, so it is not a hard preemption mechanism. Blocking services need concurrent progress. Guide :14 lists which waits wake on cancellation and which do not.
- Worker width defaults to usable CPUs, can be set with BLOOD_THREADS in 1..=4096, and is limited by carrier availability (std/tasks.blood:542-560). Each carrier reserves an 8 MiB stack (:562-565). Queues can grow up to 16,384 slots; allocation/thread/queue exhaustion can force inline execution (:2035-2038). This is not a promised real-time job scheduler.
- Parallel helper signatures:
  ~~~blood
  pub fn par_map<T: ?Discard, U>(
      items: [T], f: |T| -> U from {}
  ) -> Vec<U> needs { Tasks }              // std/tasks.blood:2590

  pub fn par_for<T>(
      items: [T], f: |T| -> () from {}
  ) needs { Tasks }                       // :2716

  pub fn par_for_chunks_mut<T: std.Portable>(
      mut items: [T], chunk_len: u64,
      f: |u64, mut [T]| -> () from {}
  ) needs { Tasks }                       // :2966

  pub fn par_map_dynamic<T: std.Shareable, U: std.Portable>(
      items: [T], chunk_len: u64, f: |T| -> U from {}
  ) -> Vec<U> needs { Tasks }              // :3039
  ~~~
  Source uses legacy pipe closure spelling, still accepted; modern docs use arrows.
- par_map preserves output order (guide :18). par_for_chunks_mut (:2960-3008) creates provably disjoint mutable slices, dynamic atomic chunk claiming, zero chunk length traps; one-thread path loops chunks in order. This is a good primitive for independent entity/component updates. No inference should be made that callbacks with the same chunk index always run on the same thread.
- Workers can only reach shareable service/state (guide :20; std/tasks.blood:520-525). Mutex/Atomic/Shared provide controlled shared state; arbitrary captured mutable layer state is refused at worker crossing. Most std.sys blocking waits lend runnable capacity; C/most std.os calls do not.

### Deterministic scheduler != deterministic native parallelism

std/tasks.blood:1991-2023 is explicit:

- fiber_seed(seed: u64) seeds the VM scheduler's interleaving (:1997-1998).
- Tasks.Deterministic uses fibers in the BIR VM, width 1 and carrier_limit 64.
- Natively the same layer runs forks INLINE on the calling thread; it is not a replay of a native worker pool.
- std.tasks.SimClock (:1999-2005) reads fiber_now for monotonic/wall time and parks virtual sleeps. fiber_now is zero natively (:1995-1996); hence native SimClock stays at zero and sleeps do nothing. First race arm can win natively even if another has a shorter virtual sleep.
- blood test --engine vm forces the VM, but refuses tests that require native services/PoolTasks behavior (guide :5). Pure task tests can explore fibers; tests using genuine host effects must use native integration checks instead.
- WebAssembly runs one task at a time; PoolTasks inline, width 1. A receive that needs a later task can never complete; with_timeout does not make it concurrent (guide :7).

### Clock layers are separate choices

- std/sys.blood:1-19 defines shareable Clock with now, wall, zone_offset, sleep; now is monotonic nanoseconds, not simulation tick time. Clock.Live is host time; default Host bundle includes it (std/sys/host.blood:1120).
- std/test/layers.blood:730-742, Clock.Fixed always returns zero/epoch/UTC and skips sleep.
- :759-790, Clock.Test creates fresh Shared<Mutex<ClockTestState>> per provide; TestControl.advance, set_step, reset, reading (:748-756) steer it. sleep immediately advances virtual time. Construction involves real state allocation; it is not a zero-cost stateless provider.
- std/sim/env.blood:342 and :409-423 provides a DIFFERENT std.sim.SimClock backed by ClockCtrl/SimClockStore, useful with in-memory simulation services. Its sleep advances a controlled counter. std.sim.SimRandom (:426-430) consumes a shared Tape. Do not confuse this controllable simulation clock with std.tasks.SimClock's VM fiber clock.

### Fixed-timestep engine design implied by these facts

The runtime supplies worker execution, not a game loop/fixed-step accumulator. Architectural inference:

1. Outer host reads Clock.Live (or platform frame clock), accumulates elapsed time and dispatches a bounded number of fixed dt simulation ticks. Keep wall/pacing time out of the state transition function.
2. Simulation accepts tick index, fixed dt, immutable input snapshot, explicit RNG state/seed, and owned world storage. Execute independent writes with par_for_chunks_mut and explicit phase barriers/joins. Avoid giving each worker “current wall clock” or a scheduler-sensitive random stream.
3. For interactions, use immutable previous-state reads plus disjoint next-state writes or per-chunk command buffers; merge in a specified chunk/entity order. Atomics/locks remove races but do not by themselves define deterministic event/reduction ordering.
4. Production provides PoolTasks. Unit/property/replay tests can use Tasks.Deterministic plus Clock.Fixed/Test or controlled std.sim services. Test explicit fork/synchronization protocols under VM seeded fibers separately; simply setting deterministic width 1 on a par_* helper exercises its sequential path.
5. Native tests across thread widths exercise actual parallel code. Record input/tick/RNG streams and hash/snapshot resulting state in a canonical order. These are engine requirements, not automatic guarantees from PoolTasks.

There is no documented guarantee here of bit-identical floating-point simulation across different CPUs/LLVM versions/targets. Native dynamic scheduling and floating reduction order remain design hazards. A fixed timestep alone does not make a game deterministic, and a passing seeded VM test does not certify native thread execution.

### Missing pieces / engine implication

No ready-made ECS scheduler, fixed-step simulation runner, cross-platform deterministic math mode, rollback netcode, authoritative replay log or persistent task graph was identified in this slice. Services/layers allow their dependencies to be faked cleanly; the engine must define update phases, data ownership, replay protocol and determinism contract.

## 7. Testing/profiling tools for gameplay code

### Property input generation and replay

- docs/guide/testing.md:5-15:
  ~~~blood
  test "round trip" (seed: u64, mut t: std.Tape) {
      // draw structured inputs, then assert properties
  }
  ~~~
  Seeded tests normally run seeds 0..7. Tape-parameter tests run only in the VM, generate failure replay tokens and shrink failed assertions.
- std/tape.blood:21,37,92-156 defines Explore/ShrinkCandidate/StrictReplay Tape state; fresh(seed), replaying/replaying_strict and pick(n). Draw is not an implicit global random number generator.
- std/draw.blood:143-151:
  ~~~blood
  @deriver(std.draw.derive_draw,
           uses: [std.draw.pick_tag, std.Tape.step_in, std.Tape.leave])
  pub trait Draw {
      fn draw(mut tape: std.Tape) -> Self from {};
  }

  pub fn std.Tape.draw<T: std.Draw>(mut t: std.Tape) -> T
  ~~~
  @derive(std.Draw) synthesizes generators for structs/enums; actual quote-based implementation is :628-973. It supports nested shapes/variant choice and bounded recursion tracking. Tape methods provide bool, pick, numeric spans, bytes/ASCII/UTF8, bounded vec and assumptions (verify README :133-150).
- CLI controls (testing guide :34-44): --seed/--seeds, --trials, --fuzz candidate count/time, --replay bt1_..., --engine vm|native, --trace one VM case, tags, timeout and guard/sanitizers. These make small deterministic gameplay invariants practical: entity handle round trips, serialization, collision solver conservation bounds, state transition laws, asset parsers.
- Exact replay requires the same meaning/order of draws and controlled environment. A token is not automatically a game replay recording. VM constraints apply to property tests and fiber scheduling.

### Model checking, conformance and state machines

pkg/verify is real pure-Blood implementation, not a wrapper around a separate external verifier.

- pkg/verify/model.blood:571-584:
  ~~~blood
  pub trait Model<S, A> {
      fn init(m: Self, mut out: Vec<S>)
      fn actions(m: Self, s: S, mut out: Vec<A>)
      fn step(m: Self, s: S, a: A) -> Option<S> from {}
      fn check(_m: Self, _s: S, mut _broken: Vec<FailureId>) {}
  }
  ~~~
  Model carries configuration only; transitions/checks are pure. Caller buffers are cleared/reused.
- pkg/verify/space.blood:3-11,179-204: BFS exploration, max_states/max_depth/deadlock options, shortest counterexample paths, exact/folded state spaces, Spec.try_explore returning Explored with verdict, and Spec.explore asserting assert_proved.
- Model/Proof output types at model.blood:667-675 and README:22-43 distinguish Proved, Bounded, Sampled, Violated, Unknown. A state/depth budget hit is NOT a proof; empty/all-rejected/incomplete input is explicitly inconclusive.
- README:67-80 maps implemented drivers: liveness via SCC/temporal/fairness analysis, conformance/refinement to real SUT, linearizability checking, Tape property/differential testing, campaigns/walks, shrinker, reachability guidance and mutation “break gates.”
- README:84-94 qualifies folded liveness and bounded concrete folding; no “prove arbitrary engine correct” claim follows.
- Gameplay uses: bounded inventory/ability/scene-loading state machines, resource ownership protocols, editor command undo models, job queue/channels and deterministic simulation protocol abstractions. Huge continuous physics/world state would need a deliberately finite abstraction.

### Snapshot tests

- std/asserts.blood:147-163:
  ~~~blood
  pub fn std.r#test.expect(got: str, content: str)
      needs { std.r#test.Asserts }
  ~~~
  Resolver attaches source location; mismatch can be rewritten IN SOURCE by blood test --update. compiler/drive/test_run/expect.blood:1,819-827 verifies the captured source snapshot before rewriting.
- compiler/drive/test_run/exec/entry.blood:16-17 refuses --update with --frozen or --engine vm; exec/run.blood:2772 refuses update for property tests. Thus updateable text snapshots are a located native test workflow, distinct from VM Tape shrinking.
- Serialize canonical world/commands/asset manifests to text and snapshot those; the tool does not automatically understand/render gameplay scenes or visual image diffs.

### Allocation and performance budgets

- docs/guide/perf.md:42-45: @budget(max_steps: ..., max_heap_allocs: ..., max_buffer_copies: ...) is a compile-time error during const evaluation and runtime trap in fn when exceeded.
- skills/blood/references/traps.md:81-99 explains heap deadline/TLS instrumentation and cross-unit inlining effects; place @budget(max_heap_allocs: 0) on a private test wrapper or outer update loop after setup/warm-up rather than every tiny hot leaf.
- docs/guide/perf.md:20,40: per-thread std.perf.heap_allocs, heap_bytes, buffer_copies; verify EACH worker in parallel code. A caller-thread budget is not evidence that every worker or third-party C allocator allocated nothing.
- Existing precedent: pkg/audio/tests/zero_alloc_tests.blood and pkg/audio/sample/voice.blood:62-66 explicitly establish setup-versus-hot-path allocation contracts. (The zero_alloc test file was discovered; the implementation/header and budget docs were read, not that entire test suite.)

### Benchmarking and profiling

- docs/guide/perf.md:22-34:
  ~~~blood
  pub fn bench_update(mut b: std.perf.Bencher) -> u64 {
      let n: u64 = 0
      while b.step() { n = n.wrapping_add(1) }
      n
  }
  ~~~
  This is a placeholder benchmark illustrating the exact protocol, not an engine benchmark. blood bench discovers public bench_* taking mut Bencher and returning u64; no needs/fails/requires/type params. Bench functions declaring needs fail before any runs. --samples, --hw, --save/--compare are available.
- profile guide :9-20: blood profile ENTRY --lines, --callers, --fn ... --asm, --alloc, --heap-live, --static/--prove; baseline comparisons and program stdout checksum. Use an executable profiling entry for whole-loop/worker/native API scenarios rather than assuming bench supports arbitrary host services.
- :36-39: release keeps safety/overflow checks; optimization, ThinLTO/PGO and CPU settings are configurable. Compare like-for-like checks/CPU/features and after warm-up.
- --ubsan instruments C/Objective-C, not Blood arithmetic/bounds (testing guide :43); Blood already emits its own checks. ASan/TSan/native tests complement VM properties.

### Missing pieces / engine implication

This is unusually useful infrastructure for a pre-alpha gameplay core: generated random inputs, shrinking/replay, finite protocol checks, deterministic fake services, source snapshots and allocation budgets. It does not replace a game replay format, hardware integration tests, actual worker-thread race checks, audio latency measurements or per-platform performance gates. No performance numbers were measured here.


## 8. Scripting: pkg/lua

### It is a Blood interpreter, not Lua C bindings

pkg/lua/README.md:3-4 explicitly calls it an EARLY pure-Blood sandboxed Lua 5.1 interpreter with zero FFI, unsafe, host caps or external deps beyond std. pkg/lua/package.blood:1-8 confirms caps: [] and no ffi/deps. Implementation is in lexer.blood, parser.blood, types.blood, vm.blood, stdlib.blood, pattern.blood and format.blood.

Traceable compile/run path:
- pkg/lua/parser.blood:1329: compile(src: [u8], limits: Limits = Limits.standard()) -> Chunk fails { Error }.
- types.blood:219-223: immutable Chunk owns Vec<Proto>, reusable across VMs.
- vm.blood:2035-2052, run_chunk resets the per-run step counter, loads protos, creates main Lua closure, calls call_sync, converts results and resets transient execution state. This is a bytecode/stack VM path, not liblua or LuaJIT.
- vm.blood:2100-2147 constructors/persistent globals/host registration; :2151-2182 run/run_all/eval with or without Host.
- vm.blood:2188-2200, Vm.call / Vm.call_with_host invoke a global Lua function by name with [Value] args.
- vm.blood:2204-2213, take_output clears captured print lines; collect compacts unreachable VM objects between runs.

Public value boundary (types.blood:71-79):
~~~blood
pub enum Value {
    Nil
    Bool(bool)
    Num(f64)
    Str(Vec<u8>)
    Table(Vec<Entry>)
    Function
}
~~~
Strings are binary-safe; table values are materialized entry vectors at this boundary, not a direct mutable view of VM table storage. Value.Function is not a public typed closure handle to call arbitrarily; public call names globals. as_bytes_view and to_str provide raw/UTF-8 conversion (README :71-76).

### Embedding host functions

types.blood:202-217:
~~~blood
pub service Host default Host.Null {
    fn call(name: str, args: [Value]) -> Vec<Value> fails { Error }
    fn print(line: str)
}
~~~

Vm.register_fn(name) creates a named global dispatching to Host.call (vm.blood:2135-2137). A Blood layer implements the host API, and caller uses *_with_host:

~~~blood
// Illustrative adaptation of pkg/lua/README.md:49-68.
priv layer GameHost: lua.Host {
    fn call(name: str, args: [lua.Value]) -> Vec<lua.Value>
        fails { lua.Error }
    {
        if name == "entity_count" {
            return [.Num(42.0)]
        }
        fail lua.Error.host("unknown host function")
    }
    fn print(_line: str) {}
}

let vm = lua.Vm.new()?
vm.register_fn("entity_count")?
let result = provide { GameHost } {
    vm.eval_with_host("return entity_count()")?
}
~~~

The example count is a placeholder for engine data. A real layer can own/borrow allowed state or ask for engine services; there is no need to store a capturing Blood callback in Vm. This also means host-function polymorphism comes from compile-time service wiring plus the named dispatch, not a dynamic registry of stored capturing Blood closures.

Errors from Host.call participate in pcall/xpcall, but ErrorKind.Limit cannot be caught and aborts execution (README :44-47,91-98). Host.Null rejects host calls, so failing to provide a host cannot silently grant access.

### Supported semantics, sandbox and limits

- README :80-90: Lua 5.1 core syntax, bytecode closures/upvalues, proper Lua tail calls, varargs/multiple returns, metamethods except __gc/__mode, pcall/xpcall, base/table/string/math/bit subset.
- types.blood:47-56 default Limits:
  ~~~blood
  max_steps: u64 = 10_000_000
  max_depth: u64 = 200
  max_tables: u64 = 262_144
  max_mem_bytes: u64 = 67_108_864
  ~~~
  README :91-98 adds a fixed 64 native reentry-frame cap and explains compile/run budgets. Vm.set_limits can change subsequent runs (:2129-2132).
- Deterministic math.random is explicitly seedable with Vm.set_seed (vm.blood:2124-2126). Deterministic default table/string hash key is used without OS randomness; custom key is supported for untrusted keys (README :27-40). This is an embedding choice, not a promise of cross-platform full simulation determinism.
- No coroutine.*, getfenv/setfenv, userdata, weak tables or __gc; intentionally no io/os/debug/package/dofile/loadfile/load/loadstring (README :100-105). There is no built-in file module loader, native extension ABI or filesystem access.
- README :106-111: allocation is charged; temporary buffers are refunded; unreachable arena objects are reclaimed only by Vm.collect on a quiescent VM. collectgarbage during a script is a no-op returning zero.
- **Thus the native Blood language is GC-free, but this Lua VM still has an explicit garbage-collection phase.** Plan that collection outside sensitive gameplay/audio loops.

### Performance evidence and missing pieces

No comparative throughput/latency numbers or LuaJIT/JIT tier were found in the inspected package. It is an early interpreter, not performance-compatible by inference with LuaJIT or production console Lua ports.

Host-call implementation is concrete overhead: pkg/lua/stdlib.blood:446-482 allocates/converts a Vec<Value> for arguments, dispatches Host.call, allocates return-vector storage and converts results back. vm.blood:2069-2078 similarly converts host-supplied call arguments. This is not a zero-allocation per-entity hot-call boundary. Compile chunks once; batch host operations; profile actual scripts; schedule Vm.collect explicitly.

### Engine implication

Useful for sandboxed game logic/tools written in a constrained Lua subset while retaining an all-Blood implementation. Use stable entity/resource IDs and coarse commands/value data across Host; no userdata or native object-pointer bridge is available here. The engine must add module/package loading, script asset lifecycle, script hot-state serialization/reload, scheduling/yield semantics if desired, and its own performance budget. Lua support does not supply a Blood source interpreter/hot-reload engine.

## 9. Language/API limits, derives, services and runtime cost

### Current gaps that directly affect engine API design

Primary gap list: docs/guide/traps.md:39-45, reinforced by skills/blood/references/language.md:301-341,361 onward and docs/features/ownership-spec.md:146-155.

1. **No trait objects/dyn, associated types or generic trait methods.** Use closed enums, static generic bounds, or services/layers. A generic trait as such exists; the absence is generic methods/associated types, not all traits. Runtime polymorphic Component/Renderer/Asset objects cannot simply be heterogeneous Vec<dyn Trait>.
2. **Stored Blood closures cannot capture.** Capturing closures can be passed directly as second-class call arguments, but storing/returning needs fn(T) -> R with no captures, needs or fails (skills language :301-341; traps reference :44-45). Use explicit state+fn tables, enum commands, IDs or services. A usual engine event-bus “store arbitrary closure capturing entity state” API is not supported.
   - This is separate from pkg/lua closures (interpreter implementation) and @objc_block's special captured heap-block bridge.
   - Bare stored fn pointers are also NOT Storable for hot boxes; use FnToken and reconstruct handlers (section 2).
3. **No arithmetic operator overloads.** Eq/Ord implement comparison operators, but + - * / %, bitwise/unary/logical stay built-in. Vec3.add/scaled, Matrix.mul etc are explicit methods; a custom vector cannot use idiomatic a + b via a trait. No as casts; use explicit conversion methods. Source: skills language :378-382 and docs/guide/traps.md:42.
4. **No imports.** Explicit public qualified paths; only @prelude names bare. Package naming/API depth matters.
5. **No blanket implicit sharing.** Owned affine/linear values, explicit move/clone, and borrow modes shape API design. Vec/Box own storage; Shared uses atomic RC. Copy is structural/explicit; views do not keep owners alive (skills language :110-150; SKILL.md Ownership). Event data and asset lifetime APIs must account for these rules.
6. **No arbitrary user implementations of structural marker traits.** Copy/Clone/Discard/Storable/Portable/Shareable are structurally decided; explicit impls and derive(Clone) are refused (skills language :366-381; compiler/check/types/traits/coherence.blood:538-547). These are not unchecked escape hatches for engine handles.
7. **No user @interior_mut.** std/compiler-only; app code uses std.sync primitives (skills language :149-151). A custom ECS borrow escape cannot simply opt out.
8. **Layers cannot capture a mut borrow.** Only view/move constructor state and explicit owned let state; multithread crossing needs shareable state. This favors passing world buffers directly to update functions and using owned Shared<Mutex/...> only where actual sharing is required.
9. **Checked arithmetic/bounds remain in release; conversions have their own semantics.** docs/guide/traps.md:18-24: integer add/sub/mul/shift/div traps unless deliberate wrapping; narrowing integer conversions truncate/wrap, float-to-int saturates/NaN->0. Expected malformed asset/network data should use typed failures/checks rather than unwinding assumptions.
10. **Traps skip defers and tail calls are not guaranteed.** docs/guide/effects.md:62 and traps.md:24. Explicit loop+continue for unbounded dispatch; expected failures should be fails/catch. Do not equate typed failure cleanup with trap cleanup.
11. **Collection “get/filter/slice” can clone/allocate.** traps guide :26-37 and skill traps :129-142 list borrowing alternatives. Enforce allocation budgets around actual engine loops instead of relying on short method names.
12. **Iteration/generic rough edges remain.** Gap guide :43 says no Map.iter/Vec.iter; use for loops/for_each/map/fold. std.SoA's own comment (std/soa.blood:32-38) records missing generic Iter-impl and borrowed/field-aligned layouts in that derive. Do not treat all plausible generic metaprogramming combinations as production-ready.

These are API constraints rather than reasons a game engine is impossible. A data-oriented ECS with typed IDs, homogeneous storage, explicit methods, command enums and compile-time platform services fits better than a classic class hierarchy plus capturing callback graph.

### What package authors can derive

This is real compile-time reflection/code generation written in Blood:

- std/meta.blood:1-6:
  > A trait's @deriver(f) names a pure, @budget-bounded function fn(Schema) -> DerivePlan or fn(Schema) -> DerivePlan fails { std.meta.Refused }. During expansion, the compiler evaluates the deriver in the BIR VM and checks the generated definitions like hand-written code.

  Handles refer only to reached schema definitions; a deriver cannot forge arbitrary definition hashes/names.
- A package declares a trait with @deriver(package.derive_x), optionally uses, outputs, forward_derives and attribute schema metadata; users write @derive(package.Trait). This is not restricted to built-in std derives: pkg/abi/bridge_derive.blood:10-19 is a package-owned example. The exact real minimal line is:
  ~~~blood
  @deriver(abi.derive_c)
  pub trait C { fn c_decl(probe: Option<Self>) -> str }
  ~~~
- Schema (std/meta.blood:301-312) carries target, trait_def, reached defs/types, implemented types, explicitly permitted uses, layouts and derive attributes.
- Field/Variant/FnSig metadata (:142-188,214-232) includes names/types, field defaults, per-trait attrs, docs, privacy, borrow/refinement information, variants, parameter convention, return type, needs/fails and export name. Layout metadata (:315-327) includes written repr/align and field alignment.
- Builder/nodes/quote APIs construct typed AST in arenas. std/meta/nodes.blood:55-117 defines ExprNode; :209-229 has Quote trees/name placeholders. This enables generating executable code rather than string macro substitution.
- std.meta.DerivePlan (meta.blood:622-651) can:
  - Emit an implementation of the trait;
  - Refuse with field/reason;
  - Define a companion function (such as C_for_f);
  - Items emit several definitions.
- std.meta.Item (meta.blood:537-591) supports Layer, Fn, Type(enum), Struct, Impl and Const; generated layers have params/needs/ops, generated functions have explicit signature and inferred fails, and sibling types get named bindings before dependent items.
- Generated items still pass normal privacy, ownership, capability, type and budget checks; no general arbitrary file I/O, compiler process execution, runtime reflection, or unrestricted source rewrite follows from a derive. Uses are explicit; AST handles are sealed. It is a promising route for serializers/component metadata/service adapters, not proof every desired ECS generator is already supported.

### Real nontrivial example: std.SoA

std/soa.blood:1-38,41-86,997-1006:

~~~blood
@deriver(
    std.derive_soa,
    outputs: [
        "struct {T}.SoA",
        "struct {T}.SoA.View",
        "struct {T}.SoA.Ref",
        "struct {T}.SoA.Iter",
        "fn {T}.SoA.new",
        "fn {T}.SoA.with_capacity",
        "fn {T}.SoA.len",
        // real source lists all operations and Default impl
    ],
    forward_derives: ["{T}.SoA"],
    uses: [
        std.Vec, std.Vec.new, std.Vec.with_capacity,
        // abbreviated; source lists every permitted operation
    ],
)
pub trait std.SoA {}

@budget(max_steps: 500000)
pub fn std.derive_soa(s: std.meta.Schema) -> std.meta.DerivePlan {
    try {
        build_soa_plan(s)?
    } catch {
        std.meta.Refused { field, reason } =>
            std.meta.DerivePlan.Refuse { field, reason },
    }
}
~~~

The outputs and uses lists above are abbreviated; the exact file lists every generated name and permitted handle.

The implementation emits one private Vec<F> column per field, public slice View and borrowing Ref, zipped Iter, new/with_capacity/reserve/push/pop/swap_remove/set/get_view/view_of/view_of_mut/iter/clear/truncate, and Default (std/soa.blood:3-19). At :997 it returns DerivePlan.Items with accumulated types/pats/exprs/items. This is directly relevant to ECS component storage and zero-clone access.

It accepts non-empty, non-linear structs, including generics, but refuses borrowed/unreflected fields and field-level align; source :28-38 records remaining generic Iter and borrow/alignment gaps. Private columns prevent ordinary external code resizing one column independently. Source :21-26 even handles unequal columns defensively for in-home/JSON construction. This is a substantial working derive, not just planned reflection.

### service, layer, bundle and stateful cost

- README.md:26 expressly says the compiler resolves service calls at compile time. docs/guide/effects.md:21-24 and skills language :241-291 define the syntax:
  ~~~blood
  pub service ClockLike {
      fn now() -> u64
  }

  pub layer ClockLike.Fixed: ClockLike {
      fn now() -> u64 { 0 }
  }

  pub bundle TestServices = { ClockLike.Fixed, std.sys.Stdio.Null }
  ~~~
- A service is an open compile-time interface/effect requirement, not a runtime singleton registry or a trait-object vtable. A layer supplies operation implementations; a bundle names several providers/requirements. Distinct dependencies are topologically ordered, wrapping same-service layers stack left-to-right, cleanup is LIFO (effects guide :21-24).
- Implementation evidence: compiler/cfg/layer_call.blood:3-16,47-58 describes hidden state views/capabilities; select_method (:102-135) resolves the exact captured provider occurrence and forwarding route. State is passed through hidden arguments to the selected operation, not looked up in a global dependency container each call.
- Stateless service/layer/bundle composition therefore need not allocate or dispatch through a vtable. It can become direct specialized calls and be inlined by normal optimization. This does NOT promise every provider operation has zero cost: logging/locking/FFI still do their work, and specialization can produce more code.
- Stateful layers initialize on a provide frame, with view/move parameters, ordered let steps and deferred cleanup (skills language :287-291). Runtime cost is construction/storage plus hidden state references, field accesses and the operations/cleanup chosen. There is no implied heap allocation just because something is a layer.
- Conversely, real stateful constructors can allocate/lock: Clock.Test at std/test/layers.blood:765-790 explicitly builds Shared<Mutex<ClockTestState>>; mutex reads in :725-727 lock it. This is an example of provider-chosen cost, not unavoidable dispatch overhead.
- Shared/cross-thread layers pay atomics/locks required by their state; pure local mutable layer capture is rejected at worker crossings. Ops may narrow/omit fails, not widen; a layer cannot implement an extern service directly. To mock/wrap foreign code, define a Blood service and write a layer whose explicit method bodies call the foreign dependency (skills language :274-285).
- Default auto-wiring is limited to appropriate root main/stateless infallible parameterless default layers; stateful/fallible/default-constructor cases require explicit provide (guide/effects.md:9,13). Host services are roots-only provisioning; helpers declare needs.
- These compile-time dependencies make native/mock/replay environments interchangeable at build/test call sites. They do not create a runtime-selectable rendering/audio backend object or arbitrary dynamically loaded service implementation. For a runtime backend choice, use an enum branch, an explicit typed C function table, or separate build roots; assess extra code size/dispatch explicitly.

### Missing pieces / engine implication

No first-class dynamic plugin object system, runtime reflection/closure heap, arithmetic operator extension or automatic hot-state migration is supplied by this language snapshot. Derives and services make an explicit data/service-oriented API attractive, but should be validated with a small engine prototype on the pinned compiler before scaling generic ECS/asset/editor APIs. Pre-alpha source compatibility is not promised (skills/blood/SKILL.md pre-alpha notice).

### Files Read

All paths below are relative to the supplied checkout. “Read” includes targeted source ranges and symbol/search inspection, not necessarily every line in a large file. No repository code was executed. This list excludes unrelated search hits.

Language/project documentation:
- skills/blood/SKILL.md
- skills/blood/references/language.md
- skills/blood/references/traps.md
- docs/guide/ffi.md
- docs/guide/packages.md
- docs/guide/concurrency.md
- docs/guide/testing.md
- docs/guide/perf.md
- docs/guide/effects.md
- docs/guide/traps.md
- docs/guide/language.md (targeted gap/search comparison)
- docs/features/ownership-spec.md
- docs/targets.md
- docs/windows-bootstrap.md
- docs/compiler-workflow.md (build/hot-output references)
- docs/style.md (targeted visibility/effects search)
- README.md
- package.blood
- workspace.blood

Audio:
- pkg/audio/README.md
- pkg/audio/package.blood
- pkg/audio/core/buffer.blood
- pkg/audio/core/ring.blood
- pkg/audio/core/resample.blood
- pkg/audio/dsp/console.blood
- pkg/audio/dsp/kernel.blood
- pkg/audio/sample/voice.blood
- pkg/audio/sample/sfz.blood
- pkg/audio/score/score.blood
- pkg/audio/score/rack.blood
- pkg/audio/score/bounce.blood
- pkg/audio/sfx/README.md
- pkg/audio/sfx/package.blood
- pkg/audio/sfx/track.blood
- pkg/flac/README.md
- pkg/flac/package.blood
- pkg/flac/flac.blood
- pkg/flac/decode.blood
- pkg/flac/stream.blood
- site/README.md
- site/workspace.blood
- site/seq/main.blood (only non-musical header/ABI search)
- site/anime_seq/package.blood and main.blood (only non-musical header/ABI search)
- site/requiem/req_run.blood (only host worklet/URL integration search)

Hot/runtime/toolchain:
- std/hot.blood
- std/hot/rt.blood
- std/rt/mem.blood
- std/rt/libc.blood
- std/rt/win32.blood
- compiler/check/call/type_rule.blood
- compiler/check/types/traits/coherence.blood (marker-trait refusal search)
- compiler/codegen/target_profile.blood
- compiler/codegen/unit_input.blood
- compiler/codegen/runtime_sigs.blood
- compiler/codegen/c_ffi.blood (target C ABI search)
- compiler/bir/layout_hash.blood
- compiler/drive/build/targets.blood
- compiler/drive/build/product/model.blood (build-route search)
- compiler/drive/cli_parse.blood
- compiler/drive_core/target.blood
- compiler/drive_core/link_policy.blood
- compiler/drive_core/toolchain/link_publish.blood
- compiler/drive_core/toolchain/link_toolchain.blood
- compiler/drive_core/toolchain/link_exec.blood (cross/platform-route search)
- compiler/drive_core/toolchain/link_apple.blood
- compiler/drive_core/toolchain/android_ndk.blood
- compiler/drive_core/toolchain/win_lld.blood (DLL/import-library search)
- compiler/emit/emit_ir.blood
- compiler/emit/dev/x64.blood
- compiler/emit/layer1.blood
- compiler/llvm/llvm_unit_rt.blood
- compiler/llvm/runtime/sigs.blood
- compiler/llvm/runtime/freestanding.blood
- compiler/llvm/ffi/cdylib_embed.blood
- compiler/llvm/ffi/ccall.blood
- compiler/llvm/ffi/cargs.blood
- compiler/llvm/llvm_unit_rt_primitives_tests.blood (specific host/image test evidence)
- compiler/llvm/llvm_hot_unwind_tests.blood (specific compatibility test evidence)

FFI and packaging examples:
- std/ffi/ptr.blood
- std/ffi/cfn.blood
- pkg/abi/bridge_derive.blood
- pkg/abi/c_proto.blood (derive/header symbol search)
- pkg/objc/package.blood
- pkg/objc/README.md
- pkg/objc/objc.blood
- pkg/objc/try.blood (export-mode search)
- pkg/jni/package.blood
- pkg/jni/README.md
- pkg/jni/jni.blood
- pkg/blas/cblas/package.blood
- pkg/ui/package.blood
- pkg/ui/host/abi.blood
- pkg/ui/window/shell.blood (hot-box usage search)
- pkg/ui/motion/morph.blood
- pkg/ui/step.blood
- pkg/ui/android/package.blood
- pkg/ui/android/README.md
- pkg/ui/ios/BloodViewController.h
- examples/c-library/package.blood
- examples/c-library/README.md
- examples/c-library/main.blood
- examples/c-host/package.blood (header/FFI search)
- examples/c-host/README.md

Package implementation:
- compiler/drive_core/workspace/manifest.blood
- compiler/drive_core/workspace/manifest/parse.blood
- compiler/drive_core/workspace/discover.blood
- compiler/drive_core/workspace/discover_tests.blood (nested/internal/path tests)
- compiler/drive_core/workspace/manifest_tests.blood (nested-source tests)
- compiler/drive_core/workspace/pkg_mount.blood
- compiler/drive_core/workspace/lock.blood
- compiler/drive_core/workspace/locked_cache.blood (cache/authority search)
- compiler/drive/cache/target_dir.blood (cache/store search)

Concurrency/testing/derive/Lua:
- std/tasks.blood
- std/sys.blood
- std/sys/host.blood
- std/test/layers.blood
- std/sim/env.blood
- std/tape.blood
- std/draw.blood
- std/asserts.blood
- compiler/drive/test_run/expect.blood (snapshot rewrite/search)
- compiler/drive/test_run/exec/entry.blood (update refusal paths)
- compiler/drive/test_run/exec/run.blood (property update refusal)
- pkg/verify/README.md
- pkg/verify/model.blood
- pkg/verify/space.blood
- pkg/lua/README.md
- pkg/lua/package.blood
- pkg/lua/types.blood
- pkg/lua/vm.blood
- pkg/lua/parser.blood (compile signature)
- pkg/lua/stdlib.blood
- std/meta.blood
- std/meta/nodes.blood
- std/meta/read.blood (schema read helpers/search)
- std/meta/derive.blood (derive implementation signatures/search)
- std/soa.blood
- compiler/cfg/layer_call.blood
- compiler/link/plan_unit.blood (evidence/state planning search)

### Non-Obvious Things

1. Audio has voices AND a real zero-allocation block renderer, but no packaged device-output backend. “Streaming SFZ” is predecoded-memory playback; frame FLAC streaming is a separate building block.
2. audio.core/dsp/sample/score are directory/namespace organization inside package audio; audio.sfx is a genuinely separate nested package.
3. The site has app-specific AudioWorklet/Wasm integration, yet this is not a reusable pkg/audio WebAudio service and its JS host was not found in the tracked inventory.
4. --emit dylib and --emit cdylib have different ownership of runtime/root/TLS. Using independent cdylibs as if they shared std.hot handles is wrong.
5. HotStateAbiV3 JSON contains a digest generated with internal state-ABI domain v13; do not compare schema number to digest-domain number.
6. std.hot's broad no-linear header is older than its newer ?Discard/linear-preserving constructor/claim implementation. Storable rejects references/function pointers, not every linear owning value.
7. Native std.tasks.SimClock is zero/no-op; native deterministic forks inline. VM replay and native thread correctness require separate checks.
8. --allow-ffi does not grant fetched dependencies std.Unsafe. This matters when turning a local raw-pointer/vtable backend into a published dependency.
9. A static archive cannot carry dependency Link-only metadata; embedding can require restructuring a manifest that works for an ordinary Blood executable.
10. Source manifests are plain data, and workspace default is currently ineffective. There is no implicit Cargo-style bin/example target array or multi-language build orchestration.
11. Non-Blood directories are fine, but broad recursive member globs still traverse directories and reject symlinks/hit limits. Keep website/node_modules outside broad scans.
12. Host-free IR does not admit an unknown target or remove the Blood runtime's OS ABI.
13. Native release code is GC-free, while the pure-Blood Lua interpreter explicitly collects unreachable VM objects between runs.
14. Services have compile-time dispatch, but a stateful layer can deliberately allocate or lock; “services are zero-cost” must not be used to erase provider behavior.
15. Windows's experimental status is explicitly nuanced by the docs: fresh compiler bootstrap/new-program success is newer than its last full UI/test proof. Dylib acceptance is not evidence that Windows hot reload is proven.

### Open Questions

- Windows hot pairing: how is the host import library supplied, are exported root/TLS symbols sufficient on COFF, and does a complete reload/state-preservation test pass? Accepted flags/link branches were found; an end-to-end working example was not.
- Is there an unpublished/recent application-level hot loader outside the supplied tracked snapshot? The investigated std.hot/ui/app paths expose state handoff but no complete watch/build/load/swap coordinator.
- Which console SDK ABI/runtime/packaging rules and Clang/LLVM versions must be supported? SDKs and licensed hardware were unavailable, so no honest compatibility estimate or certification promise can be made.
- Does the desired “entirely Blood” rule permit direct OS-library calls and minimal SDK-required host glue, or does it prohibit the existing C/Objective-C UI implementations as well? This changes the size of the platform effort substantially.
- Which native audio devices/APIs, buffering model, spatialization and codec set are required for an initial engine milestone? They are not supplied as an integrated audio backend.
- What is the actual cross-OS/toolchain bitwise determinism contract for floating-point simulation? No guarantee was found; native multi-width/cross-target replay tests are required.
- How stable/performance-adequate are the desired ECS/generic derive combinations on the pinned compiler? SoA demonstrates real generation but explicitly documents several unsupported combinations.
- Can raw Unsafe-dependent bindings be published without keeping a small local adapter package, under the intended capability policy? Current source explicitly refuses Unsafe in fetched dependencies, and objc README records present external-check rough edges.
- Is the website worklet JavaScript in the separately fetched blood-web source/build outputs? The tracked snapshot references it but did not include it in the inspected inventory.
- What are the measured allocation, latency and throughput properties of Lua, pool scheduling, native audio callbacks and each shipping build? This was read-only research and produced no empirical performance/platform results.

Only this research file was written. The source checkout was left unchanged (git status showed no tracked modifications).


