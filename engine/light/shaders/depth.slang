#include "output.slangh"
// The surfaces at half size, and their distances in smaller and smaller pictures.
#include "common.slangh"
#include "depth.slangh"

COMPUTE_FRAME;
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_OUTPUT_2D(float4, half_surface, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float, half0, 1, "r32f");
COMPUTE_OUTPUT_2D(float, half1, 2, "r32f");
COMPUTE_OUTPUT_2D(float, half2, 3, "r32f");
COMPUTE_OUTPUT_2D(float, half3, 4, "r32f");
COMPUTE_OUTPUT_2D(float, kept, 5, "r32f");    // the same as `half0`, for the next frame

groupshared float held[8][8];

static const float NOTHING = 60000;

[shader("compute")]
[numthreads(8, 8, 1)]
void depth_cs(uint3 id : SV_DispatchThreadID, uint3 local : SV_GroupThreadID)
{
    uint2 size = uint2(frame.size.xy);
    uint2 at = min(stands_for(id.xy, frame.size.xy), size - 1);
    float d = DEPTH_TEXEL(depth, at, frame.size.zw).r;
    d = d > 0 ? view_distance(frame, d) : NOTHING;
    COMPUTE_STORE(half_surface, id.xy, d < NOTHING ? texel(surface, at, frame.size.zw) : float4(0, 0, -1, 1));
    COMPUTE_STORE(half0, id.xy, d);
    COMPUTE_STORE(kept, id.xy, d);
    held[local.y][local.x] = d;
    // The mean of each four, without those far behind the nearest, so that a slope stays a slope and thin
    // things do not vanish.
    [unroll] for (uint level = 1; level <= 3; level++) {
        GroupMemoryBarrierWithGroupSync();
        uint apart = 1u << level, before = apart >> 1;
        if (all(local.xy % apart == 0)) {
            float4 of = float4(held[local.y][local.x], held[local.y][local.x + before], held[local.y + before][local.x], held[local.y + before][local.x + before]);
            float least = min(min(of.x, of.y), min(of.z, of.w));
            float4 counts = step(of, least * 1.1);
            float mean = dot(of, counts) / dot(counts, 1);
            held[local.y][local.x] = mean;
            uint2 to = id.xy >> level;
            if (level == 1) COMPUTE_STORE(half1, to, mean);
            if (level == 2) COMPUTE_STORE(half2, to, mean);
            if (level == 3) COMPUTE_STORE(half3, to, mean);
        }
    }
}
