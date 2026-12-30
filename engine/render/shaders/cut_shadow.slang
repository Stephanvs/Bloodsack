// The shadow of a cut-out material, such as leaves.
#include "sdl.slangh"
struct Cutoff { float4 place; float4 base; float4 cutoff; };
FRAGMENT_UNIFORM(Cutoff, cut, 0);
FRAGMENT_SAMPLED(Sampler2D, base_map, 0);
struct Dark { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("fragment")]
float4 cut_shadow_fs(Dark i) : SV_Target
{
    // A smaller mip blends thin wires away, so this reads one level finer than the map asks for.
    if (base_map.SampleBias(i.uv * cut.place.xy + cut.place.zw, -1).a * cut.base.a < cut.cutoff.x) discard;
    return 0;
}
