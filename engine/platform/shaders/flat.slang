// Every 2D thing is one instanced square: an image, a box with round corners, or a letter.
#include "sdl.slangh"

struct View { float2 size; float2 unused; };
VERTEX_UNIFORM(View, view, 0);

struct Quad
{
    float4 box : TEXCOORD0;    // centre and half size, in pixels from the top left
    float4 how : TEXCOORD1;    // cosine and sine of the turn, kind, corner radius or stroke weight
    float4 color : TEXCOORD2;  // linear, not multiplied by alpha
    float4 uv : TEXCOORD3;
};

struct Out
{
    float4 pos : SV_Position;
    float4 color : TEXCOORD0;
    float2 uv : TEXCOORD1;
    float2 local : TEXCOORD2;              // pixels from the centre, before the turn
    nointerpolation float4 shape : TEXCOORD3; // half size, kind, radius or weight
};

[shader("vertex")]
Out flat_vs(Quad q, uint id : SV_VertexID)
{
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    // A box gets one more pixel on each side, so its smooth edge is not cut off.
    float2 grown = q.box.zw + (q.how.z == 1 ? 1 : 0);
    float2 local = corner * grown;
    float2 at = q.box.xy + float2(local.x * q.how.x - local.y * q.how.y, local.x * q.how.y + local.y * q.how.x);
    Out o;
    o.pos = float4(at.x / view.size.x * 2 - 1, 1 - at.y / view.size.y * 2, 0, 1);
    o.color = q.color;
    o.uv = lerp(q.uv.xy, q.uv.zw, corner * 0.5 + 0.5);
    o.local = local;
    o.shape = float4(q.box.zw, q.how.zw);
    return o;
}

FRAGMENT_SAMPLED(Sampler2D, image, 0);
FRAGMENT_SAMPLED(Sampler2D, letters, 1);

[shader("fragment")]
float4 flat_fs(Out i) : SV_Target
{
    float4 color = i.color;
    float4 texel = image.Sample(i.uv);
    float near = letters.Sample(i.uv).r;
    if (i.shape.z == 0) {
        color *= texel;
    } else if (i.shape.z == 1) {
        float2 q = abs(i.local) - i.shape.xy + i.shape.w;
        float outside = length(max(q, 0)) + min(max(q.x, q.y), 0) - i.shape.w;
        color.a *= saturate(0.5 - outside);
    } else {
        // The atlas holds 1 on a stroke and 0 at 8 units from it. The weight is in units. A cell is 34
        // units wide, so its size on screen says how many pixels one unit is. Screen derivatives would
        // say it too, but backends take them from different pixels.
        float pixels = i.shape.x * 2 / 34;
        color.a *= saturate(((near - 1) * 8 + i.shape.w) * pixels + 0.5);
    }
    return float4(color.rgb * color.a, color.a);
}
