#include "output.slangh"
// Blurs light over a surface, wider with each run and less where much is known: Dammertz and others,
// "Edge-Avoiding A-Trous Wavelet Transform for fast Global Illumination Filtering", 2010, with the brightness
// limits of Schied and others, "Spatiotemporal Variance-Guided Filtering", 2017.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; };  // the step in pixels, and 1 in the first run
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, source, 2);     // light, and how many frames are in it or, later, its spread
COMPUTE_SAMPLED(Sampler2D, quick, 3);
COMPUTE_OUTPUT_2D(float4, smoother, 0, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void bounce_smooth_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { COMPUTE_STORE(smoother, id.xy, 0); return; }
    int step_ = int(mine.numbers.x);
    bool first = mine.numbers.y > 0;
    float4 here = source.SampleLevel(at, 0);
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float3 p = world_from(frame, (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw, d);
    // How uncertain the brightness is: the spread of the rays around here over the root of their number.
    float spread = here.a;
    if (first) {
        float m1 = 0, m2 = 0, c = 0;
        [loop] for (int y = -2; y <= 2; y++) [loop] for (int x = -2; x <= 2; x++) {
            float2 there = (int2(id.xy) + int2(x, y) + 0.5) / size;
            float e = near.SampleLevel(there, 0).r;
            if (abs(e - d) > 0.05 * d) continue;
            float4 q = quick.SampleLevel(there, 0);
            m1 += luminance(q.rgb);
            m2 += q.a;
            c += 1;
        }
        m1 /= max(c, 1);
        m2 /= max(c, 1);
        spread = sqrt(max(m2 - m1 * m1, 0) / clamp(here.a, 1, 48));
        // The slow mean may not leave what the last frames say, or light that went out would linger.
        float4 q = quick.SampleLevel(at, 0);
        float now = sqrt(max(m2 - m1 * m1, 0) / 40) * 2 + 0.05 * m1;
        float l = luminance(here.rgb);
        float held = clamp(l, m1 - now, m1 + now);
        if (l > 1e-6) here.rgb *= held / l; else here.rgb = q.rgb;
    }
    float l0 = luminance(here.rgb);
    float3 sum = here.rgb;
    float whole = 1, spreads = spread * spread;
    float limit = spread * 4 + 0.01 * l0 + 1e-5;
    [loop] for (int y = -1; y <= 1; y++) [loop] for (int x = -1; x <= 1; x++) {
        [loop] for (int ring = 1; ring <= 2; ring++) {
            if (x == 0 && y == 0) continue;
            int2 q = int2(id.xy) + int2(x, y) * step_ * ring;
            if (any(q < 0) || any(q >= int2(size))) continue;
            float2 there = (q + 0.5) / size;
            float e = near.SampleLevel(there, 0).r;
            if (e > 50000) continue;
            float3 o = world_from(frame, (float2(stands_for(uint2(q), frame.size.xy)) + 0.5) * frame.size.zw, e);
            float w = (ring == 1 ? (x != 0 && y != 0 ? 0.44 : 0.66) : (x != 0 && y != 0 ? 0.04 : 0.17));
            w *= exp(-abs(dot(o - p, n)) / (0.006 * d + 0.002)) * pow(saturate(dot(n, unfold(half_surface.SampleLevel(there, 0).xy))), 32);
            if (w < 1e-4) continue;
            float4 v = source.SampleLevel(there, 0);
            w *= exp(-abs(luminance(v.rgb) - l0) / limit);
            sum += v.rgb * w;
            spreads += (first ? spread * spread : v.a * v.a) * w * w;
            whole += w;
        }
    }
    COMPUTE_STORE(smoother, id.xy, float4(sum / whole, sqrt(spreads) / whole));
}
