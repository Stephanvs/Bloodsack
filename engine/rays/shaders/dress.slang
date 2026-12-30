// Fills in how the triangles of the renderer's models look, from its own vertices. The CPU never sees those numbers.
#include "sdl.slangh"

struct Mine { uint first; uint count; uint2 unused; };   // triangles
COMPUTE_UNIFORM(Mine, mine, 0);
COMPUTE_READ(StructuredBuffer<uint4>, corners, 0);
COMPUTE_READ(StructuredBuffer<uint4>, vertices, 1);      // two rows a vertex: place, texture place, normal, tangent
COMPUTE_READ(StructuredBuffer<uint>, indices, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, facts, 0);

static const uint DRESS_AT = 163844;

[shader("compute")]
[numthreads(64, 1, 1)]
void dress_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= mine.count) return;
    uint tri = mine.first + id.x;
    uint4 a[3], b[3];
    for (uint k = 0; k < 3; k++) {
        uint v = corners[tri * 3 + 2].w + indices[(corners[tri * 3 + 1].w & 0x7FFFFFFF) + k];
        a[k] = vertices[v * 2];
        b[k] = vertices[v * 2 + 1];
    }
    uint to = DRESS_AT + tri * 4;
    facts[to] = uint4(a[0].w, b[0].x, a[1].w, b[1].x);
    facts[to + 1] = uint4(a[2].w, b[2].x, b[0].y, b[1].y);
    facts[to + 2] = uint4(b[2].y, b[0].zw, b[1].z);
    facts[to + 3] = uint4(b[1].w, b[2].zw, corners[tri * 3].w);
}
