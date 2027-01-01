#include "mirror_history.slangh"
[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_cs(uint3 id : SV_DispatchThreadID) { reflection_history(id); }
