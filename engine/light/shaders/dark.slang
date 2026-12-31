// Black for a draw that multiplies: it empties the light of a texture and leaves its alpha, which belongs to
// another pass.
#include "pass.slangh"
struct Out { float4 light : SV_Target0; float4 mirrored : SV_Target1; };

[shader("fragment")]
Out dark_fs(Cover i)
{
    Out o = { float4(i.uv * 0, 0, 0), 0 };
    return o;
}
