// See-through models under the lamps that reach them, when a layer has made `World.lists`.
#define LAMP_LISTS
#include "model.slangh"

[shader("fragment")]
float4 glass_lists_fs(Seen i, bool front : SV_IsFrontFace) : SV_Target
{
    Lit x = shade(i, front, false);
    return float4(min(x.direct + x.around, 60000), x.alpha);
}
