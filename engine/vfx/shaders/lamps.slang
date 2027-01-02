#include "words.slang"
// The light that particles cast, and the lists of lights for each cell of the view.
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

COMPUTE_UNIFORM(Show, show, 0);
COMPUTE_READ(StructuredBuffer<uint>, book, 0);
COMPUTE_READ(StructuredBuffer<uint>, looks, 1);
COMPUTE_READ(StructuredBuffer<Particle>, pool, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint>, lamps, 0);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, merged, 1);
COMPUTE_WRITE(RWStructuredBuffer<ATOMIC_UINT>, work, 2);

// Lights close to one another become one. Each place in `merged` stands for a cell of space, and
// takes in every light in it. Whole numbers add up to the same in any order. A light that finds no
// free place joins the last one it tried, so there are never more than this many and none is lost.
static const uint PLACES = 256;
static const uint WORDS = 12;

uint book_u(uint at) { return book[at]; }
float book_f(uint at) { return asfloat(book[at]); }
float look_f(uint slot, uint word) { return asfloat(looks[slot * 32 + word]); }

float4 shade(uint flat, uint table, float t)
{
    if (table == NONE) return 1;
    float x = saturate(t) * 63;
    uint i = min(uint(x), 62), o = flat + book[flat + 12] + table + i * 4;
    float4 a = asfloat(uint4(book[o], book[o + 1], book[o + 2], book[o + 3]));
    float4 b = asfloat(uint4(book[o + 4], book[o + 5], book[o + 6], book[o + 7]));
    return lerp(a, b, x - float(i));
}

[shader("compute")]
[numthreads(64, 1, 1)]
void clear_lamps_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x < PLACES * WORDS) merged[id.x] = 0;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void merge_lamps_cs(uint3 thread : SV_DispatchThreadID)
{
    if (thread.x >= VFX_LOAD(work[0])) return;
    Particle p = pool[thread.x];
    if (p.slot == NONE || looks[p.slot * 32] == 0) return;
    uint slot = p.slot, row = looks[slot * 32 + 1], flat = looks[slot * 32 + 2];
    if (book[row] != 5 || p.age < show.eye.w * STEP) return;
    float t = max(p.age - show.eye.w * STEP, 0.0) / p.life;
    float4 tint_a = asfloat(uint4(book[row + 52], book[row + 53], book[row + 54], book[row + 55]));
    float4 tint_b = asfloat(uint4(book[row + 56], book[row + 57], book[row + 58], book[row + 59]));
    float tint_x = (book[row + 2] & 16) != 0 ? unit(scramble(looks[slot * 32 + 4], p.id & 255, FOR_TINT).x) : unit(scramble(looks[slot * 32 + 3], p.id, FOR_TINT).x);
    float4 c = shade(flat, book[row + 47], t) * lerp(tint_a, tint_b, tint_x) * float4(look_f(slot, 16), look_f(slot, 17), look_f(slot, 18), look_f(slot, 19));
    float3 color = c.rgb * (c.a * book_f(row + 60) * look_f(slot, 21));
    if (max(color.r, max(color.g, color.b)) <= 0) return;
    float scale = look_f(slot, 11);
    float3 pos = lerp(p.pos, p.was, show.eye.w) * scale;
    if ((book[row + 2] & 2) != 0) pos = spun(float4(look_f(slot, 12), look_f(slot, 13), look_f(slot, 14), look_f(slot, 15)), pos) + float3(look_f(slot, 8), look_f(slot, 9), look_f(slot, 10));
    float range = book_f(row + 48) * scale;

    // Cells of a third of the range, to the power of two below.
    int level = int(floor(log2(max(range * 0.35, 1e-3))));
    float cell = exp2(float(level));
    int3 at = int3(floor(pos / cell));
    uint3 h = scramble(uint(at.x) * 73856093u ^ uint(at.y), uint(at.z), uint(level + 64));
    uint key = h.x | 1;
    uint place = h.y % PLACES;
    for (uint k = 0; k < 32; k++)
    {
        uint was;
        VFX_COMPARE_OLD(merged[place * WORDS], 0, key, was);
        if (was == 0 || was == key) break;
        if (k < 31) place = (place + 1) % PLACES;
    }
    uint o = place * WORDS;
    float3 inside = (pos / cell - float3(at)) * 255;
    float strong = max(color.r, max(color.g, color.b));
    uint w = uint(clamp(strong * 64, 1.0, 4095.0));
    uint3 light = uint3(min(color, 1000.0) * 256 + 0.5);
    ATOMIC_ADD(merged[o + 1], light.r);
    ATOMIC_ADD(merged[o + 2], light.g);
    ATOMIC_ADD(merged[o + 3], light.b);
    ATOMIC_ADD(merged[o + 4], w);
    ATOMIC_ADD(merged[o + 5], uint(inside.x) * w);
    ATOMIC_ADD(merged[o + 6], uint(inside.y) * w);
    ATOMIC_ADD(merged[o + 7], uint(inside.z) * w);
    ATOMIC_MAX(merged[o + 8], uint(range * 256));
    // All that share a key share these.
    merged[o + 9] = asuint(float(at.x) * cell);
    merged[o + 10] = asuint(float(at.y) * cell);
    merged[o + 11] = asuint(float(at.z) * cell);
    uint n;
    VFX_ADD_OLD(work[2], 1, n);
}

// Adds the merged lights behind those the game gave.
[shader("compute")]
[numthreads(1, 1, 1)]
void list_lamps_cs()
{
    uint n = lamps[1];
    for (uint i = 0; i < PLACES && n < MOST_LAMPS; i++)
    {
        uint m = i * WORDS;
        if (VFX_LOAD(merged[m]) == 0 || VFX_LOAD(merged[m + 4]) == 0) continue;
        float range = float(VFX_LOAD(merged[m + 8])) / 256;
        float cell = exp2(floor(log2(max(range * 0.35, 1e-3))));
        float w = float(VFX_LOAD(merged[m + 4]));
        uint o = LAMP_AT + n * LAMP_WORDS;
        for (uint k = 0; k < 3; k++)
        {
            lamps[o + k] = asuint(asfloat(VFX_LOAD(merged[m + 9 + k])) + float(VFX_LOAD(merged[m + 5 + k])) / w / 255 * cell);
            lamps[o + 4 + k] = asuint(float(VFX_LOAD(merged[m + 1 + k])) / 256);
        }
        lamps[o + 3] = asuint(range);
        lamps[o + 7] = asuint(1.0);
        lamps[o + 8] = 0; lamps[o + 9] = asuint(-1.0); lamps[o + 10] = 0;
        lamps[o + 11] = asuint(-2.0);
        lamps[o + 12] = 0; lamps[o + 13] = NONE; lamps[o + 14] = asuint(-2.0); lamps[o + 15] = 0;
        n++;
    }
    lamps[0] = n;
}

// Which lights reach each cell of the view. The strongest are not chosen: a cell that more than 63
// reach keeps the first 63, and the count says how many there were.
[shader("compute")]
[numthreads(4, 4, 4)]
void grid_lamps_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id >= GRID)) return;
    uint word = cell_word(id);
    uint n = 0, total = lamps[0];
    float d0 = id.z == 0 ? 0 : slice_distance(float(id.z)), d1 = slice_distance(float(id.z) + 1);
    if (id.z + 1 == GRID.z) d1 = 1e6;
    float2 lo = float2(id.xy) / float2(GRID.xy) * 2 - 1, hi = float2(id.xy + 1) / float2(GRID.xy) * 2 - 1;
    // The cell in the space of the view: across, up and into the picture.
    float2 wide = show.right.w * show.size.xy * 0.5;
    float far = show.up.w != 0 ? 1 : d1, near = show.up.w != 0 ? 1 : d0;
    float x0 = min(lo.x * near, lo.x * far) * wide.x, x1 = max(hi.x * near, hi.x * far) * wide.x;
    float y0 = min(-hi.y * near, -hi.y * far) * wide.y, y1 = max(-lo.y * near, -lo.y * far) * wide.y;
    for (uint i = 0; i < total; i++)
    {
        uint o = LAMP_AT + i * LAMP_WORDS;
        float3 to = asfloat(uint3(lamps[o], lamps[o + 1], lamps[o + 2])) - show.eye.xyz;
        float range = asfloat(lamps[o + 3]);
        float3 v = float3(dot(to, show.right.xyz), dot(to, show.up.xyz), dot(to, show.ahead.xyz));
        float3 off = v - clamp(v, float3(x0, y0, d0), float3(x1, y1, d1));
        if (dot(off, off) > range * range) continue;
        if (n < CELL - 1) lamps[word + 1 + n] = i;
        n++;
    }
    lamps[word] = n;
}
