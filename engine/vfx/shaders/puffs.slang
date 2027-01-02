#include "words.slang"
#include "output.slangh"
// Writes the particles that are balls of smoke into a fog grid, and works out how much sun reaches
// into them.
#include "sdl.slangh"
#include "exact.slang"
#include "show.slang"

struct Particle
{
    float3 pos; float age;
    float3 vel; float life;
    uint id; uint slot; uint trail; uint note;
    float3 was; uint spare;
};

struct Grid
{
    float4 cells;       // Cells across, down and deep, and 1 when distances run along the ray.
    float4 slices;      // The distance of the part `s` of the depth is `x * (exp(y * s) - z)`. `w` is how fine the detail is, or 0.
    float4 ends;        // From where on cards take over from the grid, and where they have, in metres.
};

COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_UNIFORM(Grid, grid, 1);
COMPUTE_SAMPLED(Sampler3D, base_media, 0);      // What is in the grid already: scattering and extinction,
COMPUTE_SAMPLED(Sampler3D, base_glow, 1);       // and the light it gives off.
COMPUTE_SAMPLED(Sampler3D, shade_in, 2);
COMPUTE_READ(StructuredBuffer<uint>, book, 3);
COMPUTE_READ(StructuredBuffer<uint>, looks, 4);
COMPUTE_READ(StructuredBuffer<Particle>, pool, 5);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), out_a, 0);
COMPUTE_WRITE(WRITE_ONLY_3D(float4, "rgba16f"), out_b, 1);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, puffs, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 3);
COMPUTE_WRITE(RWStructuredBuffer<uint>, args, 4);   // A dispatch over the box, and what a parallel sum asks.

// `puffs`: 1 to 6 the box around all of them as whole numbers in order, 7 to 9 its cells, 10 the side of one, 11 how many numbers found no
// room in the lists. Then how many puffs touch each block, where the list of each begins, room for the sum, the lists, and the puffs, one
// for each particle. The blocks of the view come first, and then those of the box.
static const uint3 BLOCKS = uint3(32, 18, 16), BOX = uint3(8, 8, 8);
static const uint VIEW_BLOCKS = 9216, ALL_BLOCKS = 9728;
static const uint COUNT_AT = 16, FIRST_AT = COUNT_AT + ALL_BLOCKS, SUM_AT = FIRST_AT + ALL_BLOCKS + 1, LIST_AT = SUM_AT + 16;
static const uint MOST_LISTED = 2000000, PUFF_AT = LIST_AT + MOST_LISTED, PUFF_WORDS = 8;
static const uint SHADE = 96, MOST_SHADED = 160000;

// Order as whole numbers is order as floats.
uint ordered(float x) { uint u = asuint(x); return (u & 0x80000000u) != 0 ? ~u : u | 0x80000000u; }
float disordered(uint u) { return asfloat((u & 0x80000000u) != 0 ? u & 0x7fffffffu : ~u); }

float book_f(uint at) { return asfloat(book[at]); }
float look_f(uint slot, uint word) { return asfloat(looks[slot * 32 + word]); }
float number(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    float x = saturate(t) * 63;
    uint i = min(uint(x), 62), o = flat + book[flat + 12] + table + i;
    return lerp(book_f(o), book_f(o + 1), x - float(i));
}
float4 shade_of(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    float x = saturate(t) * 63;
    uint i = min(uint(x), 62), o = flat + book[flat + 12] + table + i * 4;
    return lerp(asfloat(uint4(book[o], book[o + 1], book[o + 2], book[o + 3])), asfloat(uint4(book[o + 4], book[o + 5], book[o + 6], book[o + 7])), x - float(i));
}

float far_at(float s) { return grid.slices.x * (exp(grid.slices.y * s) - grid.slices.z); }
float part_at(float distance) { return log(max(distance / grid.slices.x + grid.slices.z, 1e-6)) / grid.slices.y; }
// The size of a cell at a distance, for spreading out what is smaller.
float cell_size(float distance) { return distance * show.right.w * show.size.y / grid.cells.y; }

struct Puff { float3 pos; float r; float3 color; float density; };
Puff puff_at(uint i)
{
    uint o = PUFF_AT + i * PUFF_WORDS;
    Puff p;
    p.pos = asfloat(uint3(VFX_LOAD(puffs[o]), VFX_LOAD(puffs[o + 1]), VFX_LOAD(puffs[o + 2])));
    p.r = asfloat(VFX_LOAD(puffs[o + 3]));
    p.color = asfloat(uint3(VFX_LOAD(puffs[o + 4]), VFX_LOAD(puffs[o + 5]), VFX_LOAD(puffs[o + 6])));
    p.density = asfloat(VFX_LOAD(puffs[o + 7]));
    return p;
}
float3 box_low() { return float3(disordered(VFX_LOAD(puffs[1])), disordered(VFX_LOAD(puffs[2])), disordered(VFX_LOAD(puffs[3]))); }
float3 box_high() { return float3(disordered(VFX_LOAD(puffs[4])), disordered(VFX_LOAD(puffs[5])), disordered(VFX_LOAD(puffs[6]))); }
uint3 box_cells() { return uint3(VFX_LOAD(puffs[7]), VFX_LOAD(puffs[8]), VFX_LOAD(puffs[9])); }
float box_cell() { return asfloat(VFX_LOAD(puffs[10])); }

// The slopes to the left and to the right of all that a circle covers, for somebody at the origin who looks along the second axis.
float2 slopes(float2 at, float r)
{
    float d2 = dot(at, at);
    if (d2 <= r * r * 1.0001) return float2(-1e9, 1e9);
    float t = sqrt(d2 - r * r);
    float2 across = float2(at.x * t - at.y * r, at.x * t + at.y * r), deep = float2(at.y * t + at.x * r, at.y * t - at.x * r);
    return float2(deep.x > 1e-6 ? across.x / deep.x : -1e9, deep.y > 1e-6 ? across.y / deep.y : 1e9);
}

// The blocks of the view that a puff touches. False when there is none.
bool blocks_of(Puff p, out uint3 lo, out uint3 hi)
{
    lo = 0; hi = 0;
    float3 to = p.pos - show.eye.xyz, q = float3(dot(to, show.right.xyz), dot(to, show.up.xyz), dot(to, show.ahead.xyz));
    float far = length(to);
    float r = max(p.r, cell_size(far + p.r) * 1.2);
    // Without a grid, or where cards show all of it, there is nothing to do.
    if (grid.cells.x == 0 || q.z + r <= 0 || far + p.r >= grid.ends.y) return false;
    float along = grid.cells.w != 0 ? far : q.z;
    float2 z = float2(part_at(max(along - r, 0)), part_at(along + r));
    if (z.x >= 1) return false;
    float2 wide = show.right.w * show.size.xy * 0.5;
    float2 x = slopes(q.xz, r) / wide.x * 0.5 + 0.5, y = 0.5 - slopes(q.yz, r).yx / wide.y * 0.5;
    if (x.y <= 0 || x.x >= 1 || y.y <= 0 || y.x >= 1) return false;
    lo = uint3(saturate(float3(x.x, y.x, z.x)) * float3(BLOCKS));
    hi = min(uint3(saturate(float3(x.y, y.y, z.y)) * float3(BLOCKS)), BLOCKS - 1);
    return true;
}

// The blocks of the box.
void parts_of(Puff p, out uint3 lo, out uint3 hi)
{
    float r = max(p.r, box_cell() * 1.2);
    float3 low = box_low(), side = box_cell() * float3(box_cells()) / float3(BOX);
    lo = uint3(clamp((p.pos - r - low) / side, 0, float3(BOX) - 1));
    hi = uint3(clamp((p.pos + r - low) / side, 0, float3(BOX) - 1));
}

[shader("compute")]
[numthreads(64, 1, 1)]
void clear_puffs_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x < ALL_BLOCKS) puffs[COUNT_AT + id.x] = 0;
    if (id.x != 0) return;
    for (uint i = 0; i < 3; i++) { puffs[1 + i] = 0xffffffffu; puffs[4 + i] = 0; }
    puffs[11] = 0;
    args[4] = ALL_BLOCKS;
}

// Finds the particles that are smoke, and counts them in the blocks of the view.
[shader("compute")]
[numthreads(64, 1, 1)]
void collect_puffs_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= work[0]) return;
    uint o = PUFF_AT + thread.x * PUFF_WORDS;
    puffs[o + 7] = 0;
    Particle p = pool[thread.x];
    if (p.slot == NONE || looks[p.slot * 32] == 0) return;
    uint slot = p.slot, row = looks[slot * 32 + 1], flat = looks[slot * 32 + 2], flags = book[row + 2];
    if (book[row] != 6 || p.age < show.eye.w * STEP) return;
    float t = max(p.age - show.eye.w * STEP, 0.0) / p.life, scale = look_f(slot, 11);
    float keep = max(asfloat(work[show.modes.w + slot]), 0.0001);
    float size = lerp(book_f(row + 40), book_f(row + 41), roll(looks[slot * 32 + 3], p.id, FOR_START).z);
    size *= number(flat, book[row + 46], t) * min(1 / sqrt(keep), 1.5) * look_f(slot, 20) * scale;
    float4 tint_a = asfloat(uint4(book[row + 52], book[row + 53], book[row + 54], book[row + 55]));
    float4 tint_b = asfloat(uint4(book[row + 56], book[row + 57], book[row + 58], book[row + 59]));
    float tint_x = (flags & 16) != 0 ? unit(scramble(looks[slot * 32 + 4], p.id & 255, FOR_TINT).x) : unit(scramble(looks[slot * 32 + 3], p.id, FOR_TINT).x);
    float4 c = shade_of(flat, book[row + 47], t) * lerp(tint_a, tint_b, tint_x) * float4(look_f(slot, 16), look_f(slot, 17), look_f(slot, 18), look_f(slot, 19));
    float density = book_f(row + 48) * c.a;
    if (!(density > 0) || !(size > 0)) return;
    c.rgb *= book_f(row + 60) * look_f(slot, 21);
    float3 at = lerp(p.pos, p.was, show.eye.w) * scale;
    if ((flags & 2) != 0) at = spun(float4(look_f(slot, 12), look_f(slot, 13), look_f(slot, 14), look_f(slot, 15)), at) + float3(look_f(slot, 8), look_f(slot, 9), look_f(slot, 10));
    Puff q;
    q.pos = at;
    q.r = size * 0.5;
    q.color = c.rgb;
    uint3 lo, hi;
    // A smoke that adds light glows instead of scattering what falls on it.
    q.density = (flags & 1) != 0 ? -density : density;
    puffs[o] = asuint(at.x); puffs[o + 1] = asuint(at.y); puffs[o + 2] = asuint(at.z);
    puffs[o + 3] = asuint(q.r);
    puffs[o + 4] = asuint(c.r); puffs[o + 5] = asuint(c.g); puffs[o + 6] = asuint(c.b);
    puffs[o + 7] = asuint(q.density);
    // What is out of the picture throws its shade into it all the same.
    [unroll] for (uint i = 0; i < 3; i++)
    {
        ATOMIC_MIN(puffs[1 + i], ordered(at[i] - q.r));
        ATOMIC_MAX(puffs[4 + i], ordered(at[i] + q.r));
    }
    if (!blocks_of(q, lo, hi)) return;
    for (uint z = lo.z; z <= hi.z; z++) for (uint y = lo.y; y <= hi.y; y++) for (uint x = lo.x; x <= hi.x; x++) ATOMIC_ADD(puffs[COUNT_AT + (z * BLOCKS.y + y) * BLOCKS.x + x], 1);
}

// Divides the box into cubes, as small as their number allows.
[shader("compute")]
[numthreads(1, 1, 1)]
void size_box_cs()
{
    bool none = VFX_LOAD(puffs[1]) == 0xffffffffu;
    float3 size = none ? 1 : max(box_high() - box_low(), 1e-3);
    float cell = max(pow(size.x * size.y * size.z / float(MOST_SHADED), 1.0 / 3), max(size.x, max(size.y, size.z)) / float(SHADE - 1));
    uint3 n = none ? 0 : clamp(uint3(ceil(size / cell)), 1, SHADE - 1);
    puffs[7] = n.x; puffs[8] = n.y; puffs[9] = n.z;
    puffs[10] = asuint(cell);
    // One more on each side, which stays empty, for looks past the rim.
    args[0] = none ? 0 : (n.x + 4) / 4; args[1] = (n.y + 4) / 4; args[2] = (n.z + 4) / 4;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void count_box_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= work[0]) return;
    Puff p = puff_at(thread.x);
    if (p.density == 0) return;
    uint3 lo, hi;
    parts_of(p, lo, hi);
    for (uint z = lo.z; z <= hi.z; z++) for (uint y = lo.y; y <= hi.y; y++) for (uint x = lo.x; x <= hi.x; x++) ATOMIC_ADD(puffs[COUNT_AT + VIEW_BLOCKS + (z * BOX.y + y) * BOX.x + x], 1);
}

void list(uint block, uint i)
{
    uint left;
    VFX_ADD_OLD(puffs[COUNT_AT + block], 0xffffffffu, left);
    uint at = VFX_LOAD(puffs[FIRST_AT + block]) + left - 1;
    if (at < MOST_LISTED) puffs[LIST_AT + at] = i; else ATOMIC_ADD(puffs[11], 1);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void list_puffs_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= work[0]) return;
    Puff p = puff_at(thread.x);
    if (p.density == 0) return;
    uint3 lo, hi;
    uint x, y, z;
    if (blocks_of(p, lo, hi)) for (z = lo.z; z <= hi.z; z++) for (y = lo.y; y <= hi.y; y++) for (x = lo.x; x <= hi.x; x++) list((z * BLOCKS.y + y) * BLOCKS.x + x, thread.x);
    parts_of(p, lo, hi);
    for (z = lo.z; z <= hi.z; z++) for (y = lo.y; y <= hi.y; y++) for (x = lo.x; x <= hi.x; x++) list(VIEW_BLOCKS + (z * BOX.y + y) * BOX.x + x, thread.x);
}

// The order of a list is up to chance, and a sum of whole numbers is not.
static const float STEPS = 16384;
uint4 whole(float4 x) { return uint4(min(x * STEPS + 0.5, 60000.0 * STEPS)); }

#include "detail.slangh"

// Falls off as the square of `1 - d * d / r * r`, like `Fog.add` of `engine/fx`. A ball smaller than a cell is spread over one, with the
// same mass.
[shader("compute")]
[numthreads(4, 4, 4)]
void box_density_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 n = box_cells();
    if (any(id >= n)) { COMPUTE_STORE(out_a, id, 0); return; }
    float cell = box_cell();
    float3 at = box_low() + cell * (float3(id) + 0.5);
    uint3 b = min(id * BOX / n, BOX - 1);
    uint block = VIEW_BLOCKS + (b.z * BOX.y + b.y) * BOX.x + b.x;
    uint4 sum = 0;
    uint end = min(VFX_LOAD(puffs[FIRST_AT + block + 1]), MOST_LISTED);
    for (uint k = VFX_LOAD(puffs[FIRST_AT + block]); k < end; k++)
    {
        Puff p = puff_at(VFX_LOAD(puffs[LIST_AT + k]));
        if (p.density < 0) continue;
        float r = max(p.r, cell * 1.2), thin = p.r / r;
        float3 d = at - p.pos;
        float w = max(1 - dot(d, d) / (r * r), 0.0);
        float much = p.density * thin * thin * thin * w * w;
        sum += whole(float4(p.color * much, much));
    }
    COMPUTE_STORE(out_a, id, float4(sum) / STEPS);
}

// Goes from each cell toward the sun and adds up the smoke on the way. Light that is scattered more
// than once reaches deeper, which the second term stands for.
[shader("compute")]
[numthreads(4, 4, 4)]
void box_shade_cs(uint3 id : SV_DispatchThreadID)
{
    float3 n = float3(box_cells());
    float3 at = float3(id) + 0.5;
    float cell = box_cell(), sum = 0;
    for (uint i = 0; i < 64; i++)
    {
        float3 q = at + show.sun.xyz * 1.5 * (float(i) + 0.75);
        if (any(q < 0) || any(q > n)) break;
        sum += shade_in.SampleLevel(q / float(SHADE), 0).a * cell * 1.5;
    }
    COMPUTE_STORE(out_a, id, float4(0, 0, 0, 0.7 * exp(-sum) + 0.3 * exp(-sum * 0.25)));
}

// Local source of overlapping puffs, independent of the order in which cards are drawn.
[shader("compute")]
[numthreads(4, 4, 4)]
void box_light_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 n = box_cells();
    if (any(id >= n)) { COMPUTE_STORE(out_a, id, 0); return; }
    float cell = box_cell();
    float3 at = box_low() + cell * (float3(id) + 0.5);
    uint3 b = min(id * BOX / n, BOX - 1);
    uint block = VIEW_BLOCKS + (b.z * BOX.y + b.y) * BOX.x + b.x;
    uint end = min(VFX_LOAD(puffs[FIRST_AT + block + 1]), MOST_LISTED);
    uint4 sum = 0;
    for (uint k = VFX_LOAD(puffs[FIRST_AT + block]); k < end; k++) {
        Puff p = puff_at(VFX_LOAD(puffs[LIST_AT + k]));
        if (p.density <= 0) continue;
        float r = max(p.r, cell * 1.2), thin = p.r / r;
        float3 d = at - p.pos;
        float w = max(1 - dot(d, d) / (r * r), 0);
        float much = p.density * thin * thin * thin * w * w;
        float3 toward_eye = normalize(show.eye.xyz - p.pos);
        float3 side = p.pos + (toward_eye + show.sun.xyz) * p.r * 0.5;
        float sun = shade_in.SampleLevel((side - box_low()) / (cell * float(SHADE)), 0).a;
        sum += whole(float4(p.color * (much * sun), much));
    }
    COMPUTE_STORE(out_a, id, float4(sum) / STEPS);
}

[shader("compute")]
[numthreads(4, 4, 4)]
void fill_fog_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 cells = uint3(grid.cells.xyz);
    if (any(id >= cells)) return;
    float3 uvw = (float3(id) + 0.5) / float3(cells);
    float4 media = 0;
    float3 glow = 0;
    float lit = 1;
    static const uint SUN_STEPS = 16;
    uint sun_mass[SUN_STEPS], eye_mass[SUN_STEPS];
    [unroll] for (uint j = 0; j < SUN_STEPS; j++) { sun_mass[j] = 0; eye_mass[j] = 0; }
    float grain = 1;
    uint3 b = min(uint3(uvw * float3(BLOCKS)), BLOCKS - 1);
    uint block = (b.z * BLOCKS.y + b.y) * BLOCKS.x + b.x;
    uint k = VFX_LOAD(puffs[FIRST_AT + block]), end = min(VFX_LOAD(puffs[FIRST_AT + block + 1]), MOST_LISTED);
    if (k < end)
    {
        float2 s = (uvw.xy * 2 - 1) * float2(1, -1) * show.size.xy * 0.5 * show.right.w;
        float3 ray = show.ahead.xyz + show.right.xyz * s.x + show.up.xyz * s.y;
        float longer = length(ray);
        ray /= longer;
        float2 ends = float2(max(far_at(float(id.z) / cells.z), 0), far_at(float(id.z + 1) / cells.z)) * (grid.cells.w != 0 ? 1 : longer);
        float middle = (ends.x + ends.y) * 0.5, cell = cell_size(middle), deep = max(ends.y - ends.x, 1e-6);
        uint4 sum = 0;
        uint3 light = 0;
        float2 smoke = float2(ends.y, ends.x);
        for (; k < end; k++)
        {
            Puff p = puff_at(VFX_LOAD(puffs[LIST_AT + k]));
            float3 to = p.pos - show.eye.xyz;
            float along = dot(to, ray), r = max(p.r, cell * 1.2), thin = p.r / r;
            float around = 1 - max(dot(to, to) - along * along, 0) / (r * r);
            if (around <= 0) continue;
            // Far away cards show the smoke, and on the way there both do.
            thin *= pow(max(1 - smoothstep(grid.ends.x, grid.ends.y, length(to) + p.r), 0), 1.0 / 3);
            float half = r * sqrt(around);
            float2 t = clamp(ends - along, -half, half);
            if (t.y <= t.x) continue;
            // All that lies in the slice, not only in its middle. Far away a slice is deeper than a puff.
            float much = abs(p.density) * thin * thin * thin * (chord(t.y / r, around) - chord(t.x / r, around)) * r / deep;
            smoke = float2(min(smoke.x, along + t.x), max(smoke.y, along + t.y));
            if (p.density > 0) {
                sum += whole(float4(p.color * much, much));
                // The same place on this ball as cards use. Sum sunlight with density before a deep slice or
                // a small ball is spread out, so interpolation never replaces shade with clear empty air.
                float3 toward_eye = normalize(show.eye.xyz - p.pos);
                float3 side = p.pos + (toward_eye + show.sun.xyz) * p.r * 0.5;
                float seen = shade_in.SampleLevel((side - box_low()) / (box_cell() * float(SHADE)), 0).a;
                [unroll] for (uint j = 0; j < SUN_STEPS; j++) {
                    float2 part = clamp(lerp(ends.x, ends.y, float2(j, j + 1) / float(SUN_STEPS)) - along, -half, half);
                    float depth = p.density * thin * thin * thin * (chord(part.y / r, around) - chord(part.x / r, around)) * r;
                    eye_mass[j] += whole(depth).x;
                    sun_mass[j] += whole(depth * seen).x;
                }
            }
            else light += whole(float4(p.color * much, 0)).rgb;
        }
        media = float4(sum) / STEPS;
        glow = float3(light) / STEPS;
        if (sum.w > 0 || any(light > 0))
        {
            // The light is that of the place where a look into the smoke ends: soon behind its front when it is thick.
            float far = max(smoke.y - smoke.x, 1e-4);
            float3 place = show.eye.xyz + ray * (smoke.x + min(far * 0.5, 0.7 * far / max(media.a * deep, 1e-4)));
            // Lumps smaller than a cell would come and go.
            // Detail belongs to the thin rim. The opaque core keeps its mass instead of opening
            // a view through to a wall when one low noise sample covers the full cell.
            float rim = rcp(1 + media.a * deep);
            float d = lerp(1, puff_detail(place, grid.slices.w), rim * saturate(2 - max(cell, deep * 0.25) * grid.slices.w));
            grain = d;
            media *= d;
            glow *= d;
            lit = shade_in.SampleLevel((place - box_low()) / (box_cell() * float(SHADE)), 0).a;
        }
    }
    // Integrate light in depth order inside the slice. Averaging the light by mass would give a thick slice
    // the dark smoke behind its visible front; one sample would let the whole slice borrow its sun.
    float toward_eye = 1, sun_here = 0;
    [unroll] for (uint j = 0; j < SUN_STEPS; j++) {
        float depth = float(eye_mass[j]) / STEPS * grain;
        float left = exp(-depth);
        sun_here += toward_eye * (1 - left) * float(sun_mass[j]) / max(float(eye_mass[j]), 1);
        toward_eye *= left;
    }
    float weighted_sun = sun_here / max(1 - toward_eye, 1e-8) * media.a;
    COMPUTE_STORE(out_a, id, min(base_media.SampleLevel(uvw, 0) + media, 60000.0));
    float4 already = base_glow.SampleLevel(uvw, 0);
    COMPUTE_STORE(out_b, id, float4(min(already.rgb + glow, 60000.0), grid.ends.z != 0 ? weighted_sun : lit));
}
