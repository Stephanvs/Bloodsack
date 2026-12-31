// Empties the samples of a frame that never was: after a cut, a new size, or at the start.
#include "pass.slangh"
COMPUTE_FRAME;
struct Clearing { uint4 numbers; };
COMPUTE_UNIFORM(Clearing, clearing, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, samples, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void forget_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x + id.y * 65536;
    // Metal cannot ask a structured buffer for its length. Its owner supplies the exact count.
    if (i < clearing.numbers.x) samples[i] = 0;
}
