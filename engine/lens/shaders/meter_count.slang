#include "atomic.slangh"
// Counts how much of the picture has which brightness, in 128 steps from 2^-14 to 2^18.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, hdr, 0);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, counts, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void meter_count_cs(uint3 id : SV_DispatchThreadID)
{
    // One pixel of every sixteen, another one each frame.
    uint turn = uint(frame.expose.z);
    uint2 p = id.xy * 4 + uint2(turn % 4, turn / 4 % 4);
    if (any(p >= uint2(frame.size.xy))) return;
    float l = luminance(TEXEL(hdr, p, frame.size.zw).rgb);
    // The middle of the picture counts four times as much as its corners.
    float2 d = (p + 0.5) * frame.size.zw * 2 - 1;
    uint share = uint(4.5 - 3 * saturate(dot(d, d) * 0.5));
    uint at = uint(clamp((log2(max(l, 1e-6)) + 14) * 4, 0, 127));
    ATOMIC_ADD(counts[at], share);
}
