#include "output.slangh"
// Blurs what rough surfaces mirror, as `bounce_smooth.slang` does the dull light.
#include "common.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; };  // the part of the disc for this run, 1 in the first run, how large a pixel is a metre away, and a turn
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, source, 2);     // light, and how many frames are in it or, later, its spread
COMPUTE_SAMPLED(Sampler2D, held, 3);       // its alpha says how far off the mirrored things are
COMPUTE_OUTPUT_2D(float4, smoother, 0, "rgba16f");

// The part of the way to a mirrored thing over which its light may be smoothed, for a roughness of 1.
static const float WIDE = 0.22;
static const uint LOOKS = 8;

[shader("compute")]
[numthreads(8, 8, 1)]
void gloss_smooth_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { COMPUTE_STORE(smoother, id.xy, 0); return; }
    float4 here = source.SampleLevel(at, 0), own = half_surface.SampleLevel(at, 0);
    float3 n = unfold(own.xy);
    float3 p = world_from(frame, (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw, d);
    float spread = here.a;
    if (mine.numbers.y > 0) {
        // How much it differs around here says how uncertain it is.
        float m1 = 0, m2 = 0, c = 0;
        [loop] for (int y = -2; y <= 2; y++) [loop] for (int x = -2; x <= 2; x++) {
            float2 there = (int2(id.xy) + int2(x, y) + 0.5) / size;
            if (abs(near.SampleLevel(there, 0).r - d) > 0.05 * d) continue;
            float l = luminance(source.SampleLevel(there, 0).rgb);
            m1 += l;
            m2 += l * l;
            c += 1;
        }
        m1 /= max(c, 1);
        spread = sqrt(max(m2 / max(c, 1) - m1 * m1, 0));
    }
    float l0 = luminance(here.rgb);
    float3 sum = here.rgb;
    float whole = 1, spreads = spread * spread;
    // A rough surface blurs what is far off over a wide place, and what stands on it over a narrow one. So much may be smoothed, in pixels.
    float reach = max(own.z * own.z * held.SampleLevel(at, 0).a * WIDE / (d * mine.numbers.z), 3), far = saturate(reach / 40);
    float limit = spread * (3 + 5 * far) + (0.02 + 0.15 * far) * l0 + 1e-5;
    // A few looks over a disc as wide as may be smoothed, from the middle outward. Each run has a larger disc and another turn.
    float wide = max(reach * mine.numbers.x, 1.5), turn = mine.numbers.w;
    [loop] for (uint i = 0; i < LOOKS; i++) {
        float2 off = sunflower(i, LOOKS, turn);
        int2 q = int2(id.xy) + int2(round(off * wide));
        if (any(q < 0) || any(q >= int2(size)) || all(q == int2(id.xy))) continue;
        float2 there = (q + 0.5) / size;
        float e = near.SampleLevel(there, 0).r;
        if (e > 50000) continue;
        float4 other = half_surface.SampleLevel(there, 0);
        float3 o = world_from(frame, (float2(stands_for(uint2(q), frame.size.xy)) + 0.5) * frame.size.zw, e);
        float w = exp(-dot(off, off) - abs(dot(o - p, n)) / (0.006 * d + 0.002) - abs(other.z - own.z) * 20) * pow(saturate(dot(n, unfold(other.xy))), 64);
        if (w < 1e-4) continue;
        float4 v = source.SampleLevel(there, 0);
        w *= exp(-abs(luminance(v.rgb) - l0) / limit);
        sum += v.rgb * w;
        spreads += (mine.numbers.y > 0 ? spread * spread : v.a * v.a) * w * w;
        whole += w;
    }
    COMPUTE_STORE(smoother, id.xy, float4(sum / whole, sqrt(spreads) / whole));
}
