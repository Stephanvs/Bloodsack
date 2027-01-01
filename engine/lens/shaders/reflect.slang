#include "depth.slangh"
// Puts the mirror images in the place of the sky's light, as far as they can be trusted. What it adds is the
// difference of the two, so other passes may change `ambient` before or after it.
#include "surface.slangh"
#include "../../render/shaders/sky.slangh"
FRAGMENT_FRAME;
struct Mine { float4 strength; };  // of the mirror images, and 1 when `mirrored` says what `ambient` has
FRAGMENT_UNIFORM(Mine, mine, 1);
FRAGMENT_SAMPLED(Sampler2D, mirror, 0);
FRAGMENT_SAMPLED(DEPTH_MAP, depth, 1);
FRAGMENT_SAMPLED(Sampler2D, surface, 2);
FRAGMENT_SAMPLED(Sampler2D, albedo, 3);
FRAGMENT_SAMPLED(Sampler2D, environment, 4);
FRAGMENT_SAMPLED(Sampler2D, energy, 5);
FRAGMENT_SAMPLED(Sampler2D, mirrored, 6);

[shader("fragment")]
float4 reflect_fs(Cover i) : SV_Target
{
    float d = DEPTH_LEVEL(depth, i.uv, 0).r;
    float4 g = surface.SampleLevel(i.uv, 0);
    if (d <= 0 || g.z > 0.8) return 0;
    // A layer's rough reflection already has a smoothed estimate. Hand the light to it over the same
    // roughness interval as light.Dynamic, instead of replacing it with one screen sample per frame.
    float share = mine.strength.y > 0 ? 1 - smoothstep(0.3, 0.5, g.z) : 1;
    if (share <= 0) return 0;
    // The four rays around, each as far as it lies on the same surface.
    float2 size = ceil(frame.size.xy * 0.5);
    float2 at = i.pos.xy * 0.5 - 0.25;
    float2 base = floor(at - 0.5 + 0.25), f = saturate(at - base);
    float4 sum = 0;
    float weights = 1e-4;
    for (int k = 0; k < 4; k++) {
        float2 o = float2(k & 1, k >> 1);
        float2 q = clamp(base + o, 0, size - 1);
        float qd = DEPTH_LEVEL(depth, (q * 2 + 0.5) * frame.size.zw, 0).r;
        float w = (o.x > 0 ? f.x : 1 - f.x) * (o.y > 0 ? f.y : 1 - f.y) * exp(-abs(qd - d) / d * 40) + 1e-5;
        sum += mirror.SampleLevel((q + 0.5) / size, 0) * w;
        weights += w;
    }
    float4 seen = sum / weights;
    if (seen.a <= 0) return 0;
    float4 a = albedo.SampleLevel(i.uv, 0);
    float3 n = unfold(g.xy), view = normalize(frame.eye.xyz - world_at(frame, i.uv, d));
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));
    Surface s = surface_of(a.rgb, a.a, g.z, n, view, energy);
    float3 toward = normalize(lerp(reflect(-view, n), n, s.roughness * s.roughness * 0.5));
    // What smooth things mirror in `ambient` now: the sky, or in a room what a layer found there. To take out the whole sky in a
    // room would leave less than no light.
    float3 there = mine.strength.y > 0 ? mirrored.SampleLevel(i.uv, 0).rgb : sharp_light(environment, toward, s.roughness) * frame.expose.x * surface_occlusion(g);
    float3 change = reflect_around(s, 0, 1) * (seen.rgb * surface_occlusion(g) - there * seen.a) * mine.strength.x * share;
    // Adding multiplies by the alpha here, and leaves the key of the thing in `ambient.a` alone.
    return float4(clamp(change, -60000, 60000), 1);
}
