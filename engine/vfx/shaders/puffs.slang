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
};

COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_UNIFORM(Grid, grid, 1);
COMPUTE_SAMPLED(Sampler3D, base_media, 0);      // What is in the grid already: scattering and extinction,
COMPUTE_SAMPLED(Sampler3D, base_glow, 1);       // and the light it gives off.
COMPUTE_SAMPLED(Sampler3D, shade_in, 2);
COMPUTE_READ(StructuredBuffer<uint>, book, 3);
COMPUTE_READ(StructuredBuffer<uint>, looks, 4);
COMPUTE_READ(StructuredBuffer<Particle>, pool, 5);
COMPUTE_WRITE([vk::image_format("rgba16f")] RWTexture3D<float4>, out_a, 0);
COMPUTE_WRITE([vk::image_format("rgba16f")] RWTexture3D<float4>, out_b, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, puffs, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 3);

// `puffs`: 0 how many, 1 to 6 the box around them as whole numbers in order, 7 numbers in the lists,
// 8 puffs or numbers that found no room, 9 to 11 a dispatch, then the puffs, the blocks of the view, those of the box, and the lists.
static const uint MOST_PUFFS = 4096, PUFF_AT = 16, PUFF_WORDS = 8;
static const uint3 BLOCKS = uint3(16, 9, 24);
static const uint3 BOX = uint3(6, 6, 6);
static const uint BLOCK_AT = PUFF_AT + MOST_PUFFS * PUFF_WORDS;
static const uint BOX_AT = BLOCK_AT + 16 * 9 * 24 * 2;
static const uint LIST_AT = BOX_AT + 216 * 2;
static const uint MOST_LISTED = 1000000;
static const uint SHADE = 48;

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

[shader("compute")]
[numthreads(1, 1, 1)]
void clear_puffs_cs()
{
    puffs[0] = 0;
    for (uint i = 0; i < 3; i++) { puffs[1 + i] = 0xffffffffu; puffs[4 + i] = 0; }
    puffs[7] = 0;
    puffs[8] = 0;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void collect_puffs_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= work[0]) return;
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
    if (density <= 0 || size <= 0) return;
    c.rgb *= book_f(row + 60) * look_f(slot, 21);
    float3 at = lerp(p.pos, p.was, show.eye.w) * scale;
    if ((flags & 2) != 0) at = spun(float4(look_f(slot, 12), look_f(slot, 13), look_f(slot, 14), look_f(slot, 15)), at) + float3(look_f(slot, 8), look_f(slot, 9), look_f(slot, 10));
    uint n;
    InterlockedAdd(puffs[0], 1, n);
    if (n >= MOST_PUFFS) { InterlockedAdd(puffs[8], 1); return; }
    uint o = PUFF_AT + n * PUFF_WORDS;
    float r = size * 0.5;
    puffs[o] = asuint(at.x); puffs[o + 1] = asuint(at.y); puffs[o + 2] = asuint(at.z);
    puffs[o + 3] = asuint(r);
    puffs[o + 4] = asuint(c.r); puffs[o + 5] = asuint(c.g); puffs[o + 6] = asuint(c.b);
    // A smoke that adds light glows instead of scattering what falls on it.
    puffs[o + 7] = asuint((flags & 1) != 0 ? -density : density);
    [unroll] for (uint i = 0; i < 3; i++)
    {
        InterlockedMin(puffs[1 + i], ordered(at[i] - r));
        InterlockedMax(puffs[4 + i], ordered(at[i] + r));
    }
}

float far_at(float s) { return grid.slices.x * (exp(grid.slices.y * s) - grid.slices.z); }

struct Puff { float3 pos; float r; float3 color; float density; };
Puff puff_at(uint i)
{
    uint o = PUFF_AT + i * PUFF_WORDS;
    Puff p;
    p.pos = asfloat(uint3(puffs[o], puffs[o + 1], puffs[o + 2]));
    p.r = asfloat(puffs[o + 3]);
    p.color = asfloat(uint3(puffs[o + 4], puffs[o + 5], puffs[o + 6]));
    p.density = asfloat(puffs[o + 7]);
    return p;
}
float3 box_low() { return float3(disordered(puffs[1]), disordered(puffs[2]), disordered(puffs[3])); }
float3 box_high() { return float3(disordered(puffs[4]), disordered(puffs[5]), disordered(puffs[6])); }

void list_block(uint word, float3 lo, float3 hi, bool in_view, float grow)
{
    uint n = min(puffs[0], MOST_PUFFS), count = 0, i;
    for (uint round = 0; round < 2; round++)
    {
        uint first = 0, k = 0;
        if (round == 1)
        {
            if (count == 0) { puffs[word] = 0; puffs[word + 1] = 0; return; }
            InterlockedAdd(puffs[7], count, first);
            if (first + count > MOST_LISTED) { InterlockedAdd(puffs[8], count); count = first < MOST_LISTED ? MOST_LISTED - first : 0; }
            puffs[word] = first;
            puffs[word + 1] = count;
        }
        for (i = 0; i < n; i++)
        {
            Puff p = puff_at(i);
            float3 q = p.pos;
            if (in_view)
            {
                float3 to = p.pos - show.eye.xyz;
                q = float3(dot(to, show.right.xyz), dot(to, show.up.xyz), dot(to, show.ahead.xyz));
            }
            float3 off = q - clamp(q, lo, hi);
            float r = max(p.r, grow);
            if (dot(off, off) > r * r) continue;
            if (round == 0) count++;
            else if (k < count) puffs[LIST_AT + first + k++] = i;
        }
    }
}

// The size of a cell at a distance, for spreading out what is smaller.
float cell_size(float distance) { return distance * show.right.w * show.size.y / grid.cells.y; }

[shader("compute")]
[numthreads(4, 4, 4)]
void list_view_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id >= BLOCKS)) return;
    uint word = BLOCK_AT + ((id.z * BLOCKS.y + id.y) * BLOCKS.x + id.x) * 2;
    float2 lo = float2(id.xy) / float2(BLOCKS.xy) * 2 - 1, hi = float2(id.xy + 1) / float2(BLOCKS.xy) * 2 - 1;
    float2 wide = show.right.w * show.size.xy * 0.5;
    float near = max(far_at(float(id.z) / BLOCKS.z), 0.0), far = far_at(float(id.z + 1) / BLOCKS.z);
    // Along a ray the same distance is less deep at the corners.
    float ray = grid.cells.w != 0 ? rsqrt(1 + dot(wide, wide)) : 1;
    float x0 = min(lo.x * near, lo.x * far) * wide.x, x1 = max(hi.x * near, hi.x * far) * wide.x;
    float y0 = min(-hi.y * near, -hi.y * far) * wide.y, y1 = max(-lo.y * near, -lo.y * far) * wide.y;
    list_block(word, float3(x0, y0, near * ray), float3(x1, y1, far), true, cell_size(far) * 1.2);
}

float3 shade_cell() { return max(box_high() - box_low(), 1e-3) / float(SHADE); }

[shader("compute")]
[numthreads(6, 6, 6)]
void list_box_cs(uint3 id : SV_DispatchThreadID)
{
    uint word = BOX_AT + ((id.z * BOX.y + id.y) * BOX.x + id.x) * 2;
    if (puffs[0] == 0) { puffs[word] = 0; puffs[word + 1] = 0; return; }
    float3 low = box_low(), side = (box_high() - low) / float3(BOX);
    list_block(word, low + side * float3(id), low + side * float3(id + 1), false, 0);
}

// Falls off as the square of `1 - d * d / r * r`, like `Fog.add` of `engine/fx`. A ball smaller than a
// cell is spread over one, with the same mass.
void add_puff(Puff p, float3 at, float cell, inout float4 media, inout float3 glow)
{
    float r = max(p.r, cell * 1.2), thin = p.r / r;
    float3 d = at - p.pos;
    float w = max(1 - dot(d, d) / (r * r), 0.0);
    float density = abs(p.density) * thin * thin * thin * w * w;
    if (p.density > 0) media += float4(p.color * density, density); else glow += p.color * density;
}

float corner(int3 c) { return unit(scramble(uint(c.x), uint(c.y), uint(c.z)).x); }
float noise(float3 p)
{
    float3 c = floor(p), f = p - c;
    int3 i = int3(c);
    f = f * f * (3 - 2 * f);
    float4 a = float4(corner(i), corner(i + int3(0, 1, 0)), corner(i + int3(0, 0, 1)), corner(i + int3(0, 1, 1)));
    float4 b = float4(corner(i + int3(1, 0, 0)), corner(i + int3(1, 1, 0)), corner(i + int3(1, 0, 1)), corner(i + int3(1, 1, 1)));
    float4 x = lerp(a, b, f.x);
    float2 y = lerp(x.xz, x.yw, f.y);
    return lerp(y.x, y.y, f.z);
}
// Lumps finer than the puffs. On average it leaves the density as it is.
float detail(float3 p)
{
    if (grid.slices.w <= 0) return 1;
    p *= grid.slices.w;
    float n = (noise(p) * 4 + noise(p * 2.03) * 2 + noise(p * 4.12)) / 7;
    return clamp((n - 0.3) * 3.2, 0.0, 1.7) * 1.5;
}

[shader("compute")]
[numthreads(4, 4, 4)]
void box_density_cs(uint3 id : SV_DispatchThreadID)
{
    float3 cell = shade_cell(), at = box_low() + cell * (float3(id) + 0.5);
    uint3 b = min(id / (SHADE / 6), 5);
    uint word = BOX_AT + ((b.z * BOX.y + b.y) * BOX.x + b.x) * 2;
    float4 media = 0;
    float3 glow = 0;
    if (puffs[0] > 0) for (uint k = 0; k < puffs[word + 1]; k++) add_puff(puff_at(puffs[LIST_AT + puffs[word] + k]), at, 0, media, glow);
    out_a[id] = float4(0, 0, 0, media.a);
}

// Goes from each cell toward the sun and adds up the smoke on the way. Light that is scattered more
// than once reaches deeper, which the second term stands for.
[shader("compute")]
[numthreads(4, 4, 4)]
void box_shade_cs(uint3 id : SV_DispatchThreadID)
{
    float3 cell = shade_cell(), size = cell * float(SHADE), uvw = (float3(id) + 0.5) / float(SHADE);
    float3 way = show.sun.xyz / size;
    float step = min(cell.x, min(cell.y, cell.z)) * 1.5, sum = 0;
    for (uint i = 0; i < 48; i++)
    {
        float3 q = uvw + way * step * (float(i) + 0.75);
        if (any(q < 0) || any(q > 1)) break;
        sum += shade_in.SampleLevel(q, 0).a * step;
    }
    out_a[id] = float4(0, 0, 0, 0.7 * exp(-sum) + 0.3 * exp(-sum * 0.25));
}

[shader("compute")]
[numthreads(4, 4, 4)]
void fill_fog_cs(uint3 id : SV_DispatchThreadID)
{
    uint3 cells = uint3(grid.cells.xyz);
    if (any(id >= cells)) return;
    float3 uvw = (float3(id) + 0.5) / float3(cells);
    float2 s = (uvw.xy * 2 - 1) * float2(1, -1) * show.size.xy * 0.5 * show.right.w;
    float3 ray = show.ahead.xyz + show.right.xyz * s.x + show.up.xyz * s.y;
    if (grid.cells.w != 0) ray = normalize(ray);
    float distance = max(far_at(uvw.z), 0.0);
    float3 at = show.eye.xyz + ray * distance;
    float4 media = 0;
    float3 glow = 0;
    uint3 b = min(uint3(uvw * float3(BLOCKS)), BLOCKS - 1);
    uint word = BLOCK_AT + ((b.z * BLOCKS.y + b.y) * BLOCKS.x + b.x) * 2;
    uint n = puffs[word + 1];
    for (uint k = 0; k < n; k++) add_puff(puff_at(puffs[LIST_AT + puffs[word] + k]), at, cell_size(distance), media, glow);
    float lit = 1;
    if (media.a > 0 || any(glow > 0))
    {
        float d = detail(at);
        media *= d;
        glow *= d;
        float3 q = (at - box_low()) / max(box_high() - box_low(), 1e-3);
        lit = shade_in.SampleLevel(q, 0).a;
    }
    out_a[id] = min(base_media.SampleLevel(uvw, 0) + media, 60000.0);
    float4 already = base_glow.SampleLevel(uvw, 0);
    out_b[id] = float4(min(already.rgb + glow, 60000.0), lit);
}
