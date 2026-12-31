// Every 2D thing is one instanced square: an image, a box with round corners, or a letter.
#include "pass.slangh"
VERTEX_FRAME;

struct View { float2 size; float2 unused; };
VERTEX_UNIFORM(View, view, 1);

struct Quad
{
    float4 box : TEXCOORD0;    // centre and half size, in pixels from the top left
    float4 how : TEXCOORD1;    // cosine and sine of the turn, kind (plus 4 when it adds light, 8 when it multiplies
                               // and 12 when it screens), and the corner radius, the stroke weight, or the place of its image plus 8 times its samples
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
    nointerpolation float4 part : TEXCOORD4;  // the part of the image
};

[shader("vertex")]
Out flat_vs(Quad q, uint id : SV_VertexID)
{
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    // A box and an image that is turned get one more pixel on each side, so their smooth edge is not cut off.
    float kind = q.how.z - 4 * floor(q.how.z / 4);
    float2 grown = q.box.zw + (kind == 1 || kind == 3 ? 1 : 0);
    float2 local = corner * grown;
    float2 at = q.box.xy + float2(local.x * q.how.x - local.y * q.how.y, local.x * q.how.y + local.y * q.how.x);
    Out o;
    o.pos = float4(at.x / view.size.x * 2 - 1, 1 - at.y / view.size.y * 2, 0, 1);
    o.color = q.color;
    o.uv = lerp(q.uv.xy, q.uv.zw, local / max(q.box.zw, 1e-6) * 0.5 + 0.5);
    o.part = float4(min(q.uv.xy, q.uv.zw), max(q.uv.xy, q.uv.zw));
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

float4 texel_of(uint image, float2 uv, float2 dx, float2 dy)
{
    switch (image) {
        case 0: return image0.SampleGrad(uv, dx, dy);
        case 1: return image1.SampleGrad(uv, dx, dy);
        case 2: return image2.SampleGrad(uv, dx, dy);
        case 3: return image3.SampleGrad(uv, dx, dy);
        case 4: return image4.SampleGrad(uv, dx, dy);
        case 5: return image5.SampleGrad(uv, dx, dy);
        case 6: return image6.SampleGrad(uv, dx, dy);
        default: return image7.SampleGrad(uv, dx, dy);
    }
}

// How much of a pixel a stripe covers whose edge is `outside` pixels away, and which is `half_wide` wide on each side of
// its middle. One that is thinner than a pixel gets fainter, and not less thin.
float covered(float outside, float half_wide)
{
    return saturate(0.5 - outside) * (half_wide < 0.5 ? 2 * half_wide / ((0.5 + half_wide) * (0.5 + half_wide)) : 1);
}

[shader("fragment")]
float4 flat_fs(Out i) : SV_Target
{
    float4 color = i.color;
    float way = floor(i.shape.z / 4), kind = i.shape.z - 4 * way;
    float2 dx = ddx(i.uv), dy = ddy(i.uv);
    if (kind == 0 || kind == 3) {
        // Images have no smaller copies, because the parts of a sheet would run into each other. One that is drawn
        // smaller than it is, or pixel art that is turned, takes several samples over the area of the pixel instead.
        uint how = uint(i.shape.w), image = how % 8, n = max(how / 8, 1);
        float4 sum = 0;
        for (uint y = 0; y < n; y++) for (uint x = 0; x < n; x++) {
            float2 off = (float2(x, y) + 0.5) / n - 0.5;
            // Never from beside the part, where another one may be.
            float4 texel = texel_of(image, clamp(i.uv + dx * off.x + dy * off.y, i.part.xy, i.part.zw), dx, dy);
            sum += float4(texel.rgb * texel.a, texel.a);
        }
        color *= float4(sum.rgb / max(sum.a, 1e-6), sum.a / (n * n));
        if (kind == 3) {
            float2 q = abs(i.local) - i.shape.xy;
            color.a *= covered(q.x, i.shape.x) * covered(q.y, i.shape.y);
        }
    } else if (kind == 1) {
        float2 q = abs(i.local) - i.shape.xy + i.shape.w;
        float outside = length(max(q, 0)) + min(max(q.x, q.y), 0) - i.shape.w;
        color.a *= covered(outside, min(i.shape.x, i.shape.y));
    } else {
        // The atlas holds 1 on a stroke and 0 at 8 units from it. The weight is in units. A cell is 34
        // units wide, so its size on screen says how many pixels one unit is. Screen derivatives would
        // say it too, but backends take them from different pixels.
        float near = letters.SampleLevel(i.uv, 0).r;
        float pixels = i.shape.x * 2 / 34;
        color.a *= covered((1 - near) * 8 * pixels - i.shape.w * pixels, i.shape.w * pixels);
    }
    // A filter says how much it leaves of what is behind: all of it where it covers nothing.
    if (way == 2) return float4(1 - color.a + color.rgb * color.a, 1);
    // Colours are multiplied by their cover. Light that only adds covers nothing.
    return float4(color.rgb * color.a, way == 1 ? 0 : color.a);
}
