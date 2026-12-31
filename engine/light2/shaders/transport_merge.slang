// Angular fluence, from the widest cascade down. Equations 14 and 15 use global column parity.
#include "transport.slangh"
COMPUTE_READ(StructuredBuffer<float4>, near_rays, 0);
COMPUTE_READ(StructuredBuffer<float4>, far_rays, 1);
COMPUTE_READ(StructuredBuffer<float4>, above, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, fluence, 0);

float4 near_ray(int x, int y, uint k)
{
    uint i;
    return ray_index(transport.level, x, y, k, i) ? near_rays[i] : float4(0, 0, 0, 1);
}
float4 far_ray(int x, int y, uint k)
{
    uint i;
    return ray_index(transport.level + 1, x, y, k, i) ? far_rays[i] : float4(0, 0, 0, 1);
}
float3 from_above(int x, int y, uint j)
{
    if (transport.above == 0) return 0;
    int a = x - first_column(transport.level + 1), b = y - rotated_origin().y;
    uint across = columns(transport.level + 1), cones = 2u << transport.level;
    if (a < 0 || a >= int(across) || b < 0 || b >= int(transport.side)) return 0;
    return above[(uint(b) * across + uint(a)) * cones + j].rgb;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void transport_merge_cs(uint3 id : SV_DispatchThreadID)
{
    uint l = transport.level, across = columns(l), cones = 1u << l;
    if (id.x >= across * transport.side * cones) return;
    uint i = id.x % cones, x = id.x / cones % across, y = id.x / cones / across;
    int gx = first_column(l) + int(x), gy = rotated_origin().y + int(y), step = int(cones);
    float3 sum = 0;
    for (uint s = 0; s < 2; s++) {
        uint k = i + s, j = 2 * i + s;
        float size = atan2(float(2 * j + 2) - 2 * step, float(2 * step)) - atan2(float(2 * j) - 2 * step, float(2 * step));
        int up = 2 * int(k) - step;
        if ((gx & 1) != 0) {
            float4 r = near_ray(gx, gy, k);
            sum += size * r.rgb + r.a * from_above((gx + 1) / 2, gy + up, j);
        } else {
            float3 near = from_above(gx / 2, gy, j);
            float4 r = far_ray(gx / 2, gy, 2 * k);
            sum += 0.5 * (near + size * r.rgb + r.a * from_above(gx / 2 + 1, gy + 2 * up, j));
        }
    }
    fluence[id.x] = float4(sum, 0);
}
