// Every draw of `gui.Picture` is one instanced rectangle of whole pixels: a box, a letter, or a part of an image.
// The formulas are those of `examples/gui_check/canvas.blood`, pixel for pixel. Colours come as sRGB numbers and
// become light here, because a gradient runs between the numbers and not between the lights.
#include "pass.slangh"
VERTEX_FRAME;

struct Size
{
    float4 picture;   // the UI in its pixels, and the atlas in texels
    float4 step;      // pixels of the UI for each pixel of the picture: 1, unless a recording comes from another window
};
VERTEX_UNIFORM(Size, size, 1);

struct Quad
{
    float4 box : TEXCOORD0;    // left, top, width, height, in pixels
    float4 part : TEXCOORD1;   // the same of its letter in the atlas, or of its part of an image. The lower colour of a box
    float4 color : TEXCOORD2;
    float4 edge : TEXCOORD3;   // the colour of a box's border, or the size of an image in texels
    float4 how : TEXCOORD4;    // kind, and then: radius, border and blur, or reach and halo, or the place of its image
    float4 clip : TEXCOORD5;   // left, top, right, bottom
};

struct Out
{
    float4 pos : SV_Position;
    nointerpolation float4 box : TEXCOORD0;
    nointerpolation float4 part : TEXCOORD1;
    nointerpolation float4 color : TEXCOORD2;
    nointerpolation float4 edge : TEXCOORD3;
    nointerpolation float4 how : TEXCOORD4;
    nointerpolation float4 atlas : TEXCOORD5;    // its size, and the step
};

static const float BOX = 0, LETTER = 1, IMAGE = 2;

[shader("vertex")]
Out screen_vs(Quad q, uint id : SV_VertexID)
{
    // Every pixel that the rectangle touches, inside the clip. A shadow reaches out by its blur.
    float grow = q.how.x == BOX ? q.how.w : 0;
    float2 low = floor(max(max(q.box.xy - grow, q.clip.xy), 0));
    float2 high = ceil(min(min(q.box.xy + q.box.zw + grow, q.clip.zw), size.picture.xy));
    high = max(high, low);
    float2 corner = float2(id == 1 || id == 2 || id == 4 ? 1 : 0, id == 2 || id == 4 || id == 5 ? 1 : 0);
    float2 at = lerp(low, high, corner);
    Out o;
    o.pos = float4(at.x / size.picture.x * 2 - 1, 1 - at.y / size.picture.y * 2, 0, 1);
    o.box = q.box;
    o.part = q.part;
    o.color = q.color;
    o.edge = q.edge;
    o.how = q.how;
    o.atlas = float4(size.picture.zw, size.step.xy);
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

float3 to_light(float3 c) { return select(c <= 0.04045, c / 12.92, pow((max(c, 0) + 0.055) / 1.055, 2.4)); }

// A place between four texels of the atlas. The samplers read whole texels, because hardware mixes them in steps
// of 1/256, which small letters show.
float4 between(float2 p, float2 atlas)
{
    float2 at = clamp(p - 0.5, 0, atlas - 1.001);
    float2 first = floor(at), t = at - first;
    float2 a = (first + 0.5) / atlas, b = (first + 1.5) / atlas;
    return lerp(lerp(letters.SampleLevel(a, 0), letters.SampleLevel(float2(b.x, a.y), 0), t.x),
                lerp(letters.SampleLevel(float2(a.x, b.y), 0), letters.SampleLevel(b, 0), t.x), t.y);
}

float letter(Out i, float2 pixel)
{
    // Four places in each pixel keep small letters even.
    float cover = 0;
    for (uint k = 0; k < 4; k++) {
        float2 p = floor(pixel) + float2((k & 1) != 0 ? 0.75 : 0.25, (k & 2) != 0 ? 0.75 : 0.25);
        float4 s = between(i.part.xy + (p - i.box.xy) * (i.part.zw / i.box.zw), i.atlas.xy);
        float middle = max(min(s.r, s.g), min(max(s.r, s.g), s.b));
        cover += i.how.z > 0 ? saturate(((s.a - 0.502) * i.how.y + i.how.z) / i.how.z) : saturate((middle - 0.502) * max(i.how.y, 1) + 0.5);
    }
    return cover * 0.25;
}

float4 texel(uint slot, float2 uv)
{
    switch (slot) {
        case 0: return image0.SampleLevel(uv, 0);
        case 1: return image1.SampleLevel(uv, 0);
        case 2: return image2.SampleLevel(uv, 0);
        case 3: return image3.SampleLevel(uv, 0);
        case 4: return image4.SampleLevel(uv, 0);
        case 5: return image5.SampleLevel(uv, 0);
        case 6: return image6.SampleLevel(uv, 0);
        default: return image7.SampleLevel(uv, 0);
    }
}

// The colour of an image under a pixel, multiplied by its cover. An image that is drawn smaller than it is gets
// up to four places in each direction, so it does not sparkle.
float4 picture(Out i, float2 pixel)
{
    uint slot = uint(i.how.y);
    float2 n = i.edge.xy;
    float2 step = i.part.zw * n / i.box.zw;     // texels for each pixel
    if (i.how.z != 0) {
        float2 at = floor(i.part.xy * n + (pixel - i.box.xy) * step);
        float4 s = texel(slot, (clamp(at, 0, n - 1) + 0.5) / n);
        return float4(s.rgb * s.a, s.a);
    }
    uint2 taps = uint2(clamp(ceil(abs(step)), 1, 4));
    float4 sum = 0;
    for (uint y = 0; y < taps.y; y++) {
        for (uint x = 0; x < taps.x; x++) {
            float2 p = floor(pixel) + (float2(x, y) + 0.5) / float2(taps);
            float2 at = i.part.xy * n + (p - i.box.xy) * step - 0.5;
            float2 first = floor(at), t = at - first;
            for (uint k = 0; k < 4; k++) {
                float2 c = float2(k & 1, k >> 1);
                float2 w = 1 - abs(t - c);
                float4 s = texel(slot, (clamp(first + c, 0, n - 1) + 0.5) / n);
                sum += float4(s.rgb * s.a, s.a) * (w.x * w.y);
            }
        }
    }
    return sum / (taps.x * taps.y);
}

[shader("fragment")]
float4 screen_fs(Out i) : SV_Target
{
    float2 pixel = floor(i.pos.xy * i.atlas.zw) + 0.5;
    if (i.how.x == LETTER) {
        float a = i.color.a * letter(i, pixel);
        return float4(to_light(i.color.rgb) * a, a);
    }
    if (i.how.x == IMAGE) {
        // How much of the pixel the rectangle covers.
        float2 low = max(floor(pixel), i.box.xy), high = min(floor(pixel) + 1, i.box.xy + i.box.zw);
        float2 side = max(high - low, 0);
        return picture(i, pixel) * float4(to_light(i.color.rgb) * i.color.a, i.color.a) * (side.x * side.y);
    }
    float radius = i.how.y, border = i.how.z, blur = i.how.w;
    float down = saturate((pixel.y - i.box.y) / max(i.box.w, 1));
    float4 fill = lerp(i.color, i.part, down);
    fill.rgb = to_light(fill.rgb);
    float2 middle = i.box.zw * 0.5;
    if (blur > 0) radius = min(radius + blur * 0.5, min(middle.x, middle.y));
    float2 q = abs(pixel - i.box.xy - middle) - middle + radius;
    float outside = length(max(q, 0)) + min(max(q.x, q.y), 0) - radius;
    if (blur > 0) {
        float s = saturate((blur - outside) / (blur * 2));
        float a = fill.a * s * s * (3 - 2 * s);
        return float4(fill.rgb * a, a);
    }
    float cover = saturate(0.5 - outside);
    float inside = border > 0 ? saturate(0.5 - outside - border) : cover;
    // The filling first, and the border over it.
    float a = fill.a * inside, b = i.edge.a * (cover - inside);
    return float4(fill.rgb * a * (1 - b) + to_light(i.edge.rgb) * b, a + b - a * b);
}
