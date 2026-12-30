// Sees the scene with one ray for each pixel, and compares what the ray finds with what the renderer drew there.
#define RAYS_TEXTURES 3
#define RAYS_BUFFERS 5
#define RAYS_LOST 2
#include "../../../engine/rays/shaders/rays.slangh"

COMPUTE_FRAME;
struct Mine { uint4 tile; uint show; uint a; uint b; uint c; };
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_SAMPLED(Sampler2D, albedo, 2);
COMPUTE_WRITE(RWTexture2D<float4>, look, 0);
COMPUTE_WRITE(RWStructuredBuffer<uint>, counts, 1);

// What `show` asks for.
static const uint COMPARE = 0, BASE = 1, NORMAL = 2, LIGHT = 3, RACE_FIRST = 4, RACE_SURFACE = 5, RACE_SHADOW = 6, RACE_BOUNCE = 7;

uint scramble(uint x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; return x ^ (x >> 16); }
float chance(inout uint s) { s = scramble(s + 0x9E3779B9u); return float(s >> 8) / 16777216.0; }

float3 around(float3 n, inout uint seed)
{
    float a = chance(seed), b = chance(seed) * 2 * PI;
    float3 x = normalize(abs(n.x) > 0.5 ? cross(n, float3(0, 1, 0)) : cross(n, float3(1, 0, 0))), y = cross(n, x);
    return normalize((x * cos(b) + y * sin(b)) * sqrt(a) + n * sqrt(1 - a));
}

Ray limited(Ray r) { r.steps = rays_steps(mine.tile); return r; }

[shader("compute")]
[numthreads(8, 8, 1)]
void look_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!rays_pixel(mine.tile, id.xy, pixel)) return;
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float3 way = normalize(world_at(frame, uv, 0.5) - frame.eye.xyz);
    Ray r = ray(frame.eye.xyz, way);
    r.steps = rays_steps(mine.tile);
    // The angle of one pixel in the middle of the picture, as sharp as the renderer draws its textures.
    r.spread = 2 / (length(frame.to_clip[1].xyz) * frame.size.y) * exp2(frame.counts.y);
    float d = depth.SampleLevel(uv, 0).r;
    uint seed = scramble(pixel.x + pixel.y * 7919);
    if (mine.show >= RACE_SHADOW) {
        // Rays from what the renderer drew, as passes cast them.
        if (d <= 0) { look[pixel] = 0; return; }
        float3 at = world_at(frame, uv, d), n = unfold(surface.SampleLevel(uv, 0).xy);
        float3 from_ = leave(at, n, view_distance(frame, d));
        if (mine.show == RACE_SHADOW) { look[pixel] = trace_any(limited(ray(from_, -frame.sun_toward.xyz))) ? 0 : 1; return; }
        Ray q = limited(ray(from_, around(n, seed)));
        Hit g = trace_closest(q);
        look[pixel] = met(g) ? float4(plain_at(q, g).color, 1) : float4(0.5, 0.6, 0.8, 1);
        return;
    }
    if (mine.show == COMPARE && d > 0) InterlockedAdd(counts[7], 1);
    Hit h = trace_closest(r);
    if (mine.show == RACE_FIRST) { look[pixel] = h.far * 0.05; return; }
    if (!met(h)) {
        look[pixel] = float4(0.45, 0.55, 0.7, 1);
        InterlockedAdd(counts[0], 1);
        if (d > 0) { InterlockedAdd(counts[1], 1); look[pixel] = float4(1, 0, 1, 1); }
        return;
    }
    Found f = surface_at(r, h);
    if (mine.show == RACE_SURFACE || mine.show == BASE) { look[pixel] = float4(f.base + f.glow, 1); return; }
    if (mine.show == NORMAL) { look[pixel] = float4(f.normal * 0.5 + 0.5, 1); return; }
    if (mine.show == LIGHT) {
        float3 light = float3(0.25, 0.3, 0.38);
        float nl = dot(f.normal, -frame.sun_toward.xyz);
        if (nl > 0 && !trace_any(limited(ray(leave(f.at, f.flat_normal, h.far), -frame.sun_toward.xyz)))) light += 0.9 * nl;
        look[pixel] = float4(sqrt(saturate(f.base * light + f.glow)), 1);
        return;
    }
    float4 s = surface.SampleLevel(uv, 0), b = albedo.SampleLevel(uv, 0);
    float mine_far = mul(frame.to_clip, float4(f.at, 1)).w, drawn_far = view_distance(frame, d);
    InterlockedAdd(counts[0], 1);
    // The edge of a thing can fall on either side of a pixel's middle, and then everything differs.
    if (d <= 0 || abs(mine_far - drawn_far) > 0.002 * drawn_far + 0.0005) { InterlockedAdd(counts[1], 1); look[pixel] = float4(1, 0, 1, 1); return; }
    float off = length(unfold(s.xy) - f.normal);
    float3 wrong = abs(b.rgb - f.base);
    InterlockedAdd(counts[2], off > 0.02 ? 1 : 0);
    InterlockedAdd(counts[3], uint(min(off, 1) * 1000));
    InterlockedAdd(counts[4], any(wrong > 0.02) ? 1 : 0);
    InterlockedAdd(counts[5], uint(dot(wrong, 1) / 3 * 10000));
    InterlockedAdd(counts[6], abs(s.z - f.roughness) > 0.02 || abs(b.a - f.metallic) > 0.02 ? 1 : 0);
    look[pixel] = float4(saturate(wrong * 8), 1) + float4(0, 0, saturate(off * 4), 0);
}
