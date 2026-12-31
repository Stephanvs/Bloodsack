// The same for a renderer that has sorted its lamps and drawn their shadow maps.
#define LISTED
#include "fog_light.slangh"

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_listed_cs(uint3 id : SV_DispatchThreadID) { light_cell(id); }
