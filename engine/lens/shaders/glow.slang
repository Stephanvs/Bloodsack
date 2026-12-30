// Light that a lens scatters: a stack of ever smaller pictures, added up from the smallest.
// The filters are those of Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", 2014.
#include "pass.slangh"
FRAGMENT_FRAME;
struct Mine { float4 one; };     // one texel of what it reads, how much less a bright texel counts in the first picture, the share of the smaller one
FRAGMENT_UNIFORM(Mine, mine, 1);
FRAGMENT_SAMPLED(Sampler2D, from_, 0);

float3 tap(float2 uv, float x, float y) { return from_.SampleLevel(uv + float2(x, y) * mine.one.xy, 0).rgb; }
float3 four(float3 a, float3 b, float3 c, float3 d)
{
    if (mine.one.z == 0) return (a + b + c + d) * 0.25;
    // A single very bright pixel counts less, so it does not flicker. Karis, 2014. Only the first step does it.
    float4 w = 1 / (1 + mine.one.z * float4(luminance(a), luminance(b), luminance(c), luminance(d)));
    return (a * w.x + b * w.y + c * w.z + d * w.w) / dot(w, 1);
}

[shader("fragment")]
float4 glow_down_fs(Cover i) : SV_Target
{
    float3 a = tap(i.uv, -2, -2), b = tap(i.uv, 0, -2), c = tap(i.uv, 2, -2);
    float3 d = tap(i.uv, -2, 0), e = tap(i.uv, 0, 0), f = tap(i.uv, 2, 0);
    float3 g = tap(i.uv, -2, 2), h = tap(i.uv, 0, 2), j = tap(i.uv, 2, 2);
    float3 k = tap(i.uv, -1, -1), l = tap(i.uv, 1, -1), m = tap(i.uv, -1, 1), n = tap(i.uv, 1, 1);
    float3 sum = four(k, l, m, n) * 0.5 + (four(a, b, d, e) + four(b, c, e, f) + four(d, e, g, h) + four(e, f, h, j)) * 0.125;
    return float4(min(sum, 60000), 1);
}

[shader("fragment")]
float4 glow_up_fs(Cover i) : SV_Target
{
    float3 sum = tap(i.uv, 0, 0) * 4;
    sum += (tap(i.uv, -1, 0) + tap(i.uv, 1, 0) + tap(i.uv, 0, -1) + tap(i.uv, 0, 1)) * 2;
    sum += tap(i.uv, -1, -1) + tap(i.uv, 1, -1) + tap(i.uv, -1, 1) + tap(i.uv, 1, 1);
    // The share of the smaller picture. The rest stays, so no light is won or lost.
    return float4(sum / 16, mine.one.w);
}
