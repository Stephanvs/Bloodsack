#include "sdl.slangh"
#include "sea_waves.slangh"
COMPUTE_UNIFORM(SeaWaves, sea, 0);
COMPUTE_READ(StructuredBuffer<float4>, queries, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, answers, 0);
[shader("compute")]
[numthreads(1, 1, 1)]
void liquid_sea_probe_cs(uint3 id : SV_DispatchThreadID)
{
    float4 q = queries[id.x];
    answers[id.x] = sea_at(sea, q.xy, q.z);
}
