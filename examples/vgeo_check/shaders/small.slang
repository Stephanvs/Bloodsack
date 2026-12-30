// An experiment: triangles drawn by a compute shader with 32-bit atomics. SDL offers no 64-bit ones,
// so it takes two runs over the same triangles. The first keeps the nearest depth of every pixel.
// The second writes the id of the triangle that has exactly this depth.
#include "sdl.slangh"

struct Step { uint second; uint width; uint height; uint unused; };
COMPUTE_UNIFORM(Step, step, 0);
COMPUTE_READ(StructuredBuffer<uint4>, visible, 0);
COMPUTE_READ(StructuredBuffer<float4>, inside, 1);
COMPUTE_READ(StructuredBuffer<uint>, pages, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint>, depths, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, names, 1);

groupshared float3 held[128];

float3 steps_of(uint at, uint head, uint vertex)
{
    uint3 bits = uint3(head >> 16, head >> 21, head >> 26) & 31;
    // It leaves the blending out, and steps over its words.
    uint own = head & 255;
    uint more = (head >> 31) != 0 ? pages[at + 7] >> 24 : 0;
    uint stream = at + 8 + ((head >> 8) & 255) + ((head >> 31) != 0 ? (own + 3) / 4 : 0) + (own + more) * 2;
    uint bit = vertex * (bits.x + bits.y + bits.z);
    int3 place;
    for (uint k = 0; k < 3; k++) {
        uint first = stream + (bit >> 5);
        uint shift = bit & 31;
        uint field = (pages[first] >> shift) | ((pages[first + 1] << (31 - shift)) << 1);
        place[k] = int(pages[at + k]) + int(field & ((1u << bits[k]) - 1));
        bit += bits[k];
    }
    return float3(place);
}

// One group per cluster.
[shader("compute")]
[numthreads(128, 1, 1)]
void small_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    uint4 entry = visible[group.x];
    uint head = pages[entry.z + 3];
    if (lane < (head & 255)) {
        float4 p = float4(steps_of(entry.z, head, lane), 1);
        uint at = (entry.x & 0xFFFFFF) * 20 + 8;
        float w = dot(inside[at + 3], p);
        // Behind the eye a vertex gets no place, and its triangles are left out.
        held[lane] = w <= 0 ? float3(0, 0, -1) : float3(
            (dot(inside[at], p) / w * 0.5 + 0.5) * step.width, (0.5 - dot(inside[at + 1], p) / w * 0.5) * step.height, dot(inside[at + 2], p) / w);
    }
    GroupMemoryBarrierWithGroupSync();
    if (lane >= ((head >> 8) & 255)) return;
    uint word = pages[entry.z + 8 + lane];
    float3 a = held[word & 127], b = held[(word >> 7) & 127], c = held[(word >> 14) & 127];
    if (min(a.z, min(b.z, c.z)) < 0) return;
    precise float area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
    if (area >= 0) return; // it shows its back
    int2 low = max(int2(ceil(min(a.xy, min(b.xy, c.xy)) - 0.5)), 0);
    int2 high = min(int2(floor(max(a.xy, max(b.xy, c.xy)) - 0.5)), int2(step.width, step.height) - 1);
    // Larger ones belong to the hardware. The experiment leaves them out.
    if (any(high - low > 24)) return;
    for (int y = low.y; y <= high.y; y++) {
        for (int x = low.x; x <= high.x; x++) {
            float2 p = float2(x, y) + 0.5;
            precise float u = ((b.x - p.x) * (c.y - p.y) - (b.y - p.y) * (c.x - p.x)) / area;
            precise float v = ((c.x - p.x) * (a.y - p.y) - (c.y - p.y) * (a.x - p.x)) / area;
            precise float t = 1 - u - v;
            if (u < 0 || v < 0 || t < 0) continue;
            precise float z = a.z * u + b.z * v + c.z * t;
            uint at = y * step.width + x;
            // Positive floats sort like whole numbers.
            if (step.second == 0) InterlockedMax(depths[at], asuint(z));
            else if (depths[at] == asuint(z)) InterlockedMax(names[at], ((group.x + 1) << 7) | lane);
        }
    }
}
