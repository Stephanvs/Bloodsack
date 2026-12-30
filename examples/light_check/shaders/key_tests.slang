// Fills `ambient` with a light that must go and an alpha that must stay.
#include "pass.slangh"
[shader("fragment")]
float4 key_fs(Cover i) : SV_Target { return float4(50, 50, 50, 7 + i.uv.x * 0); }
