#include "depth.slangh"
// Light from all around, for each pixel: what bounced, what glows, and the sky. It takes the place of the
// engine's `ambient`, which knows the sky alone.
#include "field.slangh"

FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Field, field, 1);
struct Mine { float4 numbers; };  // 1 when rays gave the light; 1 to show irradiance over pi, 2 to show openness
FRAGMENT_UNIFORM(Mine, mine, 2);
FRAGMENT_SAMPLED(DEPTH_MAP, depth, 0);
FRAGMENT_SAMPLED(Sampler2D, surface, 1);
FRAGMENT_SAMPLED(Sampler2D, albedo, 2);
FRAGMENT_SAMPLED(Sampler2D, energy, 3);
FRAGMENT_SAMPLED(Sampler2D, environment, 4);
FRAGMENT_SAMPLED(Sampler2D, near, 5);
FRAGMENT_SAMPLED(Sampler2D, half_surface, 6);
FRAGMENT_SAMPLED(Sampler2D, open, 7);
FRAGMENT_SAMPLED(Sampler2D, field_map, 8);
FRAGMENT_SAMPLED(Sampler2D, reach_map, 9);
FRAGMENT_SAMPLED(Sampler2D, bounce, 10);
FRAGMENT_SAMPLED(Sampler2D, gloss, 11);

struct Out
{
    float4 light : SV_Target0;
    float4 mirrored : SV_Target1;  // `render.World.in_mirrors`
};
Out only(float4 light) { Out o = { light, 0 }; return o; }

[shader("fragment")]
Out around_fs(Cover i)
{
    float raw = DEPTH_LEVEL(depth, i.uv, 0).r;
    if (raw <= 0) return only(mine.numbers.y == 2 ? 1 : float4(0, 0, 0, 1));
    float4 g = surface.SampleLevel(i.uv, 0);
    if (g.z < 0) return only(float4(0, 0, 0, 1));
    float4 a = albedo.SampleLevel(i.uv, 0);
    float3 at = world_at(frame, i.uv, raw);
    float d = view_distance(frame, raw);
    float3 n = unfold(g.xy);
    float3 view = normalize(frame.eye.xyz - at);
    float3 seen = normalize(n + view * max(0, 0.001 - dot(n, view)));
    Surface s = surface_of(a.rgb, a.a, g.z, seen, view, energy);

    // The four half-size pixels around this one, those on the same surface.
    float2 size = ceil(frame.size.xy * 0.5);
    float2 h = i.pos.xy * 0.5 - 0.5;
    int2 b = int2(floor(h));
    float2 t = h - b;
    float3 light = 0, way = 0, shine = 0;
    float free = 0, whole = 0;
    [loop] for (uint k = 0; k < 4; k++) {
        int2 o = int2(k & 1, k >> 1);
        int2 q = clamp(b + o, 0, int2(size) - 1);
        float2 there = (q + 0.5) / size;
        float e = near.SampleLevel(there, 0).r;
        if (e > 50000) continue;
        float3 p = world_from(frame, (float2(stands_for(uint2(q), frame.size.xy)) + 0.5) * frame.size.zw, e);
        float w = (o.x == 1 ? t.x : 1 - t.x) * (o.y == 1 ? t.y : 1 - t.y) + 0.02;
        w *= exp(-abs(dot(p - at, n)) / (0.004 * d + 0.001)) * pow(saturate(dot(n, unfold(half_surface.SampleLevel(there, 0).xy))), 16) + 1e-5;
        float4 v = open.SampleLevel(there, 0);
        light += bounce.SampleLevel(there, 0).rgb * w;
        shine += gloss.SampleLevel(there, 0).rgb * w;
        way += unfold(v.xy) * w;
        free += v.z * w;
        whole += w;
    }
    free = whole > 0 ? free / whole : 1;
    float3 bent = dot(way, way) > 1e-8 ? normalize(way) : n;
    float3 even;
    // A strip two pixels wide may have no half-size pixel of its own. Its neighbours' light is another surface's, so
    // the light field answers there, as far as its points see the place.
    bool rays = mine.numbers.x > 0 && whole > 0;
    float ours = rays ? smoothstep(0.005, 0.05, whole) : 0;
    even = rays ? light / whole : 0;
    if (ours < 1) {
        float4 there = field_answer(field, field_map, reach_map, environment, at, n, normalize(n + bent * 0.5), view);
        // Beneath a ball no point sees the place an eighth of a metre above the floor, because it lies inside the ball. But the eye sees the
        // floor, so the air on the way to it is free, and in the same room.
        if (there.a < 0.3) {
            float3 asks = normalize(n + bent * 0.5), lift = n * 0.02 + view * 0.3;
            // The points before the surface, and those before the eye's way to it, for an edge that turns away. Each counts as far as it sees.
            Two front = field_lifted(field, field_map, reach_map, environment, at, n, asks, n, false, lift);
            Two eyes = field_lifted(field, field_map, reach_map, environment, at, view, asks, n, false, lift);
            Two nearer;
            nearer.sure = max(front.sure, eyes.sure);
            nearer.one = (front.one * front.sure + eyes.one * eyes.sure) / max(front.sure + eyes.sure, 1e-6);
            there = lerp(float4(nearer.one, nearer.sure), there, smoothstep(0.05, 0.3, there.a));
        }
        // The points know the walls near them already. What they miss is small, so only a part of the shade counts.
        even = lerp(even, there.rgb * sqrt(min(free, surface_occlusion(g))) * frame.expose.x, rays ? (1 - ours) * smoothstep(0.25, 0.6, there.a) : 1);
    }
    if (mine.numbers.y == 1) return only(float4(even, 1));
    if (mine.numbers.y == 2) return only(float4(free, free, free, 1));

    // What a mirror sees: the light on the surface, turned by how the light field differs between the two
    // directions. Its own brightness may have come through a wall, and the ratio takes that out again. The sky
    // shows in it as far as the field says that the sky is seen that way. Where no point sees the place, the
    // field knows nothing, and the mirror shows the light that the surface itself gets.
    float3 mirror = reflect(-s.view, s.normal);
    mirror = normalize(lerp(mirror, s.normal, s.roughness * s.roughness * 0.5));
    Two answer = field_both(field, field_map, reach_map, environment, at, n, mirror, n, true, view);
    float3 soft = answer.one, facing = answer.other;
    float trust = smoothstep(0.02, 0.2, answer.sure);
    float3 sky = even_light(environment, mirror);
    float sees = saturate(luminance(soft) / max(luminance(sky), 1e-6));
    float3 own = even / max(frame.expose.x * min(free, surface_occlusion(g)), 1e-9);
    float even_share = saturate(luminance(own) / max(luminance(facing), 1e-9));
    float3 sharp = soft * min(even_share * 1.5, 1);
    sharp += max(sharp_light(environment, mirror, s.roughness) - sky, -sharp) * sees * min(even_share * 1.5, 1);
    sharp = lerp(even / max(frame.expose.x, 1e-9), sharp, trust);
    float held = min(free, surface_occlusion(g));
    held = saturate(pow(s.nv + held, exp2(-16 * s.roughness - 1)) - 1 + held);
    Out o;
    // A rough surface mirrors what the samples of its dull light have found, from where they found it. Rays have asked what stands in
    // the way, so no shade is put on it. Single samples would flicker in a smooth one.
    float3 mirrors = lerp(sharp * held * frame.expose.x, shine / max(whole, 1e-6), smoothstep(0.3, 0.5, s.roughness) * ours);
    o.mirrored = float4(min(mirrors, 60000), 1);
    o.light = float4(min(reflect_around(s, even, o.mirrored.rgb), 60000), 1);
    return o;
}
