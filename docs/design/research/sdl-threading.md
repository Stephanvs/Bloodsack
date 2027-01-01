BLOCKED

# SDL pipeline workers: the source gate

Do not move SDL shader or pipeline creation onto workers on the evidence available for our pinned SDL 3.4.22. The official GPU documentation and pinned public contracts do not promise that `SDL_CreateGPUGraphicsPipeline`, `SDL_CreateGPUComputePipeline` or `SDL_CreateGPUShader` can execute concurrently with recording and submission on another thread. This is a missing documented guarantee, not a finding that these functions necessarily race.

The requested rule was to stop if SDL does not promise it. No worker scheduler, backend change, new shader sets or timing runs were made. The existing drawing-thread portions remain. The accepted timing for the game's own loading UI is consequently still outstanding; [the existing native UI captures](loading-ui.md) are functional observations under load.

## Exact source

The repository pins SDL 3.4.22 in [the vendor provenance](../../../engine/platform/vendor/sdl3/SOURCE.md). The official `release-3.4.22` tag resolves to commit `4efb4a0d95e8187a77f2574d197e6843e483c5bf`. This audit fetched that tag's header, generic GPU implementation and both native backend implementations. It also read the official current wiki pages, without treating newer documentation as a change to the pin.

| Pinned file | SHA-256 |
| --- | --- |
| `include/SDL3/SDL_gpu.h` | `126b7407f5a81448a8888e435dee49a1c1c9808e6c3f4eb93a91778066b8c3e5` |
| `src/gpu/SDL_gpu.c` | `5560ff468bdb8b81ffe7ea52cc155c799f6c7b403ea12939024c9d1704f41e6f` |
| `src/gpu/d3d12/SDL_gpu_d3d12.c` | `567885ba50ef208feb03166a4fac0fa41f40386f5f64ec201034ce9366233a5e` |
| `src/gpu/vulkan/SDL_gpu_vulkan.c` | `bba38d665004c052b7d445865cb8dec756115b733c1efa773c4d373223ad3ff3` |

## What is actually promised

The [pinned GPU overview, lines 50 to 55](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L50-L55) says:

> Complex scenes can use multiple command buffers, maybe configured across multiple threads in parallel, as long as they are submitted in the correct order

The [command-buffer type, lines 538 to 539](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L538-L539) qualifies that access:

> In multi-threading scenarios, you should only access a command buffer on the thread you acquired it from.

Those statements support separate command buffers on their owning threads. They do not address concurrent shader or pipeline creation. The [acquisition contract, lines 3154 to 3159](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L3154-L3159) repeats the owning-thread requirement.

| Creation contract | Result of reading the complete function comment | Official wiki |
| --- | --- | --- |
| [Graphics, header through line 2674](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L2651-L2674) | No `threadsafety` clause and no prose guaranteeing concurrent creation | [SDL_CreateGPUGraphicsPipeline](https://wiki.libsdl.org/SDL3/SDL_CreateGPUGraphicsPipeline), no Thread Safety section |
| [Compute, header through line 2647](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L2600-L2647) | No `threadsafety` clause and no prose guaranteeing concurrent creation | [SDL_CreateGPUComputePipeline](https://wiki.libsdl.org/SDL3/SDL_CreateGPUComputePipeline), no Thread Safety section |
| [Shader, header through line 2780](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L2705-L2780) | No `threadsafety` clause and no prose guaranteeing concurrent creation | [SDL_CreateGPUShader](https://wiki.libsdl.org/SDL3/SDL_CreateGPUShader), no Thread Safety section |

This absence is not an implicit positive contract. SDL's [pinned documentation rules, line 97](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/docs/README-documentation-rules.md#L97) describe `\threadsafety description` as “one per function/macro”. The same header expressly says “It is safe to call this function from any thread” for [SDL_GetGPUDeviceProperties, line 2586](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/include/SDL3/SDL_gpu.h#L2586). The GPU overview, thread overview and main-function guidance supply no blanket concurrency guarantee for the three creation functions.

## What the implementation shows, and its limit

The generic entry points validate inputs and delegate to the backend at [compute line 1021](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/SDL_gpu.c#L1021), [graphics line 1157](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/SDL_gpu.c#L1157) and [shader line 1228](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/SDL_gpu.c#L1228). There is no public synchronization promise in those wrappers.

Vulkan does lock its [descriptor layout cache at line 3865](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/vulkan/SDL_gpu_vulkan.c#L3865), [graphics layout cache at line 4001](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/vulkan/SDL_gpu_vulkan.c#L4001) and [compute layout cache at line 4121](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/vulkan/SDL_gpu_vulkan.c#L4121). Direct3D 12 reaches native PSO creation at [compute line 2999](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/d3d12/SDL_gpu_d3d12.c#L2999) and [graphics line 3289](https://github.com/libsdl-org/SDL/blob/4efb4a0d95e8187a77f2574d197e6843e483c5bf/src/gpu/d3d12/SDL_gpu_d3d12.c#L3289). Those are encouraging implementation details; neither establishes the requested SDL contract for all creation, recording, submission, refusal and device-lifetime interactions.

Validation was a source/document audit: four exact-tag files hashed, three complete creation comments and three official function pages checked, plus the GPU/thread/main-function and documentation guidance. No engine source changed and no runtime tests were needed. The missing promise stops this piece before implementation and performance claims.
