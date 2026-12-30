// Turns the counts of one half of the frame into draws. When a list was too short, some of the cut is
// missing, so the root clusters of every instance are drawn instead. They always fit.
#include "common.slang"
struct Step { uint late; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 0);

void draw(uint draws, uint which, uint clusters, uint first)
{
    uint at = (draws + which) * 4;
    tally[at] = 384; // three corners of 128 triangles
    tally[at + 1] = clusters;
    tally[at + 2] = 0;
    tally[at + 3] = first;
}

[shader("compute")]
[numthreads(1, 1, 1)]
void settle_cs()
{
    uint found = tally[VISIBLE * 4 + 3];
    bool failed = tally[OVERFLOW] != 0;
    uint first = step.late != 0 ? tally[DRAWN_EARLY] : 0;
    draw(DRAWS, step.late * 2, failed ? 0 : found - first, first);
    draw(DRAWS, step.late * 2 + 1, failed ? frame.count.w : 0, frame.capacity.x);
    uint cut = tally[CUT_VISIBLE * 4 + 3];
    uint cut_first = step.late != 0 ? tally[CUT_DRAWN_EARLY] : 0;
    uint cut_at = frame.capacity.x + frame.count.w;
    draw(CUT_DRAWS, step.late * 2, failed ? 0 : cut - cut_first, cut_at + cut_first);
    draw(CUT_DRAWS, step.late * 2 + 1, failed ? frame.count.w : 0, cut_at + frame.more.y);
    tally[(ROOTS + step.late) * 4] = failed ? (frame.count.x + 63) / 64 : 0;
    if (step.late == 0) {
        tally[DRAWN_EARLY] = failed ? 0 : found;
        tally[CUT_DRAWN_EARLY] = failed ? 0 : cut;
    }
    if (!failed) return;
    tally[OVERFLOW_FRAME] |= tally[OVERFLOW];
    tally[OVERFLOW] = 0;
    if (step.late != 0) return;
    // The roots cover everything, so nothing is left for the late pass.
    tally[LATE_LEVELS * 4 + 1] = 0;
    tally[LATE_LEVELS * 4 + 3] = 0;
    tally[LATE_CHUNKS * 4 + 1] = 0;
    tally[LATE_CHUNKS * 4 + 3] = 0;
}
