// The shadow of a cut-out material, such as leaves.
#include "sdl.slangh"
#include "taps.slangh"
#include "thin.slangh"
// The numbers of `Piece.cut_numbers`. `cutoff` holds the number that alpha is tested against, and the size of the picture.
// A pass that leaves out the size and what follows gets the plain test.
struct Cutoff { float4 place; float4 base; float4 cutoff; uint4 thin; };
FRAGMENT_UNIFORM(Cutoff, cut, 0);
FRAGMENT_SAMPLED(Sampler2D, base_map, 0);
struct Dark { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("fragment")]
float4 cut_shadow_fs(Dark i) : SV_Target
{
    float2 uv = i.uv * cut.place.xy + cut.place.zw;
    if (cut.cutoff.y == 0) {
        // One level finer than the map asks for, because a smaller copy blends thin wires away.
        if (base_map.SampleBias(uv, -1).a * cut.base.a < cut.cutoff.x) discard;
        return 0;
    }
    Taps taps = taps_of(ddx(uv), ddy(uv));
    float least = cut_at(cut.cutoff.x, cut.thin, level_of(taps, cut.cutoff.yz), longest_of(taps, cut.cutoff.yz), i.pos.xy, false, 0);
    if (read(base_map, uv, taps).a * cut.base.a < least) discard;
    return 0;
}
