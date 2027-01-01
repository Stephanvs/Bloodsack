// Edge-stopping a-trous filtering, with temporal luminance variance as in SVGF (Schied et al., 2017).
#include "pass.slangh"
COMPUTE_FRAME;
struct Moving { float2 previous_jitter; uint valid; uint step; };
COMPUTE_UNIFORM(Moving, moving, 1);
COMPUTE_SAMPLED(Sampler2D, signal, 0);
COMPUTE_SAMPLED(Sampler2D, geometry, 1);
COMPUTE_SAMPLED(Sampler2D, paint, 2);
COMPUTE_WRITE(RWTexture2D<float4>, filtered, 0);

[shader("compute")]
[numthreads(8, 8, 1)]
void spatial_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel = id.xy;
    if (any(pixel >= uint2(frame.size.xy))) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float4 center = signal.SampleLevel(uv, 0), geom = geometry.SampleLevel(uv, 0);
    float identity = paint.SampleLevel(uv, 0).a;
    if (identity <= 0 || geom.w < 0.15) { filtered[pixel] = center; return; }
    float3 normal = unfold(geom.xy);
    float3 world = world_at(frame, uv, frame.lens.x / max(geom.z, 1e-9));
    float footprint = 2 * geom.z / max(length(frame.to_clip[1].xyz) * frame.size.y, 1e-6);
    float brightness = luminance(center.rgb);
    float3 sum = 0;
    float weights = 0, variance = 0;
    [unroll] for (int dy = -2; dy <= 2; dy++) [unroll] for (int dx = -2; dx <= 2; dx++) {
        int2 q = int2(pixel) + int2(dx, dy) * int(moving.step);
        if (any(q < 0) || any(q >= int2(frame.size.xy))) continue;
        float2 at = (q + 0.5) * frame.size.zw;
        float4 other_geom = geometry.SampleLevel(at, 0), other = signal.SampleLevel(at, 0);
        if (paint.SampleLevel(at, 0).a != identity || abs(other_geom.w - geom.w) > 0.15) continue;
        float kernel = (dx == 0 ? 6 : (abs(dx) == 1 ? 4 : 1)) * (dy == 0 ? 6 : (abs(dy) == 1 ? 4 : 1));
        float wn = pow(max(dot(normal, unfold(other_geom.xy)), 0), 64);
        // A sloping wall is one surface even when neighbouring linear depths differ a great deal.
        float3 other_world = world_at(frame, at, frame.lens.x / max(other_geom.z, 1e-9));
        float plane = abs(dot(normal, other_world - world));
        float wz = exp(-plane / max(0.002, footprint * moving.step * length(float2(dx, dy))));
        // A dark sample beside a rare bright one must see the latter's uncertainty too.
        float sigma = 4 * sqrt(max(center.a + other.a, 0)) + 0.01;
        float wl = exp(-abs(luminance(other.rgb) - brightness) / sigma);
        float w = kernel * wn * wz * wl;
        // A small glossy lobe must not borrow a wide neighbourhood.
        if (geom.w < 0.4 && moving.step > 1) w = dx == 0 && dy == 0 ? 1 : 0;
        sum += other.rgb * w; weights += w; variance += other.a * w * w;
    }
    filtered[pixel] = float4(sum / max(weights, 1e-9), variance / max(weights * weights, 1e-9));
}
