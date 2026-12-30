// Sorts tiles of 8 by 8 pixels by the texture sets of the materials in them. A tile is listed once
// for every set it shows. Empty pixels belong to set 0.
#include "common.slang"
struct Step { uint tiles; uint across; uint unused0; uint unused1; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_READ(StructuredBuffer<uint4>, visible, 0);
COMPUTE_READ(StructuredBuffer<float4>, instances, 1);
COMPUTE_READ(StructuredBuffer<uint>, models, 2);
COMPUTE_READ(StructuredBuffer<uint>, pages, 3);
COMPUTE_READ(StructuredBuffer<float4>, materials, 4);
[[vk::image_format("r32ui")]] COMPUTE_WRITE(RWTexture2D<uint>, ids, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tiles, 1);

groupshared uint sets;

// The first 128 words are the dispatches: three for the size, and the count.
[shader("compute")]
[numthreads(8, 8, 1)]
void sort_cs(uint3 pixel : SV_DispatchThreadID, uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    if (lane == 0) sets = 0;
    GroupMemoryBarrierWithGroupSync();
    if (all(float2(pixel.xy) < frame.now.picture.xy)) {
        uint id = ids[pixel.xy];
        uint set = 0;
        if (id != 0) {
            uint4 entry = visible[(id >> 7) - 1];
            set = asuint(materials[material_of(instances, models, pages, entry.z, instance_in(entry.x), id & 127) * 6 + 5].w);
        }
        InterlockedOr(sets, 1u << set);
    }
    GroupMemoryBarrierWithGroupSync();
    if (lane != 0) return;
    uint left = sets;
    while (left != 0) {
        uint set = firstbitlow(left);
        left &= left - 1;
        uint slot;
        InterlockedAdd(tiles[set * 4], 1, slot);
        tiles[128 + set * step.tiles + slot] = group.y * step.across + group.x;
    }
}
