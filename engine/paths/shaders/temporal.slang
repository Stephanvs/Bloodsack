// Original implementation following the temporal moments and geometry tests of SVGF (Schied et al., 2017).
// Surface colour and primary emission are outside this signal. The previous frame is sampled only after validation.
#include "pass.slangh"
COMPUTE_FRAME;
#include "compact.slangh"
#include "response.slangh"
struct Moving { float2 previous_jitter; uint valid; uint step; };
COMPUTE_UNIFORM(Moving, moving, 1);
COMPUTE_SAMPLED(Sampler2D, current_light, 0);
COMPUTE_SAMPLED(Sampler2D, current_albedo, 1);
COMPUTE_SAMPLED(Sampler2D, current_depth, 2);
COMPUTE_SAMPLED(Sampler2D, current_surface, 3);
COMPUTE_SAMPLED(Sampler2D, current_motion, 4);
COMPUTE_SAMPLED(Sampler2D, previous_geometry, 5);
COMPUTE_SAMPLED(Sampler2D, previous_stats, 6);
COMPUTE_SAMPLED(Sampler2D, previous_history, 7);
COMPUTE_SAMPLED(Sampler2D, gradients, 8);
COMPUTE_SAMPLED(Sampler2D, current_energy, 9);
COMPUTE_WRITE(RWTexture2D<float4>, accumulated, 0);
COMPUTE_WRITE(RWTexture2D<float4>, statistics, 1);
COMPUTE_WRITE(RWTexture2D<float4>, geometry, 2);

float4 at_pixel(Sampler2D t, int2 p) { return t.SampleLevel((float2(p) + 0.5) * frame.size.zw, 0); }
float3 positive(float3 c) { return all(isfinite(c)) ? clamp(c, 0, 1e8) : 0; }

[shader("compute")]
[numthreads(8, 8, 1)]
void temporal_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel = id.xy;
    if (any(pixel >= uint2(frame.size.xy))) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float d = current_depth.SampleLevel(uv, 0).r;
    float4 g = current_surface.SampleLevel(uv, 0), raw = unpack_raw(current_light.SampleLevel(uv, 0));
    float4 paint = float4(primary_response(pixel, current_depth, current_surface, current_albedo, current_energy), raw_identity(raw.a));
    float3 now = positive(raw.rgb);
    float y = luminance(now), far = min(view_distance(frame, d), 1e7);
    float3 normal = unfold(g.xy);
    geometry[pixel] = float4(g.xy, nearest_half(log2(1 + far)), g.z);

    // At a new surface spatial moments give a useful variance before temporal moments are available.
    float mean = 0, second = 0, count = 0;
    float low = 1e20, high = 0;
    [unroll] for (int dy = -1; dy <= 1; dy++) [unroll] for (int dx = -1; dx <= 1; dx++) {
        int2 q = int2(pixel) + int2(dx, dy);
        if (any(q < 0) || any(q >= int2(frame.size.xy))) continue;
        float4 other_raw = at_pixel(current_light, q), other_g = at_pixel(current_surface, q);
        float other_d = view_distance(frame, at_pixel(current_depth, q).r);
        if (raw_identity(other_raw.a) != uint(paint.a) || dot(normal, unfold(other_g.xy)) < 0.9 || abs(other_d - far) > max(0.02, far * 0.02)) continue;
        float l = luminance(positive(unpack_light(other_raw.rgb)));
        mean += l; second += l * l; count += 1;
        low = min(low, l); high = max(high, l);
    }
    mean /= max(count, 1); second /= max(count, 1);
    float local_variance = max(second - mean * mean, 0);

    // Sparse same-random transport differences are spread only over the same nearby surface.
    float reactive = 0;
    float2 coarse = uv * ceil(frame.size.xy / 8) - 0.5;
    int2 base_probe = int2(floor(coarse));
    [unroll] for (int py = 0; py < 2; py++) [unroll] for (int px = 0; px < 2; px++) {
        int2 q = base_probe + int2(px, py);
        if (any(q < 0) || any(q >= int2(ceil(frame.size.xy / 8)))) continue;
        float4 probe = gradients.SampleLevel((q + 0.5) / ceil(frame.size.xy / 8), 0);
        if (dot(normal, unfold(probe.yz)) > 0.9 && abs(probe.w - far) < max(0.04, far * 0.04)) reactive = max(reactive, probe.x);
    }

    float2 then = uv + current_motion.SampleLevel(uv, 0).xy + moving.previous_jitter - frame.lens.zw;
    float2 previous_pixel = then * frame.size.xy - 0.5;
    int2 base = int2(floor(previous_pixel));
    float2 fraction = frac(previous_pixel);
    float weight = 0, history_count = 0;
    float3 before = 0;
    float2 moments = 0;
    float expected = d > 0 ? abs(mul(frame.to_clip_last, float4(world_at(frame, uv, d), 1)).w) : far;
    float exposure = frame.expose.x / max(frame.expose.y, 1e-9);
    // Sharp reflections do not have surface motion. Reuse none until virtual motion is available.
    bool can_reuse = moving.valid != 0 && frame.expose.w > 0 && paint.a > 0 && g.z >= 0.15 && d > 0;
    if (can_reuse) [unroll] for (int ty = 0; ty < 2; ty++) [unroll] for (int tx = 0; tx < 2; tx++) {
        int2 q = base + int2(tx, ty);
        if (any(q < 0) || any(q >= int2(frame.size.xy))) continue;
        float4 geom = unpack_geometry(at_pixel(previous_geometry, q)), stats = unpack_stats(at_pixel(previous_stats, q));
        if (stats.w != paint.a || dot(normal, unfold(geom.xy)) < 0.95 || abs(geom.w - g.z) > 0.1) continue;
        if (abs(geom.z - expected) > max(0.015, expected * 0.015)) continue;
        float w = (tx == 0 ? 1 - fraction.x : fraction.x) * (ty == 0 ? 1 - fraction.y : fraction.y);
        before += positive(unpack_light(at_pixel(previous_history, q).rgb)) * (w * exposure);
        moments += stats.xy * float2(exposure, exposure * exposure) * w;
        history_count += stats.z * w;
        weight += w;
    }
    if (weight > 0.05) {
        before /= weight; moments /= weight; history_count /= weight;
        // A neighbourhood bound also catches a lamp going dark between sparse probes.
        float old_y = luminance(before), sigma = sqrt(local_variance);
        bool can_clip = moving.step != 0 && reactive > 0;
        float clipped = can_clip ? clamp(old_y, max(0, low - 2 * sigma), high + 2 * sigma) : old_y;
        if (abs(clipped - old_y) > max(0.005, old_y * 0.2)) reactive = max(reactive, 0.75);
        // A newly lit neighbourhood must not spend a long history climbing out of black.
        if (reactive > 0 && old_y < mean * 0.05 && mean > 0.001) reactive = 1;
        if (old_y > 1e-9) before *= clipped / old_y;
        float cap = g.z < 0.4 ? 3 : (g.z < 0.65 ? 8 : 24);
        history_count = min(history_count, cap * (1 - reactive));
        float alpha = max(1 / (1 + history_count), reactive);
        now = lerp(before, now, alpha);
        moments = lerp(moments, float2(y, y * y), alpha);
        float variance = max(moments.y - moments.x * moments.x, 0);
        accumulated[pixel] = pack_signal(float4(positive(now), max(variance, local_variance / max(history_count + 1, 1))));
        statistics[pixel] = pack_stats(float4(moments, min(history_count + 1, 1 / alpha), paint.a));
    } else {
        accumulated[pixel] = pack_signal(float4(now, local_variance * 4));
        statistics[pixel] = pack_stats(float4(y, y * y, 1, paint.a));
    }
}
