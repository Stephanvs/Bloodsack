// The same solid surfaces and light in two passes for the core WebGPU colour budget.
#include "model.slangh"

struct LightOutput { float4 hdr : SV_Target0; float4 ambient : SV_Target1; };
struct SurfaceOutput { float4 surface : SV_Target0; float4 albedo : SV_Target1; float2 motion : SV_Target2; };

LightOutput light_output(Seen i, Lit x)
{
    LightOutput o;
    o.hdr = float4(min(x.direct, 60000), 1);
    o.ambient = float4(min(x.around, 60000), thing_of(i));
    return o;
}
SurfaceOutput surface_output(Seen i, Lit x)
{
    SurfaceOutput o;
    o.surface = float4(fold(x.s.normal), x.s.roughness, x.open);
    o.albedo = float4(x.s.base, x.s.metallic);
    o.motion = (i.last.xy / i.last.z - i.now.xy / i.now.z) * float2(0.5, -0.5);
    return o;
}
[shader("fragment")]
LightOutput lit_solid_fs(Seen i, bool front : SV_IsFrontFace) { return light_output(i, shade(i, front, false)); }
[shader("fragment")]
LightOutput lit_cut_fs(Seen i, bool front : SV_IsFrontFace)
{
    Lit x = shade(i, front, true);
    if (leaves_out(i)) discard;
    return light_output(i, x);
}
[shader("fragment")]
SurfaceOutput surface_solid_fs(Seen i, bool front : SV_IsFrontFace) { return surface_output(i, look(i, front, false)); }
[shader("fragment")]
SurfaceOutput surface_cut_fs(Seen i, bool front : SV_IsFrontFace)
{
    Lit x = look(i, front, true);
    if (leaves_out(i)) discard;
    return surface_output(i, x);
}
