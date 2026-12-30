// Glare and the tone curve of a preview, as in `examples/fx_check/canvas.blood`.
#include "sdl.slangh"

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out finish_vs(uint id : SV_VertexID)
{
    Out o;
    o.pos = float4(id == 1 ? 3 : -1, id == 2 ? 3 : -1, 0, 1);
    o.uv = float2(o.pos.x * 0.5 + 0.5, 0.5 - o.pos.y * 0.5);
    return o;
}

struct Blur { float2 step; float wide; float threshold; };
FRAGMENT_UNIFORM(Blur, blur, 0);
FRAGMENT_SAMPLED(Sampler2D, light, 0);
FRAGMENT_SAMPLED(Sampler2D, narrow, 1);
FRAGMENT_SAMPLED(Sampler2D, wide, 2);

[shader("fragment")]
float4 blur_fs(Out i) : SV_Target
{
    float3 sum = 0;
    float total = 0;
    int n = int(ceil(blur.wide * 3));
    [loop] for (int k = -n; k <= n; k++)
    {
        float w = exp(-0.5 * float(k * k) / (blur.wide * blur.wide));
        float3 c = light.SampleLevel(i.uv + blur.step * float(k), 0).rgb;
        if (blur.threshold > 0) c = min(max(c - blur.threshold, 0.0), 12.0);
        sum += c * w;
        total += w;
    }
    return float4(sum / total, 1);
}

[shader("fragment")]
float4 finish_fs(Out i) : SV_Target
{
    float3 c = light.SampleLevel(i.uv, 0).rgb + narrow.SampleLevel(i.uv, 0).rgb * 0.28 + wide.SampleLevel(i.uv, 0).rgb * 0.24;
    c = 1 - exp(-max(c, 0.0) * 1.15);
    float3 s = select(c <= 0.0031308, c * 12.92, 1.055 * pow(max(c, 1e-6), 0.41666667) - 0.055);
    uint h = uint(i.pos.x) * 1973u + uint(i.pos.y) * 9277u;
    h = (h ^ (h >> 15)) * 0x2c1b3c6du;
    h ^= h >> 12;
    return float4(s + (float(h & 0xffff) / 65535.0 - 0.5) / 255.0, 1);
}
