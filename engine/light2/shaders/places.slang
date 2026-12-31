// Where the places on a lamp are from which its rays start. A place behind a wall would shine out of the other side of it, so it stays
// before the wall.
#include "cells.slangh"
#include "row.slangh"
COMPUTE_SAMPLED(Sampler2D, casters, 0);
COMPUTE_READ(StructuredBuffer<uint>, bits, 1);
COMPUTE_WRITE(RWStructuredBuffer<Row>, rows, 0);
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);
#include "march.slangh"

[shader("compute")]
[numthreads(64, 1, 1)]
void places_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= space.rows) return;
    Row r = rows[id.x];
    float wide = length(r.off);
    float2 at = r.from;
    if (wide > 0) {
        float2 way = r.off / wide;
        // A lamp inside of something shines out of it, from all of its places.
        bool within = solid_at(r, r.from) >= 0.5;
        at += way * (within ? wide : min(wide, max(way_to(r, r.from, way, wide + 1, false) - 0.5, 0)));
    }
    rows[id.x].at = at;
}
