// The shadow of a cut-out material, such as leaves.
#include "sdl.slangh"
#include "taps.slangh"
#include "thin.slangh"
// The numbers of `Piece.cut_numbers`. `cutoff` holds the number that alpha is tested against, the size
// of the picture, and `Thin.dots`.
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
    float whole = cut.cutoff.x / max(cut.base.a, 1e-6);
    if (!drawn_at(read(base_map, uv, taps).a, whole, 1, cut.thin, cut.cutoff.w, level_of(taps, cut.cutoff.yz), longest_of(taps, cut.cutoff.yz), i.pos.xy, false, 0)) discard;
    return 0;
}
