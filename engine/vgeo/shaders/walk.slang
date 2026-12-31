// One step down the search trees. An entry of the list is up to eight nodes that share a parent.
// Those that can matter pass their children on, or their clusters.
#include "common.slang"
struct Step
{
    uint from_at; uint from_counter; uint to_at; uint to_counter;
    uint chunks_at; uint chunks_counter; uint hidden_at; uint hidden_counter;
    uint late; uint unused0; uint unused1; uint unused2;
};
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_READ(StructuredBuffer<float4>, inside, 0);
COMPUTE_READ(StructuredBuffer<uint>, nodes, 1);
COMPUTE_READ(StructuredBuffer<float4>, joints, 2);
COMPUTE_READ(StructuredBuffer<float>, pyramid, 3);
COMPUTE_WRITE(RWStructuredBuffer<uint>, lists, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 1);

groupshared uint later[8];

// Room for one entry in a list, or false when it is full.
bool claim(uint counter, uint capacity, uint per_group, out uint slot)
{
    InterlockedAdd(tally[counter * 4 + 3], 1, slot);
    if (slot >= capacity) {
        InterlockedOr(tally[OVERFLOW], 1u << (counter / 8));
        return false;
    }
    InterlockedMax(tally[counter * 4 + 1], slot / (per_group * SIDE) + 1);
    return true;
}

void push_range(uint at, uint counter, uint instance, uint word)
{
    uint slot;
    if (!claim(counter, frame.capacity.z, 8, slot)) return;
    lists[at + slot * 2] = instance;
    lists[at + slot * 2 + 1] = word;
}

void push_chunk(uint instance, uint first, uint mask)
{
    uint slot;
    if (!claim(step.chunks_counter, frame.capacity.y, 2, slot)) return;
    uint at = step.chunks_at + slot * 3;
    lists[at] = instance;
    lists[at + 1] = first;
    lists[at + 2] = mask;
}

// True when the node is to be tried again in the late pass.
bool visit(uint instance, uint node)
{
    uint at = node * NODE_WORDS;
    Inside v = inside_of(inside, instance, 0);
    float reach = reach_and_step(inside, instance).x;
    if (has(frame, COUNT_WORK)) InterlockedAdd(tally[WORK], 1);
    // A mesh that bends is looked at as a whole: one distance for all of it, in every pose.
    Ball bounds = ball_at(nodes, at + 4);
    Ball far = ball_at(nodes, at);
    precise float error = asfloat(nodes[at + 8]);
    if ((flags_of(inside, instance) & SKINNED) != 0) {
        bounds = whole_ball(inside, instance);
        far = bounds;
        error = error * pose_stretch(joints, inside, instance);
    }
    // When even the largest error below is small enough, coarser clusters elsewhere do the job.
    if (enough(inside, frame, instance, v, reach, stretched(inside, instance, far), error, 0.0001)) return false;
    bounds = stretched(inside, instance, bounds);
    if (!looked_at(inside, frame, instance, v, bounds)) return false;
    if (step.late != 0) {
        if (hides(pyramid, frame, v, frame.choice, bounds)) return false;
    } else if (has(frame, HAS_HISTORY)) {
        if (hides(pyramid, frame, inside_of(inside, instance, 1), frame.before, bounds)) return true;
    }
    uint first = nodes[at + 9];
    uint count = nodes[at + 10];
    if (nodes[at + 11] == 0) {
        push_range(step.to_at, step.to_counter, instance, first | (((1u << count) - 1) << 24));
        return false;
    }
    while (count > 0) {
        uint part = min(count, 32);
        push_chunk(instance, first, part == 32 ? NONE : (1u << part) - 1);
        first += part;
        count -= part;
    }
    return false;
}

[shader("compute")]
[numthreads(64, 1, 1)]
void walk_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex)
{
    uint entry = (group.y * SIDE + group.x) * 8 + lane / 8;
    uint bit = lane % 8;
    if (bit == 0) later[lane / 8] = 0;
    GroupMemoryBarrierWithGroupSync();
    uint instance = 0, word = 0;
    if (entry < min(tally[step.from_counter * 4 + 3], frame.capacity.z)) {
        instance = lists[step.from_at + entry * 2];
        word = lists[step.from_at + entry * 2 + 1];
        if (((word >> (24 + bit)) & 1) != 0 && visit(instance, (word & 0xFFFFFF) + bit)) InterlockedOr(later[lane / 8], 1u << bit);
    }
    GroupMemoryBarrierWithGroupSync();
    if (bit == 0 && later[lane / 8] != 0) push_range(step.hidden_at, step.hidden_counter, instance, (word & 0xFFFFFF) | (later[lane / 8] << 24));
}
