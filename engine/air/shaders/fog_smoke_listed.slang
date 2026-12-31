// The same with the frame's lamp lists and shadows.
#define LISTED
#define VOLUME_SMOKE
#include "fog_light.slangh"

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_smoke_listed_cs(uint3 id : SV_DispatchThreadID) { light_cell(id); }
