// Turns particles into quads: first how many each one needs, then the quads and their distance.
#include "sdl.slangh"
#include "depth.slangh"
#include "exact.slang"
#include "show.slang"

struct Particle
{
    float3 pos; float age;
    float3 vel; float life;
    uint id; uint slot; uint trail; uint note;
    float3 was; uint spare;
};

COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_SAMPLED(DEPTH_MAP, shadow_map, 0);
COMPUTE_READ(StructuredBuffer<uint>, book, 1);
COMPUTE_READ(StructuredBuffer<uint>, looks, 2);
COMPUTE_READ(StructuredBuffer<Particle>, pool, 3);
COMPUTE_READ(StructuredBuffer<uint>, trails, 4);
COMPUTE_READ(StructuredBuffer<uint>, lamps, 5);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 0);
COMPUTE_WRITE(RWStructuredBuffer<Quad>, quads, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint2>, keys, 2);

#include "light.slang"

static const uint TRAIL_POINTS = 64;
static const uint L_HIDDEN = 0, L_SPRITE = 1, L_STREAK = 2, L_FLIPBOOK = 3, L_MODEL = 4, L_LIGHT = 5, L_VOLUME = 6, L_RIBBON = 7, L_TRAIL = 8, L_LYING = 9;

float book_f(uint at) { return asfloat(book[at]); }
float4 book_f4(uint at) { return asfloat(uint4(book[at], book[at + 1], book[at + 2], book[at + 3])); }
float2 book_f2(uint at) { return asfloat(uint2(book[at], book[at + 1])); }
uint look_u(uint slot, uint word) { return looks[slot * 32 + word]; }
float look_f(uint slot, uint word) { return asfloat(looks[slot * 32 + word]); }
float3 look_f3(uint slot, uint word) { return float3(look_f(slot, word), look_f(slot, word + 1), look_f(slot, word + 2)); }
float4 look_f4(uint slot, uint word) { return float4(look_f3(slot, word), look_f(slot, word + 3)); }

float number(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    float x = saturate(t) * 63;
    uint i = min(uint(x), 62), o = flat + book[flat + 12] + table + i;
    return lerp(book_f(o), book_f(o + 1), x - float(i));
}

float4 shade(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    float x = saturate(t) * 63;
    uint i = min(uint(x), 62), o = flat + book[flat + 12] + table + i * 4;
    return lerp(book_f4(o), book_f4(o + 4), x - float(i));
}

float3 in_world(uint slot, uint row, float3 p)
{
    float3 q = p * look_f(slot, 11);
    if ((book[row + 2] & 2) == 0) return q;
    float3 place = lerp(look_f3(slot, 8), look_f3(slot, 28), show.eye.w);
    return spun(look_f4(slot, 12), q) + place;
}

struct Look1 { float size; float4 color; float angle; float frame; float age; };

Look1 look_of(Particle p, uint slot, uint row, uint flat)
{
    Look1 l;
    uint key = look_u(slot, 3), look = book[row];
    l.age = max(p.age - show.eye.w * STEP, 0.0);
    float t = l.age / p.life;
    float size_x = roll(key, p.id, FOR_START).z;
    float3 turned = roll(key, p.id, FOR_TURN);
    float tint_x = (book[row + 2] & 16) != 0 ? unit(scramble(look_u(slot, 4), p.id & 255, FOR_TINT).x) : unit(scramble(key, p.id, FOR_TINT).x);
    float keep = max(asfloat(work[show.modes.w + slot]), 0.0001);
    float swell = min(1 / sqrt(keep), 1.5) * look_f(slot, 20) * look_f(slot, 11);
    float2 size = book_f2(row + 40), angle = book_f2(row + 42), spin = book_f2(row + 44);
    l.size = lerp(size.x, size.y, size_x) * number(flat, book[row + 46], t) * swell;
    float4 c = shade(flat, book[row + 47], t) * lerp(book_f4(row + 52), book_f4(row + 56), tint_x) * look_f4(slot, 16);
    l.color = float4(c.rgb * book_f(row + 60) * look_f(slot, 21), c.a);
    l.angle = lerp(angle.x, angle.y, turned.x) + lerp(spin.x, spin.y, turned.y) * l.age;
    float4 n = book_f4(row + 48);
    float frames = n.x * n.y;
    if (look == L_FLIPBOOK && frames >= 1)
    {
        float f = turned.z * frames + l.age * n.z;
        l.frame = f - floor(f / frames) * frames;
    }
    else l.frame = floor(turned.z * 16);
    return l;
}

float3 shown_at(Particle p) { return lerp(p.pos, p.was, show.eye.w); }

bool outside(float3 p, float r)
{
    [unroll] for (uint i = 0; i < 5; i++) if (dot(show.planes[i].xyz, p) + show.planes[i].w < -r) return true;
    return false;
}

// Quads this particle needs. None for one that is not born yet at the moment shown, or not seen.
uint quads_of(uint i, Particle p)
{
    if (p.slot == NONE || look_u(p.slot, 0) == 0) return 0;
    uint slot = p.slot, row = look_u(slot, 1), flat = look_u(slot, 2), look = book[row];
    int layer = int(look_u(slot, 6));
    if (layer < int(show.modes.y) || layer > int(show.modes.z)) return 0;
    if (p.age < show.eye.w * STEP) return 0;
    if (look == L_HIDDEN || look == L_MODEL || look == L_LIGHT || (look == L_VOLUME && show.sky.w == show.ground.w)) return 0;
    Look1 l = look_of(p, slot, row, flat);
    if (l.color.a <= 0 || l.size <= 0) return 0;
    float3 at = in_world(slot, row, shown_at(p));
    if (look == L_RIBBON) return i > 0 && pool[i - 1].slot == slot ? 1 : 0;
    if (look == L_TRAIL)
    {
        if (p.trail == NONE) return 0;
        uint points = uint(book_f(row + 48));
        // It cannot have come further than its speed carries it.
        float reach = length(p.vel) * look_f(slot, 11) * STEP * book_f(row + 49) * float(points) * 1.5 + l.size;
        return outside(at, reach) ? 0 : points;
    }
    float far = l.size * 0.7072;
    // Nearer than that a grid of fog has all of it.
    if (look == L_VOLUME && length(at - show.eye.xyz) + l.size * 0.5 <= show.sky.w) return 0;
    if (look == L_STREAK) far += length(p.vel) * look_f(slot, 11) * book_f(row + 48);
    return outside(at, far) ? 0 : 1;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void size_up_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= work[0]) return;
    work[show.room.y + i] = quads_of(i, pool[i]);
}

// Farther comes first. 65,535 steps over the logarithm of the distance are 0.02% of it each.
uint key_of(float3 at, int layer)
{
    if (show.up.w != 0) return uint(layer - int(show.modes.y)) & 0xffff;
    float d = dot(at - show.eye.xyz, show.ahead.xyz);
    float k = saturate(log2(max(d, 0.05) / 0.05) / log2(10000.0 / 0.05));
    return 65535 - uint(k * 65535 + 0.5);
}

void put(uint at, Quad q, float3 middle, int layer)
{
    if (at >= show.room.x) return;
    quads[at] = q;
    keys[at] = uint2(key_of(middle, layer), at);
}

float2 screen_at(float3 p)
{
    float4 c = mul(show.to_clip, float4(p, 1));
    return float2(c.x / c.w * 0.5 + 0.5, 0.5 - c.y / c.w * 0.5);
}

float3 plain_light(float3 p, uint flags)
{
    if ((flags & 1) != 0 || show.up.w != 0) return 1;
    return sum_of(light_on(p, screen_at(p), dot(p - show.eye.xyz, show.ahead.xyz), show.right.xyz, show.up.xyz, -show.ahead.xyz, 0));
}

// Point `k` of a trail: the particle itself, and then where it was.
float3 trail_point(Particle p, uint slot, uint row, uint points, int k)
{
    if (k <= 0) return shown_at(p);
    uint newest = look_u(slot, 22);
    uint j = min(uint(k), points) - 1;
    uint o = 0;
    uint at = p.trail * TRAIL_POINTS + (newest + points - j) % points;
    float3 q = asfloat(uint3(trails[work[1] + at * 3], trails[work[1] + at * 3 + 1], trails[work[1] + at * 3 + 2]));
    if (j + 1 == points)
    {
        uint near = p.trail * TRAIL_POINTS + (newest + points - j + 1) % points;
        float3 r = asfloat(uint3(trails[work[1] + near * 3], trails[work[1] + near * 3 + 1], trails[work[1] + near * 3 + 2]));
        q = lerp(q, r, look_f(slot, 23));
    }
    return q;
}

uint picture_of(uint sprite, uint look, float4 n, float frame, out uint next, out float part, out uint six)
{
    six = 0;
    uint i = uint(frame);
    part = frame - float(i);
    if (sprite == 3 || sprite == 7)
    {
        uint first = sprite == 3 ? 8 : 24;
        six = sprite == 3 ? SIX : 0;
        next = first + (i + 1) % 16;
        return first + i % 16;
    }
    // A picture of the game's own. A flipbook runs through its frames, which lie in one layer.
    if (sprite >= 8 && look == L_FLIPBOOK)
    {
        uint columns = uint(n.x), frames = max(uint(n.x * n.y), 1);
        next = 0x800 | min(sprite - 8, 2047);
        return 0x800 | min(sprite - 8, 2047);
    }
    part = 0;
    uint layer = sprite < 8 ? sprite : 0x800 | min(sprite - 8, 2047);
    next = layer;
    return layer;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void dress_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= work[0]) return;
    uint n = work[show.room.y + i];
    if (n == 0) return;
    uint at = work[show.room.z + i];
    Particle p = pool[i];
    uint slot = p.slot, row = look_u(slot, 1), flat = look_u(slot, 2), look = book[row], flags = book[row + 2];
    int layer = int(look_u(slot, 6));
    Look1 l = look_of(p, slot, row, flat);
    float3 pos = in_world(slot, row, shown_at(p));
    float scale = look_f(slot, 11);
    Quad q = (Quad)0;
    q.kind = (flags & 1) != 0 ? ADDS : 0;
    float soft = 1 / max(l.size * 0.35, 0.02);

    if (look == L_TRAIL || look == L_RIBBON)
    {
        q.kind |= BAND;
        float3 lit = plain_light(pos, flags);
        q.parts = f32tof16(0.0) | (f32tof16(clamp(soft, 0, 1000)) << 16);
        if (look == L_RIBBON)
        {
            Particle o = pool[i - 1];
            Look1 m = look_of(o, slot, row, flat);
            float3 from = in_world(slot, row, shown_at(o));
            float3 before = i > 1 && pool[i - 2].slot == slot ? in_world(slot, row, shown_at(pool[i - 2])) : from * 2 - pos;
            float3 after = i + 1 < work[0] && pool[i + 1].slot == slot ? in_world(slot, row, shown_at(pool[i + 1])) : pos * 2 - from;
            q.a = from; q.half_a = m.size * 0.5;
            q.b = asuint(pos); q.half_b = asuint(l.size * 0.5);
            q.color_a = half4(float4(m.color.rgb * lit, m.color.a));
            q.color_b = half4(float4(l.color.rgb * lit, l.color.a));
            q.end_a = pack_way(normalize(pos - before + 1e-7));
            q.end_b = pack_way(normalize(after - from + 1e-7));
            put(at, q, (from + pos) * 0.5, layer);
            return;
        }
        uint points = uint(book_f(row + 48));
        float part = look_f(slot, 23);
        for (uint k = 0; k < points; k++)
        {
            float3 a0 = in_world(slot, row, trail_point(p, slot, row, points, int(k) - 1));
            float3 a1 = in_world(slot, row, trail_point(p, slot, row, points, int(k)));
            float3 a2 = in_world(slot, row, trail_point(p, slot, row, points, int(k) + 1));
            float3 a3 = in_world(slot, row, trail_point(p, slot, row, points, int(k) + 2));
            float left1 = k == 0 ? 1.0 : saturate(1 - (float(k - 1) + part) / float(points - 1));
            float left2 = saturate(1 - (float(k) + part) / float(points - 1));
            q.a = a1; q.half_a = l.size * 0.5 * left1;
            q.b = asuint(a2); q.half_b = asuint(l.size * 0.5 * left2);
            q.color_a = half4(float4(l.color.rgb * lit, l.color.a * left1));
            q.color_b = half4(float4(l.color.rgb * lit, l.color.a * left2));
            q.end_a = pack_way(normalize(a0 - a2 + 1e-7));
            q.end_b = pack_way(normalize(a1 - a3 + 1e-7));
            put(at + k, q, (a1 + a2) * 0.5, layer);
        }
        return;
    }

    float4 numbers = book_f4(row + 48);
    if (look == L_VOLUME)
    {
        // The share that the grid leaves, and with it both together let through what each of them alone would.
        float share = smoothstep(show.sky.w, show.ground.w, length(pos - show.eye.xyz) + l.size * 0.5);
        l.color.a *= numbers.x * l.size * 0.5 * share;
        soft = 2 / max(l.size, 1e-4);
    }
    uint next, six;
    float part;
    uint first = picture_of(look == L_VOLUME ? 3 : book[row + 19], look, numbers, l.frame, next, part, six);
    bool own = (first & 0x800) != 0 && look == L_FLIPBOOK;
    q.kind |= six | (first << 8) | (next << 20);
    q.parts = f32tof16(part) | (f32tof16(clamp(soft, 0, 1000)) << 16);
    q.a = pos;
    q.half_a = l.size * 0.5;
    if (look == L_STREAK)
    {
        float3 v = (flags & 2) != 0 ? spun(look_f4(slot, 12), p.vel) : p.vel;
        q.kind |= STREAK;
        q.b = asuint(pos - v * numbers.x * scale);
        q.half_b = asuint(q.half_a);
        q.color_a = half4(float4(l.color.rgb * plain_light(pos, flags), l.color.a));
        q.color_b = q.color_a;
        put(at, q, pos, layer);
        return;
    }
    float3 facing = look_f3(slot, 24);
    if (dot(facing, facing) > 0.5)
    {
        q.kind |= LYING;
        q.b = asuint(facing);
        q.color_a = half4(float4(l.color.rgb * plain_light(pos, flags), l.color.a));
        q.end_a = asuint(l.angle);
        put(at, q, pos, layer);
        return;
    }
    q.kind |= look == L_VOLUME ? BALL : CARD;
    q.end_a = asuint(l.angle);
    if (own) q.half_b = uint(l.frame) | (uint(numbers.x) << 12) | (uint(numbers.y) << 22);
    q.color_a = half4(l.color);
    if ((flags & 1) == 0 && show.up.w == 0)
    {
        q.kind |= LIT;
        // A ball of smoke is lit when all of them have their place: see `balls.slang`.
        if ((show.modes.x & BY_PIXEL) == 0 && look != L_VOLUME)
        {
            float2 turned = float2(cos(l.angle * 2 * PI), sin(l.angle * 2 * PI));
            float3 x = show.right.xyz * turned.x + show.up.xyz * turned.y, y = show.up.xyz * turned.x - show.right.xyz * turned.y;
            Six s = light_on(pos, screen_at(pos), dot(pos - show.eye.xyz, show.ahead.xyz), x, y, -show.ahead.xyz, 0);
            q.b = uint3(pack_light(s.c[0]), pack_light(s.c[1]), pack_light(s.c[2]));
            q.color_b = uint2(pack_light(s.c[3]), pack_light(s.c[4]));
            q.end_b = pack_light(s.c[5]);
        }
    }
    put(at, q, pos, layer);
}
