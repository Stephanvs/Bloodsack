#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_height_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    float4 a = state[i];
    float left = i % u.nx > 0 ? state[i - 1].y : 0;
    float back = i >= u.nx ? state[i - u.nx].z : 0;
    float h = max(0, a.x + u.dt / u.cell * (left - a.y + back - a.z));
    output[i] = float4(h, a.y, a.z, 0);
}
