// Adds up the light of the rays over time, for each surface that was already there.
#include "field.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; };  // half-size pixels that share a ray, across; the most frames to add up
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_UNIFORM(Field, field, 2);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, near_last, 2);
COMPUTE_SAMPLED(Sampler2D, surface_last, 3);
COMPUTE_SAMPLED(Sampler2D, motion, 4);
COMPUTE_SAMPLED(Sampler2D, bounce, 5);
COMPUTE_SAMPLED(Sampler2D, held_last, 6);
COMPUTE_SAMPLED(Sampler2D, quick_last, 7);
COMPUTE_SAMPLED(Sampler2D, field_map, 8);
COMPUTE_WRITE(RWTexture2D<float4>, held, 0);    // the mean, and how many frames are in it
COMPUTE_WRITE(RWTexture2D<float4>, quick, 1);   // the mean of the last few frames, and the mean square of its brightness

// The quick mean is no brighter than this, so its square fits into a 16-bit float. White paper is 1.
static const float BRIGHTEST = 250;

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_steady_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { held[id.xy] = 0; quick[id.xy] = 0; return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float2 uv = (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw;
    float3 p = world_from(frame, uv, d);
    uint every = uint(mine.numbers.x);
    float2 rays = ceil(size / every);
    // What the rays around here found, on this surface.
    float3 sum = 0;
    float3 quick_sum = 0;
    float whole = 0, second = 0;
    int2 middle = int2(id.xy / every);
    [loop] for (int y = -1; y <= 1; y++) [loop] for (int x = -1; x <= 1; x++) {
        int2 q = middle + int2(x, y);
        if (any(q < 0) || any(q >= int2(rays))) continue;
        float4 b = bounce.SampleLevel((q + 0.5) / rays, 0);
        if (b.a < 0) continue;
        uint frame_no = uint(frame.expose.z);
        uint2 pixel = min(shares_with(uint2(q), every, frame_no), uint2(size) - 1);
        float2 there = (pixel + 0.5) / size;
        float3 o = world_from(frame, (float2(stands_for(pixel, frame.size.xy)) + 0.5) * frame.size.zw, near.SampleLevel(there, 0).r);
        float w = saturate(1 - abs(dot(o - p, n)) / (0.012 * d)) * pow(saturate(dot(n, unfold(half_surface.SampleLevel(there, 0).xy))), 8);
        // Its own ray counts most, so that detail is not lost here.
        w *= x == 0 && y == 0 ? 1 : (every == 1 ? 0.15 : 0.5);
        float l = luminance(b.rgb);
        sum += b.rgb * w;
        float seen = min(l, BRIGHTEST);
        quick_sum += b.rgb * (seen / max(l, 1e-9)) * w;
        second += seen * seen * w;
        whole += w;
    }
    // A pixel that had no turn waits for its own ray. Its neighbours' alone would blur it. Where the picture stands
    // still, its mean stays as it is, to the last bit.
    float2 moved = motion.SampleLevel(uv, 0).rg;
    bool waits = whole <= 1e-4 || (every == 1 && bounce.SampleLevel(at, 0).a < 0);
    if (waits) {
        whole = 0;
        float4 same = held_last.SampleLevel(at, 0);
        if (all(moved == 0) && frame.expose.w > 0 && frame.expose.x == frame.expose.y && same.a > 0) {
            held[id.xy] = same;
            quick[id.xy] = quick_last.SampleLevel(at, 0);
            return;
        }
    }
    float3 now = whole > 1e-4 ? sum / whole : 0;
    float4 now_quick = whole > 1e-4 ? float4(quick_sum, second) / whole : 0;
    // The same surface one frame ago: the four pixels around its place, those that fit.
    float2 before = uv + moved;
    float4 old = 0, old_quick = 0;
    float fit = 0;
    if (frame.expose.w > 0 && frame.expose.y > DARKEST && all(before > 0) && all(before < 1)) {
        float was = mul(frame.to_clip_last, float4(p, 1)).w;
        // Counted from this texel. The place of its full pixel lies a quarter of a texel beside its middle, and would smear a little in each frame.
        float2 g = float2(id.xy) + moved * frame.size.xy * 0.5;
        int2 b = int2(floor(g));
        float2 t = g - b;
        [loop] for (uint i = 0; i < 4; i++) {
            int2 o = int2(i & 1, i >> 1);
            int2 q = b + o;
            if (any(q < 0) || any(q >= int2(size))) continue;
            float2 there = (q + 0.5) / size;
            float e = near_last.SampleLevel(there, 0).r;
            float3 m = unfold(surface_last.SampleLevel(there, 0).xy);
            if (abs(e - was) > 0.03 * was + 0.01 || dot(m, n) < 0.85) continue;
            float w = (o.x == 1 ? t.x : 1 - t.x) * (o.y == 1 ? t.y : 1 - t.y) + 0.001;
            old += held_last.SampleLevel(there, 0) * w;
            old_quick += quick_last.SampleLevel(there, 0) * w;
            fit += w;
        }
    }
    float count = 1;
    float3 mean = now;
    float4 fast = now_quick;
    if (fit > 0.01 && sound(old) && sound(old_quick)) {
        float scale = frame.expose.x / max(frame.expose.y, 1e-9);
        old /= fit;
        old_quick /= fit;
        old.rgb = min(old.rgb * scale, 1000);
        old_quick = min(old_quick * float4(scale, scale, scale, scale * scale), float4(BRIGHTEST.xxx, BRIGHTEST * BRIGHTEST));
        fast = old_quick;
        // Where the light field says that light is changing, the past counts for little.
        float trend = abs(field_trend(field, field_map, p));
        float moving = smoothstep(0.03, 0.2, trend);
        // After a flash it counts for nothing.
        float over = gone(trend);
        float most = lerp(lerp(mine.numbers.y, 3, moving), 1, over);
        if (whole > 1e-4) fast = lerp(old_quick, now_quick, max(lerp(lerp(0.125, 0.4, moving), 1, over), 1 / (old.a + 1)));
        count = min(old.a + (whole > 1e-4 ? 1 : 0), most);
        mean = whole > 1e-4 ? lerp(old.rgb, now, 1 / max(count, 1)) : old.rgb;
    }
    if (waits) {
        uint seed = scramble(id.x + id.y * 4099 + uint(frame.expose.z) * 6271 + 131);
        mean = fair_half(mean, chance(seed));
        fast = float4(fair_half(fast.rgb, chance(seed)), fair_half(fast.aaa, chance(seed)).x);
    }
    held[id.xy] = float4(mean, count);
    quick[id.xy] = fast;
}
