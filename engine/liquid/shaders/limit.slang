#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_limit_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    float4 a = state[i];
    float left = i % u.nx > 0 ? state[i - 1].y : 0;
    float back = i >= u.nx ? state[i - u.nx].z : 0;
    float outward = max(a.y, 0) + max(a.z, 0) + max(-left, 0) + max(-back, 0);
    float scale = outward > 0 ? min(1.0, a.x * u.cell / (u.dt * outward)) : 1;
    output[i] = float4(scale, 0, 0, 0);
}
