// The farthest depth of every square, levels 0 to 3, from the depth texture.
#include "common.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_SAMPLED(Sampler2D<float>, depth, 0);
COMPUTE_WRITE(RWStructuredBuffer<float>, pyramid, 0);

groupshared float held[64];

void put(uint level, uint2 at, float far)
{
    if (level >= frame.capacity.w) return;
    uint2 size = uint2(side_at(uint(frame.now.picture.x), level), side_at(uint(frame.now.picture.y), level));
    if (all(at < size)) pyramid[frame.levels[level / 4][level % 4] + at.y * size.x + at.x] = far;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void pyramid_first_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint3 at : SV_GroupThreadID)
{
    float2 size = frame.now.picture.xy;
    // Past the edge there is nothing, and 1 changes no minimum.
    float mine = all(float2(id.xy) < size) ? depth.SampleLevel((float2(id.xy) + 0.5) / size, 0) : 1;
    held[at.y * 8 + at.x] = mine;
    put(0, id.xy, mine);
    for (uint level = 1; level <= 3; level++) {
        GroupMemoryBarrierWithGroupSync();
        uint across = 8u >> level;
        if (at.x >= across || at.y >= across) continue;
        // A thread reads the four corners of its own square and writes the first of them, so no two
        // threads touch the same value.
        uint stride = 1u << (level - 1);
        uint2 b = at.xy * 2 * stride;
        float far = min(min(held[b.y * 8 + b.x], held[b.y * 8 + b.x + stride]), min(held[(b.y + stride) * 8 + b.x], held[(b.y + stride) * 8 + b.x + stride]));
        held[b.y * 8 + b.x] = far;
        put(level, group.xy * across + at.xy, far);
    }
}
