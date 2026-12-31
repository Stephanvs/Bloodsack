#include "fog_light.slangh"

[shader("compute")]
[numthreads(4, 4, 4)]
void fog_light_cs(uint3 id : SV_DispatchThreadID) { light_cell(id); }
