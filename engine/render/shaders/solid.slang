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
    uint4 more;        // first joint row now, first joint row last frame, flags, generation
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

Seen see(Instance x, Corner c, float3 here, float3 before, float3 normal, float3 tangent)
{
    Seen o;
    float3 at = move(x.now, here);
    o.pos = mul(vframe.to_clip, float4(at, 1));
    o.at = float4(at, o.pos.w);
    o.normal = turn(x.now, normal);
    o.tangent = float4(turn(x.now, tangent), c.tangent.w < 0 ? -1 : 1);
    o.uv = c.uv;
    o.now = mul(vframe.to_clip_now, float4(at, 1)).xyw;
    o.last = mul(vframe.to_clip_last, float4(move(x.last, before), 1)).xyw;
    o.tint = x.tint;
    o.key = key_of(x.ids);
    return o;
}

[shader("vertex")]
Seen rigid_vs(Corner c, uint id : TEXCOORD4) { return see(instances[id], c, c.pos, c.pos, unfold(c.normal), c.tangent.xyz); }

[shader("vertex")]
Seen bent_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint id : TEXCOORD6)
{
    Instance x = instances[id];
    float4 now[3], last[3];
    blend_joints(x.more.x, which, weights, now);
    blend_joints(x.more.y, which, weights, last);
    return see(x, c, move(now, c.pos), move(last, c.pos), turn(now, unfold(c.normal)), turn(now, c.tangent.xyz));
}

struct Dark { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Dark rigid_shadow_vs(Corner c, uint id : TEXCOORD4)
{
    Dark o;
    o.pos = mul(map.to_clip, float4(move(instances[id].now, c.pos), 1));
    o.uv = c.uv;
    return o;
}

[shader("vertex")]
Dark bent_shadow_vs(Corner c, uint4 which : TEXCOORD4, float4 weights : TEXCOORD5, uint id : TEXCOORD6)
{
    Instance x = instances[id];
    float4 now[3];
    blend_joints(x.more.x, which, weights, now);
    Dark o;
    o.pos = mul(map.to_clip, float4(move(x.now, move(now, c.pos)), 1));
    o.uv = c.uv;
    return o;
}
