// What light does to solid and see-through models.
#include "lighting.slangh"

struct Material
{
    float4 base;
    float4 glow;        // emitted colour, and its strength
    float4 kind;        // metallic, roughness, normal scale, occlusion strength
    uint4 layers;       // texture layers, for a later pass that keeps textures in arrays
    float4 place;       // scale and offset of texture places
    float cutoff;
    uint mode;          // 0 solid, 1 cut out, 2 see-through
    uint flags;         // 1: ignores light
    uint batch;
};

FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Shadows, shadows, 1);
struct Part { uint material; uint3 unused; };
FRAGMENT_UNIFORM(Part, part, 2);

FRAGMENT_SAMPLED(Sampler2D, base_map, 0);
FRAGMENT_SAMPLED(Sampler2D, kind_map, 1);      // roughness in green, metallic in blue
FRAGMENT_SAMPLED(Sampler2D, normal_map, 2);
FRAGMENT_SAMPLED(Sampler2D, glow_map, 3);
FRAGMENT_SAMPLED(Sampler2D, occlusion_map, 4);
FRAGMENT_SAMPLED(Sampler2DArrayShadow, shadow, 5);
FRAGMENT_SAMPLED(Sampler2D, environment, 6);
FRAGMENT_SAMPLED(Sampler2D, energy, 7);
FRAGMENT_STORAGE(StructuredBuffer<Material>, materials, 8);
FRAGMENT_STORAGE(StructuredBuffer<Light>, lights, 9);

struct Seen
{
    float4 pos : SV_Position;
    float4 at : TEXCOORD0;
    float3 normal : TEXCOORD1;
    float4 tangent : TEXCOORD2;
    float2 uv : TEXCOORD3;
    float3 now : TEXCOORD4;
    float3 last : TEXCOORD5;
    float4 tint : TEXCOORD6;
    nointerpolation float key : TEXCOORD7;
};

struct Lit { float3 direct; float3 around; float alpha; Surface s; float open; };

Lit shade(Seen i, bool front, bool cut)
{
    Material m = materials[part.material];
    float2 uv = i.uv * m.place.xy + m.place.zw;
    float bias = frame.counts.y;
    float4 base = base_map.SampleBias(uv, bias) * m.base * i.tint;
    if (cut && base.a < m.cutoff) discard;
    float3 kind = kind_map.SampleBias(uv, bias).rgb;
    float3 bump = normal_map.SampleBias(uv, bias).rgb * 2 - 1;
    bump.xy *= m.kind.z;
    float3 flat_n = normalize(i.normal) * (front ? 1 : -1);
    float3 n = flat_n;
    float3 t = i.tangent.xyz - n * dot(n, i.tangent.xyz);
    if (dot(t, t) > 1e-8) {
        t = normalize(t);
        float3 b = cross(n, t) * i.tangent.w * (front ? 1 : -1);
        n = normalize(t * bump.x + b * bump.y + n * bump.z);
    }
    float3 view = normalize(frame.eye.xyz - i.at.xyz);
    // A normal map can turn a surface away from the eye that sees it.
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));
    Lit o;
    o.alpha = base.a;
    o.open = lerp(1, occlusion_map.SampleBias(uv, bias).r, m.kind.w);
    o.s = surface_of(base.rgb, saturate(m.kind.x * kind.b), m.kind.y * kind.g, n, view, energy);
    float3 glow = glow_map.SampleBias(uv, bias).rgb * m.glow.rgb * m.glow.a;
    if ((m.flags & 1) != 0) {
        // Shown as it was painted: the exposure comes out again.
        o.direct = base.rgb + glow * glow_shown(frame);
        o.around = 0;
        return o;
    }
    o.direct = light_direct(frame, shadows, shadow, lights, o.s, i.at.xyz, flat_n, i.at.w) * frame.expose.x + glow * glow_shown(frame);
    o.around = light_around(environment, o.s) * o.open * frame.expose.x;
    return o;
}

struct Out
{
    float4 hdr : SV_Target0;       // direct light and glow
    float4 ambient : SV_Target1;   // light from the surroundings, and the key of the thing in `a`
    float4 surface : SV_Target2;   // folded normal, roughness, occlusion of the material
    float4 albedo : SV_Target3;    // base colour and metallic
    float2 motion : SV_Target4;    // last place minus this one, in texture places
};

Out write(Seen i, Lit x)
{
    Out o;
    o.hdr = float4(min(x.direct, 60000), 1);
    o.ambient = float4(min(x.around, 60000), i.key);
    o.surface = float4(fold(x.s.normal), x.s.roughness, x.open);
    o.albedo = float4(x.s.base, x.s.metallic);
    float2 now = i.now.xy / i.now.z, last = i.last.xy / i.last.z;
    o.motion = (last - now) * float2(0.5, -0.5);
    return o;
}

[shader("fragment")]
Out solid_fs(Seen i, bool front : SV_IsFrontFace) { return write(i, shade(i, front, false)); }

[shader("fragment")]
Out cut_fs(Seen i, bool front : SV_IsFrontFace) { return write(i, shade(i, front, true)); }

[shader("fragment")]
float4 glass_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = shade(i, front, false);
    return float4(min(x.direct + x.around, 60000), x.alpha);
}
