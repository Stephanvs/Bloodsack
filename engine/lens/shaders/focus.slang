#include "depth.slangh"
#include "output.slangh"
// The blur of a lens that is focused on one distance. Each place gathers light from a disc around it: from every
// place whose own circle reaches this far. The loop follows Gustafsson, "Bokeh depth of field in a single pass", 2018.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
struct Mine { float4 lens; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, light, 0);
COMPUTE_SAMPLED(Sampler2D, soft, 1);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 2);
COMPUTE_OUTPUT_2D(float4, focused, 0, "rgba16f");

static const int TAPS = 48;

[shader("compute")]
[numthreads(8, 8, 1)]
void focus_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = frame.counts.zw;
    if (any(float2(id.xy) >= size)) return;
    float2 uv = (id.xy + 0.5) / size;
    float3 sharp = TEXEL(light, id.xy, 1 / size).rgb;
    float d = DEPTH_LEVEL(depth, uv, 0).r;
    float own = clamp(mine.lens.y * size.y * (1 - mine.lens.x * d / frame.lens.x), -mine.lens.z, mine.lens.z);
    float3 sum = 0;
    float weights = 0, reached = 0;
    float turn = 6.2831853 * frac(52.9829189 * frac(dot(float2(id.xy), float2(0.06711056, 0.00583715))));
    for (int i = 0; i < TAPS; i++) {
        // Points of a sunflower, evenly spread over the disc.
        float r = sqrt((i + 0.5) / TAPS) * mine.lens.z;
        float a = i * 2.3999632 + turn;
        float4 s = soft.SampleLevel(uv + float2(cos(a), sin(a)) * r / size, 0);
        float reach = abs(s.a);
        // What lies behind must not spill over something that is sharper and in front of it.
        if (s.a > own) reach = min(reach, abs(own));
        float w = saturate(reach - r + 0.5) / max(reach * reach, 1);
        float dim = 1 / (1 + luminance(s.rgb));
        sum += s.rgb * w * dim;
        weights += w * dim;
        // Something blurred in front covers this place, also when the place itself is sharp.
        if (s.a < -0.7 && s.a < own - 0.7) reached += w * mine.lens.z * mine.lens.z / TAPS;
    }
    float blur = max(smoothstep(0.7, 2, abs(own)), saturate(reached));
    float3 c = weights > 0 ? lerp(sharp, sum / weights, blur) : sharp;
    COMPUTE_STORE(focused, id.xy, float4(c, 1));
}
