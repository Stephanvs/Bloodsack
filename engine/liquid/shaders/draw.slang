#include "pass.slangh"
#include "../../render/shaders/lighting.slangh"
#include "veil.slangh"
struct Look {
    float4 floor_level;
    float4 size_cells;
    float4 color_rough;
    float4 absorb_ior;
    float4 glow_opaque;
    float4 mouth;
    float4 velocity_age;
    float4 still[16];
};
VERTEX_FRAME;
VERTEX_UNIFORM(Look, look, 1);
VERTEX_UNIFORM(float4x4, shadow_clip, 2);
VERTEX_STORAGE(StructuredBuffer<float4>, water, 0);
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Shadows, shadows, 1);
FRAGMENT_UNIFORM(Look, material, 2);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, shadow, 0);
FRAGMENT_SAMPLED(Sampler2D, environment, 1);
FRAGMENT_SAMPLED(Sampler2D, energy, 2);
FRAGMENT_SAMPLED(Sampler2D, behind, 3);
FRAGMENT_SAMPLED(Sampler2D, scene_depth, 4);
FRAGMENT_SAMPLED(Sampler3D, air, 5);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, far_map, 6);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lights, 7);

struct Seen { float4 pos : SV_Position; float3 at : TEXCOORD0; float3 normal : TEXCOORD1; float distance : TEXCOORD2; float tube : TEXCOORD3; };
float height(uint x, uint z)
{
    float h = water[z * uint(look.size_cells.z) + x].x + look.floor_level.y;
    float2 at = look.floor_level.xz + (float2(x, z) / (look.size_cells.zw - 1) - 0.5) * look.size_cells.xy;
    [unroll] for (uint k = 0; k < 16; k++) {
        float4 b = look.still[k];
        if (b.z <= 0) continue;
        float near = 1 - saturate((length((at - b.xy) / b.zw) - 1) * 2);
        h = lerp(h, look.floor_level.w + clamp(h - look.floor_level.w, -0.02, 0.02), near);
    }
    return h;
}
Seen from_point(float3 p, float3 n, float tube)
{
    Seen o;
    o.pos = mul(vframe.to_clip, float4(p, 1));
    o.at = p;
    o.normal = n;
    o.distance = -mul(vframe.to_view, float4(p, 1)).z;
    o.tube = tube;
    return o;
}
Seen grid_point(uint vertex)
{
    uint nx = uint(look.size_cells.z), nz = uint(look.size_cells.w);
    uint square = vertex / 6, corner = vertex % 6;
    uint2 offsets[6] = { uint2(0,0), uint2(0,1), uint2(1,0), uint2(1,0), uint2(0,1), uint2(1,1) };
    uint2 p = uint2(square % (nx - 1), square / (nx - 1)) + offsets[corner];
    float2 step = look.size_cells.xy / (look.size_cells.zw - 1);
    uint left = p.x > 0 ? p.x - 1 : p.x, right = min(p.x + 1, nx - 1);
    uint back = p.y > 0 ? p.y - 1 : p.y, front = min(p.y + 1, nz - 1);
    float dx = (height(right, p.y) - height(left, p.y)) / (step.x * max(right - left, 1u));
    float dz = (height(p.x, front) - height(p.x, back)) / (step.y * max(front - back, 1u));
    float2 xz = look.floor_level.xz + (float2(p) / (look.size_cells.zw - 1) - 0.5) * look.size_cells.xy;
    return from_point(float3(xz.x, height(p.x, p.y), xz.y), normalize(float3(-dx, 1, -dz)), 0);
}
Seen stream_point(uint vertex)
{
    uint face = vertex / 6, corner = vertex % 6;
    uint ring = face / 12, side = face % 12;
    uint2 offsets[6] = { uint2(0,0), uint2(1,0), uint2(0,1), uint2(0,1), uint2(1,0), uint2(1,1) };
    uint2 p = uint2(ring, side) + offsets[corner];
    uint nx = uint(look.size_cells.z), nz = uint(look.size_cells.w);
    float2 cell = (look.mouth.xz - look.floor_level.xz) / look.size_cells.xy + 0.5;
    uint2 where = uint2(saturate(cell) * (look.size_cells.zw - 1));
    float bottom = height(min(where.x, nx - 1), min(where.y, nz - 1));
    float fall = max(0, look.mouth.y - bottom);
    float end = (look.velocity_age.y + sqrt(look.velocity_age.y * look.velocity_age.y + 19.62 * fall)) / 9.81;
    float t = min(end, look.velocity_age.w) * p.x / 24.0;
    float3 speed = look.velocity_age.xyz + float3(0, -9.81 * t, 0);
    float3 tangent = normalize(speed + float3(0, -0.0001, 0));
    float3 sideward = normalize(cross(tangent, abs(tangent.z) < 0.9 ? float3(0,0,1) : float3(1,0,0)));
    float3 upward = normalize(cross(sideward, tangent));
    float angle = p.y / 12.0 * 2 * PI;
    float3 normal = sideward * cos(angle) + upward * sin(angle);
    float radius = look.mouth.w * sqrt(max(length(look.velocity_age.xyz), 0.5) / max(length(speed), 0.5));
    float3 centre = look.mouth.xyz + look.velocity_age.xyz * t + float3(0, -4.905 * t * t, 0);
    return from_point(centre + normal * radius, normal, radius * 2);
}
[shader("vertex")]
Seen liquid_vs(uint id : SV_VertexID) { return grid_point(id); }
[shader("vertex")]
Seen liquid_stream_vs(uint id : SV_VertexID) { return stream_point(id); }
[shader("vertex")]
float4 liquid_shadow_vs(uint id : SV_VertexID) : SV_Position { return mul(shadow_clip, float4(grid_point(id).at, 1)); }
[shader("vertex")]
float4 liquid_stream_shadow_vs(uint id : SV_VertexID) : SV_Position { return mul(shadow_clip, float4(stream_point(id).at, 1)); }
[shader("fragment")]
float4 liquid_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    float3 n = normalize(i.normal) * (front ? 1 : -1);
    float3 view = normalize(frame.eye.xyz - i.at);
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));
    bool opaque = material.glow_opaque.w > 0;
    Surface s = surface_of(opaque ? material.color_rough.rgb : 0, 0, material.color_rough.w, n, view, energy);
    float3 lit = (light_direct(frame, shadows, shadow, far_map, lights, s, i.at, n, i.distance) + light_around(environment, s)) * frame.expose.x;
    lit += material.glow_opaque.rgb * glow_shown(frame);
    float2 uv = i.pos.xy * frame.size.zw;
    float4 fog = veil_before(air, uv, i.distance);
    if (opaque) return float4(min(lit * fog.a + fog.rgb, 60000), 1);
    float deep = scene_depth.SampleLevel(uv, 0).r;
    float thickness = i.tube > 0 ? i.tube : min(10, max(0, view_distance(frame, deep) - i.distance));
    float f0 = pow((material.absorb_ior.w - 1) / (material.absorb_ior.w + 1), 2);
    float fresnel = f0 + (1 - f0) * pow(1 - saturate(dot(n, view)), 5);
    float3 passes = exp(-material.absorb_ior.rgb * thickness) * (1 - fresnel);
    float3 screen_n = mul((float3x3)frame.to_view, n);
    float2 offset = float2(screen_n.x, -screen_n.y) * min(0.015, thickness * 0.004) * (material.absorb_ior.w - 1);
    // Refraction cannot pull a nearer opaque object across the liquid's silhouette.
    float2 bent = saturate(uv + offset);
    if (scene_depth.SampleLevel(bent, 0).r > i.pos.z) bent = uv;
    float3 back = behind.SampleLevel(bent, 0).rgb;
    float3 scattered = material.color_rough.rgb * (1 - passes) * even_light(environment, n) * frame.expose.x;
    return float4(min((lit + scattered) * fog.a + fog.rgb * (1 - passes) + back * passes, 60000), 1);
}
