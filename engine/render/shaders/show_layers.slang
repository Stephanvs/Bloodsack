// The slices of a depth array side by side.
#include "pass.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2DArray, source, 0);

[shader("fragment")]
float4 show_layers_fs(Cover i) : SV_Target
{
    float2 at = i.uv * 2;
    float d = source.SampleLevel(float3(frac(at), floor(at.x) + 2 * floor(at.y)), 0).r;
    return float4(d.xxx, 1);
}
