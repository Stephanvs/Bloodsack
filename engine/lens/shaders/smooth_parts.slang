// Smooth edges from one finished picture, the second of three passes: what each step takes from its two sides.
// `smooth_steps.slang` tells the whole.
#include "pass.slangh"
#include "color.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, steps, 0);

static const int REACH = 48;            // pixels to follow a step each way

// Whether the pixel has a step on its near side. `along` is the way the edge runs: 0 across, 1 down.
bool step_at(int2 p, int along) { float2 e = TEXEL(steps, p, 1 / frame.counts.zw).rg; return (along == 0 ? e.g : e.r) > 0.5; }
float side_at(int2 p, int along) { float2 e = TEXEL(steps, p, 1 / frame.counts.zw).rg; return step(0.5, along == 0 ? e.r : e.g); }

// The area between a line from height `a` at 0 to `b` at `len` and the edge, over the pixel from x to x + 1. Above
// the edge in x, below it in y.
float2 cut_off(float a, float b, float len, float x)
{
    float from_ = max(x, 0), to = min(x + 1, len);
    if (to <= from_) return 0;
    float ha = lerp(a, b, from_ / len), hb = lerp(a, b, to / len), wide = to - from_;
    if (ha * hb >= 0) {
        float area = (ha + hb) * 0.5 * wide;
        return float2(max(area, 0), max(-area, 0));
    }
    // The line crosses the edge inside this pixel, and leaves a triangle on each side.
    float t = ha / (ha - hb);
    float one = ha * 0.5 * t * wide, two = hb * 0.5 * (1 - t) * wide;
    return float2(max(one, 0) + max(two, 0), max(-one, 0) + max(-two, 0));
}

// How much of a pixel beside a step belongs to the other side: x for the pixel before the edge, y for the one after.
float2 parts_of(int2 p, int along)
{
    int2 on = along == 0 ? int2(1, 0) : int2(0, 1), over = on.yx;
    // Follow the step until it ends or another edge meets it. An edge that crosses lies between two pixels.
    int back = 0, ahead = 0;
    float2 first = 0, second = 0;       // whether an edge leaves at that end, before and after this one
    [loop] for (back = 0; back < REACH; back++) {
        int2 q = p - on * back;
        first = float2(side_at(q - over, along), side_at(q, along));
        if (any(first > 0) || !step_at(q - on, along)) break;
    }
    [loop] for (ahead = 0; ahead < REACH; ahead++) {
        int2 q = p + on * (ahead + 1);
        second = float2(side_at(q - over, along), side_at(q, along));
        if (any(second > 0) || !step_at(q, along)) break;
    }
    // Half a pixel up or down at an end where one edge leaves. Two that leave both ways say nothing.
    float a = (first.x - first.y) * 0.5, b = (second.x - second.y) * 0.5;
    float len = back + ahead + 1;
    if (a == 0 && b == 0) return 0;
    // An edge that goes on past one pixel beside a long step is a corner of the thing itself, which stays sharp.
    if (len > 3) {
        int2 l = p - on * back, r = p + on * (ahead + 1);
        if ((a > 0 ? side_at(l - over * 2, along) : side_at(l + over, along)) > 0) a *= 0.25;
        if ((b > 0 ? side_at(r - over * 2, along) : side_at(r + over, along)) > 0) b *= 0.25;
    }
    float2 out_ = 0;
    if (a * b < 0) out_ = cut_off(a, b, len, back);
    else {
        // From each end the line comes back to the edge in the middle.
        if (a != 0) out_ += cut_off(a, 0, len * 0.5, back);
        if (b != 0) out_ += cut_off(b, 0, len * 0.5, ahead);
    }
    return out_;
}

[shader("fragment")]
float4 smooth_parts_fs(Cover i) : SV_Target
{
    int2 p = int2(i.pos.xy);
    float2 e = TEXEL(steps, p, 1 / frame.counts.zw).rg;
    if (!any(e > 0.5)) return 0;
    return float4(e.g > 0.5 ? parts_of(p, 0) : 0, e.r > 0.5 ? parts_of(p, 1) : 0);
}

