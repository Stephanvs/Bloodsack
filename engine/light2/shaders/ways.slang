#include "output.slangh"
// How far light gets from each place of a lamp, along 2048 ways, and how far the first thing there reaches.
#include "cells.slangh"
#include "row.slangh"
COMPUTE_SAMPLED(Sampler2D, casters, 0);
COMPUTE_READ(StructuredBuffer<uint>, bits, 1);
COMPUTE_READ(StructuredBuffer<Row>, rows, 2);
COMPUTE_OUTPUT_2D(float2, ways, 0, "rg32f");
COMPUTE_FRAME;
COMPUTE_UNIFORM(Space, space, 1);
#include "march.slangh"

[shader("compute")]
[numthreads(64, 1, 1)]
void ways_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.y >= space.rows) return;
    Row r = rows[id.y];
    float a = (id.x + 0.5) / WAYS * TURN;
    float2 toward = float2(cos(a), sin(a));
    // Out of what the lamp is in first, and a cell on, or the ray would meet that edge again.
    float enter = 0;
    bool out_of = r.within > 0;
    [loop] for (uint k = 0; k < 2; k++) {
        enter += way_to(r, r.at + toward * enter, toward, r.far - enter, out_of) + (out_of ? 1 : 0);
        if (!out_of) break;
        out_of = false;
    }
    float leave = enter;
    // Where the first thing on the way ends, near the lamp: what is behind it is another thing. An arm and a body have a gap between them.
    for (uint i = 1; i < MOST_STEPS; i++) {
        float x = enter + i * STEP;
        if (x >= r.front || x - leave > r.gap) break;
        if (solid_at(r, r.at + toward * x) >= 0.5) leave = x;
    }
    COMPUTE_STORE(ways, id.xy, float2(enter, leave));
}
