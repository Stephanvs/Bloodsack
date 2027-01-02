#include "depth.slangh"
// Puts the air over a picture of solid things: sky, haze, clouds and fog, from far to near.
#include "air.slang"
#include "float_map.slangh"
FRAGMENT_UNIFORM(AirFrame, frame, 0);
FRAGMENT_SAMPLED(Sampler2D, solid, 0);
FRAGMENT_SAMPLED(DEPTH_MAP, depths, 1);
FRAGMENT_SAMPLED(Sampler2D, view, 2);
FRAGMENT_SAMPLED(Sampler2D, through, 3);
FRAGMENT_SAMPLED(Sampler2D, again, 4);
FRAGMENT_SAMPLED(Sampler3D, haze, 5);
FRAGMENT_SAMPLED(Sampler3D, haze_through, 6);
FRAGMENT_SAMPLED(Sampler3D, fog, 7);
FRAGMENT_SAMPLED(Sampler2D, cloud, 8);
FRAGMENT_SAMPLED(AIR_FLOAT_MAP, cloud_far, 9);
FRAGMENT_SAMPLED(Sampler2D, shade, 10);

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

// One triangle that covers the screen.
[shader("vertex")]
Out compose_vs(uint id : SV_VertexID)
{
    Out o;
    o.uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(o.uv * float2(2, -2) + float2(-1, 1), 0, 1);
    return o;
}

uint mix_bits(uint3 p)
{
    uint n = p.x * 1597334677u ^ p.y * 3812015801u ^ p.z * 2798796415u;
    n = (n ^ (n >> 15)) * 2246822519u;
    n = (n ^ (n >> 13)) * 3266489917u;
    return n ^ (n >> 16);
}

float3 chance(uint n) { return float3(n & 1023, (n >> 10) & 1023, (n >> 20) & 1023) / 1023.0; }

float smooth_noise(float3 p)
{
    float3 i = floor(p), t = p - i;
    t = t * t * (3 - 2 * t);
    float sum = 0;
    for (uint k = 0; k < 8; k++)
    {
        float3 o = float3(k & 1, (k >> 1) & 1, k >> 2);
        float3 w = lerp(1 - t, t, o);
        sum += w.x * w.y * w.z * chance(mix_bits(uint3(int3(i + o) + 4096))).x;
    }
    return sum;
}

// Stars lie in the cells of a cube around the world. Each cell has one, and few are bright. A star is
// a blur of about a pixel that carries all its light, so it does not flicker as the camera turns.
// `strong` is the Milky Way's own strength beside that of the stars.
float3 stars(float3 dir, float pixel, float strong)
{
    float3 d = float3(dot(frame.stars[0].xyz, dir), dot(frame.stars[1].xyz, dir), dot(frame.stars[2].xyz, dir));
    float3 a = abs(d);
    uint face = a.x > a.y && a.x > a.z ? 0 : a.y > a.z ? 1 : 2;
    float3 q = face == 0 ? d.yzx : face == 1 ? d.zxy : d;
    if (q.z < 0) face += 3;
    float2 on = q.xy / abs(q.z) * 40;
    float3 sum = 0;
    float blur = max(pixel * 0.7, 0.0004);
    for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++)
    {
        float2 cell = floor(on) + float2(x, y);
        uint n = mix_bits(uint3(int2(cell) + 512, face));
        float3 r = chance(n);
        float2 at = (cell + r.xy) / 40;
        float3 to = float3(at, q.z < 0 ? -1 : 1);
        float3 s = normalize(face % 3 == 0 ? to.zxy : face % 3 == 1 ? to.yzx : to);
        float off = length(s - d);
        if (off > blur * 4) continue;
        // About three times more stars for each step in magnitude, down to 6.5.
        float magnitude = 6.5 + log2(max(r.z, 0.0005)) * 0.62;
        float lux = 2.54e-6 * exp(-0.921034 * magnitude);
        float warm = chance(mix_bits(uint3(n, 7, 9))).x;
        float3 color = lerp(float3(1.25, 0.95, 0.65), float3(0.75, 0.97, 1.4), smoothstep(0.1, 0.7, warm));
        sum += color * lux * exp(-0.5 * square(off / blur)) / (2 * PI * blur * blur);
    }
    // The Milky Way: many stars too faint to tell apart, with dust in front of them.
    float across = dot(d, normalize(float3(0.46, 0.49, -0.74)));
    float band = exp(-square(across / 0.22));
    if (band > 0.01)
    {
        float cloud = smooth_noise(d * 7) * 0.5 + smooth_noise(d * 15 + 31) * 0.3 + smooth_noise(d * 34 + 77) * 0.2;
        float dark = smoothstep(0.42, 0.62, smooth_noise(d * 9 + 50) * 0.6 + smooth_noise(d * 21 + 90) * 0.4) * exp(-square(across / 0.1));
        sum += float3(0.95, 0.98, 1.1) * 0.0011 * strong * band * square(cloud) * 2.2 * (1 - 0.75 * dark);
    }
    return sum;
}

// The sun, the moon and the stars beyond the air.
float3 beyond(float3 dir)
{
    float pixel = 2 * frame.up.w * frame.size.w;
    float3 sum = 0;
    float r = length(dir - frame.sun.xyz) / frame.planet.w;
    float edge = pixel / frame.planet.w;
    float disc = saturate((1 - r) / edge + 0.5);
    if (disc > 0)
    {
        // The edge of the sun is darker and redder (Hestroffer and Magnan, 1998).
        float3 fall = float3(0.397, 0.503, 0.652);
        float3 shade = pow(sqrt(max(1 - r * r, 0.0004)), fall) * (2 + fall) / 2;
        sum += frame.sun_light.rgb * shade * disc / (PI * square(frame.planet.w));
    }
    float hidden = 0;
    float3 off = (dir - frame.moon.xyz) / frame.ground.w;
    r = length(off);
    if (r < 1.5)
    {
        hidden = saturate((1 - r) * frame.ground.w / pixel + 0.5);
        float3 n = normalize(off - frame.moon.xyz * sqrt(max(1 - r * r, 0)));
        // Moon dust looks almost equally bright from its middle to its edge.
        float lit = pow(saturate(dot(n, frame.sun.xyz)), 0.45);
        float seas = smoothstep(0.38, 0.62, smooth_noise(n * 1.9 + 11) * 0.65 + smooth_noise(n * 5 + 3) * 0.35);
        float rough = smooth_noise(n * 14 + 60) * 0.25 + 0.87;
        sum += frame.stars[1].w * float3(1.02, 1, 0.94) * hidden * lit * rough * lerp(0.55, 1.15, seas);
    }
    if (frame.stars[0].w > 0) sum += (stars(dir, pixel, frame.night.w) * frame.stars[0].w + frame.night.rgb) * (1 - hidden);
    return sum;
}

// The colour of the ground seen from high up: the planet's own near the origin, and land and sea
// beyond it. w is 1 on the sea.
float4 far_ground(float3 at)
{
    float3 n = up_at(frame, at, 0);
    float away = max(smoothstep(30000, 400000, length(at.xz)), smoothstep(200000, 900000, frame.eye.w)) * smoothstep(35000, 150000, frame.eye.w);
    float pole = abs(dot(n, frame.stars[1].xyz));
    float land = 0, size = 0.5;
    float3 p = n * 2.1 + 5.2;
    for (uint i = 0; i < 6; i++)
    {
        land += smooth_noise(p) * size;
        size *= 0.52;
        p = p * 2.13 + 1.7;
    }
    float level = lerp(0.36, 0.6, frame.moon_light.w);
    float sea = frame.moon_light.w > 0 ? 1 - smoothstep(level - 0.004, level + 0.004, land) : 0;
    float dry = smoothstep(0.35, 0.65, smooth_noise(n * 6 + 20) + 0.25 - abs(pole - 0.45));
    float3 color = lerp(float3(0.05, 0.085, 0.03), float3(0.3, 0.22, 0.13), dry) * (0.7 + 0.6 * smooth_noise(n * 90));
    color = lerp(color, float3(0.7, 0.75, 0.8), smoothstep(0.9, 0.96, pole + 0.06 * smooth_noise(n * 30)));
    color = lerp(color, float3(0.006, 0.018, 0.045), sea);
    return float4(lerp(frame.ground.rgb, color, away), sea * away);
}

float3 lit_ground(float3 at, float3 dir)
{
    float4 color = far_ground(at);
    float3 light = color.rgb * ground_light(frame, through, again, at);
    if (color.w > 0)
    {
        // The sun mirrored in the waves (Cox and Munk's slopes for a light wind).
        float3 n = up_at(frame, at, 0), h = normalize(frame.sun.xyz - dir);
        float c = saturate(dot(n, h)), v = max(-dot(n, dir), 0.05), u = dot(n, frame.sun.xyz);
        float rough = 0.035, slope = (1 - c * c) / max(c * c, 1e-4);
        float mirror = 0.02 + 0.98 * pow(1 - saturate(dot(h, -dir)), 5);
        if (u > 0) light += frame.sun_light.rgb * from_space(frame, through, 0, u, frame.planet.w).exact * mirror * exp(-slope / rough) / (PI * rough * square(square(c)) * 4 * v) * color.w;
    }
    return light;
}

float3 sky(float3 dir)
{
    float3 eye = frame.eye.xyz;
    float ground = ground_hit(frame, eye, dir);
    if (frame.sun.w > 0)
    {
        Seen s = march_air(frame, through, again, shade, eye, dir, 0, 1e9, 48);
        return s.light + (ground > 0 ? s.soft * lit_ground(eye + dir * ground, dir) : s.through * beyond(dir));
    }
    float3 light = view.SampleLevel(pack_sky(frame, dir), 0).rgb;
    if (ground > 0) return light;
    return light + to_space(frame, through, frame.eye.w, dot(up_at(frame, eye, frame.eye.w), dir)).exact * beyond(dir);
}

[shader("fragment")]
float4 compose_fs(Out i) : SV_Target
{
    float longer;
    float3 dir = ray_through(frame, i.uv, longer);
    float raw = DEPTH_LEVEL(depths, i.uv, 0).r;
    bool empty = raw == frame.depth.z;
    float depth = 1e7;
    float3 color;
    if (empty)
    {
        color = sky(dir);
        float g = ground_hit(frame, frame.eye.xyz, dir);
        if (g > 0) depth = g / longer;
    }
    else
    {
        depth = linear_depth(frame, raw);
        Seen h = haze_to(frame, haze, haze_through, i.uv, depth * longer);
        // What is solid has the exposure of the picture, and the air has the one that it is kept at.
        color = h.light + h.through * solid.SampleLevel(i.uv, 0).rgb / max(frame.shown.x, 1e-6);
    }
    if (frame.cloud_more.z > 0)
    {
        // The cloud's own light already has the haze before it.
        float4 c = sharp_at(cloud, i.uv, frame.cloud_size.zw);
        c.a = min(c.a, 1);
        // A cloud that a thing stands in covers it softly.
        float over = empty ? 1 : saturate((depth * longer - AIR_FLOAT_LINEAR(cloud_far, i.uv, 0).r * 1000) / 400);
        color = lerp(color, c.rgb + c.a * color, over);
    }
    Fogged g = fog_to(frame, fog, shade, i.uv, dir, depth * longer);
    return float4(min((g.light + g.through * color) * frame.shown.x, 60000), 1);
}
