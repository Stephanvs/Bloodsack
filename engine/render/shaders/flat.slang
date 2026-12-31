// Every 2D thing is one instanced square: an image, a box with round corners, or a letter.
#include "flat.slangh"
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

struct Sizes { float4 sizes[4]; };  // of the eight images, two in each
FRAGMENT_FRAME;
FRAGMENT_UNIFORM(Sizes, images, 1);

[shader("fragment")]
float4 flat_fs(Out i) : SV_Target
{
    float way = floor(i.shape.z / 4);
    float4 color = color_of(i, i.shape.z - 4 * way, images.sizes);
    // A filter says how much it leaves of what is behind: all of it where it covers nothing.
    if (way == 2) return float4(1 - color.a + color.rgb * color.a, 1);
    // Colours are multiplied by their cover. Light that only adds covers nothing.
    return float4(color.rgb * color.a, way == 1 ? 0 : color.a);
}

// How much of the pixel a quad covers, whatever its colour is: for a mask of what stops light. Its edges lie where they are, and not at
// the next whole pixel, or shadows would jump while the camera scrolls.
[shader("fragment")]
float4 flat_mask_fs(Out i) : SV_Target
{
#ifdef SACK_WGSL
    // Every lane computes its footprint before the kind selects a branch.
    float2 footprint = max(abs(ddx(i.uv)) + abs(ddy(i.uv)), 1e-9);
#endif
    float kind = i.shape.z - 4 * floor(i.shape.z / 4);
    if (kind == 3 && i.shape.w < 8) {
        // Whole texels, each larger than a pixel. Where two of them meet in this pixel, the sampler mixes them by their shares of it.
#ifdef SACK_WGSL
        float2 size = size_of(images.sizes, uint(i.shape.w)), at = i.uv * size, wide = footprint * size;
#else
        float2 size = size_of(images.sizes, uint(i.shape.w)), at = i.uv * size, wide = max(abs(ddx(i.uv)) + abs(ddy(i.uv)), 1e-9) * size;
#endif
        float2 border = floor(at + 0.5);
        i.uv = (border + clamp((at - border) / wide, -0.5, 0.5)) / size;
    }
    return color_of(i, kind, images.sizes).a;
}
