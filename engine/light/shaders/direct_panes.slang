// For scenes with glass.
#define PANES
#include "direct.slangh"

[shader("fragment")]
float4 direct_panes_fs(Cover i) : SV_Target { return direct(i); }
