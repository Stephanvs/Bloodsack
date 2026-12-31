#include "sdl.slangh"

COMPUTE_WRITE(RWTexture2D<uint>, image, 0);

// Reads and writes the same texel.
[shader("compute")]
[numthreads(8, 8, 1)]
void probe_read_write(uint3 id : SV_DispatchThreadID) { image[id.xy] = image[id.xy] * 2 + id.x + id.y; }
