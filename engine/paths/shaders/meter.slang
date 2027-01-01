// Optional diagnostic sums, never used by normal reconstruction or timing.
#include "pass.slangh"
COMPUTE_FRAME;
struct Mine { uint stage; uint across; uint down; uint spare; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, signal, 0);
COMPUTE_SAMPLED(Sampler2D, response, 1);
COMPUTE_SAMPLED(Sampler2D, emission, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, sums, 0);
groupshared float4 subtotal[64];
[shader("compute")]
[numthreads(8, 8, 1)]
void meter_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint which : SV_GroupIndex)
{
    float4 value = 0;
    if (all(id.xy < uint2(frame.size.xy))) {
        float2 uv = (id.xy + 0.5) * frame.size.zw;
        float3 radiance = (signal.SampleLevel(uv, 0).rgb * response.SampleLevel(uv, 0).rgb + emission.SampleLevel(uv, 0).rgb) / max(frame.expose.x, 1e-9);
        value = float4(radiance, 1);
    }
    subtotal[which] = value;
    GroupMemoryBarrierWithGroupSync();
    if (which == 0) {
        float4 sum = 0;
        [unroll] for (uint i = 0; i < 64; i++) sum += subtotal[i];
        sums[mine.stage * mine.across * mine.down + group.y * mine.across + group.x] = sum;
    }
}
