// Mixes what the rays found into the light field: one entry for light, one for how far the points see.
#include "field.slangh"

COMPUTE_FRAME;
COMPUTE_UNIFORM(Field, field, 1);
struct Mine { float4 numbers; };   // the first row to work on
COMPUTE_UNIFORM(Mine, mine, 2);
COMPUTE_SAMPLED(Sampler2D, last, 0);
COMPUTE_READ(StructuredBuffer<float4>, found, 1);
COMPUTE_READ(StructuredBuffer<float4>, found_last, 2);
COMPUTE_WRITE(RWTexture2D<float4>, now, 0);

float3 spiral(uint i, uint n, float3 axis, float turn)
{
    float z = 1 - (2 * i + 1.0) / n;
    float r = sqrt(max(0, 1 - z * z));
    float a = i * GOLDEN + turn;
    float3 x, y;
    across_of(axis, x, y);
    return x * r * cos(a) + y * r * sin(a) + axis * z;
}

// The ways of a frame's rays, which all points share. Each group works them out once.
static const uint MOST_RAYS = 64;
groupshared float3 ways[MOST_RAYS];

void learn(uint2 id, uint index, float side, float2 size, bool light)
{
    id.y += uint(mine.numbers.x);
    if (takes_turn(field, id.y / uint(side) / GRID.y)) {
        uint rays = uint(field.more.x), frame_no = uint(field.more.y);
        uint turn_seed = scramble(frame_no * 7919 + 13);
        float u = chance(turn_seed) * 2 - 1, v = chance(turn_seed) * 2 * PI, w0 = chance(turn_seed) * 2 * PI;
        float3 axis = float3(sqrt(1 - u * u) * cos(v), sqrt(1 - u * u) * sin(v), u);
        if (index < rays) ways[index] = spiral(index, rays, axis, w0);
    }
    GroupMemoryBarrierWithGroupSync();
    uint2 tile = id / uint(side);
    uint level = tile.y / GRID.y;
    int3 c = int3(tile.x % GRID.x, tile.y % GRID.y, tile.x / GRID.x);
    float4 old = last.SampleLevel((id + 0.5) / size, 0);
    // Light is stored as bright as the picture shows it, so that a sign at noon fits. Then the camera adapted.
    if (light) old.rgb = min(old.rgb * field.more3.z, MOST_STORED);
    int3 base = int3(field.level[level].xyz), was = int3(field.before[level].xyz);
    int3 here = base + wrapped(c - base), there = was + wrapped(c - was);
    // The grid moved on, and this slot now stands for another place.
    bool fresh = any(here != there) || field.more.z > 0.5;
    uint rays = uint(field.more.x);
    uint k = c.x + GRID.x * (c.y + GRID.y * c.z) + level * GRID.x * GRID.y * GRID.z;
    uint first = k * (rays + WATCH) + WATCH;
    if (found[first].w == -1) { now[id] = fresh ? float4(0, 0, 0, 0) : old; return; }
    float3 way = texel_way(id % uint(side), side);
    float space = field.level[level].w;
    float3 sum = 0;
    float whole = 0, backs = 0;
    [loop] for (uint i = 0; i < rays; i++) {
        float4 f = found[first + i];
        float cosine = dot(way, ways[i]);
        if (f.w < 0) backs += 1;
        float w = light ? max(cosine, 0) : pow(max(cosine, 0), 48);
        if (w <= 0) continue;
        // The back of a wall is near, so nothing past it is seen.
        float d = min(f.w < 0 ? max(-2 - f.w, 0) * 0.2 : f.w, space * 2.6);
        sum += (light ? f.rgb : float3(d, d * d, 0)) * w;
        whole += w;
    }
    float3 mean = whole > 1e-4 ? sum / whole * (light ? field.more3.y : 1) : (fresh ? 0 : old.rgb);
    if (light) mean = min(mean, MOST_STORED);
    bool lives = backs < rays * 0.25;
    if (old.a < 0.75) fresh = true;
    float share = fresh ? 1 : field.more.w;
    float trend = 0;
    if (light) {
        float now_all = 0, before = 0;
        [loop] for (uint i = 0; i < WATCH; i++) {
            now_all += luminance(found[first - WATCH + i].rgb);
            before += luminance(found_last[first - WATCH + i].rgb);
        }
        float change = clamp((now_all - before) / max(max(now_all, before), 1e-6), -0.9, 0.9);
        // It rises at once, and fades over some frames, because light goes on bouncing after the lamp has changed.
        float kept = (old.a - 2) * 0.92;
        // A field that starts from nothing changes as much as one can, until the light has bounced around.
        trend = field.more.z > 0.5 ? 0.9 : fresh ? 0 : abs(change) > abs(kept) ? change : kept;
        share = max(share, fresh ? 1 : lerp(share, 0.6, smoothstep(0.03, 0.2, abs(trend))));
    } else if (!fresh) {
        // How far a point sees changes less often than its light. A direction that few rays came near learns less.
        share *= 0.5 * saturate(whole / (rays * 0.006));
    }
    now[id] = float4(fresh ? mean : lerp(old.rgb, mean, share), lives ? 2 + trend : 0);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void field_light_cs(uint3 id : SV_DispatchThreadID, uint index : SV_GroupIndex) { learn(id.xy, index, LIGHT_SIDE, LIGHT_SIZE, true); }

[shader("compute")]
[numthreads(8, 8, 1)]
void field_reach_cs(uint3 id : SV_DispatchThreadID, uint index : SV_GroupIndex) { learn(id.xy, index, REACH_SIDE, REACH_SIZE, false); }
