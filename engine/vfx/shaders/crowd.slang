#include "words.slang"
// The passes that run once for each particle or birth. Every formula is the one of `engine/fx`, in
// the same order, so the result has the same bits.
#include "layout.slang"
#include "kept_depth.slangh"

COMPUTE_SAMPLED(KEPT_DEPTH_MAP, scene_depth, 0);
COMPUTE_READ(StructuredBuffer<uint>, book, 1);
COMPUTE_READ(StructuredBuffer<uint>, orders, 2);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 1);
COMPUTE_WRITE(RWStructuredBuffer<Particle>, a, 2);
COMPUTE_WRITE(RWStructuredBuffer<Particle>, b, 3);
COMPUTE_WRITE(RWStructuredBuffer<uint>, trails, 4);
COMPUTE_WRITE(RWStructuredBuffer<Event>, events, 5);

// What the cameras saw in the last picture, for forces that collide with the scene. `scene_depth` has a part for each of them.
struct Sight
{
    float4x4 to_clip;
    float4x4 to_world;
    float4 eye;     // Where it stands. With 1 in the fourth it is the way toward a camera without perspective.
    float4 size;    // A pixel as a share of the part, how many cameras there are, and the size of a pixel at a distance of 1.
    float4 part;    // Where the part begins across and how wide it is, as shares of the texture, and the pixels of the picture it is from.
};
struct Sights { Sight of[8]; };
COMPUTE_UNIFORM(Sights, seen, 1);

uint head(uint word) { return orders[u.order + word]; }
uint of_bed(uint bed, uint word) { return orders[bed + word]; }
float bed_f(uint bed, uint word) { return asfloat(orders[bed + word]); }
float3 bed_f3(uint bed, uint word) { return float3(bed_f(bed, word), bed_f(bed, word + 1), bed_f(bed, word + 2)); }
float4 bed_f4(uint bed, uint word) { return float4(bed_f3(bed, word), bed_f(bed, word + 3)); }
float book_f(uint at) { return asfloat(book[at]); }
float2 book_f2(uint at) { return float2(book_f(at), book_f(at + 1)); }
float3 book_f3(uint at) { return float3(book_f(at), book_f(at + 1), book_f(at + 2)); }
float4 book_f4(uint at) { return float4(book_f3(at), book_f(at + 3)); }
uint bed_of(uint slot) { return head(4) + slot * 40; }
uint row_of(uint slot) { return u.slots + slot * 16; }

// A table of numbers over a life, in the flat form that starts at `flat`.
float number(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    VFX_PRECISE float x = max(0.0, min(t, 1.0)) * 63.0;
    uint i = min(uint(x), 62);
    VFX_PRECISE float part = x - float(i);
    uint o = flat + book[flat + 12] + table + i;
    float from = book_f(o);
    return pick(float2(from, book_f(o + 1)), part);
}

// ---- Forces ----

uint mixed(uint h)
{
    uint a = (h ^ (h >> 15)) * 0x2c1b3c6du;
    uint c = (a ^ (a >> 12)) * 0x297a2d39u;
    return c ^ (c >> 15);
}

float signed_part(uint h, uint shift)
{
    VFX_PRECISE float r = float((h >> shift) & 1023) * 0.0019550342;
    VFX_PRECISE float s = r - 1.0;
    return s;
}

struct Moment { uint from; uint to; float from_weight; float to_weight; };

float fading(float f)
{
    VFX_PRECISE float c = f * f * f;
    VFX_PRECISE float d = f * 6.0;
    VFX_PRECISE float e = d - 15.0;
    VFX_PRECISE float g = f * e;
    VFX_PRECISE float h = g + 10.0;
    VFX_PRECISE float r = c * h;
    return r;
}

float slope_of(float f)
{
    VFX_PRECISE float g = f - 1.0;
    VFX_PRECISE float r = 30.0 * f * f * g * g;
    return r;
}

float3 corner_of(uint h, Moment m)
{
    uint ha = mixed(h ^ m.from), hb = mixed(h ^ m.to);
    float3 l = float3(signed_part(ha, 0), signed_part(ha, 10), signed_part(ha, 20));
    float3 r = float3(signed_part(hb, 0), signed_part(hb, 10), signed_part(hb, 20));
    return plus(scaled(l, m.from_weight), scaled(r, m.to_weight));
}

float3 curl3(float3 p, Moment m)
{
    float3 c = floor(p);
    float3 f = minus(p, c);
#ifdef SACK_WGSL
    // The lattice key is integer state; rounding a float offset must not change its hash.
    uint3 cell = uint3(int3(c)) + 1048576u;
#else
    float3 cell = plus(c, 1048576.0);
#endif
    uint base = uint(cell.x) * 0x9e3779b1u + uint(cell.y) * 0x85ebca77u + uint(cell.z) * 0xc2b2ae3du;
    float3 s = float3(fading(f.x), fading(f.y), fading(f.z));
    float3 g = float3(slope_of(f.x), slope_of(f.y), slope_of(f.z));
    float3 s1 = minus(1.0, s), f1 = minus(f, 1.0);
    VFX_PRECISE float3 v = 0;
    [unroll] for (uint corner = 0; corner < 8; corner++)
    {
        bool3 far = bool3((corner & 1) != 0, (corner & 2) != 0, (corner & 4) != 0);
        uint h = base + (far.x ? 0x9e3779b1u : 0) + (far.y ? 0x85ebca77u : 0) + (far.z ? 0xc2b2ae3du : 0);
        float3 A = float3(far.x ? s.x : s1.x, far.y ? s.y : s1.y, far.z ? s.z : s1.z);
        float3 B = float3(far.x ? g.x : -g.x, far.y ? g.y : -g.y, far.z ? g.z : -g.z);
        float3 d = float3(far.x ? f1.x : f.x, far.y ? f1.y : f.y, far.z ? f1.z : f.z);
        float3 o = corner_of(h, m);
        VFX_PRECISE float ex = B.x * A.y * A.z;
        VFX_PRECISE float ey = A.x * B.y * A.z;
        VFX_PRECISE float ez = A.x * A.y * B.z;
        float3 e = float3(ex, ey, ez);
        VFX_PRECISE float whole = A.x * A.y * A.z;
        VFX_PRECISE float lean = 0.5 * dot_of(e, d);
        VFX_PRECISE float w = whole + lean;
        VFX_PRECISE float q = 0.5 * dot_of(e, o);
        v = minus(plus(v, scaled(o, w)), scaled(d, q));
    }
    return scaled(v, 1.6517707);
}

float3 curl2(float3 p, Moment m)
{
    float3 c = floor(p);
    float3 f = minus(p, c);
#ifdef SACK_WGSL
    uint3 cell = uint3(int3(c)) + 1048576u;
#else
    float3 cell = plus(c, 1048576.0);
#endif
    uint base = uint(cell.x) * 0x9e3779b1u + uint(cell.y) * 0x85ebca77u;
    float2 s = float2(fading(f.x), fading(f.y));
    float2 g = float2(slope_of(f.x), slope_of(f.y));
    VFX_PRECISE float vx = 0, vy = 0;
    [unroll] for (uint corner = 0; corner < 4; corner++)
    {
        bool2 far = bool2((corner & 1) != 0, (corner & 2) != 0);
        uint h = base + (far.x ? 0x9e3779b1u : 0) + (far.y ? 0x85ebca77u : 0);
        VFX_PRECISE float ax = far.x ? s.x : 1.0 - s.x;
        VFX_PRECISE float ay = far.y ? s.y : 1.0 - s.y;
        float bx = far.x ? g.x : -g.x, by = far.y ? g.y : -g.y;
        VFX_PRECISE float dx = far.x ? f.x - 1.0 : f.x;
        VFX_PRECISE float dy = far.y ? f.y - 1.0 : f.y;
        float3 o = corner_of(h, m);
        VFX_PRECISE float rx = o.x * dx;
        VFX_PRECISE float ry = o.y * dy;
        VFX_PRECISE float reach = rx + ry;
        VFX_PRECISE float a0 = ax * ay * o.y;
        VFX_PRECISE float a1 = ax * by * reach;
        VFX_PRECISE float b0 = ax * ay * o.x;
        VFX_PRECISE float b1 = bx * ay * reach;
        vx = vx + a0;
        vx = vx + a1;
        vy = vy - b0;
        vy = vy - b1;
    }
    return scaled(float3(vx, vy, 0), 1.3851928);
}

static const uint PULL = 1, WIND = 2, CURL = 3, VORTEX = 4, ATTRACT = 5, ORBIT = 6, LIMIT = 7, FLOOR = 8, GROUND = 9, SCENE = 10;

// The acceleration one force adds.
float3 push(uint force, uint kind, float s, float3 x, float3 center, uint curls, bool plane, float3 sum)
{
    float4 n0 = book_f4(force + 4), n1 = book_f4(force + 8), n2 = book_f4(force + 12);
    float grip = book_f(force + 3);
    if (kind == CURL)
    {
        VFX_PRECISE float size = n0.y, gain = asfloat(orders[curls]);
        for (uint o = 0; o < uint(n0.w); o++)
        {
            uint at = curls + 1 + o * 4;
            Moment m = { orders[at], orders[at + 1], asfloat(orders[at + 2]), asfloat(orders[at + 3]) };
            float3 p = scaled(x, size);
            float3 v;
            if (plane) v = curl2(p, m); else v = curl3(p, m);
            VFX_PRECISE float g = s * gain;
            sum = plus(sum, scaled(v, g));
            size = size * 2.0;
            gain = gain * 0.5;
        }
        return sum;
    }
    if (kind == VORTEX)
    {
        float3 d = minus(x, plus(center, n0.xyz));
        float h = dot_of(d, n1.xyz);
        float3 r = minus(d, scaled(n1.xyz, h));
        float near = n1.w;
        VFX_PRECISE float below = dot_of(r, r) * near * near;
        VFX_PRECISE float under = 1.0 + below;
        VFX_PRECISE float strong = grip * 2.0;
        VFX_PRECISE float top = s * strong;
        float w = divided(top, under);
        VFX_PRECISE float round = w * n0.w * near;
        VFX_PRECISE float inward = w * n2.x * near;
        VFX_PRECISE float lift = w * (n2.y * 0.5);
        sum = plus(sum, scaled(cross_of(n1.xyz, r), round));
        sum = minus(sum, scaled(r, inward));
        return plus(sum, scaled(n1.xyz, lift));
    }
    if (kind == ATTRACT)
    {
        float3 d = minus(x, plus(center, n0.xyz));
        float near = n1.x;
        VFX_PRECISE float below = dot_of(d, d) * near * near;
        VFX_PRECISE float under = 1.0 + below;
        VFX_PRECISE float strong = n0.w * 2.0;
        VFX_PRECISE float top = s * strong * near;
        return minus(sum, scaled(d, divided(top, under)));
    }
    VFX_PRECISE float w = kind == WIND ? s * grip : s;
    return plus(sum, scaled(n0.xyz, w));
}

// Turns a vector around the orbit's axis by the angle of one step.
float3 carried(float3 v, float3 axis, float cosine, float sine)
{
    VFX_PRECISE float rest = 1.0 - cosine;
    VFX_PRECISE float along = dot_of(v, axis) * rest;
    return plus(plus(scaled(v, cosine), scaled(cross_of(axis, v), sine)), scaled(axis, along));
}

// The height of a ground and its slope along x and z.
float3 ground_at(uint flat, uint force, float x, float z)
{
    float4 n = book_f4(force + 4);
    uint side = uint(n.z);
    float last = float(side - 1);
    VFX_PRECISE float xs = (x + n.x) * n.y;
    VFX_PRECISE float zs = (z + n.x) * n.y;
    float cu = max(0.0, min(xs, last)), cv = max(0.0, min(zs, last));
    uint i = min(uint(cu), side - 2), j = min(uint(cv), side - 2);
    VFX_PRECISE float fa = cu - float(i);
    VFX_PRECISE float fb = cv - float(j);
    uint at = flat + book[flat + 12] + uint(n.w) + j * side + i;
    float h00 = book_f(at), h10 = book_f(at + 1), h01 = book_f(at + side), h11 = book_f(at + side + 1);
    VFX_PRECISE float d0 = h10 - h00;
    VFX_PRECISE float d1 = h11 - h01;
    VFX_PRECISE float near = h00 + d0 * fa;
    VFX_PRECISE float far = h01 + d1 * fa;
    VFX_PRECISE float slope = d0 + (d1 - d0) * fb;
    VFX_PRECISE float deep = far - near;
    VFX_PRECISE float height = near + deep * fb;
    VFX_PRECISE float sx = slope * n.y;
    VFX_PRECISE float sz = deep * n.y;
    return float3(height, sx, sz);
}

struct Strike { bool hit; float3 pos; float3 vel; float3 normal; float late; };

// `p` is `depth` below a surface. This finds the moment it went through, turns its speed around there,
// and plays the rest of the step from the surface.
void strike(inout Particle p, inout Strike s, float3 normal, float depth, float3 force, float bounce, float slides, bool kills)
{
    float3 v = p.vel;
    float down = dot_of(v, normal);
    if (down >= 0) return;
    float pull = dot_of(force, normal);
    VFX_PRECISE float dd = down * down;
    VFX_PRECISE float pd = 2.0 * pull * depth;
    VFX_PRECISE float inside = dd + pd;
    VFX_PRECISE float under = root(max(inside, 0.0)) - down;
    VFX_PRECISE float twice = 2.0 * depth;
    float since = min(divided(twice, under), STEP);
    VFX_PRECISE float ps = pull * since;
    VFX_PRECISE float struck = down - ps;
    struck = min(struck, 0.0);
    float3 at = plus(p.pos, scaled(normal, depth));
    float3 along = minus(v, scaled(normal, down));
    Strike now;
    now.hit = true;
    now.pos = at;
    now.normal = normal;
    now.late = since;
    if (kills)
    {
        p.age = p.life;
        p.pos = at;
        now.vel = along;
        if (!s.hit) s = now;
        return;
    }
    VFX_PRECISE float back = bounce * struck;
    VFX_PRECISE float away = 0.0 - back;
    VFX_PRECISE float still = 2.0 * STEP * abs(pull);
    VFX_PRECISE float up = 0;
    bool rest = away <= still;
    if (!rest)
    {
        VFX_PRECISE float rise = away * since;
        VFX_PRECISE float fall = 0.5 * pull * since * since;
        VFX_PRECISE float sum = rise + fall;
        up = max(sum, 0.0);
        away = away + ps;
    }
    else away = 0;
    float3 leaves = plus(scaled(along, slides), scaled(normal, away));
    p.pos = plus(at, scaled(normal, up));
    p.vel = leaves;
    if (rest || s.hit) return;
    now.vel = leaves;
    s = now;
}

// The place on what camera `v` saw at the nearest pixel that was kept, or one far away where it saw nothing.
float3 seen_at(uint v, float2 uv)
{
    float2 pixel = seen.of[v].size.xy, from = seen.of[v].part.zw;
    uv = clamp((floor(uv / pixel) + 0.5) * pixel, pixel * 0.5, 1 - pixel * 0.5);
    float d = KEPT_DEPTH_LEVEL(scene_depth, float2(seen.of[v].part.x + uv.x * seen.of[v].part.y, uv.y), 0).r;
    if (d <= 0 || d >= 1) return 1e8;
    // `keep_depth_fs` took this pixel of the picture. With its own middle a flat floor is flat, however far away.
    uv = (floor(uv * from - 0.25) + 0.5) / from;
    float4 p = mul(seen.of[v].to_world, float4(uv.x * 2 - 1, 1 - uv.y * 2, d, 1));
    return p.xyz / p.w;
}

// Where camera `v` has a place in its picture. False when it is not there.
bool in_picture(uint v, float3 at, out float2 uv)
{
    float4 clip = mul(seen.of[v].to_clip, float4(at, 1));
    uv = float2(clip.x / clip.w * 0.5 + 0.5, 0.5 - clip.y / clip.w * 0.5);
    return clip.w > 0 && all(uv > 0.002) && all(uv < 0.998);
}

// The surface that camera `v` saw at a place of its picture, and the way that it faces, toward the camera. The closer neighbour on each
// side decides, so an edge does not bend it.
bool look(uint v, float2 uv, out float3 surface, out float3 n)
{
    float2 px = seen.of[v].size.xy;
    surface = seen_at(v, uv);
    n = 0;
    if (surface.x >= 1e8) return false;
    float3 r = seen_at(v, uv + float2(px.x, 0)) - surface, l = surface - seen_at(v, uv - float2(px.x, 0));
    float3 d = seen_at(v, uv + float2(0, px.y)) - surface, t = surface - seen_at(v, uv - float2(0, px.y));
    float3 dx = dot(r, r) < dot(l, l) ? r : l, dy = dot(d, d) < dot(t, t) ? d : t;
    n = cross(dy, dx);
    float size = dot(n, n);
    if (dot(dx, dx) > 1e10 || dot(dy, dy) > 1e10 || !(size > 1e-20)) return false;
    n *= rsqrt(size);
    // A camera without perspective has no place that counts, but a direction.
    if (dot(n, seen.of[v].eye.xyz - surface * (1 - seen.of[v].eye.w)) < 0) n = -n;
    return true;
}

// How far a particle went through a surface in this step, by how far behind it it was before and is now. 0 when it did not. A camera sees
// one side, and what comes from behind was held by the other one: rain that falls out of a ceiling fell on the roof. It stays a little
// behind what is seen, or it would be before it in the next step.
float gone_through(float2 deep, float slack) { return max(deep.x <= slack ? deep.y : 2 * slack - deep.y, 0); }
// The part of the step after which it did.
float crossed_at(float2 deep, float slack)
{
    float over = deep.x <= slack ? max(-deep.x, 0) : max(deep.x - 2 * slack, 0);
    return saturate(over / max(abs(deep.y - deep.x), 1e-6));
}

// What stands in the scene, as far as a camera saw it in the last picture. A particle hits what any of them saw it go through in this
// step. One that was behind a surface all along stays there, and one that nobody sees falls on.
void hit_scene(inout Particle p, inout Strike s, float scale, float3 force, float bounce, float slides, bool kills)
{
    uint views = uint(seen.of[0].size.z);
    // An attached emitter has no scale here.
    if (views == 0 || scale == 0) return;
    float3 at = p.pos * scale, before = p.was * scale, normal = 0;
    float depth = 0, first = 2;
    for (uint v = 0; v < views; v++)
    {
        // What is not flat is known to about a pixel.
        float slack = 0.02 + 0.5 * seen.of[v].size.w * lerp(length(at - seen.of[v].eye.xyz), 1, seen.of[v].eye.w);
        // Before a drop that has just gone into a step stands the front of the step. Before the place where it came from is the top.
        for (uint k = 0; k < 2; k++)
        {
            float2 uv, deep;
            float3 surface, n;
            if (!in_picture(v, k == 0 ? at : before, uv) || !look(v, uv, surface, n)) continue;
            deep = float2(dot(surface - before, n), dot(surface - at, n));
            // Asked this way round, a camera without a number holds nothing.
            if (!(gone_through(deep, slack) > 0)) continue;
            // Along a flat floor that surface is far from where the particle went through. So it looks again at that place.
            if (!in_picture(v, lerp(before, at, crossed_at(deep, slack)), uv) || !look(v, uv, surface, n)) continue;
            deep = float2(dot(surface - before, n), dot(surface - at, n));
            float far = gone_through(deep, slack), when = crossed_at(deep, slack);
            if (!(far > 0)) continue;
            if (when < first) { first = when; depth = far; normal = deep.x <= slack ? n : -n; }
            break;
        }
    }
    if (first <= 1) strike(p, s, normal, depth / scale, force, bounce, slides, kills);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void move_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= VFX_LOAD(state[G_EXTENT])) return;
    Particle p = a[i];
    if (p.slot == NONE) { work[u.marks + i] = 0; return; }
    uint bed = bed_of(p.slot);
    if ((of_bed(bed, B_FLAGS) & SLEEPS) != 0) { work[u.marks + i] = STAYS; a[i].was = p.pos; return; }
    uint row = of_bed(bed, B_ROW), flat = of_bed(bed, B_FLAT);
    bool plane = (of_bed(bed, B_FLAGS) & IN_PLANE) != 0;
    float3 center = bed_f3(bed, B_CENTER);
    float keep = asfloat(VFX_LOAD(state[row_of(p.slot) + S_KEEP]));
    p.was = p.pos;

    float3 force_sum = bed_f3(bed, B_BASE);
    uint forces = book[row + E_FORCES];
    uint first = flat + book[flat + 6] + book[row + E_FORCE] * 16;
    uint curls = of_bed(bed, B_CURLS);
    bool settles = false;
    uint k;
    for (k = 0; k < forces; k++)
    {
        uint force = first + k * 16;
        uint kind = book[force];
        if (kind > ATTRACT) { settles = true; continue; }
        uint table = book[force + 1];
        float s = table == NONE ? 1.0 : number(flat, table, divided(p.age, max(p.life, STEP)));
        force_sum = push(force, kind, s, p.pos, center, curls + k * 20, plane, force_sum);
    }

    float decay = book_f(row + E_DECAY), reach = book_f(row + E_REACH), rise = book_f(row + E_RISE);
    float3 v = p.vel;
    p.pos = plus(p.pos, plus(scaled(v, reach), scaled(force_sum, rise)));
    p.vel = plus(scaled(v, decay), scaled(force_sum, reach));
    VFX_PRECISE float older = p.age + STEP;
    p.age = older;

    Strike s;
    s.hit = false;
    s.pos = 0; s.vel = 0; s.normal = 0; s.late = 0;
    if (settles)
    {
        for (k = 0; k < forces; k++)
        {
            uint force = first + k * 16;
            uint kind = book[force];
            bool kills = (book[force + 2] & 1) != 0;
            float4 n0 = book_f4(force + 4), n1 = book_f4(force + 8), n2 = book_f4(force + 12);
            if (kind == ORBIT)
            {
                float3 c = plus(center, n0.xyz);
                p.pos = plus(c, carried(minus(p.pos, c), n1.xyz, n2.x, n2.y));
                p.vel = carried(p.vel, n1.xyz, n2.x, n2.y);
            }
            else if (kind == LIMIT)
            {
                float speed = root(dot_of(p.vel, p.vel));
                if (speed > n0.x) p.vel = scaled(p.vel, divided(n0.x, speed));
            }
            else if (kind == FLOOR)
            {
                float height = dot_of(plus(center, n0.xyz), n1.xyz);
                VFX_PRECISE float under = height - dot_of(p.pos, n1.xyz);
                if (under > 0) strike(p, s, n1.xyz, under, force_sum, n0.w, n1.w, kills);
            }
            else if (kind == GROUND)
            {
                float3 g = ground_at(flat, force, minus(p.pos, center).x, minus(p.pos, center).z);
                VFX_PRECISE float above = p.pos.y - center.y - g.x;
                if (above < 0)
                {
                    VFX_PRECISE float slopes = 1.0 + g.y * g.y + g.z * g.z;
                    float steep = divided(1.0, root(slopes));
                    VFX_PRECISE float3 normal = float3(0.0 - g.y * steep, steep, 0.0 - g.z * steep);
                    VFX_PRECISE float depth = 0.0 - above * steep;
                    strike(p, s, normal, depth, force_sum, n1.x, n1.y, kills);
                }
            }
            else if (kind == SCENE) hit_scene(p, s, bed_f(bed, 35), force_sum, n0.x, n0.y, kills);
        }
    }

    // What has to go lives out the rest of its life six times as fast.
    if (keep < 1.0 && !stays(of_bed(bed, B_KEY), p.id, keep))
    {
        VFX_PRECISE float faster = STEP * 5.0;
        VFX_PRECISE float gone = p.age + faster;
        p.age = gone;
    }

    uint raises = book[row + E_RAISES];
    uint mark = p.age >= p.life ? DIED : STAYS;
    if (s.hit && (raises & ON_HIT) != 0)
    {
        uint at;
        VFX_ADD_OLD(state[G_EVENTS], 1, at);
        Event e;
        e.pos = s.pos; e.late = s.late; e.vel = s.vel; e.normal = s.normal;
        e.spare0 = 0; e.spare1 = 0;
        events[at] = e;
        mark |= (at + 1) << 2;
    }
    work[u.marks + i] = mark;
    a[i] = p;
}

// ---- Room at once ----

[shader("compute")]
[numthreads(64, 1, 1)]
void mark_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= VFX_LOAD(state[G_EXTENT])) return;
    uint slot = a[i].slot;
    uint mark = 0;
    if (slot != NONE)
    {
        float keep = asfloat(VFX_LOAD(state[row_of(slot) + S_KEEP]));
        if (keep >= 1.0 || stays(of_bed(bed_of(slot), B_KEY), a[i].id, keep)) mark = STAYS;
    }
    work[u.marks + i] = mark;
}

void give_back(uint trail)
{
    if (trail == NONE) return;
    uint at;
    VFX_ADD_OLD(state[G_TRAILS], 1, at);
    trails[at] = trail;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void drop_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= VFX_LOAD(state[G_EXTENT])) return;
    uint slot = a[i].slot;
    if (slot == NONE) return;
    uint s = row_of(slot);
    if (VFX_LOAD(state[s + S_CLEAR]) == 0) return;
    uint rank = work[u.sums + i] - work[u.sums + VFX_LOAD(state[s + S_BASE])];
    if ((work[u.marks + i] & STAYS) != 0 && rank < VFX_LOAD(state[s + S_LIMIT])) return;
    give_back(a[i].trail);
    a[i].slot = NONE;
}

// ---- Births ----

// The bed of this level whose part of a list holds `x`, by the word of its row that says where the
// part starts.
uint find_bed(uint x, uint word)
{
    uint list = head(16 + u.level * 2);
    uint lo = 0, hi = head(17 + u.level * 2);
    while (lo + 1 < hi)
    {
        uint mid = (lo + hi) / 2;
        if (VFX_LOAD(state[row_of(orders[list + mid]) + word]) <= x) lo = mid; else hi = mid;
    }
    return orders[list + lo];
}

static const uint RATE = 1, STRIDE = 2, BURST = 3, FAMILY = 4, TRACK = 5;

// What brings forth particles, and how many before thinning.
struct Origin
{
    uint kind;
    uint count;
    uint first;     // The first number: of a job's births, of a parent, or of the first along a path.
    uint skip;      // Births of the job in earlier chunks.
    uint whole;     // Births of the whole job.
    float f0, f1;
    uint salt;
    float3 pos; float3 vel; float3 normal; float late;
    bool turned;
};

uint child_id(uint parent, uint emitter, uint k)
{
    return (scramble(parent, emitter, k ^ 0x40000000u).x & 0xffffff00u) | (parent & 255);
}

Origin origin_of(uint slot, uint bed, uint item)
{
    Origin o = (Origin)0;
    uint row = of_bed(bed, B_ROW), key = of_bed(bed, B_KEY), parent = of_bed(bed, B_PARENT);
    if (parent == NONE)
    {
        uint job = head(8) + of_bed(bed, B_JOB) * 8;
        for (uint j = 1; j < of_bed(bed, B_JOBS); j++) { if (orders[job + 8 + 6] <= item) job += 8; else break; }
        uint chunk = orders[job + 3];
        o.kind = orders[job];
        o.first = orders[job + 1];
        o.whole = orders[job + 2];
        o.skip = (item - orders[job + 6]) * chunk;
        o.count = min(chunk, o.whole - o.skip);
        o.f0 = asfloat(orders[job + 4]);
        o.f1 = asfloat(orders[job + 5]);
        return o;
    }
    uint fed_on = book[row + E_FED_ON];
    uint p = row_of(parent);
    float2 many = book_f2(row + E_COUNT);
    Particle from;
    uint mark = STAYS;
    if (fed_on != ON_BIRTH && item < VFX_LOAD(state[p + S_EXTENT]))
    {
        mark = work[u.marks + VFX_LOAD(state[p + S_BASE]) + item];
        if (fed_on == ON_ALONG ? (mark & STAYS) == 0 : fed_on == ON_DEATH ? (mark & DIED) == 0 : (mark >> 2) == 0) return o;
        from = a[VFX_LOAD(state[p + S_BASE]) + item];
    }
    else
    {
        if (fed_on != ON_BIRTH) item -= VFX_LOAD(state[p + S_EXTENT]);
        from = b[VFX_LOAD(state[p + S_BORN_AT]) + item];
    }
    o.first = from.id;
    if (fed_on == ON_ALONG)
    {
        float rate = many.x;
        float phase = unit(scramble(key, from.id, FOR_CHILD).x);
        VFX_PRECISE float younger = from.age - STEP;
        VFX_PRECISE float x0 = max(younger, 0.0) * rate + phase;
        VFX_PRECISE float x1 = from.age * rate + phase;
        float first = floor(x0), last = floor(x1);
        o.kind = TRACK;
        o.count = uint(max(last - first, 0.0));
        o.f0 = first;
        o.f1 = phase;
        o.late = from.age;
        o.pos = from.pos;
        o.vel = from.vel;
        return o;
    }
    o.kind = FAMILY;
    o.salt = fed_on == ON_HIT ? of_bed(bed, B_STEP) : 0;
    if (fed_on == ON_DEATH)
    {
        VFX_PRECISE float past = from.age - from.life;
        o.late = min(past, STEP);
        o.vel = from.vel;
        o.pos = minus(from.pos, scaled(from.vel, o.late));
        o.normal = float3(0, 1, 0);
    }
    else
    {
        Event e = events[(fed_on == ON_HIT ? mark >> 2 : from.note) - 1];
        o.pos = e.pos;
        o.vel = e.vel;
        o.late = e.late;
        o.normal = e.normal;
        o.turned = fed_on == ON_HIT;
    }
    uint3 w = scramble(key ^ o.salt, from.id, FOR_COUNT);
    VFX_PRECISE float n = pick(many, unit(w.x)) + unit(w.y);
    o.count = uint(n);
    o.whole = o.count;
    return o;
}

// The number of birth `k` and how long before the end of the step it was.
void numbered(Origin o, uint bed, uint k, out uint id, out float late)
{
    if (o.kind == BURST) { id = o.first + o.skip + k; late = STEP; return; }
    if (o.kind == RATE || o.kind == STRIDE)
    {
        uint n = o.skip + k;
        VFX_PRECISE float over = float(n + 1) - o.f0;
        float at = min(divided(over, o.f1), 1.0);
        VFX_PRECISE float rest = 1.0 - at;
        VFX_PRECISE float l = rest * STEP;
        id = o.kind == STRIDE ? (o.first + n) ^ 0x80000000u : o.first + n;
        late = l;
        return;
    }
    uint emitter = (of_bed(bed, B_ROW) - of_bed(bed, B_FLAT) - 16) / 84;
    if (o.kind == TRACK)
    {
        VFX_PRECISE float n = o.f0 + float(k + 1) - o.f1;
        VFX_PRECISE float l = o.late - divided(n, book_f(of_bed(bed, B_ROW) + E_COUNT));
        id = child_id(o.first, emitter, uint(max(o.f0, 0.0)) + k);
        late = max(l, 0.0);
        return;
    }
    id = child_id(o.first ^ (o.salt << 8), emitter, k);
    late = o.late;
}

// Whether birth `k` happens, if there is room for it.
bool wanted(Origin o, uint bed, float keep, uint k, out uint id, out float late, out float life)
{
    numbered(o, bed, k, id, late);
    uint key = of_bed(bed, B_KEY);
    life = pick(book_f2(of_bed(bed, B_ROW) + E_LIFE), roll(key, id, FOR_START).x);
    if (keep < 1.0 && !stays(key, id, keep)) return false;
    return late < life;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void count_cs(uint3 thread : SV_DispatchThreadID)
{
    uint i = thread.x;
    if (i >= VFX_LOAD(state[G_ITEMS])) return;
    uint slot = find_bed(i, S_ITEM_AT);
    uint bed = bed_of(slot), s = row_of(slot);
    Origin o = origin_of(slot, bed, i - VFX_LOAD(state[s + S_ITEM_AT]));
    float keep = asfloat(VFX_LOAD(state[s + S_KEEP]));
    uint n = 0, id;
    float late, life;
    for (uint k = 0; k < o.count; k++) if (wanted(o, bed, keep, k, id, late, life)) n++;
    work[u.counts + i] = n;
}

float radius_of(float hollow, float x)
{
    VFX_PRECISE float h = hollow * hollow;
    VFX_PRECISE float r = 1.0 - h;
    VFX_PRECISE float s = h + r * x;
    return root(s);
}

// `d`, turned at random.
float3 stray(float3 d, float spread, bool plane, uint key, uint id)
{
    float3 w = roll(key, id, FOR_SPREAD);
    if (plane)
    {
        VFX_PRECISE float c = 1.0 - spread * w.x * w.x;
        VFX_PRECISE float q = 1.0 - c * c;
        float s = root(max(q, 0.0));
        if (w.y < 0.5) s = -s;
        VFX_PRECISE float x = d.x * c - d.y * s;
        VFX_PRECISE float y = d.x * s + d.y * c;
        return float3(x, y, 0);
    }
    VFX_PRECISE float c = 1.0 - spread * w.x;
    VFX_PRECISE float q = 1.0 - c * c;
    float sine = root(max(q, 0.0));
    float2 round = turn(w.y);
    float sign = d.z < 0 ? -1.0 : 1.0;
    VFX_PRECISE float below = sign + d.z;
    float f = divided(-1.0, below);
    VFX_PRECISE float g = d.x * d.y * f;
    VFX_PRECISE float3 e1 = float3(1.0 + sign * d.x * d.x * f, sign * g, 0.0 - sign * d.x);
    VFX_PRECISE float3 e2 = float3(g, sign + d.y * d.y * f, 0.0 - d.y);
    VFX_PRECISE float s1 = sine * round.x;
    VFX_PRECISE float s2 = sine * round.y;
    return plus(plus(scaled(d, c), scaled(e1, s1)), scaled(e2, s2));
}

// Where in its shape a particle is born and which way it leaves, before the effect's rotation.
void spot(uint row, uint flat, bool plane, uint flags, uint key, uint id, float x, float y, out float3 place, out float3 way)
{
    float w = roll(key, id, FOR_PLACE).z;
    float4 n = book_f4(row + E_FORM);
    uint shape = book[row + E_SHAPE];
    float3 p = 0, d = float3(0, 1, 0);
    VFX_PRECISE float wide = 2.0 * x - 1.0;
    if (shape == 1 && !plane)
    {
        VFX_PRECISE float h = 1.0 - 2.0 * x;
        VFX_PRECISE float q = 1.0 - h * h;
        float s = root(max(q, 0.0));
        float2 round = turn(y);
        VFX_PRECISE float3 dir = float3(s * round.x, h, s * round.y);
        d = dir;
        float3 r = roll(key, id, FOR_DEPTH);
        VFX_PRECISE float inner = (1.0 - n.y) * max(r.x, max(r.y, r.z));
        VFX_PRECISE float far = n.x * (n.y + inner);
        p = scaled(d, far);
    }
    else if (shape == 1 || shape == 4)
    {
        bool rim = n.y > 0.999;
        float2 round = turn(rim ? x : y);
        d = plane ? float3(round.x, round.y, 0) : float3(round.x, 0, round.y);
        VFX_PRECISE float far = n.x * (rim ? 1.0 : radius_of(n.y, x));
        p = scaled(d, far);
    }
    else if (shape == 2)
    {
        VFX_PRECISE float a1 = 2.0 * w - 1.0;
        VFX_PRECISE float a2 = 2.0 * y - 1.0;
        VFX_PRECISE float3 q = float3(wide * n.x, a1 * n.y, a2 * n.z);
        p = q;
    }
    else if (shape == 3 && plane)
    {
        VFX_PRECISE float turns = n.z * wide;
        float2 round = turn(turns);
        VFX_PRECISE float px = n.x * wide;
        p = float3(px, 0, 0);
        d = float3(round.y, round.x, 0);
    }
    else if (shape == 3)
    {
        VFX_PRECISE float h = 1.0 - x * n.y;
        VFX_PRECISE float q = 1.0 - h * h;
        float s = root(max(q, 0.0));
        float2 round = turn(y);
        VFX_PRECISE float far = n.x * root(x);
        VFX_PRECISE float3 q0 = float3(round.x * far, 0.0, round.y * far);
        VFX_PRECISE float3 q1 = float3(s * round.x, h, s * round.y);
        p = q0;
        d = q1;
    }
    else if (shape == 5) p = scaled(n.xyz, x);
    else if (shape == 6)
    {
        uint list = flat + book[flat + 10] + book[row + E_TRIANGLE] * 12;
        uint lo = 0, hi = book[row + E_TRIANGLES] - 1;
        while (lo < hi)
        {
            uint mid = (lo + hi) / 2;
            if (book_f(list + mid * 12) > x) hi = mid; else lo = mid + 1;
        }
        uint t = list + lo * 12;
        float3 e1 = book_f3(t + 4), e2 = book_f3(t + 7);
        float s = root(y);
        VFX_PRECISE float m1 = s * (1.0 - w);
        VFX_PRECISE float m2 = s * w;
        p = plus(plus(book_f3(t + 1), scaled(e1, m1)), scaled(e2, m2));
        d = unit_of(cross_of(e1, e2));
    }
    float4 up = book_f4(row + E_UP);
    place = plus(spun(up, p), book_f3(row + E_AT));
    way = (flags & FLAG_AIMED) != 0 ? book_f3(row + E_AIM) : spun(up, d);
    float spread = book_f(row + E_SPREAD);
    if (spread > 0) way = stray(way, spread, plane, key, id);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void bear_cs(uint3 thread : SV_DispatchThreadID)
{
    uint at = VFX_LOAD(state[G_LEVEL_BORN]) + thread.x;
    if (at >= VFX_LOAD(state[G_BORN])) return;
    uint slot = find_bed(at, S_BORN_AT);
    uint bed = bed_of(slot), s = row_of(slot);
    float keep = asfloat(VFX_LOAD(state[s + S_KEEP]));

    // The item that holds this birth, and which of the item's births it is.
    uint lo = VFX_LOAD(state[s + S_ITEM_AT]), hi = lo + VFX_LOAD(state[s + S_ITEMS]);
    uint item_at = lo;
    uint rank = work[u.totals + lo] + at - VFX_LOAD(state[s + S_BORN_AT]);
    while (lo + 1 < hi)
    {
        uint mid = (lo + hi) / 2;
        if (work[u.totals + mid] <= rank) lo = mid; else hi = mid;
    }
    rank -= work[u.totals + lo];
    Origin o = origin_of(slot, bed, lo - item_at);
    uint id = 0, k = 0;
    float late = 0, life = 1;
    if (work[u.counts + lo] == o.count) { k = rank; wanted(o, bed, keep, k, id, late, life); }
    else
    {
        for (k = 0; k < o.count; k++)
        {
            if (!wanted(o, bed, keep, k, id, late, life)) continue;
            if (rank == 0) break;
            rank -= 1;
        }
    }

    uint row = of_bed(bed, B_ROW), flat = of_bed(bed, B_FLAT), key = of_bed(bed, B_KEY), flags = of_bed(bed, B_FLAGS);
    bool plane = (flags & IN_PLANE) != 0;
    float4 rotation = bed_f4(bed, B_TURN);
    float3 from = bed_f3(bed, B_POS), speed_of = bed_f3(bed, B_VEL);
    uint n = o.skip + k;
    if (o.kind == RATE || o.kind == STRIDE)
    {
        if ((flags & MOVES) != 0)
        {
            VFX_PRECISE float over = float(n + 1) - o.f0;
            float t = min(divided(over, o.f1), 1.0);
            float3 was = bed_f3(bed, B_BEFORE);
            from = plus(was, scaled(minus(from, was), t));
        }
    }
    else if (o.kind == BURST) { if ((flags & MOVES) != 0) from = bed_f3(bed, B_BEFORE); }
    else
    {
        float3 origin = o.kind == TRACK ? minus(o.pos, scaled(o.vel, late)) : o.pos;
        from = plus(spun(rotation, origin), from);
        speed_of = spun(rotation, o.vel);
        if (o.turned) rotation = quat_mul(rotation, up_to(o.normal));
        else if (o.kind == FAMILY) rotation = quat_mul(rotation, float4(0, 0, 0, 1));
    }

    float2 xy = roll(key, id, FOR_PLACE).xy;
    if ((flags & FLAG_EVEN) != 0)
    {
        if (o.kind == BURST || o.kind == FAMILY)
        {
            VFX_PRECISE float h = float(n) + 0.5;
            xy = float2(divided(h, float(o.whole)), golden(n));
        }
        else
        {
            uint m = o.kind == TRACK ? uint(max(o.f0, 0.0)) + k : id;
            xy = float2(golden(m), golden(m * 0x9e3779b9u));
        }
    }
    float3 place, way;
    spot(row, flat, plane, flags, key, id, xy.x, xy.y, place, way);
    VFX_PRECISE float speed = pick(book_f2(row + E_SPEED), roll(key, id, FOR_START).y) * bed_f(bed, B_SPEED);
    float3 v = plus(scaled(spun(rotation, way), speed), scaled(speed_of, book_f(row + E_CARRY)));
    float3 start = plus(spun(rotation, place), from);
    float3 pull = book_f3(row + E_PULL);
    VFX_PRECISE float fallen = 0.5 * late * late;

    Particle p;
    p.pos = plus(plus(start, scaled(v, late)), scaled(pull, fallen));
    p.vel = plus(v, scaled(pull, late));
    p.age = late;
    p.life = life;
    p.id = id;
    p.slot = slot;
    p.trail = NONE;
    p.note = 0;
    p.was = p.pos - p.vel * STEP;
    p.spare = 0;
    if ((book[row + E_RAISES] & ON_BIRTH) != 0)
    {
        uint e_at;
        VFX_ADD_OLD(state[G_EVENTS], 1, e_at);
        Event e;
        e.pos = start; e.vel = v; e.late = late; e.normal = float3(0, 1, 0);
        e.spare0 = 0; e.spare1 = 0;
        events[e_at] = e;
        p.note = e_at + 1;
    }
    b[at] = p;
}

// ---- The next pool ----

uint point_at(uint trail, uint k) { return u.trail_cap + (trail * u.trail_points + k) * 3; }

void write_point(uint trail, uint k, float3 p)
{
    uint o = point_at(trail, k);
    trails[o] = asuint(p.x);
    trails[o + 1] = asuint(p.y);
    trails[o + 2] = asuint(p.z);
}

void note_place(Particle p, uint bed)
{
    if (p.trail != NONE && (of_bed(bed, B_FLAGS) & NOTES) != 0) write_point(p.trail, of_bed(bed, B_RING), p.pos);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void keep_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= VFX_LOAD(state[G_ITEMS])) return;
    if ((work[u.marks + i] & STAYS) == 0)
    {
        if (a[i].slot != NONE) give_back(a[i].trail);
        return;
    }
    Particle p = a[i];
    note_place(p, bed_of(p.slot));
    b[work[u.sums + i] + VFX_LOAD(state[row_of(p.slot) + S_SHIFT])] = p;
}

uint take_trail()
{
    uint n, have = VFX_LOAD(state[G_TRAILS]);
    VFX_ADD_OLD(state[G_POPPED], 1, n);
    return n < have ? trails[have - 1 - n] : NONE;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void join_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= VFX_LOAD(state[G_BORN])) return;
    Particle p = a[i];
    uint bed = bed_of(p.slot);
    uint points = of_bed(bed, B_POINTS);
    if (points > 0)
    {
        p.trail = take_trail();
        if (p.trail != NONE) for (uint k = 0; k < points; k++) write_point(p.trail, k, p.pos);
    }
    b[i + VFX_LOAD(state[row_of(p.slot) + S_JOIN])] = p;
}

// Takes in particles that the processor made. They follow all others in the pool.
[shader("compute")]
[numthreads(64, 1, 1)]
void arrive_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= u.arriving) return;
    Particle p = b[u.from + i];
    uint points = of_bed(bed_of(p.slot), B_POINTS);
    uint past = p.trail;
    p.trail = NONE;
    if (points > 0 && past != NONE)
    {
        p.trail = take_trail();
        if (p.trail != NONE) for (uint k = 0; k < points; k++)
            for (uint c = 0; c < 3; c++) trails[point_at(p.trail, k) + c] = orders[past + k * 3 + c];
    }
    a[VFX_LOAD(state[G_EXTENT]) - u.arriving + i] = p;
}
