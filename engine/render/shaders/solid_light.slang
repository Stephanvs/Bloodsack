// Solid and see-through models under every lamp of the scene.
#include "model.slangh"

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
    o.ambient = float4(min(x.around, 60000), thing_of(i));
    o.surface = float4(fold(x.s.normal), x.s.roughness, x.open);
    o.albedo = float4(x.s.base, x.s.metallic);
    float2 now = i.now.xy / i.now.z, last = i.last.xy / i.last.z;
    o.motion = (last - now) * float2(0.5, -0.5);
    return o;
}

[shader("fragment")]
Out solid_fs(Seen i, bool front : SV_IsFrontFace) { return write(i, shade(i, front, false)); }

[shader("fragment")]
Out cut_fs(Seen i, bool front : SV_IsFrontFace)
{
    // A pixel is left out at the end, because its neighbours still need its texture places.
    Lit x = shade(i, front, true);
    if (leaves_out(i)) discard;
    return write(i, x);
}

// All light of a cut-out thing in one colour.
[shader("fragment")]
float4 whole_cut_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = shade(i, front, true);
    if (leaves_out(i)) discard;
    return float4(min(x.direct + x.around, 60000), 1);
}

// What a pane leaves of the light from behind it. `glass.slang` then adds what the pane itself sends.
[shader("fragment")]
float4 veil_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = look(i, front, false);
    return float4(lerp(1, x.passes, x.alpha), 1);
}

// The same for a solid one.
[shader("fragment")]
float4 whole_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = shade(i, front, false);
    return float4(min(x.direct + x.around, 60000), 1);
}
