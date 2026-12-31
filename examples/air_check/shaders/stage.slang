// Solid things to put air over: boxes and hills, traced for each pixel. They stand in for a renderer.
#include "../../../engine/air/shaders/air.slang"
FRAGMENT_UNIFORM(AirFrame, frame, 0);

struct Box { float4 low; float4 high; float4 color; };
// `what`: boxes, 1 for hills, 1 for white walls without light, share of the sky's light
struct Bulb { float4 at; float4 color; float4 way; };
struct Things { float4 what; Box boxes[24]; Bulb bulbs[4]; };
FRAGMENT_UNIFORM(Things, things, 1);
FRAGMENT_SAMPLED(Sampler2D, shade, 0);

struct Out { float4 pos : SV_Position; float2 uv : TEXCOORD0; };

[shader("vertex")]
Out stage_vs(uint id : SV_VertexID)
{
    Out o;
    o.uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(o.uv * float2(2, -2) + float2(-1, 1), 0, 1);
    return o;
}

float chance(int2 p)
{
    uint n = uint(p.x) * 1597334677u ^ uint(p.y) * 3812015801u;
    n = (n ^ (n >> 15)) * 2246822519u;
    n = (n ^ (n >> 13)) * 3266489917u;
    return ((n ^ (n >> 16)) & 0xffffff) / 16777216.0;
}

float noise(float2 p)
{
    int2 i = int2(floor(p));
    float2 t = p - i;
    t = t * t * t * (t * (t * 6 - 15) + 10);
    return lerp(lerp(chance(i), chance(i + int2(1, 0)), t.x), lerp(chance(i + int2(0, 1)), chance(i + int2(1, 1)), t.x), t.y);
}

float hills(float2 p, uint octaves)
{
    float sum = 0, size = 1, all = 0;
    float2 q = p / 5200 + 7.3;
    for (uint i = 0; i < octaves; i++)
    {
        float n = 1 - abs(noise(q) * 2 - 1);
        sum += n * n * size;
        all += size;
        size *= 0.47;
        q = float2(q.x * 1.6 + q.y * 1.2, q.y * 1.6 - q.x * 1.2) + 3.1;
    }
    float far = smoothstep(500, 9000, length(p));
    return (sum / all) * far * 2300 - 60 * far - 1;
}

// The nearest box along a ray.
float hit_boxes(float3 at, float3 dir, float most, out uint which, out float3 normal)
{
    which = 99;
    normal = float3(0, 1, 0);
    for (uint i = 0; i < uint(things.what.x); i++)
    {
        float3 a = (things.boxes[i].low.xyz - at) / dir, b = (things.boxes[i].high.xyz - at) / dir;
        float3 lo = min(a, b), hi = max(a, b);
        float near = max(lo.x, max(lo.y, lo.z)), far = min(hi.x, min(hi.y, hi.z));
        if (near > far || near < 0.0005 || near >= most) continue;
        most = near;
        which = i;
        normal = near == lo.x ? float3(-sign(dir.x), 0, 0) : near == lo.y ? float3(0, -sign(dir.y), 0) : float3(0, 0, -sign(dir.z));
    }
    return most;
}

struct Solid { float4 color : SV_Target; float depth : SV_Depth; };

[shader("fragment")]
Solid stage_fs(Out i)
{
    float longer;
    float3 dir = ray_through(frame, i.uv, longer);
    float3 eye = frame.eye.xyz;
    uint which;
    float3 n;
    float t = hit_boxes(eye, dir, 1e8, which, n);
    float3 color = which < 24 ? things.boxes[which].color.rgb : 0;
    if (things.what.y > 0)
    {
        float s = 200, last = 0;
        for (uint k = 0; k < 220 && s < 60000; k++)
        {
            float3 p = eye + dir * s;
            float over = p.y - hills(p.xz, 5);
            if (over < 0) break;
            if (p.y > 2600 && dir.y > 0) { s = 1e8; break; }
            last = s;
            s += max(over * 0.45, s * 0.006);
        }
        if (s < min(t, 60000))
        {
            for (uint k = 0; k < 12; k++)
            {
                float mid = (s + last) * 0.5;
                float3 p = eye + dir * mid;
                if (p.y < hills(p.xz, 9)) s = mid; else last = mid;
            }
            t = s;
            float3 p = eye + dir * t;
            float e = max(t * 0.0012, 3);
            n = normalize(float3(hills(p.xz - float2(e, 0), 9) - hills(p.xz + float2(e, 0), 9), 2 * e, hills(p.xz - float2(0, e), 9) - hills(p.xz + float2(0, e), 9)));
            float snow = smoothstep(1100, 1500, p.y + 500 * (n.y - 0.75));
            color = lerp(lerp(float3(0.16, 0.14, 0.12), float3(0.07, 0.11, 0.035), smoothstep(0.8, 0.93, n.y)), 0.8, snow * smoothstep(0.55, 0.75, n.y));
            which = 0;
        }
    }
    Solid o;
    o.color = 0;
    o.depth = frame.depth.z;
    if (which > 23 || t >= 1e8) return o;
    float3 at = eye + dir * t;
    float3 way = frame.sun_way();
    uint blocked;
    float3 unused;
    hit_boxes(at + n * 0.002, way, 1e8, blocked, unused);
    float3 light = frame.fog_sun.rgb * max(dot(n, way), 0) * (blocked < 24 ? 0 : 1) * cloud_shadow(frame, shade, at) / PI + ambient_on(frame, n) * things.what.w;
    for (uint b = 0; b < 4; b++)
    {
        float3 to = things.bulbs[b].at.xyz - at;
        float d = length(to);
        if (things.bulbs[b].at.w == 0 || d > things.bulbs[b].at.w) continue;
        to /= d;
        float cone = things.bulbs[b].way.w;
        float in_cone = cone < -1 ? 1 : smoothstep(cone, lerp(cone, 1, 0.5), dot(-to, things.bulbs[b].way.xyz));
        hit_boxes(at + n * 0.002, to, d, blocked, unused);
        // Fog on the way takes its share.
        light += things.bulbs[b].color.rgb * in_cone * max(dot(n, to), 0) * (blocked < 24 ? 0 : 1) * exp(-fog_between(frame, at.y, to.y, d)) / (d * d * PI);
    }
    o.color = float4(color * light, 1);
    o.depth = (longer / t - frame.depth.y) / frame.depth.x;
    return o;
}

struct Light { float4 at; float4 right; float4 up; float4 way; };
FRAGMENT_UNIFORM(Light, light, 2);

struct Depth { float depth : SV_Depth; };

// The boxes as the sun sees them: a square `right.w * 2` wide around `at`, `way.w` deep.
[shader("fragment")]
Depth stage_shadow_fs(Out i)
{
    float3 from = light.at.xyz + light.right.xyz * ((i.uv.x * 2 - 1) * light.right.w) + light.up.xyz * ((1 - i.uv.y * 2) * light.right.w);
    uint which;
    float3 n;
    Depth o;
    o.depth = saturate(hit_boxes(from, light.way.xyz, light.way.w, which, n) / light.way.w);
    return o;
}
