// Conservative edge-stopping a-trous filtering. Symmetric pair exchanges preserve the signal sum, including at boundaries.
#include "pass.slangh"
COMPUTE_FRAME;
#include "compact.slangh"
struct Moving { float2 previous_jitter; uint valid; uint step; };
COMPUTE_UNIFORM(Moving, moving, 1);
COMPUTE_SAMPLED(Sampler2D, signal, 0);
COMPUTE_SAMPLED(Sampler2D, geometry, 1);
COMPUTE_SAMPLED(Sampler2D, statistics, 2);
COMPUTE_SAMPLED(Sampler2D, degrees, 3);
COMPUTE_SAMPLED(Sampler2D, depths, 4);
COMPUTE_WRITE(RWTexture2D<float4>, filtered, 0);

float pair_weight(uint2 pixel, int2 q, int2 offset, float4 center, float4 geom, float identity, out float4 other)
{
    other = 0;
    if (any(q < 0) || any(q >= int2(frame.size.xy))) return 0;
    float2 uv = (pixel + 0.5) * frame.size.zw, at = (q + 0.5) * frame.size.zw;
    bool wide = moving.valid != 0 && min(statistics.SampleLevel(uv, 0).z, statistics.SampleLevel(at, 0).z) < 4;
    if (!wide && any(abs(offset) > 2)) return 0;
    float4 other_geom = unpack_geometry(geometry.SampleLevel(at, 0));
    other_geom.z = view_distance(frame, depths.SampleLevel(at, 0).r);
    other = unpack_signal(signal.SampleLevel(at, 0));
    if (unpack_word(statistics.SampleLevel(at, 0).a) != uint(identity) || abs(other_geom.w - geom.w) > 0.15) return 0;
    if (min(geom.w, other_geom.w) < 0.15 || (min(geom.w, other_geom.w) < 0.4 && moving.step > 1)) return all(offset == 0) ? 36 : 0;
    float3 normal = unfold(geom.xy), other_normal = unfold(other_geom.xy);
    float3 world = world_at(frame, uv, frame.lens.x / max(geom.z, 1e-9));
    float3 other_world = world_at(frame, at, frame.lens.x / max(other_geom.z, 1e-9));
    float footprint = 2 * max(geom.z, other_geom.z) / max(length(frame.to_clip[1].xyz) * frame.size.y, 1e-6);
    float plane = max(abs(dot(normal, other_world - world)), abs(dot(other_normal, world - other_world)));
    float wz = exp(-plane / max(0.002, footprint * moving.step * length(float2(offset))));
    float wn = pow(max(dot(normal, other_normal), 0), 64);
    float sigma = 4 * sqrt(max(center.a + other.a, 0)) + 0.01;
    float wl = exp(-abs(luminance(other.rgb) - luminance(center.rgb)) / sigma);
    float kernel = (offset.x == 0 ? 6 : (abs(offset.x) == 1 ? 4 : 1)) * (offset.y == 0 ? 6 : (abs(offset.y) == 1 ? 4 : 1));
    if (wide) {
        static const float weights[5] = {70, 56, 28, 8, 1};
        kernel = weights[abs(offset.x)] * weights[abs(offset.y)] / 256;
    }
    return kernel * wn * wz * wl;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void spatial_weights_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel = id.xy;
    if (any(pixel >= uint2(frame.size.xy))) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float4 center = unpack_signal(signal.SampleLevel(uv, 0)), geom = unpack_geometry(geometry.SampleLevel(uv, 0));
    geom.z = view_distance(frame, depths.SampleLevel(uv, 0).r);
    float identity = unpack_word(statistics.SampleLevel(uv, 0).a);
    if (identity <= 0 || geom.w < 0.15) { filtered[pixel] = float4(1, 0, 0, 0); return; }
    float sum = 0;
    int radius = moving.valid != 0 ? 4 : 2;
    [loop] for (int dy = -radius; dy <= radius; dy++) [loop] for (int dx = -radius; dx <= radius; dx++) {
        float4 other;
        int2 offset = int2(dx, dy), q = int2(pixel) + offset * int(moving.step);
        sum += pair_weight(pixel, q, offset, center, geom, identity, other);
    }
    filtered[pixel] = float4(sum, 0, 0, 0);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void spatial_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel = id.xy;
    if (any(pixel >= uint2(frame.size.xy))) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float4 center = unpack_signal(signal.SampleLevel(uv, 0)), geom = unpack_geometry(geometry.SampleLevel(uv, 0));
    geom.z = view_distance(frame, depths.SampleLevel(uv, 0).r);
    float identity = unpack_word(statistics.SampleLevel(uv, 0).a);
    if (identity <= 0 || geom.w < 0.15) { filtered[pixel] = pack_signal(center); return; }
    float degree = max(degrees.SampleLevel(uv, 0).r, 1e-9);
    float3 change = 0;
    float share = 0, variance = 0;
    int radius = moving.valid != 0 ? 4 : 2;
    [loop] for (int dy = -radius; dy <= radius; dy++) [loop] for (int dx = -radius; dx <= radius; dx++) {
        if (dx == 0 && dy == 0) continue;
        int2 offset = int2(dx, dy), q = int2(pixel) + offset * int(moving.step);
        float4 other;
        float w = pair_weight(pixel, q, offset, center, geom, identity, other);
        if (w <= 0) continue;
        float2 at = (q + 0.5) * frame.size.zw;
        float other_degree = max(degrees.SampleLevel(at, 0).r, 1e-9);
        float alpha = w / max(degree, other_degree);
        change += alpha * (other.rgb - center.rgb);
        share += alpha;
        variance += alpha * alpha * other.a;
    }
    filtered[pixel] = pack_signal(float4(center.rgb + change, variance + (1 - share) * (1 - share) * center.a));
}
