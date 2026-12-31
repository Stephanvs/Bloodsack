// Adds up a list in parallel. Each place gets the sum of all before it, and the place after the last
// gets the total. Three passes: the sum of each block of 1024, the sums before each block, and the
// sums inside. Up to 4096 blocks.
#include "layout.slang"
#include "atomic.slangh"

COMPUTE_WRITE(RWStructuredBuffer<uint>, state, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, work, 1);

uint value(uint i, uint n) { return i < n ? work[u.from + i] & u.mask : 0; }

groupshared ATOMIC_UINT sum;

[shader("compute")]
[numthreads(256, 1, 1)]
void sum_blocks_cs(uint3 group : SV_GroupID, uint t : SV_GroupIndex)
{
    uint n = state[u.count_at];
    if (t == 0) sum = 0;
    GroupMemoryBarrierWithGroupSync();
    uint at = group.x * 1024 + t * 4;
    ATOMIC_ADD(sum, value(at, n) + value(at + 1, n) + value(at + 2, n) + value(at + 3, n));
    GroupMemoryBarrierWithGroupSync();
    if (t == 0) work[u.blocks + group.x] = ATOMIC_LOAD(sum);
}

groupshared uint before[2][256];

// Afterwards `before[0]` holds the sum of all earlier threads' values.
void add_up(uint t, uint mine)
{
    before[0][t] = mine;
    GroupMemoryBarrierWithGroupSync();
    uint side = 0;
    [unroll] for (uint reach = 1; reach < 256; reach *= 2)
    {
        before[1 - side][t] = before[side][t] + (t >= reach ? before[side][t - reach] : 0);
        side = 1 - side;
        GroupMemoryBarrierWithGroupSync();
    }
}

[shader("compute")]
[numthreads(256, 1, 1)]
void sum_over_blocks_cs(uint t : SV_GroupIndex)
{
    uint blocks = min(state[u.count_at] / 1024 + 1, 4096);
    uint mine = 0;
    [loop] for (uint i = t * 16; i < min(t * 16 + 16, blocks); i++) mine += work[u.blocks + i];
    add_up(t, mine);
    uint sofar = before[0][t] - mine;
    [loop] for (uint j = t * 16; j < min(t * 16 + 16, blocks); j++)
    {
        uint x = work[u.blocks + j];
        work[u.blocks + j] = sofar;
        sofar += x;
    }
}

[shader("compute")]
[numthreads(256, 1, 1)]
void sum_inside_cs(uint3 group : SV_GroupID, uint t : SV_GroupIndex)
{
    uint n = state[u.count_at];
    uint at = group.x * 1024 + t * 4;
    uint v[4];
    uint mine = 0;
    [unroll] for (uint i = 0; i < 4; i++) { v[i] = value(at + i, n); mine += v[i]; }
    add_up(t, mine);
    uint sofar = work[u.blocks + group.x] + before[0][t] - mine;
    [unroll] for (uint j = 0; j < 4; j++)
    {
        if (at + j <= n) work[u.to + at + j] = sofar;
        sofar += v[j];
    }
}
