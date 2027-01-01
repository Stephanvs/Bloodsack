// The optional scene path adds only its raw, local source validation map.
#define LENS_SCENE_HISTORY
#include "mirror_history.slangh"
[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_scene_history_cs(uint3 id : SV_DispatchThreadID) { reflection_history(id); }
