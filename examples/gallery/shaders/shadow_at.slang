// The sun's shadow at places of the world, without a picture between them and the answer.
#include "shadow.slangh"

COMPUTE_UNIFORM(Shadows, shadows, 0);
struct Asking { uint4 numbers; };
COMPUTE_UNIFORM(Asking, asking, 1);
COMPUTE_SAMPLED(Sampler2DArrayShadow, shadow, 0);
COMPUTE_SAMPLED(Sampler2DArrayShadow, far_map, 1);
struct Place { float4 at; float4 normal; float4 light; };   // `at.w` is metres along the view
COMPUTE_READ(StructuredBuffer<Place>, places, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, found, 0);

// The light, then which maps gave it: the first, the second and the share of the second.
[shader("compute")]
[numthreads(64, 1, 1)]
void shadow_at_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= asking.numbers.x) return;
    Place p = places[id.x];
    MapPick h = maps_for(shadows, p.at.xyz, p.at.w, TENT);
    found[id.x] = float4(sun_shadow(shadows, shadow, far_map, p.at.xyz, p.normal.xyz, p.light.xyz, p.at.w), h.first, h.second, h.blend);
}
