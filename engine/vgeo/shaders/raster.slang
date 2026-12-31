// Draws clusters without an index buffer: the vertex shader reads the packed pages.
#include "common.slang"
VERTEX_STORAGE(StructuredBuffer<float4>, inside, 0);
VERTEX_STORAGE(StructuredBuffer<uint>, pages, 1);
VERTEX_STORAGE(StructuredBuffer<float4>, joints, 2);

struct Out { float4 pos : SV_Position; nointerpolation uint id : TEXCOORD0; };

// `entry` steps once per instance of the draw: instance and blend, cluster, where its words are, its
// own index.
Out corner(uint4 entry, uint index, bool bends)
{
    Out o;
    o.pos = float4(0, 0, -1, 1);
    o.id = 0;
    uint tri = index / 3;
    if (entry.x == NONE) return o;
    Source s = open_cluster(pages, entry.z, blend_in(entry.x), bends);
    if (tri >= ((s.head >> 8) & 255)) return o; // the rest of the 128 have no area
    uint at = instance_in(entry.x) * INSIDE_ROWS + 8;
    // A mirrored copy takes the corners the other way around, so its front stays its front.
    uint which = index % 3;
    if ((asuint(inside[at + 8].z) & MIRRORED) != 0) which = (3 - which) % 3;
    float4 p = float4(steps_of(pages, joints, s, corners_of(pages, entry.z, tri)[which], asuint(inside[at + 10].w), inside[at + 8].y), 1);
    o.pos = float4(dot(inside[at], p), dot(inside[at + 1], p), dot(inside[at + 2], p), dot(inside[at + 3], p));
    o.id = ((entry.w + 1) << 7) | tri;
    return o;
}

// For scenes without joints.
[shader("vertex")]
Out cluster_vs(uint4 entry : TEXCOORD0, uint index : SV_VertexID) { return corner(entry, index, false); }

[shader("vertex")]
Out cluster_bent_vs(uint4 entry : TEXCOORD0, uint index : SV_VertexID) { return corner(entry, index, true); }

[shader("fragment")]
uint cluster_fs(Out i) : SV_Target { return i.id; }
