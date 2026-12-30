// Turns the counts into the exposure of this frame. A test in `examples/lens_check` holds it against its rule.
#include "pass.slangh"
COMPUTE_FRAME;
struct Mine
{
    float4 aim;    // middle grey, how much of the difference to take out, the least and the most stops
    float4 pace;   // stops a second toward dark and toward bright, 1 for a fixed exposure, stops to add
    float4 calm;   // stops around middle grey that change nothing
};
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_READ(StructuredBuffer<uint>, counts, 0);
COMPUTE_READ(StructuredBuffer<float4>, before, 1);
COMPUTE_WRITE(RWStructuredBuffer<float4>, meter, 0);

[shader("compute")]
[numthreads(1, 1, 1)]
void meter_cs()
{
    uint all = 0;
    for (uint i = 0; i < 128; i++) all += counts[i];
    // The darkest tenth and the brightest twentieth do not count, so a lamp in the picture does not make it dark.
    float skip = all * 0.10, end = all * 0.95, seen = 0, sum = 0, weight = 0;
    for (uint j = 0; j < 128; j++) {
        float from_ = max(seen, skip);
        seen += counts[j];
        float w = max(min(seen, end) - from_, 0);
        sum += w * ((j + 0.5) / 4 - 14);
        weight += w;
    }
    float mean = weight > 0 ? sum / weight : log2(mine.aim.x);
    float off = log2(mine.aim.x) - mean;
    // How far the scene's own exposure has closed the camera for bright light. It opens again that far and half a
    // stop more, and no further, so a night stays a night.
    float closed = max(log2(glow_shown(frame) / max(frame.expose.x, 1e-12)), 0);
    float want = clamp(sign(off) * max(abs(off) - mine.calm.x, 0) * mine.aim.y, mine.aim.z, min(mine.aim.w, closed + 0.5));
    if (mine.pace.z > 0) want = 0;
    float now = want;
    if (frame.expose.w > 0 && mine.pace.z == 0) {
        // An eye closes fast and opens slowly. The step shrinks near the goal, so it never overshoots.
        float was = before[0].y;
        float pace = want < was ? mine.pace.x : mine.pace.y;
        now = was + (want - was) * (1 - exp(-pace * max(frame.eye_last.w, 0)));
    }
    meter[0] = float4(exp2(now + mine.pace.w), now, mean, want);
}
