// Balls of fog, thinner toward their rim. What stands in one covers the fog behind it.
#include "pass.slangh"
VERTEX_FRAME;

struct PuffIn { float4 at : TEXCOORD0; float4 color : TEXCOORD1; };  // middle and radius; light and density
struct PuffOut
{
    float4 pos : SV_Position;
    float3 at : TEXCOORD0;
    nointerpolation float4 ball : TEXCOORD1;
    nointerpolation float4 color : TEXCOORD2;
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
    return o;
}

FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, depth, 0);

// Density times (1 - r^2 / R^2), added up along the ray from its closest point.
float inside(float x, float closest2, float radius) { return x * (1 - closest2 / (radius * radius)) - x * x * x / (3 * radius * radius); }

[shader("fragment")]
float4 puff_fs(PuffOut i) : SV_Target
{
    float3 way = normalize(i.at - frame.eye.xyz);
    float3 middle = i.ball.xyz - frame.eye.xyz;
    float along = dot(middle, way);
    float closest2 = dot(middle, middle) - along * along;
    float half2 = i.ball.w * i.ball.w - closest2;
    if (half2 <= 0) discard;
    float half = sqrt(half2);
    float2 uv = i.pos.xy * frame.size.zw;
    float3 solid = world_at(frame, uv, max(depth.SampleLevel(uv, 0).r, 1e-7)) - frame.eye.xyz;
    float from_ = max(along - half, 0) - along;
    float to = min(along + half, dot(solid, way)) - along;
    if (to <= from_) discard;
    float thick = i.color.a * (inside(to, closest2, i.ball.w) - inside(from_, closest2, i.ball.w));
    float cover = 1 - exp(-thick);
    return float4(min(i.color.rgb * cover * glow_shown(frame), 60000), cover);
}
