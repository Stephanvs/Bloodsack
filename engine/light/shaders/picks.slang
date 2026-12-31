// Draws some lamps for each cell of a grid around the camera, the ones that bring more light more often.
#include "arrive.slangh"

COMPUTE_FRAME;
COMPUTE_UNIFORM(Field, field, 1);
struct Mine { float4 numbers; };   // lamps, in how many frames all blocks have their turn, whose it is, and 1 to ask every lamp
COMPUTE_UNIFORM(Mine, mine, 2);
COMPUTE_READ(StructuredBuffer<Light>, lamps, 0);
COMPUTE_WRITE(RWStructuredBuffer<Pick>, picks, 0);

// One bit for each lamp that reaches any of the 64 cells of a group. Without it each cell would ask every lamp.
static const uint MOST_WORDS = 2064;
groupshared uint reaching[MOST_WORDS];

[shader("compute")]
[numthreads(4, 4, 4)]
void picks_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint index : SV_GroupIndex)
{
    uint cell = id.x + CELLS.x * (id.y + CELLS.y * id.z);
    uint count = uint(mine.numbers.x);
    // While nothing changes, the last picks of most blocks are still good.
    bool rests = (group.x + group.y + group.z) % uint(mine.numbers.y) != uint(mine.numbers.z);
    if (rests) count = 0;
    uint seed = scramble(cell * 1973 + uint(frame.expose.z) * 9277 + 26699);
    float side = field.more2.w;
    uint words = min((count + 31) / 32, MOST_WORDS);
    {
        float3 from_ = field.more2.xyz + float3(group * 4) * side, to = from_ + 4 * side;
        [loop] for (uint w = index; w < words; w += 64) {
            uint found = 0;
            [loop] for (uint k = 0; k < 32 && w * 32 + k < count; k++) {
                Light l = lamps[w * 32 + k];
                float3 off = l.at.xyz - clamp(l.at.xyz, from_, to);
                if (l.kind == 0 || l.at.w <= 0 || mine.numbers.w != 0 || dot(off, off) < l.at.w * l.at.w) found |= 1u << k;
            }
            reaching[w] = found;
        }
    }
    GroupMemoryBarrierWithGroupSync();
    float3 low = field.more2.xyz + float3(id) * side, high = low + side;
    uint lamp[PICKS];
    float kept[PICKS];
    { [loop] for (uint i = 0; i < PICKS; i++) { lamp[i] = 0; kept[i] = 0; } }
    int3 stands = int3(round(low / side));
    uint place = scramble(uint(stands.x) + scramble(uint(stands.y) + scramble(uint(stands.z))));
    float sum = 0, best = -1e30;
    [loop] for (uint word = 0; word < words; word++)
    [loop] for (uint left = reaching[word], k; next_lamp(left, word, k);) {
        Light l = lamps[k];
        float bright = luminance(l.light.rgb);
        if (bright <= 0) continue;
        float w;
        if (l.kind == 0) w = bright;
        else {
            // As near as the lamp comes to any place in the cell, so no place that it lights is left out.
            float3 off = l.at.xyz - clamp(l.at.xyz, low, high);
            float d2 = dot(off, off);
            w = bright * fades(l, d2) / max(d2, side * side * 0.25);
        }
        if (w <= 0) continue;
        sum += w;
        for (uint i = 0; i < PICKS - 1; i++) if (chance(seed) * sum < w) { lamp[i] = k; kept[i] = w; }
        // The last pick is for the rays that watch. It depends on the lamps alone, not on their order or the
        // frame: Efraimidis and Spirakis, "Weighted random sampling with a reservoir", 2006.
        uint own = scramble(asuint(l.at.x) ^ scramble(asuint(l.at.y) ^ scramble(asuint(l.at.z) ^ place)));
        float key = log(max(chance(own), 1e-9)) / w;
        if (key > best) { best = key; lamp[PICKS - 1] = k; kept[PICKS - 1] = w; }
    }
    if (rests) return;
    for (uint i = 0; i < PICKS; i++) {
        Pick p;
        p.lamp = lamp[i];
        p.weight = kept[i] > 0 ? sum / kept[i] : 0;
        picks[cell * PICKS + i] = p;
    }
}
