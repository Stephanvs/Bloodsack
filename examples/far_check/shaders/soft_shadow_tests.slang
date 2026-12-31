// The same grazing-wall probe, through the soft sun filter used by light.Dynamic.
#include "../../../engine/light/shaders/sun_shadow.slangh"
COMPUTE_UNIFORM(Shadows, shadows, 0);
COMPUTE_SAMPLED(Sampler2DArrayShadow, shadow, 0);
COMPUTE_SAMPLED(Sampler2DArray, raw, 1);
COMPUTE_SAMPLED(Sampler2DArrayShadow, far_map, 2);
struct Place { float4 at; float4 normal; float4 light; };
COMPUTE_READ(StructuredBuffer<Place>, places, 3);
COMPUTE_WRITE(RWStructuredBuffer<float>, found, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void soft_shadow_at_cs(uint3 id : SV_DispatchThreadID)
{
    uint count, stride;
    places.GetDimensions(count, stride);
    if (id.x >= count) return;
    Place p = places[id.x];
    found[id.x] = soft_sun(shadows, shadow, raw, far_map, p.at.xyz, p.normal.xyz, p.light.xyz, p.at.w, 32);
}
