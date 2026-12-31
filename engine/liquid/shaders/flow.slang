#include "setup.slangh"
COMPUTE_READ(StructuredBuffer<float4>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, output, 0);
float flow(float old, float a, float b)
{
    float head = a - b;
    float push = abs(head) > u.yield_height ? head - (head > 0 ? u.yield_height : -u.yield_height) : 0;
    float slump = max(0, abs(head) - u.repose) * (head >= 0 ? 1 : -1) * u.cell / (8 * u.dt);
    return (old + 9.81 * 0.5 * (a + b) * push * (u.dt / u.cell)) * u.damp + slump;
}
[shader("compute")]
[numthreads(64, 1, 1)]
void liquid_flow_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= count()) return;
    float4 a = state[i];
    float x = i % u.nx + 1 < u.nx ? flow(a.y, a.x, state[i + 1].x) : 0;
    float z = i / u.nx + 1 < u.nz ? flow(a.z, a.x, state[i + u.nx].x) : 0;
    output[i] = float4(a.x, x, z, 0);
}
