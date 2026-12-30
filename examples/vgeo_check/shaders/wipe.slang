// Empties the two buffers of `small.slang`.
#include "sdl.slangh"
struct Step { uint words; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Step, step, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, depths, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, names, 1);

[shader("compute")]
[numthreads(256, 1, 1)]
void wipe_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID)
{
    if (id.x >= step.words) return;
    depths[id.x] = 0;
    names[id.x] = 0;
}
