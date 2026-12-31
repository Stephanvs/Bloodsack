// For scenes with glass, and with more lamps than shadow maps.
#define RAYS
#define PANES
#include "direct.slangh"

[shader("fragment")]
float4 direct_rays_panes_fs(Cover i) : SV_Target { return direct(i); }
