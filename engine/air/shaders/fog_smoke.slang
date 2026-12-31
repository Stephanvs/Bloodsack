// Smoke uses the same scattering law as its far cards; mist keeps its usual light.
#define VOLUME_SMOKE
#include "fog_light.slangh"

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_smoke_cs(uint3 id : SV_DispatchThreadID) { light_cell(id); }
