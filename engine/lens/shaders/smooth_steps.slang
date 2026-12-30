// Smooth edges from one finished picture, without any memory of older ones. First of three: the steps in it.
//
// It finds the steps in the picture, follows each to its two ends, and works out from the shape between them where
// the line must have run. A pixel then takes that part of its neighbour which the line cuts off. Reshetov,
// "Morphological Antialiasing", 2009, and Jimenez, Echevarria, Sousa and Gutierrez, "SMAA: Enhanced Subpixel
// Morphological Antialiasing", 2012, whose thresholds by the contrast around an edge and whose kept corners are used
// here. The code is original. It works the areas out where SMAA reads them from a picture.
#include "pass.slangh"
#include "color.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, shown, 0);      // the finished picture, read as light

static const float SMALLEST = 0.05;     // the least difference that counts as a step, as the eye sees it

float3 seen(int2 p) { return sqrt(saturate(TEXEL(shown, p, 1 / frame.counts.zw).rgb)); }
float apart(float3 a, float3 b) { float3 d = abs(a - b); return max(d.r, max(d.g, d.b)); }

// Whether a pixel has a step to its left, and above it.
[shader("fragment")]
float2 smooth_steps_fs(Cover i) : SV_Target
{
    int2 p = int2(i.pos.xy);
    float3 c = seen(p);
    float left = apart(c, seen(p - int2(1, 0))), up = apart(c, seen(p - int2(0, 1)));
    float2 found = float2(p.x > 0 ? step(SMALLEST, left) : 0, p.y > 0 ? step(SMALLEST, up) : 0);
    if (!any(found > 0)) return 0;
    // A step beside a much stronger one is part of its slope, and the eye does not see it.
    float strongest = max(max(left, up), max(apart(c, seen(p + int2(1, 0))), apart(c, seen(p + int2(0, 1)))));
    strongest = max(strongest, max(apart(seen(p - int2(1, 0)), seen(p - int2(2, 0))), apart(seen(p - int2(0, 1)), seen(p - int2(0, 2)))));
    return found * step(strongest, float2(left, up) * 2);
}

