// Fits the boxes of some nodes to their children. Each piece of work is up to 64 nodes of one level of one thing, and no
// node of a level is the child of another. The shape of the tree comes from the shell that the thing is a copy of.
#include "sdl.slangh"

struct Node { float4 a; float4 b; float4 z; uint4 kids; };
// `tris` is how far the triangles moved. No `uint3` here: Vulkan would start it at the next 16 bytes, and Direct3D would not.
struct Piece { uint from_; uint to; uint first; uint count; uint tris; uint a; uint b; uint c; };
struct Mine { uint first; uint a; uint b; uint c; };
COMPUTE_UNIFORM(Mine, mine, 0);
COMPUTE_READ(StructuredBuffer<float4>, corners, 0);
COMPUTE_READ(StructuredBuffer<Piece>, pieces, 1);
COMPUTE_WRITE(RWStructuredBuffer<Node>, nodes, 0);

static const uint LEAF = 0x80000000, NOBODY = 0xFFFFFFFF;

void box_of(uint child, out float3 low, out float3 high)
{
    low = 1e30;
    high = -1e30;
    if (child == NOBODY) return;
    if ((child & LEAF) == 0) {
        Node n = nodes[child];
        low = min(float3(n.a.x, n.a.z, n.z.x), float3(n.b.x, n.b.z, n.z.z));
        high = max(float3(n.a.y, n.a.w, n.z.y), float3(n.b.y, n.b.w, n.z.w));
        return;
    }
    uint first = child & 0x0FFFFFFF, count = ((child >> 28) & 7) + 1;
    for (uint i = first * 3; i < (first + count) * 3; i++) {
        low = min(low, corners[i].xyz);
        high = max(high, corners[i].xyz);
    }
}

uint moved(uint child, Piece p)
{
    if (child == NOBODY) return child;
    return (child & LEAF) != 0 ? child + p.tris : child - p.from_ + p.to;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void refit_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    Piece p = pieces[mine.first + group.x];
    if (lane >= p.count) return;
    uint at = nodes[p.from_ + p.first + lane].kids.z;
    uint4 kids = nodes[p.from_ + at].kids;
    kids.x = moved(kids.x, p);
    kids.y = moved(kids.y, p);
    float3 low0, high0, low1, high1;
    box_of(kids.x, low0, high0);
    box_of(kids.y, low1, high1);
    Node n;
    n.a = float4(low0.x, high0.x, low0.y, high0.y);
    n.b = float4(low1.x, high1.x, low1.y, high1.y);
    n.z = float4(low0.z, high0.z, low1.z, high1.z);
    n.kids = kids;
    nodes[p.to + at] = n;
}
