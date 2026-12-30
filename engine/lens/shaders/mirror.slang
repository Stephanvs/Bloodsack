// Makes one steady picture of the rays: those of the neighbours that lie on the same surface, and those of the
// last frames.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, rays, 0);
COMPUTE_SAMPLED(Sampler2D, depth, 1);
COMPUTE_SAMPLED(Sampler2D, surface, 2);
COMPUTE_SAMPLED(Sampler2D, motion, 3);
COMPUTE_SAMPLED(Sampler2D, last, 4);
COMPUTE_WRITE(RWTexture2D<float4>, mirror, 0);

static const int2 AROUND[9] = { int2(0, 0), int2(1, 0), int2(-1, 1), int2(0, -1), int2(-2, 0), int2(1, 2), int2(2, -1), int2(-1, -2), int2(-2, 2) };

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_cs(uint3 id : SV_DispatchThreadID)
{
    float2 size;
    mirror.GetDimensions(size.x, size.y);
    if (any(id.xy >= uint2(size))) return;
    int2 p = min(int2(id.xy) * 2, int2(frame.size.xy) - 1);
    float d = TEXEL(depth, p, frame.size.zw).r;
    float4 s = TEXEL(surface, p, frame.size.zw);
    mirror[id.xy] = 0;
    if (d <= 0 || s.z > 0.7) return;
    float3 n = unfold(s.xy);
    // A smooth mirror needs no neighbours, and would only lose its edges to them.
    float wide = saturate((s.z - 0.07) * 7) * 2;
    float4 sum = 0, low = 1e9, high = -1e9;
    float weights = 0;
    for (int i = 0; i < 9; i++) {
        int2 q = clamp(int2(id.xy) + int2(round(AROUND[i] * wide)), 0, int2(size) - 1);
        int2 full = min(q * 2, int2(frame.size.xy) - 1);
        float4 r = TEXEL(rays, q, 1 / size);
        // One very bright ray must not decide for all.
        r.rgb /= 1 + luminance(r.rgb);
        float qd = TEXEL(depth, full, frame.size.zw).r;
        float4 qs = TEXEL(surface, full, frame.size.zw);
        float w = wide * exp(-abs(qd - d) / d * 40) * pow(saturate(dot(unfold(qs.xy), n)), 32) * exp(-abs(qs.z - s.z) * 20);
        w = i == 0 ? 1 : w;
        sum += r * w;
        weights += w;
        low = min(low, r);
        high = max(high, r);
    }
    float4 now = sum / weights;
    if (frame.expose.w > 0) {
        float2 then = (id.xy + 0.5) / size + TEXEL(motion, p, frame.size.zw).xy;
        if (all(then > 0) && all(then < 1)) {
            float4 was = last.SampleLevel(then, 0);
            was.rgb /= 1 + luminance(was.rgb);
            float4 room = (high - low) * 0.5 + 0.01;
            was = clamp(was, low - room, high + room);
            now = lerp(was, now, 0.08);
        }
    }
    now.rgb /= max(1 - luminance(now.rgb), 0.001);
    mirror[id.xy] = now;
}
