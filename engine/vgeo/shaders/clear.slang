// Starts a frame: decides from the last one how coarse to be, and empties the counters.
#include "common.slang"
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void clear_cs(uint3 group : SV_GroupID, uint3 id : SV_DispatchThreadID)
{
    if (id.x >= REQUESTS) {
        if (id.x < REQUESTS + frame.count.z && has(frame, CLEAR_REQUESTS)) tally[id.x] = 0;
        return;
    }
    // Words that outlive a frame are written by this one thread.
    if (id.x == PRESSURE) {
        float pressure = max(asfloat(tally[PRESSURE]), 1);
        float full = max(
            max(tally[VISIBLE * 4 + 3] / float(frame.capacity.x), tally[CUT_VISIBLE * 4 + 3] / float(frame.more.y)),
            max(tally[CHUNKS * 4 + 3], tally[LATE_CHUNKS * 4 + 3]) / float(frame.capacity.y));
        if (tally[OVERFLOW_FRAME] != 0) {
            pressure *= 2;
            tally[COARSE_FRAMES] += 1;
        } else if (full > 0.9) pressure *= 1.1;
        else if (full < 0.6) pressure *= 0.97;
        tally[PRESSURE] = asuint(clamp(pressure, 1, 4096));
    }
}
