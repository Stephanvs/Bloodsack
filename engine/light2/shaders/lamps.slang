// The light of one lamp on every place that it reaches, added to that of the others.
#include "cells.slangh"
#include "row.slangh"

struct Sheet
{
    float2 size;      // of this part of the picture, in cells
    float2 rim;       // cells of the mask before its first one
    float metre;      // cells in a metre
    float into;       // how many cells deep light gets into what stops it
    float2 cells;     // of the mask
    float2 first;     // its first cell in the picture
    float top;        // its first row in the mask
    float unused;
};
VERTEX_FRAME;
VERTEX_UNIFORM(Sheet, vsheet, 1);
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Sheet, sheet, 1);

struct Lamp
{
    float4 at : TEXCOORD0;      // its middle in cells of the mask, where its light ends, and its radius
    float4 light : TEXCOORD1;   // linear, where 1 is daylight at one metre, and its first row
    float4 toward : TEXCOORD2;  // the way a spot shines, and the cosines of its outer and its inner cone
    float4 more : TEXCOORD3;    // how many rows it has
};

struct Out
{
    float4 pos : SV_Position;
    nointerpolation float4 at : TEXCOORD0;
    nointerpolation float4 light : TEXCOORD1;
    nointerpolation float4 toward : TEXCOORD2;
    nointerpolation float rows : TEXCOORD3;
};

[shader("vertex")]
Out lamp_vs(Lamp l, uint id : SV_VertexID)
{
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    float2 at = l.at.xy - vsheet.rim + corner * l.at.z;
    Out o;
    o.pos = float4(at.x / vsheet.size.x * 2 - 1, 1 - at.y / vsheet.size.y * 2, 0, 1);
    o.at = l.at;
    o.light = l.light;
    o.toward = l.toward;
    o.rows = l.more.x;
    return o;
}

FRAGMENT_SAMPLED(Sampler2D, casters, 0);
#ifdef SACK_WGSL
FRAGMENT_STORAGE(Texture2D<float2>, ways, 1);
// Every caller addresses a texel centre. Numeric RG32Float needs no filtering feature.
#define WAY_SAMPLE(at) ways.Load(int3(int2((at) * float2(WAYS, MOST_ROWS)), 0))
#else
FRAGMENT_SAMPLED(Sampler2D, ways, 1);
#define WAY_SAMPLE(at) ways.SampleLevel(at, 0)
#endif
FRAGMENT_SAMPLED(Sampler2D, around, 2);
FRAGMENT_STORAGE(StructuredBuffer<Row>, rows, 3);

float2 table_at(uint row, float angle) { return float2((floor(frac(angle / TURN) * WAYS) + 0.5) / WAYS, (row + 0.5) / MOST_ROWS); }

// A place of the lamp stands for this much of the disc around it, in parts of the radius over the number of places.
static const float SPREAD = 3.0;
static const uint LOOKS = 6, HALVES = 3;
// How far a lamp hangs before the picture, and up to where that counts, in metres. `lamps.blood` has the same numbers.
static const float BEFORE = 0.45, FRONT = 2.0;

// Half the width of a shadow's edge in radians, for something this far from the lamp and a place that is `d` from it: how far the
// edge moves when one goes from this place of the lamp to the end of what it stands for.
float edge(float gap, float way, float d) { return max(gap * (1 / max(way, 1) - 1 / max(d, 1e-3)), TURN / 2 / WAYS); }

// How much of the light arrives from the part of the lamp on one side of its place. The nearest edge of a shadow on that side decides:
// what matters is how far away the thing is at that very edge. So a wall along the way, which has none, lets nothing by.
float beside(uint row, float a, float side, float d, float gap, float own, float wide, bool hidden)
{
    float in_ = 0, out_ = -1, at = own;
    for (uint k = 1; k <= LOOKS; k++) {
        float b = wide * k / LOOKS, way = WAY_SAMPLE(table_at(row, a + side * b)).r;
        bool dark = d > way + 0.5;
        if (dark) at = way;
        if (dark != hidden) { out_ = b; break; }
        in_ = b;
    }
    if (out_ < 0) return hidden ? 0 : 1;
    for (uint h = 0; h < HALVES; h++) {
        float b = 0.5 * (in_ + out_), way = WAY_SAMPLE(table_at(row, a + side * b)).r;
        bool dark = d > way + 0.5;
        if (dark) at = way;
        if (dark != hidden) out_ = b; else in_ = b;
    }
    float past = saturate(1 - 0.5 * (in_ + out_) / edge(gap, at, d));
    return hidden ? past : 1 - past;
}

[shader("fragment")]
float4 lamp_fs(Out i) : SV_Target
{
    float2 p = i.pos.xy - sheet.first + sheet.rim, off = p - i.at.xy;
    float far = i.at.z, d2 = dot(off, off);
    if (d2 >= far * far) discard;
    // The square law, faded to nothing where the light ends, and never nearer than the lamp is large.
    float r2 = d2 / (far * far), fade = 1 - r2 * r2;
    fade *= fade;
    if (i.toward.z > -1) {
        float cone = saturate((dot(off * rsqrt(max(d2, 1e-6)), i.toward.xy) - i.toward.z) / max(i.toward.w - i.toward.z, 1e-4));
        fade *= cone * cone;
    }
    float3 light = i.light.rgb * (fade * sheet.metre * sheet.metre / max(d2, max(i.at.w * i.at.w, 1e-4)));
    // The largest number of 16 bits is 65504, and beyond it there is none to go on with.
    light = min(light, 60000);
    if (max(light.r, max(light.g, light.b)) < 0.0005) discard;

    bool solid = casters.SampleLevel((p + float2(0, sheet.top)) / sheet.cells, 0).r >= 0.5;
    uint first = uint(i.light.w), count = clamp(uint(i.rows), 1, 8);
    float seen = 0, near2 = d2 / (sheet.metre * sheet.metre), part = saturate(1 - near2 / (FRONT * FRONT));
    float before = BEFORE * BEFORE / (BEFORE * BEFORE + near2) * part * part;
    for (uint n = 0; n < count; n++) {
        float2 v = p - rows[first + n].at;
        float d = length(v), a = atan2(v.y, v.x);
        float2 here = table_at(first + n, a);
        if (solid) {
            // Into what stops it, light fades within a short way. And a lamp hangs a little before the picture, so it lights the front of
            // what is close to it, unless another thing is between the two.
            float2 way = WAY_SAMPLE(here).rg;
            seen += max(saturate(1 - (d - way.r - 1) / sheet.into), d <= way.g + 1 ? before : 0);
            continue;
        }
        float4 near = around.SampleLevel(here, 0) * far;
        if (d <= near.x) { seen += 1; continue; }
        float gap = SPREAD * i.at.w / count, wide = min(edge(gap, near.x, d), WINDOW * TURN / WAYS);
        // Most shadows have a narrow edge, and then only what is near this way counts.
        if (wide <= SLIT * TURN / WAYS) {
            if (d <= near.z) { seen += 1; continue; }
            near.y = near.w;
            wide = min(wide, edge(gap, near.z, d));
        }
        if (d > near.y + 1) continue;
        float own = WAY_SAMPLE(here).r;
        bool hidden = d > own + 0.5;
        seen += 0.5 * (beside(first + n, a, 1, d, gap, own, wide, hidden) + beside(first + n, a, -1, d, gap, own, wide, hidden));
    }
    return float4(light * (seen / count), 0);
}
