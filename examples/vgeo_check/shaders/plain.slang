// The ordinary way to draw a mesh: a vertex buffer, and a fragment shader that writes the surface.
// The tests compare `vgeo` with it. The outputs are those of `engine/vgeo/shaders/resolve.slang`.
#include "sdl.slangh"

struct Copy
{
    float4x4 to_clip; float4x4 before_clip; // jittered and not
    float4x4 to_world;                      // axes of length one
    float4 tint;
    float4 picture;                         // width, height, jitter
    uint4 who;                              // key low, key high, generation, first material
};
VERTEX_UNIFORM(Copy, copy, 0);

struct Vertex { float3 at : TEXCOORD0; float3 normal : TEXCOORD1; float2 uv : TEXCOORD2; uint material : TEXCOORD3; };
struct Out
{
    float4 pos : SV_Position;
    float3 normal : TEXCOORD0;
    float2 uv : TEXCOORD1;
    float3 before : TEXCOORD2;
    nointerpolation uint material : TEXCOORD3;
};

[shader("vertex")]
Out plain_vs(Vertex v)
{
    Out o;
    o.pos = mul(copy.to_clip, float4(v.at, 1));
    o.before = mul(copy.before_clip, float4(v.at, 1)).xyw;
    o.normal = mul(copy.to_world, float4(v.normal, 0)).xyz;
    o.uv = v.uv;
    o.material = v.material;
    return o;
}

FRAGMENT_UNIFORM(Copy, mine, 0);
FRAGMENT_SAMPLED(Sampler2DArray<float4>, colors, 0);
FRAGMENT_SAMPLED(Sampler2DArray<float4>, normals, 1);
FRAGMENT_SAMPLED(Sampler2DArray<float4>, mixes, 2);
FRAGMENT_SAMPLED(Sampler2DArray<float4>, glows, 3);
FRAGMENT_STORAGE(StructuredBuffer<float4>, materials, 4);

struct Surface { float4 g0 : SV_Target0; float4 g1 : SV_Target1; float4 g2 : SV_Target2; float2 motion : SV_Target3; };

static const uint NONE = 0xFFFFFFFF;

[shader("fragment")]
Surface plain_fs(Out i)
{
    uint m = (mine.who.w + i.material) * 6;
    float4 color = materials[m] * mine.tint;
    float4 glow = materials[m + 1];
    float4 rough = materials[m + 2];
    uint4 layers = asuint(materials[m + 3]);
    float4 turn = materials[m + 4];
    float2 uv = i.uv * turn.xy + turn.zw;
    float occlusion = 1;
    // Every texture is read, so that no derivative is taken inside a branch.
    float4 a = colors.Sample(float3(uv, layers.x == NONE ? 0 : layers.x));
    float4 b = mixes.Sample(float3(uv, layers.z == NONE ? 0 : layers.z));
    float4 c = glows.Sample(float3(uv, layers.w == NONE ? 0 : layers.w));
    if (layers.x != NONE) color *= a;
    if (layers.z != NONE) { occlusion = lerp(1, b.r, rough.w); rough.y *= b.g; rough.x *= b.b; }
    if (layers.w != NONE) glow.rgb *= c.rgb;
    float3 n = normalize(i.normal);
    float2 p = n.xy / (abs(n.x) + abs(n.y) + abs(n.z));
    if (n.z < 0) p = float2((1 - abs(p.y)) * (p.x >= 0 ? 1 : -1), (1 - abs(p.x)) * (p.y >= 0 ? 1 : -1));
    Surface o;
    o.g0 = float4(color.rgb, rough.x);
    o.g1 = float4(p, rough.y, occlusion);
    o.g2 = float4(glow.rgb * glow.a, 0);
    float2 here = (i.pos.xy - mine.picture.zw) / mine.picture.xy;
    o.motion = float2(i.before.x, -i.before.y) / i.before.z * 0.5 + 0.5 - here;
    return o;
}
