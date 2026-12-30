// A texture of the frame as a picture for people.
#include "pass.slangh"
FRAGMENT_FRAME;
struct How { float kind; float3 unused; };   // 0 light, 1 depth, 2 surface, 3 motion, 4 plain
FRAGMENT_UNIFORM(How, how, 1);
FRAGMENT_SAMPLED(Sampler2D, source, 0);

[shader("fragment")]
float4 show_fs(Cover i) : SV_Target
{
    float4 c = source.SampleLevel(i.uv, 0);
    if (how.kind == 1) return float4(c.r <= 0 ? 0 : 1 / (1 + log2(1 + view_distance(frame, c.r))), c.r <= 0 ? 0 : 1 / (1 + 0.25 * view_distance(frame, c.r)), c.r <= 0 ? 0.1 : 1, 1);
    if (how.kind == 2) return float4(unfold(c.rg) * 0.5 + 0.5, 1);
    if (how.kind == 3) return float4(saturate(0.5 + c.rg * 20), 0.5, 1);
    if (how.kind == 4) return float4(saturate(c.rgb), 1);
    return float4(c.rgb / (1 + c.rgb), 1);
}
