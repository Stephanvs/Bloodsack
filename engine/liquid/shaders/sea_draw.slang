#include "pass.slangh"
#include "../../render/shaders/lighting.slangh"
#include "veil.slangh"
#include "sea_waves.slangh"
#include "sea_detail.slangh"

struct SeaMatter { float4 color_rough; float4 absorb_ior; float4 glow_opaque; float4 body; };
VERTEX_FRAME;
VERTEX_UNIFORM(SeaWaves, waves, 1);
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Shadows, shadows, 1);
FRAGMENT_UNIFORM(SeaWaves, sea, 2);
FRAGMENT_UNIFORM(SeaMatter, material, 3);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, shadow, 0);
FRAGMENT_SAMPLED(Sampler2D, environment, 1);
FRAGMENT_SAMPLED(Sampler2D, energy, 2);
FRAGMENT_SAMPLED(Sampler2D, behind, 3);
FRAGMENT_SAMPLED(Sampler2D, scene_depth, 4);
FRAGMENT_SAMPLED(Sampler3D, air, 5);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, far_map, 6);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lights, 7);

static const float SEA_REACH = 65536;
struct SeaSeen { float4 pos : SV_Position; float3 at : TEXCOORD0; float2 local : TEXCOORD1; float distance : TEXCOORD2; };

[shader("vertex")]
SeaSeen liquid_sea_vs(uint id : SV_VertexID)
{
    uint square = id / 6, corner = id % 6;
    uint ring = 0;
    uint2 cell;
    if (square < 4096) cell = uint2(square % 64, square / 64);
    else {
        square -= 4096;
        ring = square / 3072 + 1;
        uint q = square % 3072;
        if (q < 1024) cell = uint2(q % 64, q / 64);
        else if (q < 2048) {
            q -= 1024;
            cell = uint2(q % 32, 16 + q / 32);
            if (cell.x >= 16) cell.x += 32;
        } else { q -= 2048; cell = uint2(q % 64, 48 + q / 64); }
    }
    uint2 offsets[6] = { uint2(0,0), uint2(0,1), uint2(1,0), uint2(1,0), uint2(0,1), uint2(1,1) };
    float2 grid = float2(cell + offsets[corner]) - 32;
    float cell_size = 0.5 * exp2(float(ring));
    float morph = smoothstep(24, 32, max(abs(grid.x), abs(grid.y)));
    // At every outer edge the fine odd vertices collapse onto the next ring's even vertices.
    grid = lerp(grid, floor(grid * 0.5 + 0.5) * 2, morph);
    float2 local = grid * cell_size;
    float radius = max(abs(local.x), abs(local.y));
    float4 value = sea_at(waves, local, max(0.25, radius / 32));
    float3 at = float3(waves.origin_level.x + local.x, value.x, waves.origin_level.y + local.y);
    SeaSeen o;
    o.pos = mul(vframe.to_clip, float4(at, 1));
    o.at = at;
    o.local = local;
    o.distance = -mul(vframe.to_view, float4(at, 1)).z;
    return o;
}

[shader("vertex")]
Cover liquid_sea_horizon_vs(uint id : SV_VertexID)
{
    Cover o;
    o.uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(o.uv.x * 2 - 1, 1 - o.uv.y * 2, 0, 1);
    return o;
}

float4 sea_color(float3 at, float3 n, float variance, float4 pos, float distance)
{
    float3 view = normalize(frame.eye.xyz - at);
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));
    float roughness = sqrt(saturate(material.color_rough.w * material.color_rough.w + variance));
    Surface s = surface_of(0, 0, roughness, n, view, energy);
    float3 mirror = normalize(lerp(reflect(-view,n), n, roughness*roughness*0.5));
    // A downward reflected ray meets more water, not the environment's dark ground hemisphere.
    mirror = normalize(float3(mirror.x,max(0.01,mirror.y),mirror.z));
    float3 around = reflect_around(s,even_light(environment,n),sharp_light(environment,mirror,roughness));
    float3 lit = (light_direct(frame, shadows, shadow, far_map, lights, s, at, n, distance) + around) * frame.expose.x;
    float2 uv = pos.xy * frame.size.zw;
    float4 fog = veil_before(air, uv, distance);
    float deep = scene_depth.SampleLevel(uv, 0).r;
    float thickness = min(40, max(0, view_distance(frame, deep) - distance));
    float f0 = pow((material.absorb_ior.w - 1) / (material.absorb_ior.w + 1), 2);
    float fresnel = f0 + (1 - f0) * pow(1 - saturate(dot(n, view)), 5);
    float3 passes = exp(-material.absorb_ior.rgb * thickness) * (1 - fresnel);
    float3 screen_n = mul((float3x3)frame.to_view, n);
    float2 bent = saturate(uv + float2(screen_n.x, -screen_n.y) * min(0.02, thickness * 0.02) * (material.absorb_ior.w - 1));
    if (scene_depth.SampleLevel(bent, 0).r > pos.z) bent = uv;
    float3 back = behind.SampleLevel(bent, 0).rgb;
    float3 scattered = material.color_rough.rgb * (1 - passes) * even_light(environment, n) * frame.expose.x;
    if (material.glow_opaque.w > 0) return float4(min((lit + material.color_rough.rgb * even_light(environment, n) * frame.expose.x + material.glow_opaque.rgb * glow_shown(frame)) * fog.a + fog.rgb, 60000), 1);
    return float4(min((lit + scattered) * fog.a + fog.rgb * (1 - passes) + back * passes, 60000), 1);
}

[shader("fragment")]
float4 liquid_sea_fs(SeaSeen i) : SV_Target
{
    float footprint = max(length(ddx(i.local)), length(ddy(i.local)));
    float4 value = sea_at(sea, i.local, footprint);
    float3 detail = sea_detail(sea, i.local, footprint);
    return sea_color(i.at, normalize(float3(-value.y-detail.x, 1, -value.z-detail.y)), value.w+detail.z, i.pos, i.distance);
}

struct SeaHorizon { float4 color : SV_Target; float depth : SV_Depth; };
[shader("fragment")]
SeaHorizon liquid_sea_horizon_fs(Cover i)
{
    float3 ray = world_at(frame, i.uv, 1) - frame.eye.xyz;
    // There is no far clipping plate. A ray meets the infinite mean plane or keeps the real sky.
    if (abs(ray.y) < 1e-10) discard;
    float t = (sea.origin_level.z - frame.eye.y) / ray.y;
    if (t <= 0) discard;
    float3 at = frame.eye.xyz + ray * t;
    float2 local = at.xz - sea.origin_level.xy;
    if (max(abs(local.x), abs(local.y)) < SEA_REACH) discard;
    float4 clip = mul(frame.to_clip, float4(at, 1));
    float depth = clip.z / clip.w;
    float variance = 0;
    [loop] for (int k = 0; k < 12; k++) { float4 v = sea.waves[k]; variance += 0.5 * v.z * v.z * dot(v.xy, v.xy) * 0.5025; }
    [unroll] for (int k = 0; k < 2; k++) variance += 0.35 * sea.ripples[k].w * sea.ripples[k].w * 0.65 * 0.65;
    SeaHorizon o;
    o.depth = depth;
    o.color = sea_color(at, float3(0,1,0), variance, float4(i.pos.xy, depth, 1), clip.w);
    return o;
}
