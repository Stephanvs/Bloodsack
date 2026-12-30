// Every 2D thing is one instanced square: an image, a box with round corners, or a letter.
#include "pass.slangh"
VERTEX_FRAME;

struct View { float2 size; float2 unused; };
VERTEX_UNIFORM(View, view, 1);

struct Quad
{
    float4 box : TEXCOORD0;    // centre and half size, in pixels from the top left
    float4 how : TEXCOORD1;    // cosine and sine of the turn, kind (plus 4 when it adds light), and the corner
                               // radius, the stroke weight or the place of its image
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
    float2 grown = q.box.zw + (q.how.z == 1 || q.how.z == 5 ? 1 : 0);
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

FRAGMENT_SAMPLED(Sampler2D, image0, 0);
FRAGMENT_SAMPLED(Sampler2D, image1, 1);
FRAGMENT_SAMPLED(Sampler2D, image2, 2);
FRAGMENT_SAMPLED(Sampler2D, image3, 3);
FRAGMENT_SAMPLED(Sampler2D, image4, 4);
FRAGMENT_SAMPLED(Sampler2D, image5, 5);
FRAGMENT_SAMPLED(Sampler2D, image6, 6);
FRAGMENT_SAMPLED(Sampler2D, image7, 7);
FRAGMENT_SAMPLED(Sampler2D, letters, 8);

[shader("fragment")]
float4 flat_fs(Out i) : SV_Target
{
    float4 color = i.color;
    float kind = i.shape.z >= 4 ? i.shape.z - 4 : i.shape.z;
    float2 dx = ddx(i.uv), dy = ddy(i.uv);
    if (kind == 0) {
        float4 texel;
        switch (uint(i.shape.w)) {
            case 0: texel = image0.SampleGrad(i.uv, dx, dy); break;
            case 1: texel = image1.SampleGrad(i.uv, dx, dy); break;
            case 2: texel = image2.SampleGrad(i.uv, dx, dy); break;
            case 3: texel = image3.SampleGrad(i.uv, dx, dy); break;
            case 4: texel = image4.SampleGrad(i.uv, dx, dy); break;
            case 5: texel = image5.SampleGrad(i.uv, dx, dy); break;
            case 6: texel = image6.SampleGrad(i.uv, dx, dy); break;
            default: texel = image7.SampleGrad(i.uv, dx, dy); break;
        }
        color *= texel;
    } else if (kind == 1) {
        float2 q = abs(i.local) - i.shape.xy + i.shape.w;
        float outside = length(max(q, 0)) + min(max(q.x, q.y), 0) - i.shape.w;
        color.a *= saturate(0.5 - outside);
    } else {
        // The atlas holds 1 on a stroke and 0 at 8 units from it. The weight is in units. A cell is 34
        // units wide, so its size on screen says how many pixels one unit is. Screen derivatives would
        // say it too, but backends take them from different pixels.
        float near = letters.SampleLevel(i.uv, 0).r;
        float pixels = i.shape.x * 2 / 34;
        color.a *= saturate(((near - 1) * 8 + i.shape.w) * pixels + 0.5);
    }
    // Colours are multiplied by their cover. Light that only adds covers nothing.
    return float4(color.rgb * color.a, i.shape.z >= 4 ? 0 : color.a);
}
