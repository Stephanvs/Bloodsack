# Host ABI, version 1 (experimental)

`host.h` has the native signatures and `host.blood` the Blood declarations.
Slices lower to pointer plus element count, `size_t` natively, `u32` in wasm.
IDs are opaque u32, 0 means failure/none. Released IDs must remain invalid even
when their storage is reused. Native object IDs use a slot and generation;
completion tickets use queue serials without allocating object slots.
`address`, `now` and `error` return u64 (BigInt in JavaScript). Addresses passed
to `put` are u64. No call waits for the GPU or keeps a borrowed CPU pointer.
All input words and bytes are consumed/copied before the call returns.

`open(flags)` starts a device, returns its ID. Flag 1 selects Vulkan natively.
The browser must request a device asynchronously before entering Blood.
`info(device,out)` returns -1 failed, 0 pending, 1 ready, and writes these words:
may_wait, lost, samplers, storage_textures, storage_buffers, uniforms,
color_targets, color_bytes_per_sample, uniform_offset_alignment, error_count.
An optional eleventh word reports enabled format features: packed RG11B10Float
colour targets (bit 0), BC textures (bit 1), Depth32FloatStencil8 (bit 2).
Hosts continue to accept a ten-word caller; an absent feature word means none.
Browser may_wait is 0; native is 1. `error` copies the newest error message and
returns its full length. `drop(device,0,0)` closes the device; other kinds drop
one object. Release submitted references only when the implementation permits.

`create(device,kind,words,data)` returns an object ID. Descriptors:

| Kind | Words | Bytes |
|---|---|---|
| 1 buffer | byte size, use mask | empty |
| 2 texture | width,height,format,shape,layers,mips,samples,use mask | empty |
| 3 sampler | smooth,repeat,anisotropy,compare | empty |
| 4 shader | stage,samplers,read textures,read buffers,write textures,write buffers,uniforms,name length | name,NUL,WGSL (no final NUL required) |
| 5 render pipeline | vs,fs,slot count,output count,depth format+1 (0 none),depth compare,depth write,primitive,cull,mirrored,samples,wireframe,bias bits,slope bias bits; then each vertex slot as per-instance,attribute count,attributes; then outputs as format,blend | empty |
| 6 compute pipeline | shader ID | empty |
| 7 surface | native connection low/high,window low/high,vsync,optional system (Win32=0,X11=1,Wayland=2) | browser may ignore native handles |

Wire enums are in `codes.blood`; they are not webgpu.h enum values. Buffer uses
are vertex1,index2,indirect4,storage8,compute-read16,compute-write32. Texture uses
are sampled1,target2,storage4,compute-read8,compute-write16,read-write32.
Read-only textures map to textureLoad bindings, not WebGPU storage images.

`submit(device,words,bytes)` consumes a complete command list and returns a
completion ticket. Every command starts with opcode,argument count. The byte
arena contains snapshots at distinct offsets, including uniform updates aligned
to 256 bytes. Uniform snapshots include zeroed trailing padding through their
last alignment block; their binding byte count includes that padding. Uploads happen at their recorded places, using encoder copies:
queue writes issued before the submission would reorder an upload made after
an earlier draw. Do not retain pointers into wasm memory.

| Opcode | Arguments |
|---|---|
| 1 upload buffer | target,offset,arena offset,byte count |
| 2 upload texture | target,mip,layer,first row,row count,arena offset,byte count; packed rows, host pads to 256 for encoder copies |
| 3 copy buffer | source,source offset,target,target offset,bytes |
| 4 uniform snapshot | stage,slot,arena offset,bytes |
| 5 begin render | color count,depth ID,depth clear flag,depth clear f32 bits,depth keep,depth layer; each color is texture,mip,layer,clear flag,RGBA f32 bits (4),resolve texture ID |
| 6 end render | empty |
| 7 render pipeline | ID |
| 8 viewport | x,y,width,height f32 bits |
| 9 scissor | x,y,width,height i32 bits; clamp to attachment |
| 10 vertices | count,IDs |
| 11 indices | ID,wide |
| 12 sampled textures | stage,count,texture/sampler ID pairs |
| 13 read textures | stage,count,IDs |
| 14 read buffers | stage,count,IDs |
| 15 draw | vertices,instances,first vertex,first instance |
| 16 indexed draw | indices,instances,first index,base vertex i32 bits,first instance |
| 17 indirect draw | argument buffer,indexed,count,offset |
| 18 begin compute | texture count,buffer count; each writable texture as ID,mip,layer; then buffer IDs |
| 19 compute pipeline | ID |
| 20 dispatch | x,y,z |
| 21 indirect dispatch | argument buffer,offset |
| 22 end compute | empty |
| 23 mipmaps | texture ID |
| 24 blit | source,target |
| 25/26 | reserved debug group/end; no rendering effect |

Shader binding groups: vertex reads0/uniforms1, fragment reads2/uniforms3;
compute reads0/writes1/uniforms2. Stages are vertex0,fragment1,compute2.
Resource slot n uses binding 2*n, sampler 2*n+1; uniform slot n uses binding n.
Blend modes follow `gpu.Blend`, including alpha used as metadata: Add uses
source-alpha/one for colour, Multiply uses zero/source-colour, and both use
zero/one for alpha so they preserve the destination value, even above one.
Read slots count sampled textures first, then read textures, then buffers.
Compute write slots count textures first, then buffers. Bind only bindings that
the WGSL actually declares: Slang eliminates unused declarations. Preserve the
current uniform snapshot separately for each stage/slot across passes in a list.

`read(device,kind,id,words)` starts a ticket: kind1 buffer words offset,bytes;
kind2 texture words mip,layer. Copy then mapAsync. `poll(device,ticket)` returns
0 pending, 1 ready, -1 failed. `take(device,ticket,out)` copies packed rows without
padding, frees the ready ticket, and returns byte count (0 for completion-only
tickets). A premature take fails; it never blocks. Completion callbacks may run
after CPU recording returns, so ticket storage must be stable. Native Blood
code can poll/yield; browser Blood returns to its frame loop.

`acquire(device,surface,out4)` returns 1 for a picture and writes texture ID,
width,height,format; 0 while minimized. Natively the input `out4` starts with
requested drawable width,height,0,0; the native state provider asks SDL again
before every acquisition. Windows may query its HWND directly. Browser hosts
ignore that input and use their canvas size. The host presents borrowed surface
textures after the submission. `address` and `put` touch CPU staging only.
`yield` is a CPU yield, and is never called for a browser device.

Browser preparation uses `Browser.message` kind 11, one byte: 1 while the shared
inventory requests or polls work, 0 before ordinary drawing, and 2 for an exact
picture's synchronous requests. Kind 10 remains
the window request. Prepared kinds 5 and 6 start the asynchronous WebGPU pipeline
methods and return 0 with exactly `gpu.PIPELINE_WAIT` until their result exists.
This status is not a developer problem. A real preparation failure is retained
for the drawing site that requests that full specification. The opening flat
painter keeps its synchronous creation path before the wasm session exists.
Exact mode also uses synchronous creation after startup, sharing ready requests
and superseding an unfinished asynchronous result for the same specification.
An obsolete asynchronous failure cannot replace that exact result.

The host shares shader modules by exact copied WGSL and pending pipelines by
their full shader identity, entry, resource layout and fixed state. Every
request starts immediately in the inventory's order; drawing starts its exact
missing request without another queue. No promise retains borrowed wasm bytes.
Released shader IDs become invalid even while the module or pending pipeline
still uses its copied data. Closed or lost device callbacks never publish a
handle into another device. Native pipeline creation retains its own shader
references, so Blood releases its temporary shader IDs on both success and
pending/error returns.
