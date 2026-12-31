// Sorts pairs of a key and a number, four bits of the key at a time, the lowest first. Equal keys keep
// their order. Counting and scattering work on blocks of 512 pairs.
#include "sdl.slangh"
#include "atomic.slangh"

struct Sorting { uint shift; uint counts_at; uint sums_at; uint unused; };
COMPUTE_UNIFORM(Sorting, s, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint2>, from, 2);
COMPUTE_WRITE(RWStructuredBuffer<uint2>, to, 3);

uint digit(uint key) { return (key >> s.shift) & 15; }

groupshared ATOMIC_UINT bins[16];

[shader("compute")]
[numthreads(128, 1, 1)]
void count_digits_cs(uint3 group : SV_GroupID, uint t : SV_GroupIndex)
{
    if (t < 16) bins[t] = 0;
    GroupMemoryBarrierWithGroupSync();
    uint n = tally[1];
    [unroll] for (uint i = 0; i < 4; i++)
    {
        uint at = group.x * 512 + t * 4 + i;
        if (at < n) ATOMIC_ADD(bins[digit(from[at].x)], 1);
    }
    GroupMemoryBarrierWithGroupSync();
    if (t < 16) work[s.counts_at + t * tally[2] + group.x] = ATOMIC_LOAD(bins[t]);
}

// For each thread, how many of each digit its four pairs hold, two counts in a word.
groupshared uint4 low[2][128];
groupshared uint4 high[2][128];

void add_digit(uint d, inout uint4 l, inout uint4 h)
{
    uint one = (d & 1) != 0 ? 0x10000 : 1;
    if (d < 8) l[d / 2] += one; else h[d / 2 - 4] += one;
}

uint count_of(uint d, uint4 l, uint4 h)
{
    uint w = d < 8 ? l[d / 2] : h[d / 2 - 4];
    return (d & 1) != 0 ? w >> 16 : w & 0xffff;
}

[shader("compute")]
[numthreads(128, 1, 1)]
void scatter_cs(uint3 group : SV_GroupID, uint t : SV_GroupIndex)
{
    uint n = tally[1], blocks = tally[2];
    uint first = group.x * 512 + t * 4;
    uint2 pairs[4];
    uint4 l = 0, h = 0;
    uint i;
    [unroll] for (i = 0; i < 4; i++)
    {
        if (first + i >= n) { pairs[i] = 0; continue; }
        pairs[i] = from[first + i];
        add_digit(digit(pairs[i].x), l, h);
    }
    low[0][t] = l;
    high[0][t] = h;
    GroupMemoryBarrierWithGroupSync();
    uint side = 0;
    [unroll] for (uint reach = 1; reach < 128; reach *= 2)
    {
        low[1 - side][t] = low[side][t] + (t >= reach ? low[side][t - reach] : 0);
        high[1 - side][t] = high[side][t] + (t >= reach ? high[side][t - reach] : 0);
        side = 1 - side;
        GroupMemoryBarrierWithGroupSync();
    }
    // Seven rounds end on side 1.
    l = low[1][t] - l;
    h = high[1][t] - h;
    [unroll] for (i = 0; i < 4; i++)
    {
        if (first + i >= n) continue;
        uint d = digit(pairs[i].x);
        to[work[s.sums_at + d * blocks + group.x] + count_of(d, l, h)] = pairs[i];
        add_digit(d, l, h);
    }
}
