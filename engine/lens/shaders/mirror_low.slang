// A small, linear screen filter with no history, moments or witness textures.
#include "depth.slangh"
#include "output.slangh"
#include "pass.slangh"
#include "color.slangh"
#include "reflection.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(Sampler2D, rays, 0);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 1);
COMPUTE_SAMPLED(Sampler2D, surface, 2);
COMPUTE_SAMPLED(Sampler2D, ambient, 3);
COMPUTE_OUTPUT_2D(float4, mirror, 0, "rgba16f");

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_low_cs(uint3 id : SV_DispatchThreadID)
{
    int2 size = int2(ceil(frame.size.xy * 0.5)), p = int2(id.xy);
    if (any(p >= size)) return;
    int2 full = min(p * 2, int2(frame.size.xy) - 1);
    float d = DEPTH_FETCH(depth, full, frame.size.zw).r;
    float4 s = TEXEL(surface, full, frame.size.zw);
    float4 center = TEXEL(rays, p, 1.0 / float2(size)), result = center;
    if (d > 0 && s.z >= 0.12 && s.z <= 0.8) {
        float3 n = unfold(s.xy), at = world_at(frame, (full + 0.5) * frame.size.zw, d);
        float identity = TEXEL(ambient, full, frame.size.zw).a;
        [unroll] for (int y = -1; y <= 1; y++) [unroll] for (int x = -1; x <= 1; x++) {
            int2 q = p + int2(x, y), fq = min(q * 2, int2(frame.size.xy) - 1);
            if (any(q < 0) || any(q >= size) || (x == 0 && y == 0)) continue;
            float qd = DEPTH_FETCH(depth, fq, frame.size.zw).r;
            float4 qs = TEXEL(surface, fq, frame.size.zw);
            if (qd <= 0 || qs.z < 0.12 || abs(qs.z - s.z) > 0.1 || TEXEL(ambient, fq, frame.size.zw).a != identity) continue;
            float3 m = unfold(qs.xy), delta = world_at(frame, (fq + 0.5) * frame.size.zw, qd) - at;
            float plane = max(abs(dot(n, delta)), abs(dot(m, delta)));
            float tolerance = 0.005 + min(view_distance(frame, d), view_distance(frame, qd)) * 0.003;
            if (plane > tolerance * 3) continue;
            // The same coefficient at both ends preserves total light without a second degree pass.
            float weight = pow(saturate(dot(n, m)), 32) * exp(-plane / tolerance - abs(qs.z - s.z) * 20) / 9;
            result += weight * (TEXEL(rays, q, 1.0 / float2(size)) - center);
        }
    }
    COMPUTE_STORE(mirror, p, reflection_half(max(result, 0)));
}
