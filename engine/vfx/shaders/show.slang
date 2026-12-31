// What the drawing passes share: the view, the light around the effects, and the quad.
static const float PI = 3.14159265;

struct Show
{
    float4x4 to_clip;
    float4 eye;         // Place, and how far before the last step the picture is, in steps.
    float4 right;       // To the right on the screen, and the size of a pixel at distance 1.
    float4 up;          // Up on the screen, and 1 in a flat view.
    float4 ahead;       // Into the picture, and the distance below which particles fade.
    float4 planes[5];   // The sides of the view and its front. Inside is positive.
    float4 depth;       // Turns a value of the depth texture into a distance: `x * d + y`, inverted if z is 1.
    float4 size;        // Of the picture, and one over it.
    uint4 room;         // Quads, places in `work`: counts, sums, blocks.
    uint4 modes;        // Bits: 1 sorted, 2 light for each pixel, 4 has a depth texture. Lowest and highest layer. Words of the keeps.
    float4 sun;         // Toward it, and 1 when it has a shadow map.
    float4 sun_color;
    float4 sky;         // Light from above, and from where on cards show smoke with real thickness, in metres.
    float4 ground;      // Light from below, and from where on only cards do. Equal numbers are no cards.
    float4x4 to_shadow;
    float4 shadow;      // Size of a texel, bias, softness in texels, how much more or less than one picture of smoke covers.
    float4 cloud;       // Ground-map middle x and z, half width, sunlight outside it or 0 without clouds.
    float4 smoke_sky;   // Mean sky light for smoke, and 1 when a fog grid supplied it.
};

static const uint SORTED = 1, BY_PIXEL = 2, HAS_DEPTH = 4;

// One flat piece of a picture. A card uses `b`, `color_b` and `end_b` for the light from its six
// sides instead.
struct Quad
{
    float3 a; float half_a;
    uint3 b; uint half_b;
    uint2 color_a;
    uint2 color_b;
    uint kind;          // Bits 0 to 3 kind, 4 adds, 5 has light maps, 6 lit, 8 to 19 picture, 20 to 31 the next one.
    uint parts;         // How much of the next picture shows, and how soft it is, as halves.
    uint end_a;         // The angle of a card, or the directions of a band at its two ends.
    uint end_b;
};

// A ball of smoke is a card whose `color_a` has its density in the middle times its radius, and `parts` one over the radius.
static const uint CARD = 0, STREAK = 1, LYING = 2, BAND = 3, BALL = 4;
static const uint ADDS = 16, SIX = 32, LIT = 64;

// The part of a chord through a ball of radius 1 up to `s` from its middle, weighed by the density there: `(1 - d * d) ^ 2`. `k` is 1 less
// the square of how far the chord passes the middle.
float chord(float s, float k) { return s * (k * k - s * s * (k * 2 / 3 - s * s / 5)); }

uint2 half4(float4 c) { c = clamp(c, -65000.0, 65000.0); return uint2(f32tof16(c.x) | (f32tof16(c.y) << 16), f32tof16(c.z) | (f32tof16(c.w) << 16)); }
float4 from_half4(uint2 h) { return float4(f16tof32(h.x & 0xffff), f16tof32(h.x >> 16), f16tof32(h.y & 0xffff), f16tof32(h.y >> 16)); }

// Light with one exponent for all three colours.
uint pack_light(float3 c)
{
    c = clamp(c, 0.0, 65000.0);
    float most = max(max(c.r, c.g), max(c.b, 1e-5));
    int e = int(ceil(log2(most))) + 15;
    e = clamp(e, 0, 31);
    float k = exp2(float(e - 15));
    uint3 m = min(uint3(c / k * 511.0 + 0.5), 511);
    return m.r | (m.g << 9) | (m.b << 18) | (uint(e) << 27);
}
float3 unpack_light(uint p) { return float3(p & 511, (p >> 9) & 511, (p >> 18) & 511) / 511.0 * exp2(float(int(p >> 27) - 15)); }

uint pack_way(float3 n)
{
    n /= abs(n.x) + abs(n.y) + abs(n.z) + 1e-20;
    float2 e = n.z >= 0 ? n.xy : (1 - abs(n.yx)) * float2(n.x >= 0 ? 1 : -1, n.y >= 0 ? 1 : -1);
    uint2 q = uint2(clamp(e * 0.5 + 0.5, 0, 1) * 65535.0 + 0.5);
    return q.x | (q.y << 16);
}
float3 unpack_way(uint p)
{
    float2 e = float2(p & 0xffff, p >> 16) / 65535.0 * 2 - 1;
    float3 n = float3(e, 1 - abs(e.x) - abs(e.y));
    if (n.z < 0) n.xy = (1 - abs(n.yx)) * float2(n.x >= 0 ? 1 : -1, n.y >= 0 ? 1 : -1);
    return normalize(n);
}

// A light, as the lists of the architecture hold it.
struct Lamp { float3 pos; float range; float3 color; float power; float3 way; float outer; uint kind; uint shadow; float inner; uint flags; };

// `lamps`: how many lights, then their records, then for each cell of the view how many reach it and
// which.
static const uint LAMP_AT = 16, LAMP_WORDS = 16, MOST_LAMPS = 1024;
static const uint GRID_AT = LAMP_AT + LAMP_WORDS * MOST_LAMPS;
static const uint3 GRID = uint3(16, 9, 24);
static const uint CELL = 64;
static const float GRID_NEAR = 0.1, GRID_FAR = 500.0;

float slice_distance(float k) { return GRID_NEAR * pow(GRID_FAR / GRID_NEAR, k / float(GRID.z)); }
uint3 cell_at(float2 uv, float distance)
{
    float k = log(max(distance, GRID_NEAR) / GRID_NEAR) / log(GRID_FAR / GRID_NEAR) * float(GRID.z);
    return min(uint3(uint2(saturate(uv) * float2(GRID.xy)), uint(max(k, 0.0))), GRID - 1);
}
uint cell_word(uint3 c) { return GRID_AT + ((c.z * GRID.y + c.y) * GRID.x + c.x) * CELL; }

// Light that arrives from the six sides of a particle: right, up, toward the viewer, left, down and
// away from the viewer. What a particle shows is the sum, each part times how much of it the picture
// lets through.
struct Six { float3 c[6]; };

void add_from(inout Six s, float3 way, float3 color, float3 x, float3 y, float3 z)
{
    float3 d = float3(dot(way, x), dot(way, y), dot(way, z));
    float3 p = max(d, 0.0), n = max(-d, 0.0);
    p *= p * 0.6;
    n *= n * 0.6;
    s.c[0] += color * p.x; s.c[1] += color * p.y; s.c[2] += color * p.z;
    s.c[3] += color * n.x; s.c[4] += color * n.y; s.c[5] += color * n.z;
}

// Falls with the square of the distance and ends smoothly at the light's range. A flame is not a point,
// so close to it the light grows no further.
float3 lamp_light(Lamp l, float3 p, out float3 way)
{
    float3 to = l.pos - p;
    float d2 = dot(to, to);
    way = to / sqrt(d2 + 1e-8);
    float x = d2 / (l.range * l.range);
    float window = saturate(1 - x * x);
    float cone = l.outer > -1 ? smoothstep(l.outer, max(l.inner, l.outer + 0.001), dot(-way, l.way)) : 1;
    return l.color * (l.power * window * window * cone / (d2 * 1.5 + 1));
}
