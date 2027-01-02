#include "output.slangh"
// The light of the column along a ray. Cards keep their own extinction and sample this projected source.
#include "sdl.slangh"
#include "depth.slangh"
#include "show.slang"
COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_SAMPLED(Sampler3D, density_in, 0);
COMPUTE_SAMPLED(Sampler3D, source_in, 1);
COMPUTE_SAMPLED(Sampler2D, cloud_map, 2);
COMPUTE_SAMPLED(DEPTH_MAP, shadow_map, 3);
COMPUTE_READ(StructuredBuffer<uint>, puffs, 4);
COMPUTE_READ(StructuredBuffer<uint>, lamps, 5);
COMPUTE_WRITE(WRITE_ONLY_2D(float4, "rgba16f"), projected, 0);
#include "light.slang"
float unsorted(uint u) { return asfloat((u & 0x80000000u) != 0 ? u & 0x7fffffffu : ~u); }

[shader("compute")]
[numthreads(8, 8, 1)]
void smoke_source_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 size = (uint2(show.size.xy) + 7) / 8;
    if (any(id.xy >= size)) return;
    float2 uv = (id.xy + 0.5) / float2(size);
    float2 slope = (uv * 2 - 1) * float2(1, -1) * show.size.xy * show.right.w * 0.5;
    float3 dir = normalize(show.ahead.xyz + show.right.xyz * slope.x + show.up.xyz * slope.y);
    float3 low = float3(unsorted(puffs[1]), unsorted(puffs[2]), unsorted(puffs[3]));
    float cell = asfloat(puffs[10]), span = cell * 96;
    float3 high = low + cell * float3(puffs[7], puffs[8], puffs[9]);
    float3 inverse = rcp(select(abs(dir) < 1e-7, 1e-7, dir));
    float3 a = (low - show.eye.xyz) * inverse, b = (high - show.eye.xyz) * inverse;
    float3 enter = min(a, b), leave = max(a, b);
    float start = max(max(enter.x, max(enter.y, enter.z)), 0);
    float end = min(leave.x, min(leave.y, leave.z));
    if (end <= start || any(uint3(puffs[7], puffs[8], puffs[9]) == 0)) { COMPUTE_STORE(projected, id.xy, 0); return; }
    float3 around = show.smoke_sky.w > 0 ? show.smoke_sky.rgb : (show.sky.rgb + show.ground.rgb) * 0.5;
    float3 light = 0;
    float left = 1;
    static const uint STEPS = 64;
    float step = (end - start) / STEPS;
    for (uint i = 0; i < STEPS; i++) {
        float distance = start + (i + 0.5) * step;
        float3 at = show.eye.xyz + dir * distance;
        float3 place = (at - low) / span;
        float4 density = density_in.SampleLevel(place, 0), source = source_in.SampleLevel(place, 0);
        if (density.a <= 1e-8) continue;
        float cloud = 1;
        if (show.cloud.w > 0) {
            float2 on = at.xz - show.sun.xz * (at.y / max(show.sun.y, 0.08));
            float2 local = (on - show.cloud.xy) / show.cloud.z;
            float edge = saturate((1 - max(abs(local.x), abs(local.y))) * 8);
            cloud = lerp(show.cloud.w, cloud_map.SampleLevel(local * 0.5 + 0.5, 0).r, edge);
        }
        float shadow = sun_at(at, 0);
        Six all = light_on(at, uv, dot(at - show.eye.xyz, show.ahead.xyz), show.right.xyz, show.up.xyz, -show.ahead.xyz, 0);
        float3 lamps_only = max(sum_of(all) - (show.sky.rgb + show.ground.rgb) * 0.5 - show.sun_color.rgb * (0.6 * shadow), 0);
        float3 emitted = source.rgb * show.sun_color.rgb * (0.6 * shadow * cloud) + density.rgb * (around + lamps_only);
        float kept = exp(-density.a * step);
        light += left * (1 - kept) * emitted / density.a;
        left *= kept;
        if (left < 1e-5) break;
    }
    COMPUTE_STORE(projected, id.xy, float4(light, 1 - left));
}
