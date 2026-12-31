// Adds what path tracing changes to the picture. `gpu.Blend.Add` multiplies with alpha, so that is 1.
#include "pass.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, over, 0);

[shader("fragment")]
float4 show_fs(Cover i) : SV_Target { return float4(over.SampleLevel(i.uv, 0).rgb, 1); }
