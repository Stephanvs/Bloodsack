// Longer intervals compose shorter ones. Each dispatch writes its own buffer and reads the previous level.
#include "transport.slangh"
COMPUTE_READ(StructuredBuffer<float4>, previous, 0);
COMPUTE_WRITE(RWStructuredBuffer<float4>, next_rays, 0);

float4 before(int x, int y, uint k)
{
    uint i;
    return ray_index(transport.level - 1, x, y, k, i) ? previous[i] : float4(0, 0, 0, 1);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void transport_extend_cs(uint3 id : SV_DispatchThreadID)
{
    uint l = transport.level, across = columns(l), ways = (1u << l) + 1;
    if (id.x >= across * transport.side * ways) return;
    uint k = id.x % ways, x = id.x / ways % across, y = id.x / ways / across;
    int gx = first_column(l) + int(x), gy = rotated_origin().y + int(y), step = 1 << (l - 1);
    if (k % 2 == 0) {
        uint h = k / 2;
        next_rays[id.x] = then(before(2 * gx, gy, h), before(2 * gx + 1, gy + 2 * int(h) - step, h));
    } else {
        uint a = k / 2, b = a + 1;
        float4 one = then(before(2 * gx, gy, a), before(2 * gx + 1, gy + 2 * int(a) - step, b));
        float4 two = then(before(2 * gx, gy, b), before(2 * gx + 1, gy + 2 * int(b) - step, a));
        next_rays[id.x] = 0.5 * (one + two);
    }
}
