// What a see-through model sends to the eye, through the air before it.
#define MAPS 10
#define OWN_LIGHT 11     // the lamps, behind the materials
#include "model.slangh"
#include "veil.slangh"
FRAGMENT_SAMPLED(Sampler3D, air, 9);

[shader("fragment")]
float4 glass_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = shade(i, front, false);
    float4 v = veil_before(air, i.pos.xy * frame.size.zw, i.at.w);
    // What shines through a pane has the air of the whole way in it already.
    return float4(min((x.direct + x.around) * v.a + v.rgb * (1 - x.passes), 60000), x.alpha);
}
