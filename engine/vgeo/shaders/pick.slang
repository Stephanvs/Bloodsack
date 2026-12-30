// Decides about single clusters. An entry of the list is up to 32 clusters of one group.
#include "common.slang"
struct Step { uint chunks_at; uint chunks_counter; uint later_at; uint later_counter; uint late; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_READ(StructuredBuffer<float4>, inside, 0);
COMPUTE_READ(StructuredBuffer<uint>, records, 1);
COMPUTE_READ(StructuredBuffer<uint>, paging, 2);
COMPUTE_READ(StructuredBuffer<float>, pyramid, 3);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, visible, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, lists, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 2);

groupshared uint later[2];

void note(uint what) { if (has(frame, COUNT_WORK)) InterlockedAdd(tally[WORK + what], 1); }

// True when the cluster is to be tried again in the late pass.
bool consider(uint instance, uint cluster)
{
    uint at = cluster * RECORD_WORDS;
    uint place = records[at + 15];
    uint page = place >> 13;
    uint slot = paging[page];
    if (slot == NONE) return false; // the coarser clusters it would replace stand in
    note(1);
    Inside v = inside_of(inside, instance, 0);
    float reach = reach_and_step(inside, instance).x;
    bool parallel = frame.choice.reach.y != 0;

    // `Packed.in_cut`. Every cluster of a group asks this with the same numbers.
    uint finer = paging[frame.count.z + cluster];
    float error = asfloat(records[at + 12]);
    Ball made_by = ball_at(records, at + 4);
    bool wants_finer = finer != NONE && !fits(v, reach, parallel, made_by, error);
    if (wants_finer && paging[finer] != NONE) return false;
    float above = asfloat(records[at + 13]);
    if (above < INFINITE && fits(v, reach, parallel, ball_at(records, at + 8), above)) return false;

    // `Packed.is_visible`.
    Ball bounds = ball_at(records, at);
    if (!frames(v, frame.choice, bounds)) { note(2); return false; }
    if (behind(v, parallel, bounds, records[at + 14])) { note(3); return false; }
    if (step.late != 0) {
        if (hides(pyramid, frame, v, frame.choice, bounds)) { note(4); return false; }
    } else if (has(frame, HAS_HISTORY)) {
        if (hides(pyramid, frame, inside_of(inside, instance, 1), frame.before, bounds)) return true;
    }

    // What is drawn stays loaded, and what is missing is asked for, the largest error first.
    InterlockedMax(tally[REQUESTS + page], 1);
    if (wants_finer) InterlockedMax(tally[REQUESTS + finer], asuint(excess(v, reach, parallel, made_by, error)));

    uint index;
    InterlockedAdd(tally[VISIBLE * 4 + 3], 1, index);
    if (index >= frame.capacity.x) InterlockedOr(tally[OVERFLOW], 1u << (VISIBLE / 8));
    else visible[index] = uint4(instance, cluster, slot * PAGE_WORDS + (place & 0x1FFF) * 4, index);
    return false;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void pick_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    uint entry = group.x * 2 + lane / 32;
    uint bit = lane % 32;
    if (bit == 0) later[lane / 32] = 0;
    GroupMemoryBarrierWithGroupSync();
    uint instance = 0, first = 0;
    if (entry < min(tally[step.chunks_counter * 4 + 3], frame.capacity.y)) {
        uint at = step.chunks_at + entry * 3;
        instance = lists[at];
        first = lists[at + 1];
        if (((lists[at + 2] >> bit) & 1) != 0 && consider(instance, first + bit)) InterlockedOr(later[lane / 32], 1u << bit);
    }
    GroupMemoryBarrierWithGroupSync();
    if (bit != 0 || later[lane / 32] == 0) return;
    uint slot;
    InterlockedAdd(tally[step.later_counter * 4 + 3], 1, slot);
    if (slot >= frame.capacity.y) {
        InterlockedOr(tally[OVERFLOW], 1u << (step.later_counter / 8));
        return;
    }
    InterlockedMax(tally[step.later_counter * 4], slot / 2 + 1);
    uint to = step.later_at + slot * 3;
    lists[to] = instance;
    lists[to + 1] = first;
    lists[to + 2] = later[lane / 32];
}
