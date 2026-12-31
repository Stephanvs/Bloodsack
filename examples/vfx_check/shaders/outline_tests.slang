// Compare every ray through a smoke grid with the independent analytic integral of one sphere.
#include "sdl.slangh"
COMPUTE_SAMPLED(Sampler3D, media, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, errors, 0);
[shader("compute")]
[numthreads(8, 8, 1)]
void outline_error_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy >= 64)) return;
    float2 uv = (id.xy + 0.5) / 64;
    float2 slope = (uv * 2 - 1) * float2(1, -1) * tan(0.5);
    float longer = length(float3(slope, -1));
    float3 ray = float3(slope, -1) / longer;
    float3 to = float3(0.2, -0.1, -5);
    float along = dot(to, ray);
    float a = max(1 - dot(to, to) + along * along, 0);
    // Integral of density 3 * (1 - radius_squared)^2 over the unit sphere's full chord.
    float exact = 1 - exp(-3 * (16.0 / 15) * pow(a, 2.5));
    float depth = 0, from = 1;
    for (uint z = 0; z < 64; z++) {
        float end = exp(log(20.0) * (z + 1) / 64);
        depth += media.SampleLevel(float3(uv, (z + 0.5) / 64), 0).a * (end - from) * longer;
        from = end;
    }
    float error = abs(1 - exp(-depth) - exact);
    InterlockedAdd(errors[0], uint(error * 1000000 + 0.5));
    InterlockedMax(errors[1], asuint(error));
    if (error > 0.08) InterlockedAdd(errors[2], 1);
}
