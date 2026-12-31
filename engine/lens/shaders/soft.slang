#include "depth.slangh"
#include "output.slangh"
// How blurred each place is, and a half-size picture to blur.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
struct Mine { float4 lens; };   // metres to what is sharp, the blur at infinity as a share of the picture's height, the most pixels
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, light, 0);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 1);
COMPUTE_OUTPUT_2D(float4, soft, 0, "rgba16f");    // light, and the radius in pixels of the picture: below 0 in front

[shader("compute")]
[numthreads(8, 8, 1)]
void soft_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size;
    soft.GetDimensions(size.x, size.y);
    float2 uv = (id.xy + 0.5) / size;
    float4 sum = 0;
    float radius = 0, weights = 0;
    for (int i = 0; i < 4; i++) {
        float2 at = uv + (float2(i & 1, i >> 1) - 0.5) / frame.counts.zw;
        float d = DEPTH_LEVEL(depth, at, 0).r;
        // A thin lens: the circle grows with the distance from the sharp plane, in one over metres.
        float r = clamp(mine.lens.y * frame.counts.w * (1 - mine.lens.x * d / frame.lens.x), -mine.lens.z, mine.lens.z);
        float3 c = light.SampleLevel(at, 0).rgb;
        float w = 1 / (1 + luminance(c));
        sum += float4(c * w, w);
        if (abs(r) > abs(radius) || i == 0) radius = r;
    }
    COMPUTE_STORE(soft, id.xy, float4(sum.rgb / sum.w, radius));
}
