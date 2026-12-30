// Smooth edges from one finished picture, the last of three passes: each pixel takes its parts of its neighbours.
// `smooth_steps.slang` tells the whole.
#include "pass.slangh"
#include "color.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, shown, 0);
FRAGMENT_SAMPLED(Sampler2D, parts, 1);

[shader("fragment")]
float4 smooth_fs(Cover i) : SV_Target
{
    int2 p = int2(i.pos.xy);
    float2 one = 1 / frame.counts.zw;
    // What this pixel takes from above, below, the left and the right. A step belongs to the pixel after it, so
    // the two others are kept by the neighbours.
    float4 own = TEXEL(parts, p, one);
    float up = own.y, left = own.w;
    float down = TEXEL(parts, p + int2(0, 1), one).x, right = TEXEL(parts, p + int2(1, 0), one).z;
    float3 c = TEXEL(shown, p, one).rgb;
    if (max(max(up, down), max(left, right)) <= 0) return float4(c, 1);
    // The way with the larger parts decides. Both at once would blur a corner.
    float3 a, b;
    float2 w;
    if (max(up, down) >= max(left, right)) {
        w = float2(up, down);
        a = TEXEL(shown, p - int2(0, 1), one).rgb;
        b = TEXEL(shown, p + int2(0, 1), one).rgb;
    } else {
        w = float2(left, right);
        a = TEXEL(shown, p - int2(1, 0), one).rgb;
        b = TEXEL(shown, p + int2(1, 0), one).rgb;
    }
    w /= max(w.x + w.y, 1);
    return float4(c * (1 - w.x - w.y) + a * w.x + b * w.y, 1);
}
