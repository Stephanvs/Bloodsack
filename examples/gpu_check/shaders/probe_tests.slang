// Shaders that ask whether a GPU feature works. `gpu_check_tests.blood` checks the answers.
#include "sdl.slangh"

struct Count { uint n; };
COMPUTE_UNIFORM(Count, count, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, words, 0);

// Every thread adds to word 0, races for the maximum in word 1, and sets one bit of word 2.
[shader("compute")]
[numthreads(64, 1, 1)]
void probe_atomics(uint3 id : SV_DispatchThreadID)
{
    uint before;
    InterlockedAdd(words[0], 1, before);
    InterlockedMax(words[1], id.x);
    InterlockedOr(words[2], 1u << (id.x & 31));
    // Each thread got a different number, so every slot after the first four is written once.
    if (before < count.n) InterlockedAdd(words[4 + before], 1);
}

// Writes `n` draws of one small square each, with the instance as the only difference.
[shader("compute")]
[numthreads(64, 1, 1)]
void probe_draws(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= count.n) return;
    words[id.x * 4 + 0] = 6;
    words[id.x * 4 + 1] = 1;
    words[id.x * 4 + 2] = 0;
    words[id.x * 4 + 3] = id.x;
}
