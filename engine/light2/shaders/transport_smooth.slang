// The paper's cross removes the parity pattern without mixing a wall with the air before it.
#include "transport.slangh"
COMPUTE_READ(StructuredBuffer<float4>, light, 0);
COMPUTE_READ(StructuredBuffer<float4>, field, 1);
COMPUTE_WRITE(RWStructuredBuffer<float4>, filtered, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void transport_smooth_cs(uint3 id : SV_DispatchThreadID)
{
    uint n = transport.side;
    if (id.x >= n * n) return;
    int2 at = int2(id.x % n, id.x / n);
    float3 sum = 4 * light[id.x].rgb;
    float weight = 4;
    int2 directions[4] = { int2(1, 0), int2(-1, 0), int2(0, 1), int2(0, -1) };
    for (uint j = 0; j < 4; j++) {
        int2 p = at + directions[j];
        if (any(p < 0) || any(p >= int(n))) continue;
        uint i = p.y * n + p.x;
        if ((field[i].a > 1) != (field[id.x].a > 1)) continue;
        sum += light[i].rgb;
        weight += 1;
    }
    filtered[id.x] = float4(sum / weight, 0);
}
