#include "depth.slangh"
// See-through models: the sun, the lamps of the tile with their shadows, and what has bounced. Glass is not in the depth
// picture, so what is worked out for each pixel of the picture says nothing about it. The points of the light field do.
#define MAPS 15
#include "field.slangh"
#include "lamp_shadow.slangh"
#include "../../render/shaders/model.slangh"
#include "veil.slangh"

struct Mine
{
    Field field;
    float4 taps;    // looks at a lamp's shadow map
};
FRAGMENT_UNIFORM(Mine, mine, 3);
FRAGMENT_SAMPLED(Sampler2DShadow, lamp_map, 9);
FRAGMENT_SAMPLED(DEPTH_MAP, lamp_raw, 10);
FRAGMENT_SAMPLED(Sampler2D, lobes, 11);
FRAGMENT_SAMPLED(Sampler2D, field_map, 12);
FRAGMENT_SAMPLED(Sampler2D, reach_map, 13);
FRAGMENT_SAMPLED(Sampler3D, air, 14);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lamps, 16);
FRAGMENT_STORAGE(StructuredBuffer<uint>, bits, 17);
FRAGMENT_STORAGE(StructuredBuffer<uint>, steps, 18);
FRAGMENT_STORAGE(StructuredBuffer<Cube>, cubes, 19);

float3 from_lamps(Seen i, Lit x)
{
    float3 at = i.at.xyz;
    float3 sum = 0;
    uint shone = 0;
    EACH_LAMP(k, i.pos, i.at.w, bits, steps) {
        // Leaves the innermost loop. What is left is one look for each 32 lamps.
        if (shone >= MOST_ASKED) break;
        // The lists of glass hold the lamps of the whole depth of the view, so most of them do not reach it.
        float4 ball = lamps[k].at;
        float3 way = ball.xyz - at;
        float d2 = dot(way, way);
        if (ball.w > 0 && d2 >= ball.w * ball.w) continue;
        Light l = lamps[k];
        float3 lit = 0;
        if (l.kind < BALL) lit = lamp_direct(l, x.s, at, x.flat_n);
        else {
            float3 dull;
            float falls;
            lit = reflect_shape(x.s, l, at, lobes, dull, falls) * l.light.rgb * fades(l, d2);
        }
        // Clear glass shows little more than highlights. What cannot be seen in it needs no look for its shadow.
        if (max(lit.r, max(lit.g, lit.b)) * frame.expose.x < 0.0002) continue;
        shone++;
        if (l.shadow != 0xFFFFFFFF) lit *= lamp_shadow(cubes[l.shadow], l, lamp_map, lamp_raw, at, x.flat_n, uint(mine.taps.x), 0.5, i.at.w, 0);
        sum += lit;
    }
    return sum;
}

// What bounced, what glows, and the sky as far as the place sees it. `around.slang` does the same for solid things.
float3 from_around(float3 at, Lit x)
{
    float3 mirror = reflect(-x.s.view, x.s.normal);
    mirror = normalize(lerp(mirror, x.s.normal, x.s.roughness * x.s.roughness * 0.5));
    Two t = field_both(mine.field, field_map, reach_map, environment, at, x.flat_n, x.s.normal, mirror, true, x.s.view);
    float3 sky = even_light(environment, mirror);
    float sees = saturate(luminance(t.other) / max(luminance(sky), 1e-6));
    float3 sharp = t.other + max(sharp_light(environment, mirror, x.s.roughness) - sky, -t.other) * sees;
    return reflect_around(x.s, t.one, sharp) * x.open;
}

[shader("fragment")]
float4 shine_glass_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = look(i, front, false);
    float3 sum = x.direct;
    if (x.s.roughness >= 0) {
        float3 lit = sun_direct(frame, shadows, shadow, far_map, x.s, i.at.xyz, x.flat_n, i.at.w);
        lit += from_lamps(i, x) + from_around(i.at.xyz, x);
        sum += lit * frame.expose.x;
    }
    float4 v = veil_before(air, i.pos.xy * frame.size.zw, i.at.w);
    return float4(min(sum * v.a + v.rgb * (1 - x.passes), 60000), x.alpha);
}
