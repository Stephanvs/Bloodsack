// Solid models: one shader for all of them, with or without joints, and the same for their shadows.
#include "surface.slangh"
#include "shadow.slangh"
#include "sky.slangh"

struct Instance
{
    float4 now[3];     // rows: model to world
    float4 last[3];    // the same one frame ago
    float4 ball;       // a sphere around it in the world
    uint4 ids;         // model, material override, and the key in two halves
    uint4 more;        // first joint row now, first joint row last frame, flags (1: not there last frame, 2: mirrored), generation
    float4 tint;
};

VERTEX_FRAME;
struct Light4x4 { float4x4 to_clip; };
VERTEX_UNIFORM(Light4x4, map, 1);
VERTEX_STORAGE(StructuredBuffer<Instance>, instances, 0);
VERTEX_STORAGE(StructuredBuffer<float4>, joints, 1);

struct Corner
{
    float3 pos : TEXCOORD0;
    float2 uv : TEXCOORD1;
    float2 normal : TEXCOORD2;   // folded
    float4 tangent : TEXCOORD3;
};

struct Bend { float3 pos; float3 normal; float3 tangent; };

float3 move(float4 rows[3], float3 p) { return float3(dot(rows[0], float4(p, 1)), dot(rows[1], float4(p, 1)), dot(rows[2], float4(p, 1))); }
float3 turn(float4 rows[3], float3 v) { return float3(dot(rows[0].xyz, v), dot(rows[1].xyz, v), dot(rows[2].xyz, v)); }

// The same for a normal. A flattened ball has steeper sides than its normals say, so an axis counts by the area that the
// two others span. That holds for a thing without any thickness too. `hand` is -1 for a mirrored thing, and 1 otherwise.
float3 turn_normal(float4 rows[3], float3 n, float hand)
{
    float3 a = float3(rows[0].x, rows[1].x, rows[2].x), b = float3(rows[0].y, rows[1].y, rows[2].y), c = float3(rows[0].z, rows[1].z, rows[2].z);
    float longest = max(dot(a, a), max(dot(b, b), dot(c, c)));
    float whole = 1 / sqrt(max(longest, 1e-30));
    a *= whole;
    b *= whole;
    c *= whole;
    float3 bc = cross(b, c), ca = cross(c, a), ab = cross(a, b);
    float3 o = bc * n.x + ca * n.y + ab * n.z;
    // The rim of a ball that is as flat as a sheet of paper has no side of its own. It gets the side of the sheet.
    if (dot(o, o) < 1e-20) o = bc + ca + ab;
    return o * (hand / sqrt(max(dot(o, o), 1e-30)));
}

void blend_joints(uint first, uint4 which, float4 weights, out float4 rows[3])
{
    weights /= max(dot(weights, 1), 0.0001);
    for (uint r = 0; r < 3; r++) {
        rows[r] = 0;
        for (uint k = 0; k < 4; k++) rows[r] += joints[first + which[k] * 3 + r] * weights[k];
    }
}

struct Seen
{
    float4 pos : SV_Position;
    float4 at : TEXCOORD0;       // world, and metres along the view
    float3 normal : TEXCOORD1;
    float4 tangent : TEXCOORD2;
    float2 uv : TEXCOORD3;
    float3 now : TEXCOORD4;      // clip x, y and w without jitter
    float3 last : TEXCOORD5;
    float4 tint : TEXCOORD6;
    nointerpolation float key : TEXCOORD7;
};

// A number from 1 to 1023 for the thing a pixel shows, the same each frame, so a pass with a history can
// tell one thing from another. Two things share one now and then.
float key_of(uint4 ids)
{
    uint h = ids.z * 0x9E3779B1u ^ ids.w * 0x85EBCA77u ^ ids.x * 0xC2B2AE3Du;
    return float((h ^ h >> 15) % 1023 + 1);
}

// An entry of `World.visible` is the place of a copy in its lower 24 bits. The bits above say how far a copy is on its way from
// one version of its model to another: `leaves_out` in `model.slangh` knows what they mean.
Instance copy_of(uint id) { return instances[id & 0xFFFFFF]; }

Seen see(uint id, Instance x, Corner c, float3 here, float3 before, float3 normal, float3 tangent)
{
    Seen o;
    float3 at = move(x.now, here);
    o.pos = mul(vframe.to_clip, float4(at, 1));
    o.at = float4(at, o.pos.w);
    float hand = (x.more.z & 2) != 0 ? -1 : 1;
    o.normal = turn_normal(x.now, normal, hand);
    o.tangent = float4(turn(x.now, tangent), c.tangent.w < 0 ? -hand : hand);
    o.uv = c.uv;
    o.now = mul(vframe.to_clip_now, float4(at, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(move(x.last, before), 1)).xyw;
    // What was not there a frame ago comes from far outside of the picture, where no pass takes any light from.
    if ((x.more.z & 1) != 0) o.last = float3(o.now.xy + 16 * o.now.z, o.now.z);
    o.tint = x.tint;
    // A float holds whole numbers up to 2^24, and this is below 2^15.
    o.key = key_of(x.ids) + 1024 * float(id >> 24);
    return o;
}

[shader("vertex")]
Seen rigid_vs(Corner c, uint id : TEXCOORD4) { return see(id, copy_of(id), c, c.pos, c.pos, unfold(c.normal), c.tangent.xyz); }

[shader("vertex")]
Seen bent_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint id : TEXCOORD6)
{
    Instance x = copy_of(id);
    float4 now[3], last[3];
    blend_joints(x.more.x, which, weights, now);
    blend_joints(x.more.y, which, weights, last);
    return see(id, x, c, move(now, c.pos), move(last, c.pos), turn(now, unfold(c.normal)), turn(now, c.tangent.xyz));
}

struct Dark { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Dark rigid_shadow_vs(Corner c, uint id : TEXCOORD4)
{
    Dark o;
    o.pos = mul(map.to_clip, float4(move(copy_of(id).now, c.pos), 1));
    o.uv = c.uv;
    return o;
}

[shader("vertex")]
Dark bent_shadow_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint id : TEXCOORD6)
{
    Instance x = copy_of(id);
    float4 now[3];
    blend_joints(x.more.x, which, weights, now);
    Dark o;
    o.pos = mul(map.to_clip, float4(move(x.now, move(now, c.pos)), 1));
    o.uv = c.uv;
    return o;
}
