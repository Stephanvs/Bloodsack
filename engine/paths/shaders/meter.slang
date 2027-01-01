// Optional diagnostic sums, never used by normal reconstruction or timing.
#include "pass.slangh"
COMPUTE_FRAME;
#include "compact.slangh"
#include "response.slangh"
struct Mine { uint stage; uint across; uint down; uint spare; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, signal, 0);
COMPUTE_SAMPLED(Sampler2D, depths, 1);
COMPUTE_SAMPLED(Sampler2D, surfaces, 2);
COMPUTE_SAMPLED(Sampler2D, colours, 3);
COMPUTE_SAMPLED(Sampler2D, energy, 4);
COMPUTE_SAMPLED(Sampler2D, emission, 5);
COMPUTE_WRITE(RWStructuredBuffer<float4>, sums, 1);
COMPUTE_WRITE(RWTexture2D<float4>, response_copy, 0);
groupshared float4 subtotal[64];
[shader("compute")]
[numthreads(8, 8, 1)]
void meter_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint which : SV_GroupIndex)
{
    float4 value = 0;
    if (all(id.xy < uint2(frame.size.xy))) {
        float2 uv = (id.xy + 0.5) * frame.size.zw;
        float3 response = primary_response(id.xy, depths, surfaces, colours, energy);
        response_copy[id.xy] = float4(response, 0);
        float3 radiance = (unpack_light(signal.SampleLevel(uv, 0).rgb) * response + unpack_light(emission.SampleLevel(uv, 0).rgb)) / max(frame.expose.x, 1e-9);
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
