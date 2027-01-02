// Moves the triangles of a bent thing to its pose, as `solid.slang` of the renderer moves its vertices. Then the boxes of its
// tree are fitted again, from the leaves up, one level in each pass.
#include "pass.slangh"

struct Mine { uint from_; uint to; uint count; uint joints; };   // first triangle of the rest pose and of the copy
COMPUTE_UNIFORM(Mine, mine, 0);
COMPUTE_READ(StructuredBuffer<uint4>, vertices, 0);
COMPUTE_READ(StructuredBuffer<uint>, indices, 1);
COMPUTE_READ(StructuredBuffer<uint2>, bends, 2);
COMPUTE_READ(StructuredBuffer<float4>, joints, 3);
COMPUTE_READ(StructuredBuffer<uint2>, shape_ranges, 4);
COMPUTE_READ(StructuredBuffer<float4>, shape_changes, 5);
struct ShapePose { uint first; uint3 unused; };
COMPUTE_UNIFORM(ShapePose, shape_pose, 1);
#include "../../render/shaders/shapes.slangh"
COMPUTE_WRITE(RWStructuredBuffer<uint4>, corners, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, facts, 1);

static const uint DRESS_AT = 163844;

float2 half_of(uint w) { return max(float2(int2(w << 16, w) >> 16) / 32767.0, -1); }
uint pack(float2 v) { int2 i = int2(round(clamp(v, -1, 1) * 32767)); return (uint(i.x) & 0xFFFF) | (uint(i.y) << 16); }

[shader("compute")]
[numthreads(64, 1, 1)]
void shape_bend_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= mine.count) return;
    uint from_ = mine.from_ + id.x, to = mine.to + id.x;
    uint4 rest[3] = { corners[from_ * 3], corners[from_ * 3 + 1], corners[from_ * 3 + 2] };
    uint2 uv[3];
    uint normal[3];
    uint2 tangent[3];
    float3 places[3];
    for (uint k = 0; k < 3; k++) {
        uint v = rest[2].w + indices[(rest[1].w & 0x7FFFFFFF) + k];
        uint4 a = vertices[v * 2], b = vertices[v * 2 + 1];
        uint2 x = bends[v];
        float4 rows[3];
        float sum = 0;
        for (uint r = 0; r < 3; r++) rows[r] = 0;
        // A part without joints stands still while the others bend. The renderer gives it joint 0, and does not use it.
        if (rest[1].w >> 31 != 0 || (x.y == 0)) {
            rows[0] = float4(1, 0, 0, 0);
            rows[1] = float4(0, 1, 0, 0);
            rows[2] = float4(0, 0, 1, 0);
            sum = 1;
        } else for (uint j = 0; j < 4; j++) {
            float weight = ((x.y >> (j * 8)) & 255) / 255.0;
            uint first = mine.joints + ((x.x >> (j * 8)) & 255) * 3;
            for (uint r = 0; r < 3; r++) rows[r] += joints[first + r] * weight;
            sum += weight;
        }
        float3 position = asfloat(a.xyz), n = unfold(half_of(b.y)), t = float3(half_of(b.z), half_of(b.w).x), before;
        add_shapes(shape_pose.first, shape_ranges[v], position, n, t, before);
        float4 p = float4(position, 1);
        float over = 1 / max(sum, 0.0001);
        places[k] = float3(dot(rows[0], p), dot(rows[1], p), dot(rows[2], p)) * over;
        n = float3(dot(rows[0].xyz, n), dot(rows[1].xyz, n), dot(rows[2].xyz, n));
        t = float3(dot(rows[0].xyz, t), dot(rows[1].xyz, t), dot(rows[2].xyz, t)) * over;
        uv[k] = uint2(a.w, b.x);
        normal[k] = pack(fold(normalize(n + float3(0, 0, 1e-12))));
        tangent[k] = uint2(pack(t.xy), pack(float2(t.z, half_of(b.w).y)));
    }
    // A pose can have joints that stand nowhere. A corner that is no number must not get into a box, and a card that casts
    // rays itself takes it for a triangle that went, which it forbids. At the origin nothing hits the triangle.
    bool whole = all(isfinite(places[0])) && all(isfinite(places[1])) && all(isfinite(places[2]));
    for (uint k = 0; k < 3; k++) corners[to * 3 + k] = uint4(whole ? asuint(places[k]) : uint3(0, 0, 0), rest[k].w);
    uint row = DRESS_AT + to * 4;
    facts[row] = uint4(uv[0], uv[1]);
    facts[row + 1] = uint4(uv[2], normal[0], normal[1]);
    facts[row + 2] = uint4(normal[2], tangent[0], tangent[1].x);
    facts[row + 3] = uint4(tangent[1].y, tangent[2], rest[0].w);
}
