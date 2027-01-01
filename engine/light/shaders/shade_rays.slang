#include "output.slangh"
// Shadows of the lamps that have no map. Each ray belongs to a group of half-size pixels, which take turns. The pixel draws one
// of its lamps, the brighter the more often, and asks for a place on it. What it writes is the share of the light of all
// these lamps that arrives: Heitz, Hill and McGuire, "Combining Analytic Direct Illumination and Stochastic Shadows", 2018.
#include "shade_cast.slangh"
#include "geometry.slangh"

COMPUTE_FRAME;
struct Mine
{
    uint4 piece;     // the first ray of this dispatch, and how many it has across and down
    uint4 numbers;   // how many half-size pixels share a ray, across and down, and a number that differs from frame to frame
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, near, 0);
COMPUTE_SAMPLED(Sampler2D, half_surface, 1);
COMPUTE_SAMPLED(Sampler2D, held_last, 2);    // the share a frame ago, and how bright the lamps were then
COMPUTE_SAMPLED(Sampler2D, lamps_last, 3);
COMPUTE_SAMPLED(Sampler2D, albedo, 4);
COMPUTE_SAMPLED(Sampler2D, energy, 5);
COMPUTE_SAMPLED(Sampler2D, lobes, 6);
CAST_BUFFERS(7, 8, 9)
COMPUTE_READ(StructuredBuffer<Light>, lamps, 10);
COMPUTE_READ(StructuredBuffer<uint>, bits, 11);
COMPUTE_READ(StructuredBuffer<uint>, steps, 12);
// The share for each colour, and how bright the lamps are together. 0 is a place that none of them reaches, and -1 a group whose
// pixel is outside of the picture.
COMPUTE_OUTPUT_2D(float4, shade, 0, "rgba16f");
// Of the light of all these lamps the part of those that rays are known to reach, how many these are, and which part of theirs is
// from lamps that move. And the share of their highlights that arrives: a lamp behind a wall may be the only one that a smooth floor mirrors.
COMPUTE_OUTPUT_2D(float4, reach, 1, "rgba16f");

// Lamps that rays have reached from a small cell of the world, eight for each. Strong lamps behind walls would else take all rays
// from the few that shine into a room. Cells share their places by chance, and nobody minds: it is only a hint.
COMPUTE_WRITE(RWStructuredBuffer<uint>, reached, 2);
static const uint PLACES = 65536, SLOTS = 8;

// The most lamps that one pixel draws from.
static const uint MOST_DRAWN = 1024;
// How often a ray goes to any lamp at all, and at most to one that was reached before. The others go by brightness.
static const float ANY_SHARE = 0.1, KNOWN_SHARE = 0.75;

// A name for a lamp that stays while it hangs still. Never 0.
uint name_of(Light l) { return scramble(asuint(l.at.x) ^ scramble(asuint(l.at.y) ^ scramble(asuint(l.at.z)))) | 1; }

// The slot of a lamp in a cell. The lowest bit of a name is always 1.
uint slot_of(uint name) { return (name >> 1) % SLOTS; }

// The light of a lamp that falls on a surface, how bright its highlight is, and how often to draw it: by all that the camera sees of it. What
// falls on a black thing still counts a little.
bool seen_of(Surface s, Light l, float3 at, out float3 falls, out float shine, out float weight)
{
    float3 dull, glint;
    bool seen = lamp_light(s, l, at, lobes, dull, glint, falls);
    shine = luminance(glint);
    weight = luminance(dull) + shine + 0.01 * luminance(falls);
    return seen;
}

// One lamp is drawn in each of three ways, all in one walk over the list: from those that rays have reached before, from all, the brighter it
// makes the surface the more often, and from all alike. Dull light and highlight count together. So where a highlight is strong, the ray asks
// for the lamp that makes it.
struct Draw
{
    float3 all;
    float weight, weight_known, lit, lit_known, lit_moved, shine;
    uint3 lamp;
    uint drawn, count_known, seed;
    // The lamps that rays have reached from this cell, as they were when the pixel began. Others write there meanwhile, and a lamp that is known
    // when it is drawn and unknown when its chance is worked out would count far too much.
    uint4 known_a, known_b;
};
// A name stands in its own slot only, so all eight may be asked at once.
bool knows(Draw t, uint name) { return any(t.known_a == name) || any(t.known_b == name); }
void take(inout Draw t, uint k, Light l, float3 falls, float h, float w)
{
    if (!(w > 0 && w < 1e30) || t.drawn >= MOST_DRAWN) return;
    t.drawn++;
    float e = luminance(falls);
    t.all += falls;
    t.lit += e;
    t.shine += h;
    t.weight += w;
    if (chance(t.seed) * t.weight < w) t.lamp.y = k;
    if (chance(t.seed) * t.drawn < 1) t.lamp.z = k;
    uint name = name_of(l);
    if (!is_fresh(steps, k) && !knows(t, name)) return;
    t.weight_known += w;
    t.lit_known += e;
    t.count_known++;
    if (has_moved(steps, k)) t.lit_moved += e;
    if (chance(t.seed) * t.weight_known < w) t.lamp.x = k;
}

// The first slot of the cell around a place on a surface. Cells grow with the distance, and the six sides of things have their own.
uint cell_of(float3 p, float3 n, float d)
{
    float level = clamp(floor(log2(max(d, 1e-3) / 8)), 0, 8);
    int3 c = int3(floor(p / (0.5 * exp2(level))));
    float3 m = abs(n);
    uint side = m.x >= m.y && m.x >= m.z ? (n.x > 0 ? 0 : 1) : m.y >= m.z ? (n.y > 0 ? 2 : 3) : (n.z > 0 ? 4 : 5);
    return scramble(uint(c.x) ^ scramble(uint(c.y) ^ scramble(uint(c.z) ^ scramble(side + 8 * uint(level))))) % PLACES * SLOTS;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void shade_rays_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy >= mine.piece.zw)) return;
    uint2 ray = mine.piece.xy + id.xy;
    uint2 every = mine.numbers.xy;
    uint turn = mine.numbers.z;
    float2 size = ceil(frame.size.xy * 0.5);
    uint2 pixel = ray * every + turn_in(every, turn);
    float2 at = (pixel + 0.5) / size;
    COMPUTE_STORE(reach, ray, 0);
    if (any(at > 1)) { COMPUTE_STORE(shade, ray, float4(1, 1, 1, -1)); return; }
    float d = near.SampleLevel(at, 0).r;
    if (d > 50000) { COMPUTE_STORE(shade, ray, float4(1, 1, 1, 0)); return; }
    float3 n = unfold(half_surface.SampleLevel(at, 0).xy);
    float2 whole_pixel = float2(stands_for(pixel, frame.size.xy)) + 0.5;
    float3 p = world_from(frame, whole_pixel * frame.size.zw, d);
    uint seed = scramble(pixel.x + pixel.y * 4099 + turn * 104729);
    uint cell = cell_of(p, n, d);
    float4 a = albedo.SampleLevel(whole_pixel * frame.size.zw, 0);
    float3 view = normalize(frame.eye.xyz - p);
    Surface s = surface_of(a.rgb, a.a, half_surface.SampleLevel(at, 0).z, normalize(n + view * max(0, 0.001 - dot(n, view))), view, energy);
    Draw t = (Draw)0;
    t.seed = seed;
    t.known_a = uint4(reached[cell], reached[cell + 1], reached[cell + 2], reached[cell + 3]);
    t.known_b = uint4(reached[cell + 4], reached[cell + 5], reached[cell + 6], reached[cell + 7]);
    float3 falls;
    float h, w;
    EACH_LAMP(k, whole_pixel, d, bits, steps) {
        Light l = lamps[k];
        if (l.shadow != 0xFFFFFFFF) continue;
        if (seen_of(s, l, p, falls, h, w)) take(t, k, l, falls, h, w);
    }
    if (t.weight <= 0) { COMPUTE_STORE(shade, ray, float4(1, 1, 1, 0)); return; }
    seed = t.seed;
    // Where most of the light arrives, the brightness alone draws best. Where little does, bright lamps are hidden, and the rays
    // should go where some have got through. With other lamps than a frame ago nobody knows.
    float was = lamps_last.SampleLevel(at, 0).x * frame.expose.x / max(frame.expose.y, 1e-9), bright = t.lit * frame.expose.x;
    float arrives = abs(bright - was) < 0.3 * bright ? luminance(held_last.SampleLevel(at, 0).rgb) : 0;
    float to_known = t.weight_known > 0 ? KNOWN_SHARE * (1 - smoothstep(0.15, 0.6, arrives)) : 0;
    float3 ways = float3(to_known, 1 - ANY_SHARE - to_known, ANY_SHARE);
    float x = chance(seed);
    uint pick = x < ways.x ? t.lamp.x : x < ways.x + ways.y ? t.lamp.y : t.lamp.z;
    Light l = lamps[pick];
    float3 light;
    float own_shine, own;
    seen_of(s, l, p, light, own_shine, own);
    uint name = name_of(l), slot = cell + slot_of(name);
    bool was_known = knows(t, name);
    // How likely this lamp was, in all three ways together. One lamp stands for all, as much more as it is drawn less often.
    float likely = ways.y * own / t.weight + ways.z / t.drawn + (is_fresh(steps, pick) || was_known ? ways.x * own / max(t.weight_known, 1e-20) : 0);
    float2 r = even_two(pixel, turn);
    float3 from_ = leave(p, n, max(d, geometry_error(frame, half_surface.SampleLevel(at, 0)) / 0.0005));
    Ray q = ray_to(from_, place_on(l, from_, s.normal, r));
    // It ends as near to the lamp as the near side of a shadow map.
    q.far = min(q.far, 1 - 0.02 / max(length(q.way), 0.021));
    float3 share = share_on(q, l);
    // A slot stays with its lamp until that is hidden, or what is known would waver from frame to frame.
    if (any(share > 0)) { if (!was_known && (reached[slot] == 0 || chance(seed) < 0.02)) reached[slot] = name; }
    else if (was_known && chance(seed) < 0.05) reached[slot] = 0;
    float3 ratio = share * select(t.all > 0, light / max(t.all * likely, 1e-20), 1);
    COMPUTE_STORE(shade, ray, float4(min(ratio, 32), clamp(bright, 1e-4, 60000)));
    float mirrored = t.shine > 1e-6 * t.weight ? min(luminance(share) * own_shine / max(t.shine * likely, 1e-20), 32) : luminance(ratio);
    COMPUTE_STORE(reach, ray, float4(t.lit_known / t.lit, t.count_known, t.lit_moved / max(t.lit_known, 1e-20), mirrored));
}
