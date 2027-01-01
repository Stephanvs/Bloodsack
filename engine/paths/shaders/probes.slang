// Sparse transport gradients: trace last frame's random path in the current scene.
// This is an approximate same-sample gradient at the reprojected surface, inspired by A-SVGF.
#define RAYS_LOST 1
#define RAYS_BUFFERS 11
#define PATH_LAMPS 14
#include "moving.slangh"
COMPUTE_SAMPLED(Sampler2D, previous_light, 7);
COMPUTE_SAMPLED(Sampler2D, moving_motion, 8);
COMPUTE_SAMPLED(Sampler2D, previous_stats, 9);
COMPUTE_SAMPLED(Sampler2D, previous_geometry, 10);
struct Probe { float2 previous_jitter; uint valid; uint current_sample; };
COMPUTE_UNIFORM(Probe, probe, 2);
COMPUTE_WRITE(RWTexture2D<float4>, gradients, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void probes_cs(uint3 id : SV_DispatchThreadID)
{
    uint hash = stirred(id.x + id.y * 8191u + probe.current_sample * 0x9E3779B9u);
    uint2 local = id.xy * 8 + uint2(hash & 7, (hash >> 3) & 7);
    uint2 side = uint2(mine.tile.z & 0xFFFF, mine.tile.z >> 16);
    if (any(id.xy * 8 >= side)) return;
    local = min(local, side - 1);
    uint2 pixel = mine.tile.xy + local;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float4 g = surface.SampleLevel(uv, 0);
    float far = view_distance(frame, depth.SampleLevel(uv, 0).r);
    float reactive = 1;
    float2 then = uv + moving_motion.SampleLevel(uv, 0).xy + probe.previous_jitter - frame.lens.zw;
    if (probe.valid != 0 && all(then >= 0) && all(then < 1)) {
        uint2 old_pixel = min(uint2(then * frame.size.xy), uint2(frame.size.xy) - 1);
        float3 response, emission;
        uint identity;
        float3 now = moving_sample(pixel, old_pixel.x + old_pixel.y * mine.width, mine.index * 2, response, emission, identity);
        float4 old_stats = unpack_stats(previous_stats.SampleLevel((old_pixel + 0.5) * frame.size.zw, 0));
        float4 old_light = unpack_raw(previous_light.SampleLevel((old_pixel + 0.5) * frame.size.zw, 0));
        if (raw_count(old_light.a) == 2) {
            float3 extra_response, extra_emission;
            uint extra_identity;
            float3 extra = moving_sample(pixel, old_pixel.x + old_pixel.y * mine.width, mine.index * 2 + 1, extra_response, extra_emission, extra_identity);
            now = (now + extra) * 0.5;
        }
        float3 before = old_light.rgb * (frame.expose.x / max(frame.expose.y, 1e-9));
        float a = luminance(now), b = luminance(before);
        // Replay lands on a nearby point of a curve. Allow its angular displacement, up to ten percent; flat surfaces
        // retain the sensitive change test. An abrupt lamp change still exceeds this allowance.
        float difference = abs(a - b) / max(max(a, b), 0.01);
        float2 old_uv = (old_pixel + 0.5) * frame.size.zw;
        float3 old_normal = unfold(previous_geometry.SampleLevel(old_uv, 0).xy);
        float allowance = min(0.10, 2 * sqrt(max(1 - dot(unfold(g.xy), old_normal), 0)));
        reactive = identity != 0 && identity == uint(old_stats.w) ? saturate((difference - 0.01 - allowance) / 0.06) : 1;
    }
    gradients[pixel / 8] = float4(reactive, g.xy, min(far, 1e7));
}
