#include "pass.slangh"
FRAGMENT_FRAME;
struct Mine { float4 strength; };
FRAGMENT_UNIFORM(Mine, mine, 1);

[shader("fragment")]
float4 vignette_fs(Cover i) : SV_Target { float2 d = i.uv - 0.5; return 1 - mine.strength.x * 2 * dot(d, d); }
