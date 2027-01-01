// Images with one of the paints of `sack.Paint`. Only these take this shader, so all others cost what they did.
#include "paint.slangh"
VERTEX_FRAME;

struct View { float2 size; float2 unused; };
VERTEX_UNIFORM(View, view, 1);

struct Quad
{
    float4 box : TEXCOORD0;    // these four as in `flat.slang`
    float4 how : TEXCOORD1;
    float4 color : TEXCOORD2;
    float4 uv : TEXCOORD3;
    float4 paint : TEXCOORD4;
    float4 ink : TEXCOORD5;
    float4 more : TEXCOORD6;   // how many pixels it grows to each side, and the size of the image
};

[shader("vertex")]
PaintOut paint_vs(Quad q, uint id : SV_VertexID)
{
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1);
    float kind = q.how.z - 4 * floor(q.how.z / 4);
    float2 local = corner * (q.box.zw + q.more.xy + (kind == 3 ? 1 : 0));
    float2 at = q.box.xy + float2(local.x * q.how.x - local.y * q.how.y, local.x * q.how.y + local.y * q.how.x);
    PaintOut o;
    o.pos = float4(at.x / view.size.x * 2 - 1, 1 - at.y / view.size.y * 2, 0, 1);
    o.color = q.color;
    o.uv = lerp(q.uv.xy, q.uv.zw, local / max(q.box.zw, 1e-6) * 0.5 + 0.5);
    o.part = float4(min(q.uv.xy, q.uv.zw), max(q.uv.xy, q.uv.zw));
    o.local = local;
    o.shape = float4(q.box.zw, q.how.zw);
    o.paint = q.paint;
    o.ink = q.ink;
    o.size = q.more.zw;
    return o;
}

[shader("fragment")]
float4 paint_fs(PaintOut i) : SV_Target
{
#ifdef SACK_WGSL
    PaintGrad grad = paint_grad(i);
#endif
    float way = floor(i.shape.z / 4);
    float4 c = laid(painted(i PAINT_GRAD_ARG), 1);
    if (way == 2) return float4(1 - c.a + c.rgb, 1);
    return float4(c.rgb, way == 1 ? 0 : c.a);
}

// How much the image covers. A line around it throws no shadow.
[shader("fragment")]
float4 paint_mask_fs(PaintOut i) : SV_Target {
#ifdef SACK_WGSL
    PaintGrad grad = paint_grad(i);
#endif
    return mask_cover(i PAINT_GRAD_ARG);
}
