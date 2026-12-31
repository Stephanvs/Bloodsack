#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_pour_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    float4 a = state[i];
    if (i == u.at) a.x += u.amount / (u.cell * u.cell);
    output[i] = a;
}
