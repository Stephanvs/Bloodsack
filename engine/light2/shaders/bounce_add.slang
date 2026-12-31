// Add one diffuse bounce to the existing light map. The direct lamps are already there.
#include "pass.slangh"
FRAGMENT_FRAME;
struct BounceView { float4 to_grid; float side; float3 unused; };
FRAGMENT_UNIFORM(BounceView, bounce, 1);
FRAGMENT_STORAGE(StructuredBuffer<float4>, light, 0);

float3 at(int2 p)
{
    if (any(p < 0) || any(p >= int(bounce.side))) return 0;
    return light[p.y * uint(bounce.side) + p.x].rgb;
}

[shader("fragment")]
float4 bounce_add_fs(Cover i) : SV_Target
{
    float2 p = i.pos.xy * bounce.to_grid.xy + bounce.to_grid.zw - 0.5;
    int2 cell = int2(floor(p));
    float2 f = p - floor(p);
    return float4(lerp(lerp(at(cell), at(cell + int2(1, 0)), f.x), lerp(at(cell + int2(0, 1)), at(cell + 1), f.x), f.y), 0);
}
