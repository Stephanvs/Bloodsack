#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_READ(StructuredBuffer<float4>, limits, 1);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_clip_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    float4 a = state[i];
    float x = i % u.nx + 1 < u.nx ? a.y * min(limits[a.y >= 0 ? i : i + 1].x, limits[a.y >= 0 ? i + 1 : i].y) : 0;
    float z = i / u.nx + 1 < u.nz ? a.z * min(limits[a.z >= 0 ? i : i + u.nx].x, limits[a.z >= 0 ? i + u.nx : i].y) : 0;
    output[i] = float4(a.x, x, z, 0);
}
