// Symmetric edge weights; a separate degree lets both ends of an exchange use the same coefficient.
#include "depth.slangh"
#include "output.slangh"
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
#include "mirror_space.slangh"
COMPUTE_OUTPUT_2D(float, degree, 0, "r32f");

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_weights_cs(uint3 id : SV_DispatchThreadID)
{
    int2 size = int2(ceil(frame.size.xy * 0.5)), p = int2(id.xy);
    if (any(p >= size)) return;
    float sum = 1;
    [unroll] for (int y = -2; y <= 2; y++) [unroll] for (int x = -2; x <= 2; x++) {
        int2 q = p + int2(x, y);
        if (all(q >= 0) && all(q < size) && (x != 0 || y != 0)) sum += mirror_weight(p, q, size);
    }
    COMPUTE_STORE(degree, p, sum);
}
