// Flat pictures, bands and balls of fog in the 3D scene.
#include "pass.slangh"
#include "veil.slangh"

VERTEX_FRAME;

struct CardIn
{
    float4 at : TEXCOORD0;      // position and size
    float4 along : TEXCOORD1;   // the path it is drawn out along, and its angle
    float4 facing : TEXCOORD2;  // the way it faces, and 1 when it shows an image, plus 2 when it multiplies or 4 when it screens
    float4 color : TEXCOORD3;   // light not multiplied by the cover, and the cover
    float4 uv : TEXCOORD4;      // the part of the image, or for a glow -1 when it adds light
};

struct CardOut
{
    float4 pos : SV_Position;
    float4 color : TEXCOORD0;
    float4 uv : TEXCOORD1;                    // place in the image, and from -1 to 1 across the card
    nointerpolation float4 part : TEXCOORD3;  // the part of the image, from its left upper corner to its right lower one
    nointerpolation float2 kind : TEXCOORD2;  // whether it shows an image, and 1 when it adds, 2 when it multiplies, 3 when it screens
};

float2 corner_of(uint id) { return float2(id == 1 || id == 2 || id == 4 ? 1 : -1, id == 2 || id == 4 || id == 5 ? 1 : -1); }

[shader("vertex")]
CardOut card_vs(CardIn q, uint id : SV_VertexID)
{
    float2 k = corner_of(id);
    float3 toward = normalize(vframe.eye.xyz - q.at.xyz);
    bool lies = dot(q.facing.xyz, q.facing.xyz) > 0;
    float3 face = lies ? normalize(q.facing.xyz) : toward;
    float3 right = normalize(cross(abs(face.y) > 0.999 ? float3(0, 0, 1) : float3(0, 1, 0), face));
    float3 up = cross(face, right);
    float half = abs(q.at.w) * 0.5;
    float s, c;
    sincos(q.along.w, s, c);
    float3 x = (right * c + up * s) * half;
    float3 y = (up * c - right * s) * half;
    float reach = length(q.along.xyz);
    if (reach > 1e-6) {
        // A streak runs along its path and turns its width to the camera.
        float3 way = q.along.xyz / reach;
        float3 wide = cross(way, toward);
        x = (dot(wide, wide) > 1e-8 ? normalize(wide) : right) * half;
        y = way * (half + reach * 0.5);
    }
    CardOut o;
    o.pos = mul(vframe.to_clip, float4(q.at.xyz + x * k.x + y * k.y, 1));
    o.color = q.color;
    o.uv = float4(lerp(q.uv.x, q.uv.z, k.x * 0.5 + 0.5), lerp(q.uv.w, q.uv.y, k.y * 0.5 + 0.5), k);
    o.part = float4(min(q.uv.xy, q.uv.zw), max(q.uv.xy, q.uv.zw));
    float filter = floor(q.facing.w / 2);
    o.kind = float2(q.facing.w - 2 * filter, q.at.w < 0 ? 1 : filter > 0 ? filter + 1 : 0);
    return o;
}

struct BandIn { float4 at : TEXCOORD0; float4 color : TEXCOORD1; };

// A band's corners come ready from the CPU. Its shader is the one of a card.
[shader("vertex")]
CardOut band_vs(BandIn q)
{
    CardOut o;
    o.pos = mul(vframe.to_clip, float4(q.at.xyz, 1));
    o.color = float4(q.color.rgb, abs(q.color.a));
    o.uv = float4(0, 0, frac(abs(q.at.w)) > 0.4 ? sign(q.at.w) : 0, 0);
    o.part = 0;
    float filter = floor(abs(q.at.w));
    o.kind = float2(2, q.color.a < 0 ? 1 : filter > 0 ? filter + 1 : 0);
    return o;
}

FRAGMENT_FRAME;
FRAGMENT_SAMPLED(Sampler2D, image, 0);
FRAGMENT_SAMPLED(Sampler3D, air, 1);
struct Sheet { float2 size; float2 unused; };  // of the image, in its pixels
FRAGMENT_UNIFORM(Sheet, sheet, 1);

// Its colour, and how much it covers of this pixel.
float4 seen(CardOut i)
{
    float4 color = i.color;
#ifdef SACK_WGSL
    // WebGPU needs derivatives before the varying shape branch. Keep the same clamped sample footprint.
    float2 inset = 0.5 / sheet.size;
    float2 place = clamp(i.uv.xy, i.part.xy + select(i.part.xy > 0, inset, 0), i.part.zw - select(i.part.zw < 1, inset, 0));
    float2 across = ddx(place), down = ddy(place);
#endif
    if (i.kind.x == 1) {
#ifdef SACK_WGSL
        color *= image.SampleGrad(place, across, down);
#else
        // Half a pixel inside of the part, where it has a neighbour: see `color_of` in `flat.slangh`.
        float2 inset = 0.5 / sheet.size;
        color *= image.Sample(clamp(i.uv.xy, i.part.xy + select(i.part.xy > 0, inset, 0), i.part.zw - select(i.part.zw < 1, inset, 0)));
#endif
    } else {
        // A glow without an edge: 1 in the middle, and 0 with no slope at its rim.
        float r2 = i.kind.x == 2 ? i.uv.z * i.uv.z : dot(i.uv.zw, i.uv.zw);
        float e = saturate(1 - r2);
        color.a *= i.kind.x == 2 ? e : e * e * e;
    }
    return color;
}

[shader("fragment")]
float4 card_fs(CardOut i) : SV_Target
{
    float4 color = seen(i);
    float3 light = color.rgb * color.a * glow_shown(frame);
    float covers = i.kind.y > 0 ? 0 : color.a;
    float4 v = veil_before(air, i.pos.xy * frame.size.zw, 1 / max(i.pos.w, 1e-9));
    return float4(min(light * v.a + v.rgb * covers, 60000), covers);
}

// What a filter leaves of the light behind it, from 0 to 1.
float3 left_by(CardOut i, float4 color) { return i.kind.y == 2 ? saturate(1 - color.a + color.rgb * color.a) : 1 - saturate(color.rgb * color.a); }

// The first of two draws of a filter multiplies the picture by what it leaves.
[shader("fragment")]
float4 card_leaves_fs(CardOut i) : SV_Target { return float4(left_by(i, seen(i)), 1); }

// The second one adds. The air between the eye and the filter is before it, so what the first draw took of its light comes back. One that
// screens adds its own light too, and it is white where it leaves nothing.
[shader("fragment")]
float4 card_sends_fs(CardOut i) : SV_Target
{
    float3 left = left_by(i, seen(i));
    float4 v = veil_before(air, i.pos.xy * frame.size.zw, 1 / max(i.pos.w, 1e-9));
    float3 own = i.kind.y == 3 ? (1 - left) * glow_shown(frame) * v.a : 0;
    return float4(min(own + v.rgb * (1 - left), 60000), 0);
}
