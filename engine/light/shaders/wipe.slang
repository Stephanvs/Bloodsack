// Empties a square of the shadow atlas: a triangle at the far end of its depth. A second one at the near end closes a side that
// the lamp does not shine into. Should the lamp turn there before a new map is drawn, it is dark and not open.
#include "sdl.slangh"
[shader("vertex")]
float4 wipe_vs(uint id : SV_VertexID, uint which : SV_InstanceID) : SV_Position { return float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, which == 0 ? 1 : 0, 1); }
