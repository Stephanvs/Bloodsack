#include "pass.slangh"
FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, source, 0);
FRAGMENT_UNIFORM(float4, numeric, 1);

// Host images are sRGB. Numeric maps need their original values before filtering smaller mips.
[shader("fragment")]
float4 ground_data_fs(Cover i) : SV_Target0
{
    float4 value = source.SampleLevel(i.uv, 0);
    if (numeric.x > 0) value.rgb = lerp(value.rgb * 12.92, 1.055 * pow(max(value.rgb, 0), 1 / 2.4) - 0.055, step(0.0031308, value.rgb));
    return value;
}
