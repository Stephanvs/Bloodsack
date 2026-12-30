// Light from the sun and from every lamp, once for each pixel.
#include "lamp_shadow.slangh"
#include "sun_shadow.slangh"

FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Shadows, shadows, 1);
struct Mine
{
    float4 taps;    // for the sun, and for a lamp
    float4 across;  // the tangents of half the view, steps of the short shadows, and 1 to count lamps instead
};
FRAGMENT_UNIFORM(Mine, mine, 2);
FRAGMENT_SAMPLED(Sampler2D, depth, 0);
FRAGMENT_SAMPLED(Sampler2D, surface, 1);
FRAGMENT_SAMPLED(Sampler2D, albedo, 2);
FRAGMENT_SAMPLED(Sampler2D, energy, 3);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, sun_map, 4);
FRAGMENT_SAMPLED(Sampler2DArray, sun_raw, 5);
FRAGMENT_SAMPLED(Sampler2DShadow, lamp_map, 6);
FRAGMENT_SAMPLED(Sampler2D, lamp_raw, 7);
FRAGMENT_SAMPLED(Sampler2D, lobes, 8);
FRAGMENT_SAMPLED(Sampler2D, near, 9);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lamps, 10);
FRAGMENT_STORAGE(StructuredBuffer<uint>, bits, 11);
FRAGMENT_STORAGE(StructuredBuffer<uint>, steps, 12);
FRAGMENT_STORAGE(StructuredBuffer<Cube>, cubes, 13);

// The most lamps that one pixel shades. No scene of use comes near it. Without a limit, tens of thousands of lamps in one
// place would keep the card busy for so long that the system resets it.
static const uint MOST_SHADED = 1024;

// A short walk over the picture toward a light, for what is too small for a shadow map.
float close_by(float3 at, float3 flat_n, float3 toward, float reach, float distance, float2 pixel)
{
    uint count = uint(mine.across.z);
    if (count == 0) return 1;
    float t0 = dither(pixel);
    float3 view_at = mul(frame.to_view, float4(at, 1)).xyz;
    float3 way = mul(frame.to_view, float4(toward, 0)).xyz * reach;
    float3 up = mul(frame.to_view, float4(flat_n, 0)).xyz;
    float slack = 0.002 * distance + 0.002;
    [loop] for (uint i = 0; i < count; i++) {
        float t = (i + t0) / count;
        float3 p = view_at + way * t * t;
        float d = -p.z;
        if (d <= 0.06) break;
        float2 uv = float2(p.x / (d * mine.across.x), -p.y / (d * mine.across.y)) * 0.5 + 0.5 + frame.lens.zw;
        if (any(uv < 0) || any(uv > 1)) break;
        float2 place;
        float seen = near_at(frame, near, uv, 0, place);
        // What lies in the surface's own plane does not shade it.
        place -= frame.lens.zw;
        float3 there = float3((place.x * 2 - 1) * mine.across.x, (1 - place.y * 2) * mine.across.y, -1) * seen;
        if (dot(there - view_at, up) < slack) continue;
        float gap = d - seen;
        // A thing in the way is taken to be about as thick as the walk is long.
        if (gap > slack + t * t * reach * 0.05 && gap < reach * 0.6) return smoothstep(0.7, 1, t);
    }
    return 1;
}

float3 beside(float2 uv) { return world_at(frame, uv, depth.SampleLevel(uv, 0).r); }

[shader("fragment")]
float4 direct_fs(Cover i) : SV_Target
{
    float raw = depth.SampleLevel(i.uv, 0).r;
    if (raw <= 0) discard;
    float4 g = surface.SampleLevel(i.uv, 0);
    if (g.z < 0) discard;   // it ignores light
    float4 a = albedo.SampleLevel(i.uv, 0);
    float3 at = world_at(frame, i.uv, raw);
    float distance = view_distance(frame, raw);
    float3 n = unfold(g.xy);
    float3 view = normalize(frame.eye.xyz - at);
    float3 seen = normalize(n + view * max(0, 0.001 - dot(n, view)));
    Surface s = surface_of(a.rgb, a.a, g.z, seen, view, energy);
    // The surface's own normal, without bumps, from the depth around it.
    float3 px = beside(i.uv + float2(frame.size.z, 0)) - at;
    float3 mx = at - beside(i.uv - float2(frame.size.z, 0));
    float3 py = beside(i.uv + float2(0, frame.size.w)) - at;
    float3 my = at - beside(i.uv - float2(0, frame.size.w));
    float3 dx = dot(px, px) < dot(mx, mx) ? px : mx, dy = dot(py, py) < dot(my, my) ? py : my;
    float3 flat_n = cross(dy, dx);
    flat_n = dot(flat_n, flat_n) > 0 ? normalize(flat_n) : n;
    if (dot(flat_n, view) < 0) flat_n = -flat_n;
    if (dot(flat_n, n) < 0.2) flat_n = n;

    float3 sum = 0;
    if (frame.sun_toward.w > 0) {
        float3 sun = -frame.sun_toward.xyz;
        float3 lit = reflect_light(s, sun) * frame.sun_light.rgb;
        if (any(lit > 0) && dot(flat_n, sun) > 0) {
            if (frame.sun_light.w > 0) lit *= soft_sun(shadows, sun_map, sun_raw, at, flat_n, sun, distance, uint(mine.taps.x));
            if (any(lit > 0)) lit *= close_by(at, flat_n, sun, 0.02 * distance + 0.03, distance, i.pos.xy);
            sum += lit;
        }
    }
    uint3 looked = 0;   // lamps on the list, those that reach the place, and those whose shadow was asked for
    EACH_LAMP(k, i.pos, distance, bits, steps) {
        looked.x++;
        Light l = lamps[k];
        float3 way = l.at.xyz - at;
        float d2 = dot(way, way);
        float3 toward = l.kind == 0 ? -l.toward.xyz : way / sqrt(max(d2, 1e-8));
        if (l.kind != 0 && l.at.w > 0 && d2 >= l.at.w * l.at.w) continue;
        looked.y++;
        if (looked.y > MOST_SHADED) break;
        float3 lit;
        if (l.kind >= BALL) lit = reflect_shape(s, l, at, lobes) * l.light.rgb * fades(l, d2);
        else if (dot(flat_n, toward) <= 0) continue;
        else lit = reflect_light(s, toward) * l.light.rgb * (l.kind == 0 ? 1 : arrives(l, toward, d2));
        if (!any(lit > 0)) continue;
        if (l.shadow != 0xFFFFFFFF) looked.z++;
        if (l.shadow != 0xFFFFFFFF) lit *= lamp_shadow(cubes[l.shadow], l, lamp_map, lamp_raw, at, flat_n, uint(mine.taps.y), 0.5);
        sum += lit;
    }
    if (mine.across.w > 0) return float4(looked, 1);
    return float4(min(sum * frame.expose.x, 60000), 1);
}
