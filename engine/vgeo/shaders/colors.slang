// A picture for people: every cluster, level, triangle or copy in a colour of its own, with a little
// light from above so that shapes can be told apart.
#include "common.slang"
struct Step { uint what; uint unused0; uint unused1; uint unused2; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Step, step, 1);
COMPUTE_SAMPLED(Sampler2D<float4>, g1, 0);
COMPUTE_READ(StructuredBuffer<uint4>, visible, 1);
COMPUTE_READ(StructuredBuffer<uint>, records, 2);
[[vk::image_format("r32ui")]] COMPUTE_WRITE(RWTexture2D<uint>, ids, 0);
[[vk::image_format("rgba8")]] COMPUTE_WRITE(RWTexture2D<float4>, picture, 1);

float3 hue(uint n)
{
    n = (n ^ (n >> 15)) * 0x2C1B3C6Du;
    n = (n ^ (n >> 12)) * 0x297A2D39u;
    n ^= n >> 15;
    return 0.25 + 0.75 * float3(n & 255, (n >> 8) & 255, (n >> 16) & 255) / 255;
}

// Blue for the source, then green, yellow and red for ever coarser levels.
float3 warmth(uint level)
{
    float t = min(level / 9.0, 1) * 4;
    return saturate(float3(t - 1.5, min(t, 4.5 - t), 1.5 - t)) * 0.85 + 0.1;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void colors_cs(uint3 pixel : SV_DispatchThreadID)
{
    float2 size = frame.now.picture.xy;
    if (any(float2(pixel.xy) >= size)) return;
    uint id = ids[pixel.xy];
    if (id == 0) {
        picture[pixel.xy] = float4(0.02, 0.02, 0.03, 1);
        return;
    }
    uint4 entry = visible[(id >> 7) - 1];
    float3 color;
    if (step.what == 0) color = hue(entry.y * 7919 + instance_in(entry.x));
    else if (step.what == 1) color = warmth((records[entry.y * RECORD_WORDS + 14] >> 24) & 31);
    else if (step.what == 2) color = hue(id * 31 + entry.y);
    else if (step.what == 3) color = hue(instance_in(entry.x) + 1);
    else color = lerp(float3(0.15, 0.25, 0.6), float3(1, 0.55, 0.1), blend_in(entry.x)); // how far it has blended
    float3 n = unfold(g1.SampleLevel((float2(pixel.xy) + 0.5) / size, 0).xy);
    float light = 0.45 + 0.55 * saturate(dot(n, normalize(float3(0.4, 0.8, 0.45))));
    picture[pixel.xy] = float4(color * light, 1);
}
