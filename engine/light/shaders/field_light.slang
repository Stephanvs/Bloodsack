#include "output.slangh"
// Mixes what the rays found into the light around each point.
//
// Few rays find a bright doorway or the spot beside a candle, so the mean of a few frames wavers, and each point in its
// own way: the walls get stains. The mean of many frames has none, but it would lag behind a door that opens. So there are
// two. The eye gets the slow one, and it may stray from the quick one only as far as the noise of that one explains. Light
// that bounces on goes by the quick one, or each bounce would lag behind the one before.
#include "field_learn.slangh"

COMPUTE_SAMPLED(Sampler2D, last, 0);
COMPUTE_SAMPLED(Sampler2D, quick_last, 1);
COMPUTE_SAMPLED(Sampler2D, reach, 2);         // what `field_reach.slang` has just written
COMPUTE_READ(StructuredBuffer<uint4>, found, 3);
COMPUTE_OUTPUT_2D(float4, now, 0, "rgba16f");   // the slow mean, and 0 or 2 and the trend
COMPUTE_OUTPUT_2D(float4, quick, 1, "rgba16f"); // the quick mean, and 0 or 1 and how far a frame strays from it, as a share of its light

[shader("compute")]
[numthreads(8, 8, 1)]
void field_light_cs(uint3 at : SV_DispatchThreadID, uint index : SV_GroupIndex)
{
    uint2 id = at.xy + uint2(0, uint(mine.numbers.x));
    Mote m = mote_of(id, LIGHT_SIDE);
    if (takes_turn(field, m.level)) find_ways(index);
    GroupMemoryBarrierWithGroupSync();
    float2 place = (id + 0.5) / LIGHT_SIZE;
    // Light is stored as bright as the picture shows it, so that a sign at noon fits. Then the camera adapted.
    float4 slow = last.SampleLevel(place, 0), fast = quick_last.SampleLevel(place, 0);
    slow.rgb = min(slow.rgb * field.more3.z, MOST_STORED);
    fast.rgb = min(fast.rgb * field.more3.z, MOST_STORED);
    if (found_reach(found[m.first]) == -1) {
        if (m.moved || field.more.z > 0.5) { slow = 0; fast = 0; }
        COMPUTE_STORE(now, id, slow);
        COMPUTE_STORE(quick, id, fast);
        return;
    }
    uint rays = uint(field.more.x);
    float3 way = texel_way(id % uint(LIGHT_SIDE), LIGHT_SIDE);
    // A wall asks the point for the light that falls on the wall, and the point stands in front of it, on average half
    // a step of the grid. There it is brighter: about 7 % in a closed room, and again with each bounce. So the point works out
    // what falls on the wall behind it. How far away that is, its own rays say.
    float near = 0, asked = 0;
    [loop] for (uint i = 0; i < rays; i++) {
        float c = -dot(way, ways[i]);
        float t = length_of(found_reach(found[m.first + i])) * c;
        // No wall that is farther away asks this point.
        if (c <= 0 || t > 1.8 * m.space) continue;
        float w = pow(c, 32);
        near += t * w;
        asked += w;
    }
    float behind = asked > 0.01 ? near / asked : 0;
    float3 sum = 0;
    float whole = 0;
    [loop] for (uint i = 0; i < rays; i++) {
        uint4 record = found[m.first + i];
        // The same piece of wall seen from there: at another angle, and larger or smaller. The wall itself is left out.
        // The directions of the texels lean against its normal, so half of it would seem to stand in front and light
        // it, more with each bounce.
        float t = length_of(found_reach(record));
        float3 to = ways[i] * t + way * behind;
        float r2 = max(dot(to, to), 1e-6);
        float3 n = found_normal(record);
        if (dot(n, way) > 0.6 && abs(dot(n, to)) < 0.16 * m.space) continue;
        float w = max(dot(to, way) / sqrt(r2) - 0.03 * saturate(behind / (0.1 * m.space)), 0) * min(t * t / r2, 8);
        if (w <= 0) continue;
        sum += found_light(record) * w;
        whole += w;
    }
    float4 point_ = reach.SampleLevel((float2(m.tile) + 0.5) * REACH_SIDE / REACH_SIZE, 0);
    float frames = point_.b;
    bool fresh = frames == 1 || !sound(slow) || !sound(fast);
    if (frames < 1) {
        slow.rgb *= frames;
        fast.rgb *= frames;
        frames = 1 / share_of_change(m.level);
    }
    float3 mean = whole > 1e-4 ? min(sum / whole * field.more3.y, MOST_STORED) : fresh ? 0 : fast.rgb;
    float noise = fresh || fast.a < 0.75 ? 1 : fast.a - 1;
    if (fresh) { slow.rgb = mean; fast.rgb = mean; }
    else {
        float changes = smoothstep(0.03, 0.2, abs(point_.a - 2));
        float share = lerp(field.more.w, share_of_change(m.level), changes);
        float3 off = mean - fast.rgb;
        fast.rgb += off * share;
        // A frame that finds the doorway is rare, so what it says about the noise is kept for long. Light that changes is no noise.
        // Of the brighter mean. While no ray finds the doorway the quick one falls, and a limit that falls with it would pull the slow one
        // down each time, and never up again.
        float bright = max(max(luminance(fast.rgb), luminance(slow.rgb)), 1e-6);
        noise = sqrt(lerp(noise * noise, min(dot(off, off) / 3 / (bright * bright), 1e4), max(0.03, 0.25 / frames) * (1 - changes)));
        slow.rgb = lerp(slow.rgb, mean, 1 / frames);
        float3 apart = slow.rgb - fast.rgb;
        float allowed = (STRAYS * noise * sqrt(share / (2 - share)) + 0.01) * bright;
        slow.rgb = max(fast.rgb + apart * min(1, allowed / max(sqrt(dot(apart, apart) / 3), 1e-9)), 0);
    }
    // A step of a mean over 64 frames is smaller than what a 16-bit float can tell apart. Cut off each time, it would make closed
    // rooms darker, so it is rounded up as often as it is cut.
    uint seed = scramble(id.x + id.y * 4099 + uint(field.more.y) * 6271);
    COMPUTE_STORE(now, id, float4(fair_half(slow.rgb, chance(seed)), point_.a));
    COMPUTE_STORE(quick, id, float4(fair_half(fast.rgb, chance(seed)), point_.a > 0.75 ? 1 + noise : 0));
}
