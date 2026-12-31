#include "depth.slangh"
#include "atomic.slangh"
// The lamps of each tile that may reach a surface in it. `lists.slang` keeps those that reach anything behind the
// tile, for fog and particles. This takes out the ones that end before the surfaces or begin behind them: Harada,
// "A 2.5D Culling for Forward+", 2012.
#include "tile.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; float4 across; };   // as in `lists.slang`
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_READ(StructuredBuffer<Light>, lamps, 1);
COMPUTE_READ(StructuredBuffer<uint>, bits, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint>, near_bits, 0);

groupshared ATOMIC_UINT nearest;    // distances as bits, which sort as the numbers do
groupshared ATOMIC_UINT farthest;
groupshared ATOMIC_UINT filled;     // which of 32 steps between them hold a surface

uint step_in(float d, float low, float high) { return min(uint((d - low) / max(high - low, 1e-6) * 32), 31); }

[shader("compute")]
[numthreads(16, 16, 1)]
void near_lists_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint index : SV_GroupIndex)
{
    uint across = uint(mine.numbers.x), down = uint(mine.numbers.y), words = uint(mine.numbers.z);
    if (index == 0) { nearest = 0x7F7FFFFF; farthest = 0; filled = 0; }
    GroupMemoryBarrierWithGroupSync();
    float raw = any(id.xy >= uint2(frame.size.xy)) ? 0 : DEPTH_TEXEL(depth, id.xy, frame.size.zw).r;
    float d = raw > 0 ? view_distance(frame, raw) : 0;
    if (raw > 0) { ATOMIC_MIN(nearest, asuint(d)); ATOMIC_MAX(farthest, asuint(d)); }
    GroupMemoryBarrierWithGroupSync();
    float low = asfloat(ATOMIC_LOAD(nearest)), high = asfloat(ATOMIC_LOAD(farthest));
    if (raw > 0) ATOMIC_OR(filled, 1u << step_in(d, low, high));
    GroupMemoryBarrierWithGroupSync();

    float4 slope = tile_slope(frame, mine.across.xy, group.xy);
    // The box around the surfaces, a little wider, so that rounding leaves no lamp out.
    float slack = high * 1e-4 + 1e-4;
    float3 box_low = float3(min(slope.xy * low, slope.xy * high), low) - slack, box_high = float3(max(slope.zw * low, slope.zw * high), high) + slack;
    uint first = (group.x + group.y * across) * words;
    [loop] for (uint w = index; w < words; w += 256) {
        uint left = high > 0 ? bits[first + w] : 0, found = 0;
        [loop] while (left != 0) {
            uint k = firstbitlow(left);
            left &= left - 1;
            Light l = lamps[w * 32 + k];
            bool reaches = true;
            if (l.kind != 0 && l.at.w > 0 && mine.numbers.w == 0) {
                float3 c = mul(frame.to_view, float4(l.at.xyz, 1)).xyz;
                c.z = -c.z;
                float r = l.at.w + slack;
                float3 off = c - clamp(c, box_low, box_high);
                reaches = dot(off, off) < r * r;
                if (reaches) {
                    uint from_ = step_in(max(c.z - r, low), low, high), to = step_in(clamp(c.z + r, low, high), low, high);
                    reaches = (ATOMIC_LOAD(filled) & ((0xFFFFFFFFu >> (31 - to)) & (0xFFFFFFFFu << from_))) != 0;
                }
            }
            if (reaches) found |= 1u << k;
        }
        near_bits[first + w] = found;
    }
}
