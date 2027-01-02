#include "pass.slangh"
#include "water_lighting.slangh"
#include "veil.slangh"
#include "sea_waves.slangh"
#include "sea_detail.slangh"
#include "water_depth.slangh"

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
FRAGMENT_SAMPLED(WATER_DEPTH_MAP, scene_depth, 4);
FRAGMENT_SAMPLED(Sampler3D, air, 5);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, far_map, 6);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lights, 7);
#include "water.slangh"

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

float4 sea_color(float3 at, float3 n, float variance, float4 pos, float distance, float grain, float resolved, float depth_aa)
{
    float deep=WATER_DEPTH(scene_depth, pos.xy*frame.size.zw);
    float foam=0;
    float3 bottom=world_at(frame,pos.xy*frame.size.zw,max(deep,frame.lens.x/1000000));
    // Geometric path length is never shorter than the vertical depth, at any camera angle above water.
    float thickness=min(128*material.body.w,length(bottom-at));
    float water_depth=max(0,at.y-bottom.y);
    float aa=clamp(depth_aa,0.003,0.018);
    if (deep>0 && water_depth<0.32) {
        // Thin moving depth contours follow sand and object contacts instead of filling the shallow zone.
        float edge=1-smoothstep(0.003,0.01+aa*0.5,abs(water_depth-0.008));
        float band1=1-smoothstep(0.008,0.019+aa,abs(water_depth-0.11));
        float band2=1-smoothstep(0.01,0.024+aa,abs(water_depth-0.24));
        float lace=lerp(0.3,smoothstep(-0.06,0.18,grain),resolved);
        float floorlike=smoothstep(0.2,0.6,water_depth_normal(pos.xy*frame.size.zw,bottom).y);
        foam=(edge*1.8+(band1*0.28+band2*0.14)*floorlike)*lace;
        foam*=smoothstep(0,0.008,thickness)*smoothstep(2,10,material.body.z);
        foam=saturate(foam);
    }
    WaterMatter m=water_matter(material.color_rough,material.absorb_ior,material.glow_opaque,material.body.x,1);
    return water_color(m,at,n,variance,pos,distance,thickness,foam,1,0,true);
}

[shader("fragment")]
float4 liquid_sea_fs(SeaSeen i) : SV_Target
{
    float footprint = max(length(ddx(i.local)), length(ddy(i.local)));
    // Derivatives stay in uniform entry flow, including on WGSL. The distant analytic plane needs no foam derivative.
    float deep=WATER_DEPTH(scene_depth, i.pos.xy*frame.size.zw);
    float bottom_y=world_at(frame,i.pos.xy*frame.size.zw,max(deep,frame.lens.x/1000000)).y;
    float depth_aa=fwidth(max(0,i.at.y-bottom_y));
    float4 value = sea_at(sea, i.local, footprint);
    float4 detail = sea_detail(sea, i.local, footprint);
    return sea_color(i.at, normalize(float3(-value.y-detail.x, 1, -value.z-detail.y)), value.w+detail.z, i.pos, i.distance,detail.w,ripple_weight(footprint,sea.ripples[1].z),depth_aa);
}

float3 sea_ray(float2 uv)
{
    // Depth zero is a homogeneous direction. Avoid subtracting the eye from a near point at high coordinates.
    return mul(frame.from_clip, float4(uv.x*2-1, 1-uv.y*2, 0, 1)).xyz;
}

float4 sea_mean(float2 uv, float distance, float3 at)
{
    float3 view = normalize(frame.eye.xyz - at);
    float3 mirror = normalize(float3(-view.x, max(0.01, view.y), -view.z));
    // One prefiltered reflection, plus the same even sky and body scattering as the full water.
    float3 reflected = environment.SampleLevel(tile_place(mirror, 3), 0).rgb;
    float f0 = pow((material.absorb_ior.w - 1) / (material.absorb_ior.w + 1), 2);
    float fresnel = f0 + (1 - f0) * pow(1 - saturate(view.y), 5);
    float3 even = even_light(environment, float3(0,1,0));
    float3 above = even + frame.sun_light.rgb * max(0,-frame.sun_toward.y) * sun_left(frame,at) / PI;
    float3 body = material.color_rough.rgb * (even + above * (material.body.x * 0.7 * (1-fresnel)));
    float3 light = (reflected * fresnel + body) * frame.expose.x + material.glow_opaque.rgb * glow_shown(frame);
    float4 fog = veil_before(air, uv, distance);
    return float4(min(light * fog.a + fog.rgb, 60000), 1);
}

[shader("fragment")]
float4 liquid_sea_mean_fs(Cover i) : SV_Target
{
    float opaque_depth = WATER_DEPTH(scene_depth, i.uv);
    float3 ray = sea_ray(i.uv);
    if (abs(ray.y) < 1e-10) discard;
    float t = (sea.origin_level.z - frame.eye.y) / ray.y;
    if (t <= 0) discard;
    float3 at = frame.eye.xyz + ray * t;
    float2 local = at.xz - sea.origin_level.xy;
    if (max(abs(local.x), abs(local.y)) < SEA_REACH) discard;
    float4 clip = mul(frame.to_clip, float4(at, 1));
    float depth = clip.z / clip.w;
    if (depth <= 0 || opaque_depth > depth) discard;
    return sea_mean(i.uv, clip.w, at);
}

[shader("fragment")]
float4 liquid_sea_horizon_fs(Cover i) : SV_Target
{
    float opaque_depth=WATER_DEPTH(scene_depth, i.uv);
    if (opaque_depth>0) {
        float distance=view_distance(frame,opaque_depth);
        float3 ground=world_at(frame,i.uv,opaque_depth);
        float bound=material.body.y+0.25;
        if (distance<96 && abs(ground.y-sea.origin_level.z)<bound) {
            float2 local=ground.xz-sea.origin_level.xy;
            float level=sea_at(sea,local,0).x;
            // A stable wash band stays wet between crests; it is presentation, not an erosion simulation.
            float wet=1-smoothstep(0.03,0.2,ground.y-max(level,sea.origin_level.z+0.06));
            if (wet>0 && ground.y>=level) {
                float3 source=behind.SampleLevel(i.uv,0).rgb;
                float4 fog=veil_before(air,i.uv,distance);
                float3 local_light=max(0,(source-fog.rgb)/max(fog.a,0.05));
                float3 n=water_depth_normal(i.uv,ground);
                float3 view=normalize(frame.eye.xyz-ground);
                Surface film=surface_of(0,0,0.14,n,view,energy);
                float3 mirror=reflect(-view,n);
                mirror=normalize(float3(mirror.x,max(0.01,mirror.y),mirror.z));
                float3 film_light=light_direct(frame,shadows,shadow,far_map,lights,film,ground,n,distance);
                film_light+=reflect_around(film,even_light(environment,n),sharp_light(environment,mirror,film.roughness));
#ifdef SACK_WGSL
                float4 shown = float4(min((local_light*lerp(1,0.66,wet)+film_light*(wet*0.4*frame.expose.x))*fog.a+fog.rgb,60000),1);
                return lerp(float4(source,1), shown, sea.origin_level.w);
#else
                return float4(min((local_light*lerp(1,0.66,wet)+film_light*(wet*0.4*frame.expose.x))*fog.a+fog.rgb,60000),1);
#endif
            }
        }
    }
#ifdef SACK_WGSL
    float3 ray = sea_ray(i.uv);
#else
    float3 ray = world_at(frame, i.uv, 1) - frame.eye.xyz;
#endif
    // There is no far clipping plate. A ray meets the infinite mean plane or keeps the real sky.
    if (abs(ray.y) < 1e-10) discard;
    float t = (sea.origin_level.z - frame.eye.y) / ray.y;
    if (t <= 0) discard;
    float3 at = frame.eye.xyz + ray * t;
    float2 local = at.xz - sea.origin_level.xy;
    if (max(abs(local.x), abs(local.y)) < SEA_REACH) discard;
    float4 clip = mul(frame.to_clip, float4(at, 1));
    float depth = clip.z / clip.w;
    // Reversed depth: nearer opaque geometry hides the infinite plane without a depth attachment.
    if (depth<=0 || opaque_depth>depth) discard;
    float variance = 0;
    [loop] for (int k = 0; k < 12; k++) { float4 v = sea.waves[k]; variance += 0.5 * v.z * v.z * dot(v.xy, v.xy) * 0.5025; }
    [unroll] for (int k = 0; k < 2; k++) variance += 0.35 * sea.ripples[k].w * sea.ripples[k].w * 0.65 * 0.65;
#ifdef SACK_WGSL
    float4 shown = sea_color(at, float3(0,1,0), variance, float4(i.pos.xy, depth, 1), clip.w,0,0,0.01);
    return lerp(sea_mean(i.uv, clip.w, at), shown, sea.origin_level.w);
#else
    return sea_color(at, float3(0,1,0), variance, float4(i.pos.xy, depth, 1), clip.w,0,0,0.01);
#endif
}
