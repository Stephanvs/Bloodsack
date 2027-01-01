// Reflection history validates every tap before interpolating. The surface response is applied later by reflect_fs.
#include "depth.slangh"
#include "output.slangh"
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
#include "reflection.slangh"
REFLECTION_DATA(rays, 0);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 1);
REFLECTION_DATA(surface, 2);
REFLECTION_DATA(motion, 3);
REFLECTION_DATA(last, 4);
REFLECTION_DATA(past_geometry, 5);
REFLECTION_DATA(past_moments, 6);
REFLECTION_DATA(ambient, 7);
REFLECTION_DATA(raw_witness, 8);
REFLECTION_DATA(past_witness, 9);
COMPUTE_SAMPLED(Sampler2D, incident, 10);
COMPUTE_OUTPUT_2D(float4, temporal, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float4, moments, 1, "rgba16f");
COMPUTE_OUTPUT_2D(float4, geometry, 2, "rgba16f");
COMPUTE_OUTPUT_2D(float4, witness, 3, "rgba16f");
struct Mine { float4 history; }; // seen, previous jitter in texture places, spare
COMPUTE_UNIFORM(Mine, mine, 1);

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_cs(uint3 id : SV_DispatchThreadID)
{
    int2 size = int2(ceil(frame.size.xy * 0.5)), pixel = int2(id.xy);
    if (any(pixel >= size)) return;
    int2 p = min(pixel * 2, int2(frame.size.xy) - 1);
    float2 uv = (p + 0.5) * frame.size.zw, inv = 1.0 / float2(size);
    float d = DEPTH_FETCH(depth, p, frame.size.zw).r;
    float4 s = REFLECTION_FETCH(surface, p, frame.size.zw);
    COMPUTE_STORE(temporal, pixel, 0);
    COMPUTE_STORE(moments, pixel, 0);
    COMPUTE_STORE(geometry, pixel, 0);
    COMPUTE_STORE(witness, pixel, 0);
    if (d <= 0 || s.z > 0.8) return;
    float far = view_distance(frame, d), identity = REFLECTION_FETCH(ambient, p, frame.size.zw).a;
    float3 normal = unfold(s.xy);
    float4 now = reflection_positive(REFLECTION_FETCH(rays, pixel, inv));
    float y = luminance(now.rgb), mean = 0, second = 0, samples = 0, high = 0;
    [unroll] for (int dy = -1; dy <= 1; dy++) [unroll] for (int dx = -1; dx <= 1; dx++) {
        int2 q = pixel + int2(dx, dy), full = min(q * 2, int2(frame.size.xy) - 1);
        if (any(q < 0) || any(q >= size)) continue;
        float qd = DEPTH_FETCH(depth, full, frame.size.zw).r;
        float4 qs = REFLECTION_FETCH(surface, full, frame.size.zw);
        if (qd <= 0 || REFLECTION_FETCH(ambient, full, frame.size.zw).a != identity || dot(normal, unfold(qs.xy)) < 0.95 || abs(qs.z - s.z) > 0.1) continue;
        if (abs(view_distance(frame, qd) - far) > max(0.02, far * 0.04)) continue;
        float l = luminance(reflection_positive(REFLECTION_FETCH(rays, q, inv)).rgb);
        mean += l; second += l * l; samples += 1; high = max(high, l);
    }
    mean /= max(samples, 1); second /= max(samples, 1);
    float local_variance = max(second - mean * mean, 0);
    // A half texel represents full pixel 2*q, not the centre of its two-by-two square.
    float2 then = uv + REFLECTION_FETCH(motion, p, frame.size.zw).xy + mine.history.yz - frame.lens.zw;
    float2 previous = then * frame.size.xy * 0.5 - 0.25;
    int2 base = int2(floor(previous));
    float2 f = frac(previous);
    float4 old = 0, strongest = 0;
    float2 stats = 0;
    float count = 0, weights = 0;
    float expected = abs(mul(frame.to_clip_last, float4(world_at(frame, uv, d), 1)).w);
    float exposure = frame.expose.x / max(frame.expose.y, 1e-9);
    if (mine.history.x > 1 && frame.expose.w > 0) [unroll] for (int ty = 0; ty < 2; ty++) [unroll] for (int tx = 0; tx < 2; tx++) {
        int2 q = base + int2(tx, ty);
        if (any(q < 0) || any(q >= size)) continue;
        float4 g = REFLECTION_FETCH(past_geometry, q, inv), m = reflection_stats(REFLECTION_FETCH(past_moments, q, inv));
        if (m.z < 1 || m.w != identity || dot(normal, unfold(g.xy)) < 0.95 || abs(g.w - s.z) > 0.1) continue;
        if (abs(exp2(g.z) - 1 - expected) > max(0.015, expected * 0.015)) continue;
        float w = (tx == 0 ? 1 - f.x : f.x) * (ty == 0 ? 1 - f.y : f.y);
        float4 before = REFLECTION_FETCH(last, q, inv); before.rgb *= exposure;
        old += before * w; stats += m.xy * float2(exposure, exposure * exposure) * w;
        float4 hit = reflection_hit_read(REFLECTION_FETCH(past_witness, q, inv));
        hit.zw *= exposure;
        if (hit.w * w > strongest.w) strongest = float4(hit.xyz, hit.w * w);
        count += m.z * w; weights += w;
    }
    float2 result_moments = float2(y, y * y + local_variance);
    float length = 1;
    float4 new_hit = reflection_hit_read(REFLECTION_FETCH(raw_witness, pixel, inv));
    if (weights > 0.05) {
        old /= weights; stats /= weights; count /= weights;
        float cap = s.z < 0.12 ? 3 : (s.z < 0.25 ? 8 : 24);
        count = min(count, cap);
        float alpha = 1 / (count + 1);
        // Re-read the dominant incident sample, rather than mistaking a noisy new ray for a change.
        // Its place is in the preceding, unjittered picture. Surface motion at the hit carries it forward.
        float reactive = 0;
        if (strongest.w > 0) {
            float3 checked = incident.SampleLevel(strongest.xy, 0).rgb * exposure;
            float value = luminance(checked);
            float difference = abs(value - strongest.z) / max(max(value, strongest.z), 0.01);
            reactive = smoothstep(0.1, 0.6, difference);
            if (strongest.z > 0.01 && value < strongest.z * 0.05) reactive = 1;
            if (any(strongest.xy <= 0) || any(strongest.xy >= 1)) reactive = 1;
            int2 at = clamp(int2((strongest.xy + frame.lens.zw) * frame.size.xy), 0, int2(frame.size.xy) - 1);
            strongest.xy -= REFLECTION_FETCH(motion, at, frame.size.zw).xy;
            strongest.z = value;
            strongest.w *= (1 - alpha) * (1 - reactive);
        }
        alpha = max(alpha, reactive);
        now = lerp(old, now, alpha);
        result_moments = lerp(stats, result_moments, alpha);
        length = min(count + 1, 1 / alpha);
    }
    if (strongest.w > new_hit.w) new_hit = strongest;
    COMPUTE_STORE(witness, pixel, reflection_hit_pack(new_hit));
    COMPUTE_STORE(temporal, pixel, reflection_half(reflection_positive(now)));
    COMPUTE_STORE(moments, pixel, reflection_pack(result_moments, length, identity));
    COMPUTE_STORE(geometry, pixel, float4(s.xy, reflection_half(log2(1 + far)), s.z));
}
