// For scenes with more lamps than shadow maps.
#define RAYS
#include "direct.slangh"

[shader("fragment")]
float4 direct_rays_fs(Cover i) : SV_Target { return direct(i); }
