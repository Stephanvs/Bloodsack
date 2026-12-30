// Lights a resolved surface for the pictures of this package: one sun, a sky and some haze.
#include "sdl.slangh"

struct Scene
{
    float4 eye;     // position, near
    float4 right;   // axis, slope
    float4 up;      // axis, slope
    float4 forward; // axis, how fast haze thickens
    float4 size;
    float4 toward;  // the sun's light, then how much shadows count
    float4x4 to_shadow;
};
COMPUTE_UNIFORM(Scene, scene, 0);
COMPUTE_SAMPLED(Sampler2D<float4>, g0, 0);
COMPUTE_SAMPLED(Sampler2D<float4>, g1, 1);
COMPUTE_SAMPLED(Sampler2D<float4>, g2, 2);
COMPUTE_SAMPLED(Sampler2D<float>, depth, 3);
COMPUTE_SAMPLED(Sampler2DShadow, shadow, 4);
[[vk::image_format("rgba8")]] COMPUTE_WRITE(RWTexture2D<float4>, picture, 0);

float3 sky(float3 d)
{
    float up = saturate(d.y);
    float sun = saturate(dot(d, -scene.toward.xyz));
    return lerp(float3(0.60, 0.64, 0.68), float3(0.13, 0.27, 0.55), pow(up, 0.55)) + float3(1.0, 0.75, 0.45) * (0.25 * pow(sun, 24) + 2 * pow(sun, 1500));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void light_cs(uint3 pixel : SV_DispatchThreadID)
{
    if (any(float2(pixel.xy) >= scene.size.xy)) return;
    float2 uv = (float2(pixel.xy) + 0.5) / scene.size.xy;
    float3 ray = scene.forward.xyz + scene.right.xyz * ((uv.x * 2 - 1) * scene.right.w) + scene.up.xyz * ((1 - uv.y * 2) * scene.up.w);
    float d = depth.SampleLevel(uv, 0);
    float3 toward = normalize(ray);
    float3 color = sky(toward);
    if (d > 0) {
        float z = scene.eye.w / d;
        float3 at = scene.eye.xyz + ray * z;
        float4 base = g0.SampleLevel(uv, 0);
        float4 n4 = g1.SampleLevel(uv, 0);
        float3 n = float3(n4.xy, 1 - abs(n4.x) - abs(n4.y));
        float t = max(-n.z, 0);
        n = normalize(float3(n.x + (n.x >= 0 ? -t : t), n.y + (n.y >= 0 ? -t : t), n.z));
        float lit = saturate(dot(n, -scene.toward.xyz));
        if (scene.toward.w > 0 && lit > 0) {
            float3 s = mul(scene.to_shadow, float4(at + n * 0.05, 1)).xyz;
            float2 suv = float2(s.x, -s.y) * 0.5 + 0.5;
            if (all(suv > 0) && all(suv < 1)) lit *= lerp(1, shadow.SampleCmpLevelZero(suv, s.z - 0.0005), scene.toward.w);
        }
        float3 h = normalize(-scene.toward.xyz - toward);
        float shine = pow(saturate(dot(n, h)), lerp(120, 4, n4.z)) * (1 - n4.z) * 0.6;
        float3 light = float3(2.3, 1.95, 1.5) * lit + lerp(float3(0.20, 0.15, 0.11), float3(0.22, 0.30, 0.44), n.y * 0.5 + 0.5) * n4.w;
        float3 seen = base.rgb * light + shine * lit + g2.SampleLevel(uv, 0).rgb;
        float haze = 1 - exp(-length(ray) * z * scene.forward.w);
        color = lerp(seen, sky(normalize(float3(toward.x, max(toward.y, 0.02), toward.z))), haze);
    }
    // A shoulder for bright light, then a gamma.
    color *= 0.75;
    color = color * (2.51 * color + 0.03) / (color * (2.43 * color + 0.59) + 0.14);
    picture[pixel.xy] = float4(pow(saturate(color), 1 / 2.2), 1);
}
