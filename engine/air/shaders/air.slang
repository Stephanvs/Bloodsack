// What every pass of this package shares: the numbers of a frame, the geometry of rays around a
// planet, and what air does with light. `planet.blood` and `tables.blood` hold the same formulas for
// the CPU. This file has no entry point.
#ifndef AIR_SLANG
#define AIR_SLANG
// A pass that also takes something of `engine/render` includes that first, and it has these two already.
#ifndef PASS_SLANGH
#include "sdl.slangh"
static const float PI = 3.14159265;
#endif

// The numbers of a frame. `Frame.pack` in `frame.blood` writes them in this order.
struct AirFrame
{
    float4 planet;       // radius, height of the air, how forward dust scatters, angular radius of the sun
    float4 gas;          // scattering, scale height
    float4 dust;         // scattering, scale height
    float4 dust_out;     // extinction, middle of the ozone layer
    float4 ozone;        // absorption, half thickness
    float4 ground;       // albedo, angular radius of the moon
    float4 sun;          // toward it, 1 when the sky must be marched for each pixel
    float4 sun_light;    // lux outside the air times exposure, exposure
    float4 moon;         // toward it, exposure now over exposure before
    float4 moon_light;   // lux outside the air times exposure, the share of the planet that is sea
    float4 eye;          // place, altitude
    float4 right;        // axis, tangent of half the width of the view
    float4 up;           // axis, tangent of half the height
    float4 forward;      // axis, reach of the haze volume
    float4 old_eye;      // place, 1 when there is history
    float4 old_right;
    float4 old_up;
    float4 old_forward;  // axis, seconds since the last frame
    float4 size;         // pixels across and down, and one over each
    float4 depth;        // 1 / distance = x * depth + y, the depth of an empty pixel, frame number
    float4 stars[3];     // rows that turn the world to the stars. w: star light, light of the moon's disc,
                         // the share of light that clouds leave to the air below them
    float4 ambient[9];   // light from the whole sky and ground as spherical harmonics, times exposure
    float4 fog;          // extinction, base height, scale height, how forward it scatters
    float4 fog_color;    // albedo, reach of the grid
    float4 fog_sun;      // the sun's light at the fog times exposure, history weight
    float4 fog_grid;     // froxels across, down and deep, lamps
    float4 fog_more;     // bodies, shadow cascades, shadow bias in metres, diffuse light of the sun in the fog
    float4 drift;        // how far the wind has carried clouds, and the part of it that came with this frame
    float4 cloud;        // base height, thickness, cover, extinction
    float4 cloud_more;   // stormy 0 to 1, primary steps, 1 when there are clouds, clouds' history weight
    float4 cloud_shadow; // middle x and z, half size, the mean share of light outside it or 0 for no map
    float4 cloud_size;   // traced pixels across and down, kept pixels across and down
    float4 cloud_top;    // the clear sky's light on the top of the clouds times exposure, how fine the steps are
    float4 cloud_low;    // the light that has come through the clouds to their undersides, times exposure. w: what
                         // the light of smoke is multiplied by, and 0 without smoke
    float4 main;         // toward the brighter of the sun and the moon
    float4 night;        // the glow of the high air as the eye sees it times exposure, and what the Milky Way is multiplied by
    float4 smoke;        // how far smoke has drifted and risen in metres, and 1 when the pass that lights the fog has the depth of solid things
    float4 shown;        // the exposure of the picture over the one that light is kept at: 1, and less in a picture that is nearly black
    float4x4 shadow[4];  // world to the shadow map, for each cascade

    float3 sun_way() { return main.xyz; }
};

float square(float x) { return x * x; }

// The place of the middle of a texel. `Load` does not compile for a texture that carries its sampler.
float2 texel(int2 at, float2 size) { return (at + 0.5) / size; }

// How high a place is above the ground, exact to centimetres.
float altitude(AirFrame f, float3 at)
{
    float r = f.planet.x;
    float k = 2 * r * at.y + dot(at, at);
    return k / (sqrt(max(r * r + k, 0)) + r);
}

float3 up_at(AirFrame f, float3 at, float h) { return (at + float3(0, f.planet.x, 0)) / (f.planet.x + h); }

// Where a ray crosses the shell `height` above the ground. x > y when it misses.
float2 crossings(AirFrame f, float3 at, float3 dir, float height)
{
    float r = f.planet.x;
    float c = 2 * r * (at.y - height) + dot(at, at) - height * height;
    float b = r * dir.y + dot(at, dir);
    float d = b * b - c;
    if (d < 0) return float2(1, 0);
    float s = sqrt(d);
    if (b >= 0)
    {
        float far = -b - s;
        return float2(far, far == 0 ? 0 : c / far);
    }
    float far = s - b;
    return float2(c / far, far);
}

// The distance to the ground, or -1.
float ground_hit(AirFrame f, float3 at, float3 dir)
{
    float2 t = crossings(f, at, dir, 0);
    return t.x <= t.y && t.x > 0 ? t.x : -1;
}

// The part of a ray in the air and above the ground. x >= y when there is none.
float2 inside_air(AirFrame f, float3 at, float3 dir)
{
    float2 t = crossings(f, at, dir, f.planet.y);
    if (t.x > t.y || t.y <= 0) return float2(0, 0);
    float g = ground_hit(f, at, dir);
    return float2(max(t.x, 0), g > 0 ? min(t.y, g) : t.y);
}

// `soft` is the extinction for light that dust may have sent almost straight on. `tables.blood` says why.
struct Medium { float3 gas; float3 dust; float3 extinction; float3 soft; };

// The share of the light scattered by dust that counts as going straight on.
float onward(AirFrame f) { return f.planet.z > 0 ? square(square(f.planet.z)) : 0; }

Medium medium_at(AirFrame f, float h)
{
    h = max(h, 0);
    Medium m;
    float dusty = exp(-h / f.dust.w);
    m.gas = f.gas.rgb * exp(-h / f.gas.w);
    m.dust = f.dust.rgb * dusty;
    m.extinction = m.gas + f.dust_out.rgb * dusty + f.ozone.rgb * max(1 - abs(h - f.dust_out.w) / f.ozone.w, 0);
    m.soft = m.extinction - m.dust * onward(f);
    return m;
}

float gas_phase(float c) { return 0.0596831 * (1 + c * c); }

float dust_phase(float c, float g)
{
    float d = max(1 + g * g - 2 * g * c, 1e-6);
    return 0.1193662 * (1 - g * g) * (1 + c * c) / ((2 + g * g) * d * sqrt(d));
}

// Henyey and Greenstein's phase function, for fog and clouds.
float hg(float c, float g)
{
    float d = max(1 + g * g - 2 * g * c, 1e-6);
    return 0.0795775 * (1 - g * g) / (d * sqrt(d));
}

// The first and last texel sit on the ends of a range, so nothing is read from beyond it.
float on_texels(float u, float n) { return (saturate(u) * (n - 1) + 0.5) / n; }

float2 pack_through(AirFrame f, float h, float up)
{
    float r0 = f.planet.x, top = f.planet.y;
    h = clamp(h, 0, top);
    float widest = sqrt(top * (2 * r0 + top));
    float rho = sqrt(h * (2 * r0 + h));
    float b = (r0 + h) * up;
    float c = (top - h) * (2 * r0 + top + h);
    float s = sqrt(max(b * b + c, 0));
    float d = b > 0 ? c / (b + s) : s - b;
    float least = top - h;
    return float2((d - least) / (rho + widest - least), rho / widest);
}

// The share of a round light above the horizon.
float above_horizon(AirFrame f, float h, float up, float width)
{
    h = max(h, 0);
    float horizon = -sqrt(h * (2 * f.planet.x + h)) / (f.planet.x + h);
    return smoothstep(-width, width, up - horizon);
}

// What gets through from outside. The table holds the soft share, and in its alpha how much dust takes
// from green light on top of that.
struct Arriving { float3 soft; float3 exact; };

Arriving to_space(AirFrame f, Sampler2D through, float h, float up)
{
    float2 uv = pack_through(f, h, up);
    float4 t = through.SampleLevel(float2(on_texels(uv.x, 256), on_texels(uv.y, 64)), 0);
    Arriving a;
    a.soft = t.rgb;
    a.exact = t.rgb * pow(max(t.a, 1e-6), f.dust.rgb / max(f.dust.g, 1e-12));
    return a;
}

Arriving from_space(AirFrame f, Sampler2D through, float h, float up, float width)
{
    Arriving a = to_space(f, through, h, up);
    float seen = above_horizon(f, h, up, width);
    a.soft *= seen;
    a.exact *= seen;
    return a;
}

// Light that has bounced, in seven squares of 32 texels beside each other: all of it, and then six numbers for from where the
// light of the second bounce comes. The texels crowd at the horizon and near the ground, where it changes fastest.
static const uint BOUNCED = 7;
float3 bounced(AirFrame f, Sampler2D again, uint tile, float h, float up)
{
    float u = on_texels(sign(up) * sqrt(abs(up)) * 0.5 + 0.5, 32);
    return again.SampleLevel(float2((tile + u) / BOUNCED, on_texels(sqrt(saturate(h / f.planet.y)), 32)), 0).rgb;
}
float3 scattered_again(AirFrame f, Sampler2D again, float h, float up) { return bounced(f, again, 0, h, up); }

// How much more or less of the second bounce goes into a direction than into all of them alike. `tables.blood` says why.
// `along` is the part of the direction that points up, and `toward` the part to the light's side.
float3 sided(AirFrame f, Sampler2D again, float h, float up, Medium m, float along, float toward)
{
    float3 s[6];
    [unroll] for (uint k = 0; k < 6; k++) s[k] = bounced(f, again, k + 1, h, up);
    float g = f.planet.z, on = onward(f);
    float3 dust = m.dust * (1 - on);
    float3 first = (s[0] * along + s[1] * toward) * 3;
    float3 across = (s[5] - s[2] - s[4]) * (1 - along * along - toward * toward);
    float3 twice = ((s[2] * along * along + s[3] * 2 * along * toward + s[4] * toward * toward + across) * 1.5 - s[5] * 0.5) * 5;
    return dust * first * (g - on) / (1 - on) + (dust * (g * g - on) / (1 - on) + m.gas * 0.1) * twice;
}

// The share of the sun's light that clouds let through to a place below them. The map lies on the
// plane y = 0 and each place looks along the sun's light.
float cloud_shadow(AirFrame f, Sampler2D map, float3 at)
{
    if (f.cloud_shadow.w == 0) return 1;
    float3 way = f.sun_way();
    float2 on = at.xz - way.xz * (at.y / max(way.y, 0.08));
    float2 local = (on - f.cloud_shadow.xy) / f.cloud_shadow.z;
    float edge = saturate((1 - max(abs(local.x), abs(local.y))) * 8);
    return lerp(f.cloud_shadow.w, map.SampleLevel(local * 0.5 + 0.5, 0).r, edge);
}

// How much light clouds leave to the air at a place: x of what comes straight, y of what is spread.
float2 below_clouds(AirFrame f, Sampler2D shade, float3 at, float h)
{
    if (f.cloud_shadow.w == 0) return 1;
    float over = saturate((h - f.cloud.x) / f.cloud.y);
    if (over >= 1) return 1;
    return lerp(float2(cloud_shadow(f, shade, at), f.stars[2].w), 1, over);
}

// Light that a metre of air sends along a ray. `sharp` is what one bounce off dust adds to the even
// glow in `soft`, and it is less than nothing away from the sun.
struct Source { float3 soft; float3 sharp; };

void add_far_light(inout Source s, AirFrame f, Sampler2D through, Sampler2D again, float3 light, float3 toward, float width, float3 dir, float3 up, float h, Medium m, float2 open)
{
    float c = dot(dir, toward), u = dot(up, toward);
    Arriving a = from_space(f, through, h, u, width);
    float blurred = dust_phase(c, f.planet.z * abs(f.planet.z));
    float3 level = toward - up * u;
    float side = dot(level, level) > 1e-9 ? dot(dir, normalize(level)) : 0;
    float3 later = max((m.gas + m.dust * (1 - onward(f))) * scattered_again(f, again, h, u) + sided(f, again, h, u, m, dot(dir, up), side), 0);
    s.soft += light * ((m.gas * gas_phase(c) + m.dust * blurred) * a.soft * open.x + later * open.y);
    s.sharp += light * m.dust * (dust_phase(c, f.planet.z) - blurred) * a.exact * open.x;
}

Source air_source(AirFrame f, Sampler2D through, Sampler2D again, float3 at, float3 dir, float h, Medium m, float2 open)
{
    float3 up = up_at(f, at, h);
    Source s;
    s.soft = 0;
    s.sharp = 0;
    add_far_light(s, f, through, again, f.sun_light.rgb, f.sun.xyz, f.planet.w, dir, up, h, m, open);
    if (f.moon_light.g > 0) add_far_light(s, f, through, again, f.moon_light.rgb, f.moon.xyz, f.ground.w, dir, up, h, m, open);
    return s;
}

struct Seen { float3 light; float3 through; float3 soft; };

Seen nothing_seen()
{
    Seen s;
    s.light = 0;
    s.through = 1;
    s.soft = 1;
    return s;
}

// Adds a step of air that is the same all along it.
void add_step(inout Seen s, Source source, Medium m, float length)
{
    float3 kept = exp(-m.soft * length);
    s.light += s.soft * source.soft * (1 - kept) / max(m.soft, 1e-12);
    s.soft *= kept;
    kept = exp(-m.extinction * length);
    s.light += s.through * source.sharp * (1 - kept) / max(m.extinction, 1e-12);
    s.through *= kept;
}

// The light that white ground sends up where it is lit through the air.
float3 ground_light(AirFrame f, Sampler2D through, Sampler2D again, float3 at)
{
    float3 up = up_at(f, at, 0);
    float u = dot(up, f.sun.xyz), v = dot(up, f.moon.xyz);
    return (f.sun_light.rgb * (from_space(f, through, 0, u, f.planet.w).soft * max(u, 0) / PI + scattered_again(f, again, 0, u))
        + f.moon_light.rgb * (from_space(f, through, 0, v, f.ground.w).soft * max(v, 0) / PI + scattered_again(f, again, 0, v)));
}

// Follows a ray through the air to the ground or to space.
Seen march_air(AirFrame f, Sampler2D through, Sampler2D again, Sampler2D shade, float3 eye, float3 dir, float start, float reach, uint steps)
{
    Seen s = nothing_seen();
    float2 range = inside_air(f, eye, dir);
    range.x = max(range.x, start);
    float length = min(range.y, reach) - range.x;
    if (length <= 0) return s;
    for (uint i = 0; i < steps; i++)
    {
        float a = square(float(i) / steps), b = square(float(i + 1) / steps);
        float3 at = eye + dir * (range.x + length * (a + b) * 0.5);
        float h = altitude(f, at);
        Medium m = medium_at(f, h);
        add_step(s, air_source(f, through, again, at, dir, h, m, below_clouds(f, shade, at, h)), m, length * (b - a));
    }
    return s;
}

// The axes of the sky table: straight up at the eye, and two across.
void sky_axes(AirFrame f, out float3 up, out float3 x, out float3 z)
{
    up = up_at(f, f.eye.xyz, f.eye.w);
    x = normalize(float3(1, 0, 0) - up * up.x);
    z = cross(x, up);
}

static const float2 SKY = float2(256, 256);

// The angle of the horizon below eye level.
float horizon_drop(AirFrame f)
{
    float h = max(f.eye.w, 0.5);
    return atan2(sqrt(h * (2 * f.planet.x + h)), f.planet.x);
}

// The place in the sky table of a direction. The rows crowd at the horizon, and none is shared by
// the sky and the ground.
float2 pack_sky(AirFrame f, float3 dir)
{
    float3 up, x, z;
    sky_axes(f, up, x, z);
    float drop = horizon_drop(f);
    float s = dot(dir, up);
    float a = dot(dir, x), b = dot(dir, z);
    float over = atan2(s, sqrt(a * a + b * b)) + drop;
    float turn = atan2(b, a) / (2 * PI) + 0.5;
    float half_rows = SKY.y * 0.5 - 1;
    float row = over >= 0 ? SKY.y * 0.5 + sqrt(saturate(over / (PI / 2 + drop))) * half_rows : half_rows - sqrt(saturate(-over / (PI / 2 - drop))) * half_rows;
    return float2(on_texels(turn, SKY.x), (row + 0.5) / SKY.y);
}

float3 unpack_sky(AirFrame f, uint2 id)
{
    float3 up, x, z;
    sky_axes(f, up, x, z);
    float drop = horizon_drop(f);
    float half_rows = SKY.y * 0.5 - 1;
    float over;
    // The middle rows look just past the horizon and not exactly along it.
    if (id.y >= uint(SKY.y) / 2) over = max(square((id.y - SKY.y * 0.5) / half_rows) * (PI / 2 + drop), 2e-5);
    else over = -max(square((half_rows - id.y) / half_rows) * (PI / 2 - drop), 2e-5);
    float turn = (id.x / (SKY.x - 1) - 0.5) * 2 * PI;
    float e = over - drop;
    return up * sin(e) + (x * cos(turn) + z * sin(turn)) * cos(e);
}

// Cells of the haze volume across, down and deep.
static const float3 HAZE = float3(64, 64, 48);

// The unit vector through a place on the screen, and how much longer it is than its depth.
float3 ray_through(AirFrame f, float2 uv, out float longer)
{
    float3 d = f.forward.xyz + f.right.xyz * ((uv.x * 2 - 1) * f.right.w) + f.up.xyz * ((1 - uv.y * 2) * f.up.w);
    longer = length(d);
    return d / longer;
}

// The haze between the reach of the fog grid and a place `distance` metres along the ray through `uv`.
// The grid holds the air before that, where shadows fall through it.
Seen haze_to(AirFrame f, Sampler3D haze, Sampler3D haze_through, float2 uv, float distance)
{
    float w = sqrt(saturate((distance - f.fog_color.w) / f.forward.w)) * HAZE.z;
    float3 at = float3((uv * (HAZE.xy - 1) + 0.5) / HAZE.xy, max(w - 0.5, 0.5) / HAZE.z);
    // Before the first slice the haze grows from nothing.
    float near = saturate(square(w));
    Seen s = nothing_seen();
    s.light = haze.SampleLevel(at, 0).rgb * near;
    s.through = lerp(1, haze_through.SampleLevel(at, 0).rgb, near);
    return s;
}

// Distance along the view axis from the depth buffer.
float linear_depth(AirFrame f, float depth) { return 1 / max(f.depth.x * depth + f.depth.y, 1e-9); }

// Light from all around onto a surface facing `n`, over pi: what a white surface sends out.
float3 ambient_on(AirFrame f, float3 n)
{
    float3 sum = f.ambient[0].rgb * 0.886227 + f.ambient[1].rgb * 1.023327 * n.y + f.ambient[2].rgb * 1.023327 * n.z + f.ambient[3].rgb * 1.023327 * n.x
        + f.ambient[4].rgb * 0.858086 * n.x * n.y + f.ambient[5].rgb * 0.858086 * n.y * n.z + f.ambient[6].rgb * 0.247708 * (3 * n.z * n.z - 1)
        + f.ambient[7].rgb * 0.858086 * n.x * n.z + f.ambient[8].rgb * 0.429043 * (n.x * n.x - n.y * n.y);
    return max(sum / PI, 0);
}

// The mean light from all around.
float3 ambient_mean(AirFrame f) { return max(f.ambient[0].rgb * 0.282095, 0); }

// Noise that differs between neighbours as much as it can (Jimenez, 2014), moved on each frame.
float dither(float2 pixel, float frame) { return frac(52.9829189 * frac(dot(pixel, float2(0.06711056, 0.00583715))) + frame * 0.61803399); }

// A picture between its texels, sharper than the plain blend: Catmull and Rom's curve in five reads, without the corners that
// weigh next to nothing (Jimenez, 2016). `size` is the picture's in texels.
float4 sharp_at(Sampler2D t, float2 uv, float2 size)
{
    float2 at = uv * size, mid = floor(at - 0.5) + 0.5, k = at - mid;
    float2 a = k * (-0.5 + k * (1 - 0.5 * k)), b = 1 + k * k * (-2.5 + 1.5 * k), c = k * (0.5 + k * (2 - 1.5 * k)), d = k * k * (-0.5 + 0.5 * k);
    float2 bc = b + c, pa = (mid - 1) / size, pb = (mid + c / bc) / size, pd = (mid + 2) / size;
    float4 sum = t.SampleLevel(pb, 0) * bc.x * bc.y + t.SampleLevel(float2(pa.x, pb.y), 0) * a.x * bc.y + t.SampleLevel(float2(pd.x, pb.y), 0) * d.x * bc.y
        + t.SampleLevel(float2(pb.x, pa.y), 0) * bc.x * a.y + t.SampleLevel(float2(pb.x, pd.y), 0) * bc.x * d.y;
    return max(sum / (bc.x * bc.y + (a.x + d.x) * bc.y + bc.x * (a.y + d.y)), 0);
}

// --- Fog ---

// Where the fog grid's slices are, in metres along a ray: `s` from 0 at the eye to 1 at its reach. Near
// slices are thin.
float slice_start(AirFrame f, float s) { return f.fog_color.w * (exp(3.5 * s) - 1) / 32.1154520; }
float slice_of(AirFrame f, float distance) { return log(1 + saturate(distance / f.fog_color.w) * 32.1154520) / 3.5; }

// Metres of fog at full thickness between the ground of the fog and a height. Below its base the fog
// does not get thicker.
float fog_column(AirFrame f, float y)
{
    float over = y - f.fog.y;
    return over < 0 ? over : f.fog.z * (1 - exp(-over / f.fog.z));
}

float fog_extinction(AirFrame f, float y) { return f.fog.x * exp(-max(y - f.fog.y, 0) / f.fog.z); }

// The optical depth of height fog along a straight way.
float fog_between(AirFrame f, float y, float slope, float length)
{
    float rise = slope * length;
    if (max(y, y + rise) <= f.fog.y) return f.fog.x * length;
    if (abs(rise) < 0.01 * f.fog.z) return fog_extinction(f, y + rise * 0.5) * length;
    return f.fog.x * (fog_column(f, y + rise) - fog_column(f, y)) / slope;
}

// What the sun sends to a place in height fog: x is the part that comes straight, and y the mean
// light of the part that the fog above has spread, by Eddington's two-stream solution.
float2 sun_in_fog(AirFrame f, float y)
{
    float depth = f.fog.x * (f.fog.z - fog_column(f, y));
    float up = max(f.sun_way().y, 0.05);
    float straight = exp(-depth / up);
    float all = (2.0 / 3 + up + (2.0 / 3 - up) * straight) / (4.0 / 3 + (1 - f.fog.w) * depth);
    return float2(straight, max(min(all, 1) - straight, 0) * up / PI);
}

struct Fogged { float3 light; float through; };

// Fog and air between the eye and a place inside the grid.
Fogged fog_near(AirFrame f, Sampler3D sum, float2 uv, float distance)
{
    float n = f.fog_grid.z;
    float s = slice_of(f, distance) * n;
    float4 t = sum.SampleLevel(float3(uv, max(s - 0.5, 0.5) / n), 0);
    // Before the end of the first slice the fog grows from nothing.
    float near = saturate(s);
    Fogged r;
    r.light = t.rgb * near;
    r.through = lerp(1, t.a, near);
    return r;
}

// Height fog beyond the grid, where no shadow and no lamp reaches. `from` and `to` are metres.
Fogged fog_far(AirFrame f, Sampler2D shade, float3 dir, float from, float to)
{
    Fogged r;
    r.light = 0;
    r.through = 1;
    if (to <= from || f.fog.x <= 0) return r;
    float y = f.eye.y + dir.y * from;
    float depth = fog_between(f, y, dir.y, to - from);
    r.through = exp(-depth);
    // Light it as it is about one free path in, or halfway when the fog is thin.
    float in_ = min((to - from) * 0.5, 1 / max(fog_extinction(f, y), 1e-6));
    float3 at = f.eye.xyz + dir * (from + in_);
    float2 sun = sun_in_fog(f, at.y);
    float3 light = f.fog_sun.rgb * (sun.x * hg(dot(dir, f.sun_way()), f.fog.w) + sun.y) * cloud_shadow(f, shade, at) + ambient_mean(f);
    r.light = light * f.fog_color.rgb * f.fog_more.w * (1 - r.through);
    return r;
}

// All fog up to a place. Use it for see-through things too: `light + through * own colour`.
Fogged fog_to(AirFrame f, Sampler3D sum, Sampler2D shade, float2 uv, float3 dir, float distance)
{
    float reach = f.fog_color.w;
    Fogged near = fog_near(f, sum, uv, min(distance, reach));
    if (distance <= reach) return near;
    Fogged far = fog_far(f, shade, dir, reach, min(distance, 1e6));
    near.light += near.through * far.light;
    near.through *= far.through;
    return near;
}

// --- See-through things ---

// What a see-through thing at a place looks like through haze and fog. `color` is its light already
// multiplied by its cover `a`. Blend the result with one and one minus alpha.
float4 through_air(AirFrame f, Sampler3D haze, Sampler3D haze_through, Sampler3D fog, Sampler2D shade, float2 uv, float depth, float4 color)
{
    float longer;
    float3 dir = ray_through(f, uv, longer);
    Seen h = haze_to(f, haze, haze_through, uv, depth * longer);
    Fogged g = fog_to(f, fog, shade, uv, dir, depth * longer);
    float3 light = color.rgb * h.through + h.light * color.a;
    return float4(light * g.through + g.light * color.a, color.a);
}
#endif
