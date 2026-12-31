#include "output.slangh"
// Takes the noise out of `openness`: the mean over neighbours on the same surface, then over time.
#include "common.slangh"

COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, motion, 2);
COMPUTE_SAMPLED(Sampler2D, open, 3);
COMPUTE_SAMPLED(Sampler2D, open_last, 4);
COMPUTE_SAMPLED(Sampler2D, near_last, 5);
COMPUTE_OUTPUT_2D(float4, open_steady, 0, "rgba16f");   // the way, the share, and how many frames are in the mean

[shader("compute")]
[numthreads(8, 8, 1)]
void steady_open_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = (id.xy + 0.5) / size;
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { COMPUTE_STORE(open_steady, id.xy, float4(0, 0, 1, 0)); return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float2 uv = (float2(stands_for(id.xy, frame.size.xy)) + 0.5) * frame.size.zw;
    float3 p = world_from(frame, uv, d);
    if (open.SampleLevel(at, 0).a == 0) {
        // Nothing moves, so this very texel holds the mean so far.
        float4 old = open_last.SampleLevel(at, 0);
        if (old.w > 0 && sound(old)) { COMPUTE_STORE(open_steady, id.xy, old); return; }
    }
    float3 way = 0;
    float sum = 0, weight = 0, low = 1, high = 0;
    [loop] for (int y = -2; y <= 2; y++) {
        [loop] for (int x = -2; x <= 2; x++) {
            int2 q = int2(id.xy) + int2(x, y);
            if (any(q < 0) || any(q >= int2(size))) continue;
            float2 there = (q + 0.5) / size;
            float e = near.SampleLevel(there, 0).r;
            if (e > 50000) continue;
            float3 o = world_from(frame, (float2(stands_for(uint2(q), frame.size.xy)) + 0.5) * frame.size.zw, e);
            float w = exp(-0.15 * (x * x + y * y)) * saturate(1 - abs(dot(o - p, n)) / (0.01 * d)) * pow(saturate(dot(n, unfold(half_surface.SampleLevel(there, 0).xy))), 16);
            float4 v = open.SampleLevel(there, 0);
            if (v.a == 0) continue;
            way += unfold(v.xy) * w;
            sum += v.z * w;
            weight += w;
            if (w > 0.05) { low = min(low, v.z); high = max(high, v.z); }
        }
    }
    float now = weight > 1e-4 ? sum / weight : open.SampleLevel(at, 0).z;
    float3 bent = weight > 1e-4 && dot(way, way) > 1e-8 ? normalize(way) : n;
    float count = 1;
    float2 before = uv + motion.SampleLevel(uv, 0).rg;
    if (frame.expose.w > 0 && all(before > 0) && all(before < 1)) {
        float2 there = (floor(before * frame.size.xy * 0.5) + 0.5) / size;
        float4 old = open_last.SampleLevel(there, 0);
        float was = near_last.SampleLevel(there, 0).r;
        float4 c = mul(frame.to_clip_last, float4(p, 1));
        if (old.w > 0 && sound(old) && abs(c.w - was) < 0.04 * d + 0.02) {
            count = min(old.w + 1, 12);
            float kept = clamp(old.z, low - 0.05, high + 0.05);
            now = lerp(kept, now, 1 / count);
            bent = normalize(lerp(unfold(old.xy), bent, 1 / count) + 1e-5);
        }
    }
    COMPUTE_STORE(open_steady, id.xy, float4(fold(bent), now, count));
}
