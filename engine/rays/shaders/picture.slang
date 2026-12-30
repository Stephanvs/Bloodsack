// Draws one mip of a picture into its place in an array where all pictures have one size.
#include "pass.slangh"

struct Mine { float4 mip; };
FRAGMENT_UNIFORM(Mine, mine, 0);
FRAGMENT_SAMPLED(Sampler2D, picture, 0);

[shader("fragment")]
float4 picture_fs(Cover i) : SV_Target { return picture.SampleLevel(i.uv, mine.mip.x); }
