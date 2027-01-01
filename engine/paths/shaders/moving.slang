// One independently seeded path per pixel. Surface colour and primary emission are not filtered.
#define RAYS_LOST 3
#define RAYS_BUFFERS 11
#define PATH_LAMPS 14
#include "moving.slangh"
COMPUTE_SAMPLED(Sampler2D, previous_stats, 7);
COMPUTE_SAMPLED(Sampler2D, moving_motion, 8);
COMPUTE_SAMPLED(Sampler2D, previous_geometry, 9);
COMPUTE_SAMPLED(Sampler2D, previous_gradients, 10);
struct Choice { float2 previous_jitter; uint valid; uint spare; };
COMPUTE_UNIFORM(Choice, choice, 2);
COMPUTE_WRITE(RWTexture2D<float4>, moving_light, 0);
COMPUTE_WRITE(RWTexture2D<float4>, moving_paint, 1);
COMPUTE_WRITE(RWTexture2D<float4>, moving_glow, 2);

[shader("compute")]
[numthreads(8, 8, 1)]
void moving_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!rays_pixel(mine.tile, id.xy, pixel)) return;
    float3 response, emission;
    uint identity;
    float3 value = moving_sample(pixel, pixel.x + pixel.y * mine.width, mine.index * 2, response, emission, identity);
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float2 then = uv + moving_motion.SampleLevel(uv, 0).xy + choice.previous_jitter - frame.lens.zw;
    float4 stats = previous_stats.SampleLevel(then, 0), geom = previous_geometry.SampleLevel(then, 0);
    float4 g = surface.SampleLevel(uv, 0);
    float d = depth.SampleLevel(uv, 0).r;
    float expected = d > 0 ? abs(mul(frame.to_clip_last, float4(world_at(frame, uv, d), 1)).w) : 1e7;
    bool compatible = choice.valid != 0 && all(then >= 0) && all(then < 1) && stats.w == identity &&
        dot(unfold(g.xy), unfold(geom.xy)) >= 0.95 && abs(geom.z - expected) <= max(0.015, expected * 0.015);
    float4 change = previous_gradients.SampleLevel(then, 0);
    bool changing = change.x > 0.1 && dot(unfold(g.xy), unfold(change.yz)) > 0.9 && abs(change.w - expected) < max(0.04, expected * 0.04);
    uint count = 1;
    // Admission depends only on previous evidence, never on this frame's random path energy.
    if (identity != 0 && (!compatible || stats.z < 4 || changing)) {
        float3 extra_response, extra_emission;
        uint extra_identity;
        float3 extra = moving_sample(pixel, pixel.x + pixel.y * mine.width, mine.index * 2 + 1, extra_response, extra_emission, extra_identity);
        value = (value + extra) * 0.5;
        count = 2;
    }
    moving_light[pixel] = float4(value, count);
    moving_paint[pixel] = float4(response, identity);
    moving_glow[pixel] = float4(emission, 0);
}
