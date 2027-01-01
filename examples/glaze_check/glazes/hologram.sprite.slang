#include "sack/glaze.slangh"
struct Values { float strength; };
struct Textures {};
void sprite(SpriteIn i, Values p, Textures t, inout SpriteSurface s)
{
    float bands = 0.18 + 0.82 * step(0.5, frac(i.uv.y * 28.0));
    s.colour *= float3(0.05, 0.25, 0.35);
    s.glow += p.strength * bands * float3(0.02, 0.65, 1.0);
}
