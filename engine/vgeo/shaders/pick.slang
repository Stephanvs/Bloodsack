// Decides about single clusters. An entry of the list is up to 32 clusters of one group.
#include "common.slang"
struct Step { uint chunks_at; uint chunks_counter; uint later_at; uint later_counter; uint late; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_READ(StructuredBuffer<float4>, inside, 0);
COMPUTE_READ(StructuredBuffer<uint>, records, 1);
COMPUTE_READ(StructuredBuffer<uint>, paging, 2);
COMPUTE_READ(StructuredBuffer<float>, pyramid, 3);
COMPUTE_READ(StructuredBuffer<float4>, joints, 4);
COMPUTE_WRITE(RWStructuredBuffer<uint4>, visible, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, lists, 1);
COMPUTE_WRITE(RWStructuredBuffer<uint>, tally, 2);

groupshared uint later[2];

void note(uint what) { if (has(frame, COUNT_WORK)) InterlockedAdd(tally[WORK + what], 1); }

// True when the cluster is to be tried again in the late pass.
bool consider(uint instance, uint cluster, bool can_bend)
{
    uint at = cluster * RECORD_WORDS;
    uint place = records[at + 15];
    uint page = place >> 13;
    uint slot = paging[page];
    note(1);
    Inside v = inside_of(inside, instance, 0);
    float reach = reach_and_step(inside, instance).x;
    bool parallel = frame.choice.reach.y != 0;

    // `Packed.in_cut`. Every cluster of a group asks this with the same numbers.
    uint finer_word = paging[frame.count.z + cluster];
    uint finer = finer_word & NO_PAGE;
    bool cut = is_cut(finer_word, flags_of(inside, instance));
    precise float error = asfloat(records[at + 12]);
    precise float above = asfloat(records[at + 13]);
    Ball made_by = ball_at(records, at + 4);
    Ball coarser = ball_at(records, at + 8);
    Ball rest = ball_at(records, at);
    Ball bounds = rest;
    bool bends = can_bend && (flags_of(inside, instance) & SKINNED) != 0;
    if (bends) {
        // One distance for the whole mesh, so that all groups agree in every pose. The bounds follow
        // the joints of the cluster.
        Ball whole = whole_ball(inside, instance);
        float longer = pose_stretch(joints, inside, instance);
        made_by = whole;
        coarser = whole;
        error = error * longer;
        above = above * longer;
        uint limbs = frame.count.z + frame.more.x * 2 + cluster * 2;
        bounds = limb_ball(joints, asuint(inside[instance * INSIDE_ROWS + 18].w), uint2(paging[limbs], paging[limbs + 1]), rest, whole);
    }
    made_by = stretched(inside, instance, made_by);
    coarser = stretched(inside, instance, coarser);
    bounds = stretched(inside, instance, bounds);
    bool wants_finer = finer != NO_PAGE && !enough(inside, frame, instance, v, reach, made_by, error, 0);
    // A cluster that is not loaded is only asked for, when it is the one that everything loaded would
    // show. The coarser clusters it would replace stand in meanwhile.
    if (wants_finer && (slot == NONE || paging[finer] != NONE)) return false;
    if (above < INFINITE && enough(inside, frame, instance, v, reach, coarser, above, 0)) return false;

    // `Packed.is_visible`.
    if (!looked_at(inside, frame, instance, v, bounds)) { note(2); return false; }
    // `View.is_blending`. A cluster that does not blend yet has a narrower cone.
    uint code = records[at + 14] >> 29;
    float start = min(BLEND_STARTS[code], frame.choice.reach.z);
    float share = max(BLEND_SHARES[code], frame.choice.reach.w);
    precise float early = above * share;
    bool blends = above < INFINITE && share < 1 && fits(v, reach, parallel, coarser, early);
    uint cone = blends ? records[at + 14] : paging[frame.count.z + frame.more.x + cluster];
    // A cut-out surface shows both sides, and joints turn normals out of the cone. A map of the sun has both sides too.
    if (!cut && !bends && !has(frame, IS_MAP) && behind(v, parallel, rest, cone, inside[instance * INSIDE_ROWS + 19].xyz)) { note(3); return false; }
    if (step.late != 0) {
        if (hides(pyramid, frame, v, frame.choice, bounds)) { note(4); return false; }
    } else if (has(frame, HAS_HISTORY)) {
        if (hides(pyramid, frame, inside_of(inside, instance, 1), frame.before, bounds)) return true;
    }

    // What is drawn stays loaded, and what is missing is asked for: the page that is wanted in the end,
    // and not one level after the other. The largest error comes first.
    if (slot == NONE) {
        float gain = above < INFINITE ? excess(v, reach, parallel, coarser, above) : 1;
        InterlockedMax(tally[REQUESTS + page], asuint(max(gain, 1.0)));
        return false;
    }
    InterlockedMax(tally[REQUESTS + page], 1);

    // `Packed.blend`. All clusters of a group get the same number, because they ask with the same ones.
    uint blend = 0;
    if (blends) blend = uint(saturate((start - excess(v, reach, parallel, coarser, above)) / (start - 1)) * 255 + 0.5);
    // The list has the clusters without cut-outs, their reserve, those with cut-outs, and theirs.
    uint counter = cut ? CUT_VISIBLE : VISIBLE;
    uint room = cut ? frame.more.y : frame.capacity.x;
    uint index;
    InterlockedAdd(tally[counter * 4 + 3], 1, index);
    if (index >= room) {
        InterlockedOr(tally[OVERFLOW], 1u << (counter / 8));
        return false;
    }
    if (cut) index += frame.capacity.x + frame.count.w;
    visible[index] = uint4(instance | (blend << 24), cluster, slot * PAGE_WORDS + (place & 0x1FFF) * 4, index);
    return false;
}

void pick(uint3 group, uint lane, bool can_bend)
{
    uint entry = (group.y * SIDE + group.x) * 2 + lane / 32;
    uint bit = lane % 32;
    if (bit == 0) later[lane / 32] = 0;
    GroupMemoryBarrierWithGroupSync();
    uint instance = 0, first = 0;
    if (entry < min(tally[step.chunks_counter * 4 + 3], frame.capacity.y)) {
        uint at = step.chunks_at + entry * 3;
        instance = lists[at];
        first = lists[at + 1];
        if (((lists[at + 2] >> bit) & 1) != 0 && consider(instance, first + bit, can_bend)) InterlockedOr(later[lane / 32], 1u << bit);
    }
    GroupMemoryBarrierWithGroupSync();
    if (bit != 0 || later[lane / 32] == 0) return;
    uint slot;
    InterlockedAdd(tally[step.later_counter * 4 + 3], 1, slot);
    if (slot >= frame.capacity.y) {
        InterlockedOr(tally[OVERFLOW], 1u << (step.later_counter / 8));
        return;
    }
    InterlockedMax(tally[step.later_counter * 4 + 1], slot / (2 * SIDE) + 1);
    uint to = step.later_at + slot * 3;
    lists[to] = instance;
    lists[to + 1] = first;
    lists[to + 2] = later[lane / 32];
}

// For scenes without joints.
[shader("compute")]
[numthreads(64, 1, 1)]
void pick_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) { pick(group, lane, false); }

[shader("compute")]
[numthreads(64, 1, 1)]
void pick_bent_cs(uint3 group : SV_GroupID, uint lane : SV_GroupIndex) { pick(group, lane, true); }
