// Puts the lamps that other passes have added behind the scene's own, and empties the places left over.
#include "common.slangh"

COMPUTE_READ(StructuredBuffer<Light>, added, 0);
struct Mine { uint4 first; };   // where the added lamps begin
COMPUTE_UNIFORM(Mine, mine, 0);
COMPUTE_WRITE(RWStructuredBuffer<Light>, lamps, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, steps, 1);

[shader("compute")]
[numthreads(64, 1, 1)]
void added_cs(uint3 id : SV_DispatchThreadID)
{
    uint count = min(added[0].kind, MOST_ADDED);
    if (id.x >= MOST_ADDED) return;
    Light l = added[id.x + 1];
    if (id.x >= count) l.light = 0;
    // They have no shadow map, whatever they say.
    l.shadow = 0xFFFFFFFF;
    lamps[mine.first.x + id.x] = l;
    if (id.x == 0) steps[ADDED_COUNT] = count;
}
