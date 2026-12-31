#include "output.slangh"
// Mixes what the rays found into how far each point sees. It also notes what holds for a point as a whole: in how many
// frames it has learnt, and how the light around it is changing. `field_light.slang` comes next and reads that.
#include "field_learn.slangh"

COMPUTE_SAMPLED(Sampler2D, last, 0);
COMPUTE_READ(StructuredBuffer<uint4>, found, 1);
COMPUTE_READ(StructuredBuffer<uint4>, found_last, 2);
COMPUTE_OUTPUT_2D(float4, now, 0, "rgba16f");   // the mean distance and its mean square, the frames or which share of the light is left, and 0 or 2 and the trend

groupshared float change;
groupshared float heard;
groupshared float left;

// The strongest trend among the six points around and the nearest one of the finer grid. Eight rays miss a door easily, and
// then a neighbour knows better. A far grid may have had no turn while a flash lasted, and has taken in what bounced of it.
float hear(Mote m)
{
    int3 c = int3(m.tile.x % GRID.x, m.tile.y % GRID.y, m.tile.x / GRID.x);
    int3 base = int3(field.level[m.level].xyz), here = base + wrapped(c - base);
    float most = 0;
    [loop] for (uint i = 0; i < 7; i++) {
        int3 there = here;
        uint level = m.level;
        if (i < 6) there[i / 2] += i % 2 == 0 ? 1 : -1;
        else if (level > 0) {
            level--;
            there = int3(round(point_place(here, m.space) / field.level[level].w - ASIDE));
            base = int3(field.level[level].xyz);
        }
        if (any(there < base) || any(there >= base + GRID)) continue;
        float a = last.SampleLevel((float2(tile_of(there, level)) + 0.5) * REACH_SIDE / REACH_SIZE, 0).a;
        if (a > 0.75 && abs(a - 2) > abs(most)) most = a - 2;
    }
    return most;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void field_reach_cs(uint3 at : SV_DispatchThreadID, uint index : SV_GroupIndex)
{
    uint2 id = at.xy + uint2(0, uint(mine.numbers.x));
    Mote m = mote_of(id, REACH_SIDE);
    if (takes_turn(field, m.level)) {
        find_ways(index);
        if (index == 0) {
            float now_all = 0, before = 0;
            [loop] for (uint i = 0; i < WATCH; i++) {
                now_all += luminance(found_light(found[m.first - WATCH + i]));
                before += luminance(found_light(found_last[m.first - WATCH + i]));
            }
            change = clamp((now_all - before) / max(max(now_all, before), 1e-6), -0.9, 0.9);
            heard = hear(m) * 0.8;
            // After a flash hardly anything is left. What is stored would bounce on between the walls for a second. Where these rays saw no light
            // before either, as in a room that is lit through its door, they know nothing about it.
            left = before > 1e-6 ? min(now_all / before * 10, 1) : 1;
        }
    }
    GroupMemoryBarrierWithGroupSync();
    float4 old = last.SampleLevel((id + 0.5) / REACH_SIZE, 0);
    bool fresh = m.moved || field.more.z > 0.5;
    if (found_reach(found[m.first]) == -1) { COMPUTE_STORE(now, id, fresh ? 0 : old); return; }
    uint rays = uint(field.more.x);
    float3 way = texel_way(id % uint(REACH_SIDE), REACH_SIDE);
    float2 sum = 0;
    float whole = 0, backs = 0;
    [loop] for (uint i = 0; i < rays; i++) {
        float far = found_reach(found[m.first + i]);
        if (far < 0) backs += 1;
        float w = pow(max(dot(way, ways[i]), 0), 48);
        if (w <= 0) continue;
        // The back of a wall is near, so nothing past it is seen.
        float d = min(far < 0 ? length_of(far) * 0.2 : far, m.space * 2.6);
        sum += float2(d, d * d) * w;
        whole += w;
    }
    float2 mean = whole > 1e-4 ? sum / whole : (fresh ? 0 : old.rg);
    bool lives = backs < rays * 0.25;
    if (old.a < 0.75 || !sound(old)) fresh = true;
    // It rises at once, and fades over some frames, because light goes on bouncing after the lamp has changed.
    float kept = (abs(old.a - 2) > abs(heard) ? old.a - 2 : heard) * (m.level < 2 ? 0.92 : 0.78);
    // A field that starts from nothing changes as much as one can, until the light has bounced around.
    float trend = field.more.z > 0.5 ? 0.9 : fresh ? 0 : abs(change) > abs(kept) ? change : kept;
    float frames = fresh ? 1 : left < 1 ? max(left, 1e-6) : min(max(old.b, 1) + 0.33, lerp(MEMORY, 1 / share_of_change(m.level), smoothstep(0.03, 0.2, abs(trend))));
    // How far a point sees changes less often than its light. A direction that few rays came near learns less.
    float share = fresh ? 1 : field.more.w * 0.5 * saturate(whole / (rays * 0.006));
    COMPUTE_STORE(now, id, float4(lerp(old.rg, mean, share), frames, lives ? 2 + trend : 0));
}
