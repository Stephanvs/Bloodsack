#include "depth.slangh"
#include "output.slangh"
// The fastest motion in each square of 16 pixels, in places of the picture for the time the shutter is open.
#include "pass.slangh"
#include "color.slangh"
COMPUTE_FRAME;
struct Mine { float4 shutter; };    // the open share of a frame, the longest streak as a share of the height, and the size of `speed`
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, motion, 0);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 1);
COMPUTE_OUTPUT_2D(float4, speed, 0, "rgba16f");

#include "motion.slangh"

[shader("compute")]
[numthreads(8, 8, 1)]
void speed_cs(uint3 id : SV_DispatchThreadID)
{
    if (any(id.xy * 16 >= uint2(frame.size.xy))) return;
    float2 best = 0;
    float most = -1;
    for (int y = 1; y < 16; y += 2) {
        for (int x = 1; x < 16; x += 2) {
            float2 v = motion_at(motion, depth, clamp(int2(id.xy) * 16 + int2(x, y), 0, int2(frame.size.xy) - 1), mine.shutter);
            float2 s = v * frame.size.xy;
            if (dot(s, s) > most) { most = dot(s, s); best = v; }
        }
    }
    COMPUTE_STORE(speed, id.xy, float4(best, 0, 0));
}
