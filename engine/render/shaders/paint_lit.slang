// `paint_fs` in the light of lamps. The ink of a flash, of a line and of an edge is as bright in the dark.
#include "flat_light.slangh"
#include "paint.slangh"

[shader("fragment")]
float4 paint_lit_fs(PaintOut i) : SV_Target
{
#ifdef SACK_WGSL
    PaintGrad grad = paint_grad(i);
#endif
    float lights = floor(i.shape.z / 16), way = floor((i.shape.z - 16 * lights) / 4);
    Painted p = painted(i PAINT_GRAD_ARG);
    float2 at = i.pos.xy;
    if (lit.whole > 0) at += to_middle(i.uv, i.size);
    if (lights > 0) p.own.rgb = without_bands(p.own.rgb * light_at(at), i.pos.xy);
    float4 c = laid(p, 1);
    return float4(c.rgb, way == 1 ? 0 : c.a);
}
