#include "depth.slangh"
// Balls and boxes of fog, thinner toward their rim. What stands in one covers the fog behind it.
#include "pass.slangh"
#include "veil.slangh"
VERTEX_FRAME;

struct PuffIn
{
    float4 at : TEXCOORD0;     // the middle, and how far it goes from there
    float4 color : TEXCOORD1;  // light and density
    float4 half : TEXCOORD2;   // half its sides, and how soft it is
    float4 turn : TEXCOORD3;
};
struct PuffOut
{
    float4 pos : SV_Position;
    float3 at : TEXCOORD0;
    nointerpolation float4 ball : TEXCOORD1;
    nointerpolation float4 color : TEXCOORD2;
    nointerpolation float4 half : TEXCOORD3;
    nointerpolation float4 turn : TEXCOORD4;
};

[shader("vertex")]
PuffOut puff_vs(PuffIn q, uint id : SV_VertexID)
{
    float2 k = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    float3 toward = vframe.eye.xyz - q.at.xyz;
    float d = max(length(toward), 0.0001);
    toward /= d;
    float3 right = normalize(cross(abs(toward.y) > 0.999 ? float3(0, 0, 1) : float3(0, 1, 0), toward));
    float3 up = cross(toward, right);
    // From close by a ball looks wider than its middle section.
    float wide = d > q.at.w * 1.05 ? q.at.w * d / sqrt(d * d - q.at.w * q.at.w) : q.at.w * 4;
    float3 middle = d > q.at.w * 1.05 ? q.at.xyz : vframe.eye.xyz - toward * vframe.lens.x * 4;
    PuffOut o;
    o.at = middle + (right * k.x + up * k.y) * wide;
    o.pos = mul(vframe.to_clip, float4(o.at, 1));
    o.ball = q.at;
    o.color = q.color;
    o.half = q.half;
    o.turn = q.turn;
    return o;
}

// `render.World.far_fog`: another pass draws the fog near by, and here is what is left of it farther away.
struct Far
{
    float4 around;  // the mean light from all sides, times the exposure, and how many metres the other pass goes. 0 without one
};

FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Far, far, 1);
FRAGMENT_SAMPLED(DEPTH_MAP, depth, 0);
FRAGMENT_SAMPLED(Sampler3D, air, 1);

static const uint STEPS = 16;

float3 turn_back(float4 q, float3 v) { return v + 2 * cross(-q.xyz, cross(-q.xyz, v) + q.w * v); }

// The share of the sun's light that fog sends on for each unit of angle, forward more than back.
float forward(float c, float g) { return (1 - g * g) / (4 * PI * pow(max(1 + g * g - 2 * g * c, 1e-4), 1.5)); }

[shader("fragment")]
float4 puff_fs(PuffOut i) : SV_Target
{
    float3 way = normalize(i.at - frame.eye.xyz), middle = i.ball.xyz - frame.eye.xyz;
    // In a space where its sides are from -1 to 1.
    float3 at = turn_back(i.turn, -middle) / i.half.xyz, dir = turn_back(i.turn, way) / i.half.xyz;
    dir = select(abs(dir) < 1e-7, 1e-7, dir);
    float3 a = (-1 - at) / dir, b = (1 - at) / dir;
    float3 enter = min(a, b), leave = max(a, b);
    float2 uv = i.pos.xy * frame.size.zw;
    float3 solid = world_at(frame, uv, max(DEPTH_LEVEL(depth, uv, 0).r, 1e-7)) - frame.eye.xyz;
    float from_ = max(max(enter.x, max(enter.y, enter.z)), 0);
    float to = min(min(leave.x, min(leave.y, leave.z)), dot(solid, way));
    if (to <= from_) discard;
    float step = (to - from_) / STEPS, thick = 0;
    for (uint k = 0; k < STEPS; k++)
    {
        // A box whose edges are as round as it is soft. At 1 it is a ball.
        float3 p = max(abs(at + dir * (from_ + (k + 0.5) * step)) - (1 - i.half.w), 0) / i.half.w;
        thick += saturate(1 - dot(p, p));
    }
    thick *= i.color.a * step;
    float3 light = i.color.rgb * glow_shown(frame);
    if (far.around.w > 0)
    {
        thick *= smoothstep(far.around.w * 0.8, far.around.w, length(middle) + i.ball.w);
        // The same light as `fog_light.slangh` gives to the fog near by.
        float least = min(i.half.x, min(i.half.y, i.half.z));
        float bounces = 2.2 * luminance(i.color.rgb) * luminance(i.color.rgb) * saturate(i.color.a * least * 0.5);
        float3 sun = frame.sun_light.rgb * sun_left(frame, i.ball.xyz) * frame.expose.x * lerp(forward(dot(way, -frame.sun_toward.xyz), 0.55), 1 / (4 * PI), saturate(bounces));
        light = i.color.rgb * (sun + far.around.rgb) * (1 + bounces);
    }
    float cover = 1 - exp(-thick);
    float4 v = veil_before(air, uv, -mul(frame.to_view, float4(i.ball.xyz, 1)).z);
    return float4(min(light * cover * v.a + v.rgb * cover, 60000), cover);
}
