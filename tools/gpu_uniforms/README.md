# Uniform costs

`blood run --release gpu_uniforms.main` measures fragment slot 0 pushes of 16 and 448 bytes, and the real `gallery.solids` scene at 1920x1080. Add `vulkan` for SDL Vulkan. There is no window. CPU frame time ends after submission and leaves the GPU wait out.

The uniform fix belongs to the linear command list. It keeps only fragment slot 0, reuses the buffer, and uses one bulk copy. There is no lock, command lookup or retained copy of another stage or slot. A budget test proves that 10,000 pushes allocate nothing after warming.

SDL 3.4.22's [`SDL_GPU_BlitCommon`](https://github.com/libsdl-org/SDL/blob/release-3.4.22/src/gpu/SDL_gpu.c#L519) calls `SDL_PushGPUFragmentUniformData` for slot 0. It pushes no vertex or compute uniform. Direct3D 12's `D3D12_GenerateMipmaps` calls that same blit for every level. The application slot must be restored after either operation.

Measured on an RTX 3090, under the shared GPU scheduler. Three alternating process pairs; each process has seven trials, the first discarded for SDL's buffer-pool warmup. Each remaining uniform sample is the mean of 10,000 pushes; each frame sample is the median of 60 real frames after 10 warm frames. Medians of the 18 samples:

| Implementation | 16 bytes, ns | 448 bytes, ns | CPU gallery frame, ms |
|---|---:|---:|---:|
| Before the fix | 247.7 | 267.2 | 0.1825 |
| Initial all-slot lock and copy | 285.7 | 323.8 | 0.1846 |
| Reused command-list slot | 256.1 | 267.9 | 0.1905 |

The initial implementation has six samples. The command-list implementation adds 0.7 ns for a 448-byte push, and 8.4 ns for a 16-byte push. Real frame times varied more: the three paired process medians changed by +1.0, +11.4 and -0.7 microseconds. The ranges were 0.1673..0.2115 ms before and 0.1679..0.2158 ms after, so these runs do not resolve a frame regression.

The hardware regression tests both scaling and mip generation on Direct3D 12 and SDL Vulkan. Removing the restore produces a blue pixel instead of the application's constant colour and fails the test.

The standalone fix was measured again after rebasing, at `8f04214530f525c1f08f742de64e2bd0cc83a91baa0a29b76f1a0388303f26a9`. The comparison executable uses the same source with the fragment-retention block removed. The six processes ran in before/after, after/before, before/after order under the shared GPU scheduler. Only these benchmark processes were pinned to one logical core and given above-normal priority. The sample sizes and warmup are unchanged:

| Implementation | 16 bytes, ns | 448 bytes, ns | CPU gallery frame, ms |
|---|---:|---:|---:|
| Retention disabled | 265.1 | 284.7 | 0.2074 |
| Reused command-list slot | 264.9 | 272.1 | 0.1815 |

The three gallery process medians were 0.2214, 0.2080 and 0.1827 ms before, and 0.1780, 0.1813 and 0.2594 ms after. Their variation prevents a speedup claim and still does not resolve a frame regression. The allocation budget and both hardware backends passed after the rebase. Full repository verification remains pending in CI.
