// What every surface would show if it were a mirror, and in alpha whether the sun reaches it.
#define RAYS_TEXTURES 2      // the first of its two sampled slots, behind depth and surface
#define RAYS_BUFFERS 4       // the first of its three buffer slots: buffers are counted behind all sampled textures
#define RAYS_LOST 1          // the slot of `room.lost` among what the pass writes. It may be left out
#include "../../../engine/rays/shaders/rays.slangh"

COMPUTE_FRAME;
COMPUTE_UNIFORM(uint4, tile, 1);
COMPUTE_SAMPLED(Sampler2D, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_WRITE(RWTexture2D<float4>, mirrors, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void mirrors_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!rays_pixel(tile, id.xy, pixel)) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float d = depth.SampleLevel(uv, 0).r;
    mirrors[pixel] = 0;
    if (d <= 0) return;
    float3 at = world_at(frame, uv, d), n = unfold(surface.SampleLevel(uv, 0).xy);
    float3 from_ = leave(at, n, view_distance(frame, d));
    // Every ray gets the limit of the piece.
    Ray r = ray(from_, reflect(normalize(at - frame.eye.xyz), n));
    r.steps = rays_steps(tile);
    Hit h = trace_closest(r);
    Ray s = ray(from_, -frame.sun_toward.xyz);
    s.steps = rays_steps(tile);
    mirrors[pixel] = float4(met(h) ? surface_at(r, h).base : 0, trace_any(s) ? 0 : 1);
}
