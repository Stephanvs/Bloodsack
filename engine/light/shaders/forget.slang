// Empties the samples of a frame that never was: after a cut, a new size, or at the start.
#include "sdl.slangh"
COMPUTE_WRITE(RWStructuredBuffer<uint4>, samples, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void forget_cs(uint3 id : SV_DispatchThreadID)
{
    uint count, stride;
    samples.GetDimensions(count, stride);
    uint i = id.x + id.y * 65536;
    if (i < count) samples[i] = 0;
}
