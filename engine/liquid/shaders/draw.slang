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
    float4 effects; // mobility, active impacts, active body footprints, body scattering
    float4 impacts[8]; // landing XZ, radius, strength
    float4 wakes[16]; // centre XZ, box half sizes
    float4 motion[16]; // velocity XZ, velocity Y, activity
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

struct Seen { float4 pos : SV_Position; float3 at : TEXCOORD0; float3 normal : TEXCOORD1; float distance : TEXCOORD2; float tube : TEXCOORD3; float progress : TEXCOORD4; };
#ifdef SACK_WGSL
// Keep helper values free of IO semantics. Slang otherwise gives their unused fields duplicate locations in shadow entries.
struct LiquidPoint { float4 pos; float3 at; float3 normal; float distance; float tube; float progress; };
Seen liquid_seen(LiquidPoint p) { Seen o; o.pos = p.pos; o.at = p.at; o.normal = p.normal; o.distance = p.distance; o.tube = p.tube; o.progress = p.progress; return o; }
#define LIQUID_POINT LiquidPoint
#define LIQUID_SEEN(p) liquid_seen(p)
#else
#define LIQUID_POINT Seen
#define LIQUID_SEEN(p) p
#endif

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
LIQUID_POINT from_point(float3 p, float3 n, float tube, float progress)
{
    LIQUID_POINT o;
    o.pos = mul(vframe.to_clip, float4(p, 1));
    o.at = p;
    o.normal = n;
    o.distance = -mul(vframe.to_view, float4(p, 1)).z;
    o.tube = tube;
    o.progress = progress;
    return o;
}
LIQUID_POINT grid_point(uint vertex)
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
    return from_point(float3(xz.x, height(p.x, p.y), xz.y), normalize(float3(-dx, 1, -dz)), 0, 0);
}
LIQUID_POINT stream_point(uint vertex)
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
    float progress = t / max(end, 0.0001);
    // Surface tension keeps the body continuous; thin water gathers into small beads below the mouth.
    float breakup = look.effects.x * progress * progress;
    radius *= 1 + breakup * 0.16 * sin(t * 85 - vframe.eye.w * 26);
    centre += sideward * (breakup * 0.008 * sin(t * 47 - vframe.eye.w * 17));
    return from_point(centre + normal * radius, normal, radius * 2, progress);
}

float random_cell(int2 p)
{
    uint h = asuint(p.x) * 1597334677u ^ asuint(p.y) * 3812015801u;
    h = (h ^ (h >> 16)) * 2246822519u;
    return float((h ^ (h >> 13)) & 65535u) / 65535;
}
float noise_at(float2 p)
{
    int2 cell = int2(floor(p));
    float2 f = frac(p);
    f = f * f * (3 - 2 * f);
    return lerp(lerp(random_cell(cell), random_cell(cell + int2(1,0)), f.x),
                lerp(random_cell(cell + int2(0,1)), random_cell(cell + int2(1,1)), f.x), f.y);
}
float flecks(float2 p, float seconds)
{
    float patch = noise_at(p * 8 + float2(seconds * 0.2, -seconds * 0.13));
    patch = patch * 0.7 + noise_at(p * 19 - seconds * 0.1) * 0.3;
    return smoothstep(0.25, 0.65, patch);
}

// Small slopes make the surface readable without changing the authoritative surface or the 2 cm body limit.
float2 surface_detail(float3 at, out float foam, out float heat)
{
    float t = frame.eye.w;
    float mobile = material.effects.x;
    float2 p = at.xz;
    float warp = noise_at(p * 0.8 + t * 0.025) * 5;
    float2 slope = mobile * (float2(0.012, 0.008) * cos(dot(p, float2(17, 11)) + warp - t * 2.3)
                           + float2(-0.009, 0.006) * cos(dot(p, float2(-23, 16)) - warp * 1.7 - t * 3.7)
                           + float2(0.005, -0.011) * cos(dot(p, float2(8, -29)) + warp * 0.7 - t * 4.1));
    foam = 0;
    heat = 0;
    [loop] for (uint k = 0; k < uint(material.effects.y); k++) {
        float4 a = material.impacts[k];
        float2 delta = p - a.xy;
        float r = length(delta);
        float2 radial = delta / max(r, 0.001);
        float envelope = exp(-r * 1.65) * smoothstep(0, 0.09, r);
        slope += radial * (0.18 * mobile * a.w * envelope * sin(r * 27 - t * 14));
        float churn = exp(-dot(delta, delta) / max(a.z * a.z * 3, 0.001));
        float irregular = noise_at(p * 6 + t * 0.1);
        float ring = (r - a.z * (1.7 + irregular * 0.5)) / max(0.045, a.z * 0.45);
        float patch = flecks(p, t);
        foam = max(foam, a.w * mobile * (churn * patch * 0.45 + exp(-ring * ring) * patch * 0.85));
        heat = max(heat, a.w * exp(-r * 4));
    }
    [loop] for (uint k = 0; k < uint(material.effects.z); k++) {
        float4 b = material.wakes[k];
        float2 delta = p - b.xy;
        float2 q = abs(delta) - b.zw;
        float edge = length(max(q, 0)) + min(max(q.x, q.y), 0);
        float strength = material.motion[k].w;
        float wake = exp(-max(edge, 0) * 4) * smoothstep(-0.05, 0.04, edge);
        slope += delta / max(length(delta), 0.001) * (mobile * strength * wake * 0.18 * sin(edge * 30 - t * 12));
        float line = exp(-abs(edge - 0.045) * 17) * strength * mobile;
        foam = max(foam, line * (0.4 + flecks(p, t) * 0.6));
        heat = max(heat, exp(-abs(edge) * 9) * (0.25 + strength * 0.75));
    }
    return slope;
}
[shader("vertex")]
Seen liquid_vs(uint id : SV_VertexID) { return LIQUID_SEEN(grid_point(id)); }
[shader("vertex")]
Seen liquid_stream_vs(uint id : SV_VertexID) { return LIQUID_SEEN(stream_point(id)); }
[shader("vertex")]
float4 liquid_shadow_vs(uint id : SV_VertexID) : SV_Position { return mul(shadow_clip, float4(grid_point(id).at, 1)); }
[shader("vertex")]
float4 liquid_stream_shadow_vs(uint id : SV_VertexID) : SV_Position { return mul(shadow_clip, float4(stream_point(id).at, 1)); }
[shader("fragment")]
float4 liquid_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    float3 n = normalize(i.normal) * (front ? 1 : -1);
    float foam = 0;
    float heat = 0;
    if (i.tube <= 0) {
        float2 slope = surface_detail(i.at, foam, heat);
        n = normalize(n + float3(slope.x, 0, slope.y));
    } else {
        n = normalize(n + material.effects.x * 0.06 * float3(sin(i.at.y * 67 - frame.eye.w * 24), 0, cos(i.at.y * 53 - frame.eye.w * 19)));
        foam = material.effects.x * smoothstep(0.35, 1, i.progress) * 0.12;
    }
    foam = saturate(foam);
    float3 view = normalize(frame.eye.xyz - i.at);
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));
    bool opaque = material.glow_opaque.w > 0;
    float3 base = lerp(opaque ? material.color_rough.rgb : 0, float3(0.82, 0.9, 0.86), foam);
    Surface s = surface_of(base, 0, lerp(material.color_rough.w, 0.5, foam), n, view, energy);
    float3 lit = (light_direct(frame, shadows, shadow, far_map, lights, s, i.at, n, i.distance) + light_around(environment, s)) * frame.expose.x;
    float hot = 1;
    if (i.tube <= 0 && any(material.glow_opaque.rgb > 0)) {
        float2 p = i.at.xz;
        float2 warp = float2(noise_at(p * 0.65), noise_at(p * 0.65 + 11)) * 1.7;
        float body = noise_at(p * 2.3 + warp + frame.eye.w * 0.008);
        float width = 0.012 + noise_at(p * 1.1 + 4) * 0.023;
        float cracks = 1 - smoothstep(width, width + 0.018, abs(body - 0.5));
        float fine = 1 - smoothstep(0.005, 0.012, abs(noise_at(p * 6.7 + warp * 2) - 0.5));
        hot = 0.0012 + cracks * (0.55 + noise_at(p * 3.1) * 0.8) + fine * 0.04 + heat * 0.6;
    }
    lit += material.glow_opaque.rgb * hot * glow_shown(frame);
    float2 uv = i.pos.xy * frame.size.zw;
    float4 fog = veil_before(air, uv, i.distance);
    if (opaque) return float4(min(lit * fog.a + fog.rgb, 60000), 1);
    float deep = scene_depth.SampleLevel(uv, 0).r;
    float thickness = i.tube > 0 ? i.tube : min(10, max(0, view_distance(frame, deep) - i.distance));
    float f0 = pow((material.absorb_ior.w - 1) / (material.absorb_ior.w + 1), 2);
    float fresnel = f0 + (1 - f0) * pow(1 - saturate(dot(n, view)), 5);
    float3 passes = exp(-material.absorb_ior.rgb * thickness) * (1 - fresnel) * (1 - foam);
    float3 screen_n = mul((float3x3)frame.to_view, n);
    float bend = i.tube > 0 ? min(0.025, thickness * 0.6) : min(0.02, thickness * 0.02);
    float2 offset = float2(screen_n.x, -screen_n.y) * bend * (material.absorb_ior.w - 1);
    // Refraction cannot pull a nearer opaque object across the liquid's silhouette.
    float2 bent = saturate(uv + offset);
    if (scene_depth.SampleLevel(bent, 0).r > i.pos.z) bent = uv;
    float3 back = behind.SampleLevel(bent, 0).rgb;
    float3 scattered = material.color_rough.rgb * (1 - passes) * (1 - foam) * even_light(environment, n) * frame.expose.x;
    // A thick translucent liquid has a lit body even when the floor is in shadow. Transmission
    // still carries the floor, while depth builds the material's own colour under the surface.
    float body = material.effects.w;
    float3 from_above = even_light(environment, float3(0, 1, 0));
    from_above += frame.sun_light.rgb * max(0, -frame.sun_toward.y) * sun_left(frame, i.at) / PI;
    scattered += material.color_rough.rgb * (1 - exp(-thickness * 2.2)) * from_above
               * (body * 0.7 * (1 - fresnel) * (1 - foam) * frame.expose.x);
    passes *= exp(-body * thickness * 0.35);
    if (i.tube > 0) {
        // Aerated edges scatter skylight as well as reflecting a narrow sun highlight.
        float rim = pow(1 - saturate(dot(n, view)), 2);
        lit += even_light(environment, float3(0, 1, 0)) * (0.05 + rim * 0.25) * material.effects.x * frame.expose.x;
    }
    return float4(min((lit + scattered) * fog.a + fog.rgb * (1 - passes) + back * passes, 60000), 1);
}
