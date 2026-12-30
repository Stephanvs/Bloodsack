// A ball without a mesh: each pixel works out where its ray meets it.
#include "pass.slangh"

struct Ball { float4 at; float4 color; float4x4 from_map; };   // middle and radius; colour and roughness; shadow map to world
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Ball, ball, 1);

// How far along a ray the ball is, or -1.
float meet(float3 from_, float3 way)
{
    float3 to = ball.at.xyz - from_;
    float along = dot(to, way);
    // How far the ray passes from the middle. A shadow map starts half a kilometre away, and there the
    // shorter formula, dot(to, to) - along * along, is off by centimetres.
    float3 off = to - way * along;
    float inside = ball.at.w * ball.at.w - dot(off, off);
    return inside <= 0 ? -1 : along - sqrt(inside);
}

struct Out
{
    float4 surface : SV_Target0;
    float4 albedo : SV_Target1;
    float4 glow : SV_Target2;
    float2 motion : SV_Target3;
    float depth : SV_Depth;
};

[shader("fragment")]
Out orb_fs(Cover i)
{
    float3 way = normalize(world_at(frame, i.uv, 0.5) - frame.eye.xyz);
    float t = meet(frame.eye.xyz, way);
    if (t <= 0) discard;
    float3 at = frame.eye.xyz + way * t;
    Out o;
    o.surface = float4(fold(normalize(at - ball.at.xyz)), ball.color.a, 1);
    o.albedo = float4(ball.color.rgb, 0);
    o.glow = 0;
    float4 now = mul(frame.to_clip_now, float4(at, 1)), last = mul(frame.to_clip_last, float4(at, 1));
    o.motion = (last.xy / last.w - now.xy / now.w) * float2(0.5, -0.5);
    float4 p = mul(frame.to_clip, float4(at, 1));
    o.depth = p.z / p.w;
    return o;
}

// The same ball as the sun sees it. Rays run side by side through the map, and depth grows evenly.
[shader("fragment")]
float orb_shadow_fs(Cover i) : SV_Depth
{
    float2 at = float2(i.uv.x * 2 - 1, 1 - i.uv.y * 2);
    float3 near = mul(ball.from_map, float4(at, 0, 1)).xyz, far = mul(ball.from_map, float4(at, 1, 1)).xyz;
    float t = meet(near, normalize(far - near));
    if (t <= 0) discard;
    return t / length(far - near);
}
