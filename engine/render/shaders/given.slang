#include "depth.slangh"
// Lights the surfaces that a pass at `.Surface` has drawn. They look like models from here on.
#include "lighting.slangh"

FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Shadows, shadows, 1);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, shadow, 0);
FRAGMENT_SAMPLED(Sampler2D, environment, 1);
FRAGMENT_SAMPLED(Sampler2D, energy, 2);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, far_map, 3);
FRAGMENT_SAMPLED(DEPTH_MAP, depth, 4);
FRAGMENT_SAMPLED(Sampler2D, surface, 5);
FRAGMENT_SAMPLED(Sampler2D, albedo, 6);
FRAGMENT_SAMPLED(Sampler2D, glow, 7);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lights, 8);

struct Out { float4 hdr : SV_Target0; float4 ambient : SV_Target1; };

[shader("fragment")]
Out given_fs(Cover i)
{
    Out o;
    o.hdr = float4(0, 0, 0, 1);
    o.ambient = float4(0, 0, 0, 1);
    float d = DEPTH_LEVEL(depth, i.uv, 0).r;
    if (d <= 0) return o;
    float4 g = surface.SampleLevel(i.uv, 0);
    float4 a = albedo.SampleLevel(i.uv, 0);
    float3 at = world_at(frame, i.uv, d);
    float3 n = unfold(g.xy);
    float3 view = normalize(frame.eye.xyz - at);
    float3 seen = normalize(n + view * max(0, 0.001 - dot(n, view)));
    Surface s = surface_of(a.rgb, a.a, g.z, seen, view, energy);
    // `glow.a` has the key of the thing, when the pass knows it.
    float4 own = glow.SampleLevel(i.uv, 0);
    float3 direct = light_direct(frame, shadows, shadow, far_map, lights, s, at, n, view_distance(frame, d)) * frame.expose.x + own.rgb * glow_shown(frame);
    o.hdr = float4(min(direct, 60000), 1);
    o.ambient = float4(min(light_around(environment, s) * surface_occlusion(g) * frame.expose.x, 60000), own.a > 0 ? own.a : 1);
    return o;
}
