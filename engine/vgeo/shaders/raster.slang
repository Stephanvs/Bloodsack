// Draws clusters without an index buffer: the vertex shader reads the packed pages.
#include "common.slang"
VERTEX_STORAGE(StructuredBuffer<float4>, inside, 0);
VERTEX_STORAGE(StructuredBuffer<uint>, pages, 1);

struct Out { float4 pos : SV_Position; nointerpolation uint id : TEXCOORD0; };

// `entry` steps once per instance of the draw: instance, cluster, where its words are, its own index.
[shader("vertex")]
Out cluster_vs(uint4 entry : TEXCOORD0, uint index : SV_VertexID)
{
    Out o;
    o.pos = float4(0, 0, -1, 1);
    o.id = 0;
    uint tri = index / 3;
    if (entry.x == NONE) return o;
    uint head = pages[entry.z + 3];
    if (tri >= ((head >> 8) & 255)) return o; // the rest of the 128 have no area
    float4 p = float4(steps_of(pages, entry.z, head, corners_of(pages, entry.z, tri)[index % 3]), 1);
    uint at = entry.x * INSIDE_ROWS + 8;
    o.pos = float4(dot(inside[at], p), dot(inside[at + 1], p), dot(inside[at + 2], p), dot(inside[at + 3], p));
    o.id = ((entry.w + 1) << 7) | tri;
    return o;
}

[shader("fragment")]
uint cluster_fs(Out i) : SV_Target { return i.id; }
