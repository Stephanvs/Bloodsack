#include "depth.slangh"
#include "output.slangh"
// Mirror images of what is on the screen: one ray for every four pixels, in a direction that the roughness of
// the surface spreads. The picture of the last frame says what the ray sees.
//
// After Stachowiak, "Stochastic Screen-Space Reflections", 2015. Facets: Heitz, "Sampling the GGX Distribution
// of Visible Normals", 2018.
#include "surface.slangh"
#include "color.slangh"
#include "reflection.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_SAMPLED(Sampler2D, motion, 2);
COMPUTE_SAMPLED(Sampler2D, last, 3);
COMPUTE_SAMPLED(Sampler2D, albedo, 4);
COMPUTE_SAMPLED(Sampler2D, energy, 5);
COMPUTE_OUTPUT_2D(float4, rays, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float4, witness, 1, "rgba16f");    // light times trust, and the trust

#include "ray_screen.slangh"

[shader("compute")]
[numthreads(8, 8, 1)]
void rays_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy >= uint2(ceil(frame.size.xy * 0.5)))) return;
    COMPUTE_STORE(rays, id.xy, 0);
    COMPUTE_STORE(witness, id.xy, 0);
    MirrorRay ray;
    if (!reflection_ray(id.xy, ray)) return;
    ScreenSample sample = reflection_screen(ray, id.xy);
    COMPUTE_STORE(rays, id.xy, sample.light);
    if (sample.light.a > 0) COMPUTE_STORE(witness, id.xy, reflection_hit_pack(sample.hit));
}
