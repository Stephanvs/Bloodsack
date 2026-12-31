// Puts the camera into the space of every instance, once per frame, so that every later pass decides
// from the same numbers. Then it starts the walk at the root of every instance.
#include "common.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_READ(StructuredBuffer<float4>, instances, 0);
COMPUTE_READ(StructuredBuffer<uint>, models, 1);
COMPUTE_READ(StructuredBuffer<float4>, joints, 2);
COMPUTE_WRITE(RWStructuredBuffer<float4>, inside, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, lists, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 2);

struct Pose { float3 x; float3 y; float3 z; float3 at; };

Pose pose_at(uint row)
{
    float4 x = instances[row], y = instances[row + 1], z = instances[row + 2];
    Pose p;
    p.x = x.xyz;
    p.y = y.xyz;
    p.z = z.xyz;
    p.at = float3(x.w, y.w, z.w);
    return p;
}

float3 onto(Pose p, float3 d) { return float3(sum3(p.x, d), sum3(p.y, d), sum3(p.z, d)); }

// `View.from_inside`.
Inside enter(Eye eye, Pose p, float back)
{
    precise float3 d = eye.at.xyz - p.at;
    precise float3 at = onto(p, d) * back;
    precise float4 sizes = float4(eye.forward.w, eye.at.w, eye.shape.x, eye.shape.y) * back;
    Inside v;
    v.eye = float4(at, sizes.x);
    v.right = float4(onto(p, eye.right.xyz), sizes.y);
    v.up = float4(onto(p, eye.up.xyz), sizes.z);
    v.forward = float4(onto(p, eye.forward.xyz), sizes.w);
    return v;
}

// From steps of the mesh to clip space, as four rows.
void project(uint at, Eye eye, Inside v, Pose p, float3 size, bool jitter)
{
    float3 d = p.at - eye.at.xyz;
    float4 x = float4(v.right.xyz * size, dot(eye.right.xyz, d));
    float4 y = float4(v.up.xyz * size, dot(eye.up.xyz, d));
    float4 z = float4(v.forward.xyz * size, dot(eye.forward.xyz, d));
    bool parallel = eye.reach.y != 0;
    float4 w = z * eye.depth.z + float4(0, 0, 0, eye.depth.w);
    float2 shift = jitter ? eye.picture.zw * float2(2, -2) / eye.picture.xy : 0;
    inside[at] = x / (parallel ? eye.shape.x : eye.right.w) + w * shift.x;
    inside[at + 1] = y / (parallel ? eye.shape.y : eye.up.w) + w * shift.y;
    inside[at + 2] = z * eye.depth.x + float4(0, 0, 0, eye.depth.y);
    inside[at + 3] = w;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void views_cs(uint3 id : SV_DispatchThreadID)
{
    uint i = id.x;
    if (i >= frame.count.x) return;
    uint row = i * INSTANCE_ROWS;
    float4 scale = instances[row + 6];
    uint model = asuint(instances[row + 7].x) * MODEL_WORDS;
    float4 more = instances[row + 8];
    if (!is_shown(frame, asuint(more.y))) return; // hidden or removed
    float step = more.x;

    uint at = i * INSIDE_ROWS;
    float4 stretch = instances[row + 10];
    float4 unstretch = instances[row + 11];
    uint joints_now = frame.more.z + asuint(stretch.w);
    Pose now = pose_at(row);
    Inside v = enter(frame.choice, now, scale.z);
    inside[at] = v.eye;
    inside[at + 1] = v.right;
    inside[at + 2] = v.up;
    inside[at + 3] = v.forward;
    project(at + 8, frame.now, enter(frame.now, now, scale.z), now, scale.x * step * stretch.xyz, true);
    // The sun looks at a thing where it is now.
    bool map = has(frame, IS_MAP);
    Pose then = map ? now : pose_at(row + 3);
    Inside b = enter(frame.before, then, map ? scale.z : scale.w);
    inside[at + 4] = b.eye;
    inside[at + 5] = b.right;
    inside[at + 6] = b.up;
    inside[at + 7] = b.forward;
    project(at + 12, frame.before, b, then, scale.y * step * stretch.xyz, false);
    precise float reach = frame.choice.reach.x * (1 / asfloat(tally[PRESSURE]));
    inside[at + 16] = float4(reach, step, more.y, scale.x);
    inside[at + 18] = float4(stretch.xyz, asfloat(joints_now));
    inside[at + 19] = float4(unstretch.xyz, asfloat(frame.more.w + asuint(stretch.w)));
    if ((asuint(more.y) & SKINNED) != 0) {
        // `posed_ball`. The spheres of the joints are behind the models.
        uint spheres = models[model + 7];
        uint count = asuint(unstretch.w);
        float longer = joints[joints_now].x;
        Hull h = no_hull();
        for (uint j = 0; j < count; j++) {
            Ball rest;
            uint s = spheres + j * 4;
            rest.center = float3(asfloat(models[s]), asfloat(models[s + 1]), asfloat(models[s + 2]));
            rest.radius = asfloat(models[s + 3]);
            if (rest.radius >= 0) grow(h, joints, joint_row(joints_now, j), rest, longer);
        }
        Ball whole = ball_of(h);
        inside[at + 17] = float4(whole.center, whole.radius);
    } else {
        // For `shown.slang`: the number of the renderer's own copy, and the first material of the mesh.
        inside[at + 17] = asfloat(uint4(asuint(more.z), models[model + 3], 0, 0));
    }

    // There are never more instances than ranges, so this list cannot overflow.
    uint slot;
    InterlockedAdd(tally[3], 1, slot);
    InterlockedMax(tally[1], slot / (8 * SIDE) + 1);
    lists[slot * 2] = i;
    lists[slot * 2 + 1] = models[model + 2] | (1u << 24);
}
