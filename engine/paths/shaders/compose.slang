// Reapply the unfiltered surface response and emission, then use the existing additive show pass.
#include "pass.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, light, 0);
COMPUTE_SAMPLED(Sampler2D, paint, 1);
COMPUTE_SAMPLED(Sampler2D, glow, 2);
COMPUTE_SAMPLED(Sampler2D, hdr, 3);
COMPUTE_WRITE(RWTexture2D<float4>, difference, 0);
[shader("compute")]
[numthreads(8, 8, 1)]
void compose_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy >= uint2(frame.size.xy))) return;
    float2 uv = (id.xy + 0.5) * frame.size.zw;
    float3 value = light.SampleLevel(uv, 0).rgb * paint.SampleLevel(uv, 0).rgb + glow.SampleLevel(uv, 0).rgb;
    difference[id.xy] = float4(value - hdr.SampleLevel(uv, 0).rgb, 0);
}
