#include "direct.slangh"

[shader("fragment")]
float4 direct_fs(Cover i) : SV_Target { return direct(i); }
