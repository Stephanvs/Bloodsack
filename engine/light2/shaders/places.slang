// Where the places on a lamp are from which its rays start, and which of them are inside of something and shine out of it.
#include "cells.slangh"
#include "row.slangh"
COMPUTE_SAMPLED(Sampler2D, casters, 0);
COMPUTE_READ(StructuredBuffer<uint>, bits, 1);
COMPUTE_WRITE(RWStructuredBuffer<Row>, rows, 0);
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);
#include "march.slangh"

// A lamp at the edge of something stands this many cells before it.
static const float BESIDE = 0.75;

// Where a place stands that is at the edge of something. One look at the mask cannot tell on which side of an edge a place is: the mask
// has whole cells, so the answer would change while the camera scrolls by parts of a pixel, and a room behind a wall would flash. What
// holds still is how open one side is, on two rings around the place. At an edge that is nearly 1, and the place goes to the open side.
// One and a half cells inside it is nearly 0, and the place shines out of what it is in.
float2 stand(Row r, float2 p, out float within)
{
    within = 0;
    // Nothing is known outside of its part of the mask.
    if (any(p < 4) || any(p > r.size - 4)) return p;
    float open = 0;
    float2 way = 0;
    [loop] for (uint k = 1; k <= 2; k++) {
        float2 sum = 0;
        [loop] for (uint i = 0; i < 8; i++) {
            float a = (i + 0.5) / 8 * TURN;
            float2 u = float2(cos(a), sin(a));
            sum -= solid_at(r, p + u * (0.75 * k)) * u;
        }
        // A straight edge gives 1.
        float x = length(sum) * TURN / 16;
        if (x > open) { open = x; way = normalize(sum); }
    }
    within = open < r.part && solid_at(r, p) >= 0.4 ? 1 : 0;
    if (within > 0 || open < 0.05) return p;
    float face = -1e9, was = solid_at(r, p - way * BESIDE);
    [loop] for (uint i = 1; i < 14; i++) {
        float t = i * 0.25 - BESIDE, now = solid_at(r, p + way * t);
        if (was >= 0.5 && now < 0.5) {
            face = t - 0.25 * (0.5 - now) / (was - now);
            if (t >= 0) break;
        }
        was = now;
    }
    if (face < -1e8) { within = was >= 0.5 ? 1 : 0; return p; }
    return p + way * max(face + BESIDE, 0);
}

[shader("compute")]
[numthreads(64, 1, 1)]
void places_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= space.rows) return;
    Row r = rows[id.x];
    float within = 0, wide = length(r.off);
    float2 at = r.from, way = r.off / max(wide, 1e-6);
    // First the middle of the lamp, and then the place on its disc when the lamp is in something. A loop, because a driver takes long
    // for a shader that has all of this twice.
    [loop] for (uint k = 0; k < 2; k++) {
        at = stand(r, at, within);
        if (k > 0 || wide <= 0) break;
        // Out of what the lamp is in, and never past the next thing: a place behind a wall would shine out of the other side of it.
        float free = 0;
        bool out_of = within > 0;
        [loop] for (uint j = 0; j < 2; j++) {
            free += way_to(r, at + way * free, way, wide + 1 - free, out_of) + (out_of ? 1 : -0.5);
            if (!out_of || free > wide) break;
            out_of = false;
        }
        at += way * clamp(free, 0, wide);
        if (within == 0) break;
    }
    rows[id.x].at = at;
    rows[id.x].within = within;
}
