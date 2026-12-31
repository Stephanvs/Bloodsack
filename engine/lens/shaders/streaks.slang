#include "depth.slangh"
#include "output.slangh"
// Blur along the way things move. The squares and the test by depth are those of McGuire and others, "A
// Reconstruction Filter for Plausible Motion Blur", 2012. The weights are those of Jimenez, "Next Generation Post
// Processing in Call of Duty: Advanced Warfare", 2014: every moment that the shutter is open counts the same.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
struct Mine { float4 shutter; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, light, 0);
COMPUTE_SAMPLED(Sampler2D, motion, 1);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 2);
COMPUTE_SAMPLED(Sampler2D, speed, 3);
COMPUTE_OUTPUT_2D(float4, streaked, 0, "rgba16f");
#include "motion.slangh"

static const int TAPS = 14;

[shader("compute")]
[numthreads(8, 8, 1)]
void streaks_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = frame.counts.zw;
    if (any(float2(id.xy) >= size)) return;
    float2 uv = (id.xy + 0.5) / size, tiles = ceil(frame.size.xy / 16);
    float3 here = TEXEL(light, id.xy, 1 / size).rgb;
    float noise = frac(52.9829189 * frac(dot(float2(id.xy), float2(0.06711056, 0.00583715))));
    // The fastest square nearby. A little noise in the place hides the squares.
    int2 tile = int2(uv * frame.size.xy / 16 + (noise - 0.5) * 0.5);
    float2 v = 0;
    for (int i = 0; i < 9; i++) {
        float2 s = speed.SampleLevel((clamp(tile + int2(i % 3 - 1, i / 3 - 1), 0, int2(tiles) - 1) + 0.5) / mine.shutter.zw, 0).xy;
        if (dot(s * size, s * size) > dot(v * size, v * size)) v = s;
    }
    float longest = length(v * size);
    if (longest < 1) { COMPUTE_STORE(streaked, id.xy, float4(here, 1)); return; }
    int2 in_size = int2(frame.size.xy);
    int2 p = clamp(int2(uv * in_size), 0, in_size - 1);
    float d = max(DEPTH_FETCH(depth, p, frame.size.zw).r, 1e-7);
    float own = length(motion_at(motion, depth, p, mine.shutter) * size) * 0.5;
    float3 sum = 0;
    float weights = 0;
    for (int k = 0; k < TAPS; k++) {
        float t = (k + noise) / TAPS - 0.5;
        float2 at = uv + v * t;
        if (any(at < 0) || any(at > 1)) continue;
        int2 q = clamp(int2(at * in_size), 0, in_size - 1);
        float qd = max(DEPTH_FETCH(depth, q, frame.size.zw).r, 1e-7);
        float reach = length(motion_at(motion, depth, q, mine.shutter) * size) * 0.5;
        float far = abs(t) * longest;
        // 1 when it lies in front of this place, by one over the distance.
        float front = saturate(0.5 + (qd - d) / max(d, qd) * 20), back = 1 - front;
        // Something in front passes over this place when its own streak reaches it. Something behind shows when
        // this place moves away from before it.
        float w = front * saturate(reach - far + 0.5) + back * saturate(own - far + 0.5);
        sum += light.SampleLevel(at, 0).rgb * w;
        weights += w;
    }
    // Where nothing passed, the place shows itself.
    COMPUTE_STORE(streaked, id.xy, float4((sum + here * (TAPS - weights)) / TAPS, 1));
}
