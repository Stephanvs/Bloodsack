#include "sack/glaze.slangh"
struct Values { float heat; float3 tint; };
struct Textures { ColourTexture grain; ColourTexture bands; };
void sprite(SpriteIn i, Values p, Textures t, inout SpriteSurface s)
{
    float grain = glaze_sample(t.grain, i).r;
    float band = glaze_sample(t.bands, i).g;
    s.colour *= p.tint * (0.25 + 0.75 * grain);
    s.glow += p.heat * band * float3(1, 0.2, 0.02);
}
