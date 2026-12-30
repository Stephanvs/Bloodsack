// Empties a square of the shadow atlas: a triangle at the far end of its depth.
#include "sdl.slangh"
[shader("vertex")]
float4 wipe_vs(uint id : SV_VertexID) : SV_Position { return float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 1, 1); }
