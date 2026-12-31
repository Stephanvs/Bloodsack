#include "output.slangh"
// Blurs the share of light that arrives over a surface, as far as the rays leave it uncertain. An edge that they agree on stays
// sharp. The method is that of `bounce_smooth.slang`.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; };  // the step in pixels, 1 in the first run, and 1 in the last
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, source, 2);     // the share, and how many frames are in it or, later, how uncertain it is
COMPUTE_SAMPLED(Sampler2D, lamps, 3);
COMPUTE_SAMPLED(Sampler2D, shine, 4);      // the share of the highlights, and its mean square or, later, how uncertain it is
COMPUTE_OUTPUT_2D(float4, smoother, 0, "rgba16f");   // the last run ends with the share of the highlights in place of the uncertainty
COMPUTE_OUTPUT_2D(float2, smoother_shine, 1, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void shade_smooth_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { COMPUTE_STORE(smoother, id.xy, float4(1, 1, 1, 0)); COMPUTE_STORE(smoother_shine, id.xy, float2(1, 0)); return; }
    bool first = mine.numbers.y > 0;
    int step_ = int(mine.numbers.x);
    float4 here = source.SampleLevel(at, 0);
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float3 p = world_from(frame, (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw, d);
    float spread = here.a;
    float2 own = shine.SampleLevel(at, 0).rg;
    if (first) {
        // A few frames say little about how much the rays differ, so the pixels around help.
        float m1 = 0, m2 = 0, c = 0;
        float2 m = 0;
        int far = here.a < 6 ? 2 : 1;
        [loop] for (int y = -far; y <= far; y++) [loop] for (int x = -far; x <= far; x++) {
            float2 there = (int2(id.xy) + int2(x, y) + 0.5) / size;
            if (abs(near.SampleLevel(there, 0).r - d) > 0.05 * d) continue;
            m1 += luminance(source.SampleLevel(there, 0).rgb);
            m2 += lamps.SampleLevel(there, 0).y;
            m += shine.SampleLevel(there, 0).rg;
            c += 1;
        }
        m1 /= max(c, 1);
        m2 /= max(c, 1);
        spread = sqrt(max(m2 - m1 * m1, 0) / max(here.a, 1));
        m /= max(c, 1);
        own.y = sqrt(max(m.y - m.x * m.x, 0) / max(here.a, 1));
    }
    float l0 = luminance(here.rgb);
    float3 sum = here.rgb;
    float whole = 1, spreads = spread * spread;
    float shine_sum = own.x, shine_whole = 1, shine_spreads = own.y * own.y, shine_limit = own.y * 5 + 0.005;
    float strong = max(lamps.SampleLevel(at, 0).x, 1e-6);
    float limit = spread * 5 + min(0.01, 0.002 / strong);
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
            // Close to a lamp its light grows with each pixel, and its share of all light too. Smoothed over, much of it would be lost there.
            w *= exp(-2 * abs(log(max(lamps.SampleLevel(there, 0).x, 1e-6) / strong)));
            if (w < 1e-4) continue;
            float4 v = source.SampleLevel(there, 0);
            float2 other = shine.SampleLevel(there, 0).rg;
            float ws = w * exp(-abs(other.x - own.x) / shine_limit);
            shine_sum += other.x * ws;
            shine_spreads += (first ? own.y * own.y : other.y * other.y) * ws * ws;
            shine_whole += ws;
            w *= exp(-abs(luminance(v.rgb) - l0) / limit);
            sum += v.rgb * w;
            spreads += (first ? spread * spread : v.a * v.a) * w * w;
            whole += w;
        }
    }
    COMPUTE_STORE(smoother_shine, id.xy, float2(shine_sum, sqrt(shine_spreads)) / shine_whole);
    COMPUTE_STORE(smoother, id.xy, float4(sum / whole, mine.numbers.z > 0 ? shine_sum / shine_whole : sqrt(spreads) / whole));
}
