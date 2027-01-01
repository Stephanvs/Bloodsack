// Exchange light and coverage together, without losing the total at an edge of the filter.
#include "depth.slangh"
#include "output.slangh"
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
#include "mirror_space.slangh"
COMPUTE_SAMPLED(Sampler2D, degrees, 4);
COMPUTE_OUTPUT_2D(float4, mirror, 0, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_smooth_cs(uint3 id : SV_DispatchThreadID)
{
    int2 size = int2(ceil(frame.size.xy * 0.5)), p = int2(id.xy);
    if (any(p >= size)) return;
    float4 center = mirror_at(temporal, p, size), result = center;
    float degree = mirror_at(degrees, p, size).r;
    [unroll] for (int y = -2; y <= 2; y++) [unroll] for (int x = -2; x <= 2; x++) {
        int2 q = p + int2(x, y);
        if (any(q < 0) || any(q >= size) || (x == 0 && y == 0)) continue;
        float weight = mirror_weight(p, q, size) / max(degree, mirror_at(degrees, q, size).r);
        result += weight * (mirror_at(temporal, q, size) - center);
    }
    COMPUTE_STORE(mirror, p, reflection_half(max(result, 0)));
}
