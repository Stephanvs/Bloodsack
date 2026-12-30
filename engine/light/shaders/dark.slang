// Black for a draw that multiplies: it empties the light of a texture and leaves its alpha, which belongs to
// another pass.
#include "pass.slangh"
[shader("fragment")]
float4 dark_fs(Cover i) : SV_Target { return float4(i.uv * 0, 0, 0); }
