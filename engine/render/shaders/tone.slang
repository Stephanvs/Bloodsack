// From scene light to what a display shows.
#include "pass.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, hdr, 0);

// The display's brightness for a scene's: x^c / (x^c * s + t). It has a soft toe and a long shoulder.
// The constants show 0.13 as middle grey, so a white wall in the sun is almost white, and bring 9 to white.
static const float CONTRAST = 1.25;
static const float WHITE = 9;
static const float GREY = 0.13;
static const float SHOWN = 0.18;

float curve(float x)
{
    float g = pow(GREY, CONTRAST);
    float w = pow(WHITE, CONTRAST);
    float s = (g / SHOWN - w) / (g - w);
    float t = w - w * s;
    float p = pow(max(x, 0), CONTRAST);
    return p / (p * s + t);
}

[shader("fragment")]
float4 tone_fs(Cover i) : SV_Target
{
    float3 c = max(hdr.SampleLevel(i.uv, 0).rgb, 0);
    // The curve works on the strongest channel, so a colour keeps its hue. Very bright colours turn
    // toward white, as on film.
    float peak = max(max(c.r, c.g), max(c.b, 1e-6));
    float shown = curve(peak);
    float3 ratio = c / peak;
    float pale = shown * shown * shown * shown;
    float3 o = saturate(shown * lerp(ratio, 1, pale * 0.65));
    // Half a step of noise in the display's own steps hides the bands of an 8-bit gradient.
    float noise = frac(52.9829189 * frac(dot(floor(i.pos.xy), float2(0.06711056, 0.00583715)))) - 0.5;
    float3 steps = pow(o, 1 / 2.2) + noise / 255;
    return float4(pow(max(steps, 0), 2.2), 1);
}
