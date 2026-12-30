// Three more levels of the pyramid from the last one that is there.
#include "common.slang"
struct Step { uint from; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_WRITE(RWStructuredBuffer<float>, pyramid, 0);

groupshared float held[64];

uint2 size_at(uint level) { return uint2(side_at(uint(frame.now.picture.x), level), side_at(uint(frame.now.picture.y), level)); }

[shader("compute")]
[numthreads(8, 8, 1)]
void pyramid_next_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint3 at : SV_GroupThreadID)
{
    uint2 size = size_at(step.from);
    held[at.y * 8 + at.x] = all(id.xy < size) ? pyramid[frame.levels[step.from / 4][step.from % 4] + id.y * size.x + id.x] : 1;
    for (uint k = 1; k <= 3; k++) {
        GroupMemoryBarrierWithGroupSync();
        uint across = 8u >> k;
        uint level = step.from + k;
        if (at.x >= across || at.y >= across) continue;
        uint stride = 1u << (k - 1);
        uint2 b = at.xy * 2 * stride;
        float far = min(min(held[b.y * 8 + b.x], held[b.y * 8 + b.x + stride]), min(held[(b.y + stride) * 8 + b.x], held[(b.y + stride) * 8 + b.x + stride]));
        held[b.y * 8 + b.x] = far;
        uint2 to = group.xy * across + at.xy;
        uint2 room = size_at(level);
        if (level < frame.capacity.w && all(to < room)) pyramid[frame.levels[level / 4][level % 4] + to.y * room.x + to.x] = far;
    }
}
