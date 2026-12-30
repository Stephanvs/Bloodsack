// Draws clusters with cut-out materials: leaves, fences, grates. Both sides show, and a pixel whose
// alpha is too low is left out. Such a cluster can also have triangles without holes, like the bark
// beside a leaf. Those show their front.
#include "common.slang"
struct Bin { uint set; uint first; uint unused0; uint unused1; }; // 1 in the first draw
VERTEX_UNIFORM(Bin, bin, 0);
VERTEX_STORAGE(StructuredBuffer<float4>, inside, 0);
VERTEX_STORAGE(StructuredBuffer<uint>, pages, 1);
VERTEX_STORAGE(StructuredBuffer<float4>, instances, 2);
VERTEX_STORAGE(StructuredBuffer<uint>, models, 3);
VERTEX_STORAGE(StructuredBuffer<float4>, materials, 4);
VERTEX_STORAGE(StructuredBuffer<float4>, joints, 5);

struct Out
{
    float4 pos : SV_Position;
    float2 uv : TEXCOORD0;
    nointerpolation uint id : TEXCOORD1;
    nointerpolation float layer : TEXCOORD2;
    nointerpolation float cutoff : TEXCOORD3;
};

[shader("vertex")]
Out cut_vs(uint4 entry : TEXCOORD0, uint index : SV_VertexID)
{
    Out o;
    o.pos = float4(0, 0, -1, 1);
    o.uv = 0;
    o.id = 0;
    o.layer = 0;
    o.cutoff = 0;
    uint tri = index / 3;
    if (entry.x == NONE) return o;
    Source s = open_cluster(pages, entry.z, blend_in(entry.x), true);
    if (tri >= ((s.head >> 8) & 255)) return o;
    uint instance = instance_in(entry.x);
    uint m = material_of(instances, models, pages, entry.z, instance, tri) * 6;
    uint4 last = asuint(materials[m + 5]);
    // Another draw has its texture. A triangle without holes needs none, so the first draw takes it.
    bool solid = last.y == 0;
    if (solid ? bin.first == 0 : last.w != bin.set) return o;
    uint vertex = corners_of(pages, entry.z, tri)[index % 3];
    uint at = instance * INSIDE_ROWS + 8;
    float4 p = float4(steps_of(pages, joints, s, vertex, asuint(inside[at + 10].w), inside[at + 8].y), 1);
    o.pos = float4(dot(inside[at], p), dot(inside[at + 1], p), dot(inside[at + 2], p), dot(inside[at + 3], p));
    float4 turn = materials[m + 4];
    o.uv = uv_at(pages, s, vertex) * turn.xy + turn.zw;
    o.id = ((entry.w + 1) << 7) | tri;
    uint layer = asuint(materials[m + 3].x);
    o.layer = solid || layer == NONE ? 0 : float(layer);
    o.cutoff = solid ? -1 : layer == NONE ? 0 : asfloat(last.x);
    return o;
}

FRAGMENT_SAMPLED(Sampler2DArray<float4>, colors, 0);

bool is_hole(Out i, bool front) { return colors.Sample(float3(i.uv, i.layer)).a < i.cutoff || (i.cutoff < 0 && !front); }

[shader("fragment")]
uint cut_fs(Out i, bool front : SV_IsFrontFace) : SV_Target
{
    if (is_hole(i, front)) discard;
    return i.id;
}

[shader("fragment")]
void cut_shadow_fs(Out i, bool front : SV_IsFrontFace) { if (is_hole(i, front)) discard; }
