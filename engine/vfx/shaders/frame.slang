// The passes of one thread that start and end the making of a picture.
#include "sdl.slangh"

struct Frame
{
    uint slots_at;      // Where the beds are in `state`.
    uint slots;
    uint trail_cap;
    uint keeps_at;      // Where to put what each bed keeps, in `work`.
    uint sums_at;       // Quads before each particle, in `work`.
    uint most;          // Quads there is room for.
    uint unused0, unused1;
};
COMPUTE_UNIFORM(Frame, f, 0);
COMPUTE_READ(StructuredBuffer<uint>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, args, 2);

void groups(uint which, uint n) { args[which * 3] = n; args[which * 3 + 1] = 1; args[which * 3 + 2] = 1; }

[shader("compute")]
[numthreads(64, 1, 1)]
void open_frame_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x < f.slots) work[f.keeps_at + id.x] = state[f.slots_at + id.x * 16 + 3];
    if (id.x != 0) return;
    uint n = state[0];
    work[0] = n;
    work[1] = f.trail_cap;
    tally[0] = n;
    groups(0, (n + 63) / 64);
    groups(1, n / 1024 + 1);
}

[shader("compute")]
[numthreads(1, 1, 1)]
void close_frame_cs()
{
    uint want = work[f.sums_at + work[0]];
    uint n = min(want, f.most);
    uint blocks = (n + 511) / 512;
    tally[1] = n;
    tally[2] = blocks;
    tally[3] = blocks * 16;
    tally[4] = want;
    groups(2, blocks);
    groups(3, blocks * 16 / 1024 + 1);
    args[16] = 6;
    args[17] = n;
    args[18] = 0;
    args[19] = 0;
}
