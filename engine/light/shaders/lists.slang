#include "atomic.slangh"
// One bit for each lamp and tile: whether the lamp's ball touches the part of the view behind the tile, from
// the eye to the end of the world. Fog and particles read these lists, so they do not stop at the surfaces. The
// steps of distance take out what is too near or too far. `near_lists.slang` makes shorter ones for surfaces.
#include "tile.slangh"

COMPUTE_FRAME;
struct Mine { float4 numbers; float4 across; };   // tiles across and down, words a tile, 1 to list every lamp; the tangents of half the view
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_READ(StructuredBuffer<Light>, lamps, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, bits, 0);

bool endless(Light l) { return l.kind == 0 || l.at.w <= 0 || mine.numbers.w != 0; }

// Whether a ball in view space is inside or touches the four planes along the sides of a part of the view.
bool between_sides(float3 c, float d, float r, float4 slope)
{
    float4 slant = sqrt(1 + slope * slope);
    return d + r > 0
        && c.x - slope.x * d >= -r * slant.x && c.y - slope.y * d >= -r * slant.y
        && slope.z * d - c.x >= -r * slant.z && slope.w * d - c.y >= -r * slant.w;
}

// The lamps of one word that reach any of the group's 64 tiles. Without it every tile would ask every lamp.
groupshared ATOMIC_UINT reaching;

// A group stands for 8 by 8 tiles and one word, which is 32 lamps.
[shader("compute")]
[numthreads(8, 8, 1)]
void lists_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint index : SV_GroupIndex)
{
    uint across = uint(mine.numbers.x), down = uint(mine.numbers.y), words = uint(mine.numbers.z), word = group.z;
    if (index == 0) reaching = 0;
    GroupMemoryBarrierWithGroupSync();
    if (index < 32) {
        Light l = lamps[word * 32 + index];
        uint2 last = min(group.xy * 8 + 7, uint2(across, down) - 1);
        // Pictures count rows downward and the view upward, so the last tile has the lower side.
        float4 one = tile_slope(frame, mine.across.xy, group.xy * 8), other = tile_slope(frame, mine.across.xy, last);
        float4 slope = float4(one.x, other.y, other.z, one.w);
        float3 c = mul(frame.to_view, float4(l.at.xyz, 1)).xyz;
        // A little wider than the tiles' own test, so that rounding leaves no lamp out.
        if (any(l.light.rgb > 0) && (endless(l) || between_sides(c, -c.z, l.at.w * 1.0001 + 1e-4, slope))) ATOMIC_OR(reaching, 1u << index);
    }
    GroupMemoryBarrierWithGroupSync();
    if (any(id.xy >= uint2(across, down))) return;
    float4 slope = tile_slope(frame, mine.across.xy, id.xy);
    float3 middle = normalize(float3((slope.xy + slope.zw) * 0.5, 1));
    float3 corner = normalize(float3(slope.zw, 1));
    float cs = dot(middle, corner), sn = sqrt(max(1 - cs * cs, 0));
    uint found = 0;
    [loop] for (uint left = ATOMIC_LOAD(reaching), k; next_lamp(left, 0, k);) {
        Light l = lamps[word * 32 + k];
        bool touches = true;
        if (!endless(l)) {
            float3 c = mul(frame.to_view, float4(l.at.xyz, 1)).xyz;
            float d = -c.z, r = l.at.w;
            touches = between_sides(c, d, r, slope);
            // The planes let far corners through. The cone around the tile does not.
            float along = c.x * middle.x + c.y * middle.y + d * middle.z;
            float aside = sqrt(max(dot(c, c) - along * along, 0));
            touches = touches && aside * cs - along * sn <= r;
        }
        if (touches) found |= 1u << k;
    }
    bits[(id.x + id.y * across) * words + word] = found;
}
