// Follows one path of light a pixel, backwards from the camera, for a piece of the picture, and adds what it finds to what
// earlier frames found. The first surface is the one that the renderer drew.
#define RAYS_TEXTURES 5
#ifndef RAYS_BUFFERS
#define RAYS_BUFFERS 7
#endif
#ifndef RAYS_LOST
#define RAYS_LOST 1
#endif
#ifndef PATH_LAMPS
#define PATH_LAMPS 10
#endif
#include "../../rays/shaders/rays.slangh"
#include "lamps.slangh"
#include "../../render/shaders/lamp_body.slangh"
#include "chance.slangh"

COMPUTE_FRAME;
// `tile` is a piece of `rays.tiles`. `index` is how many paths each of its pixels has had since the picture began.
struct Mine { uint4 tile; uint index; uint width; uint lamps; uint bounces; };
#ifndef PATH_INDEX
#define PATH_INDEX mine.index
#endif
static const uint DRY = 0xFFFFFFFFu;
COMPUTE_UNIFORM(Mine, mine, 1);
COMPUTE_SAMPLED(Sampler2D, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_SAMPLED(Sampler2D, albedo, 2);
COMPUTE_SAMPLED(Sampler2D, energy, 3);
// The sky from every side, whoever made it: the small one of the renderer, or a real one with an hour and clouds.
COMPUTE_SAMPLED(Sampler2D, environment, 4);
#define PATH_READ(T, name, n) COMPUTE_READ(T, name, n)
PATH_READ(StructuredBuffer<Light>, lamps, PATH_LAMPS);
// For each pixel the sum of its light in nits, and of the square of its brightness.
#ifndef PATHS_PRIMARY
COMPUTE_WRITE(RWStructuredBuffer<float4>, sums, 0);
// For each block of 8 by 8 pixels the brightness that its pixels took, and what was too much for one of them.
COMPUTE_WRITE(RWStructuredBuffer<float2>, blocks, 2);
#endif

// The most that a path can bounce, and how many lamps it looks at before it chooses one.
static const uint MOST_BOUNCES = 64, LOOKS = 16, ASKED = 4;

// Each ray gets what is left of the path's own limit: four times what one ray may take. In a bright closed room light goes on
// for dozens of bounces, and what is cut off there is missing from the picture.
Ray fair(Ray r)
{
    uint most = rays_steps(mine.tile) * 4;
    r.steps = min(most - min(steps_taken(), most), rays_steps(mine.tile));
    return r;
}

// Whether nothing solid lies between a place and a direction or a point.
bool open_to(Ray r) { r = fair(r); return r.steps > 0 && !trace_any(r); }

// The ray to a point on a lamp, or toward a sun, for which `lamp_from` gives a direction.
Ray ray_at(Light l, float3 from_, float3 end) { return l.kind == SUN ? ray(from_, end) : ray_to(from_, end); }

bool open_lamp(Light l, Ray r)
{
    if (l.kind != 1 || l.flags == 0) return open_to(r);
    [loop] for (uint i = 0; i < 32; i++) {
        r = fair(r);
        if (r.steps == 0) return false;
        Hit h = trace_closest(r);
        if (!met(h)) return true;
        if (!lamp_body(l, lamps, rays_source(h.thing))) return false;
        float step = h.far + 0.00001 / max(length(r.way), 1e-10);
        r.from_ += r.way * step;
        r.far -= step;
        if (r.far <= 0) return true;
    }
    return false;
}

// What a path that hits nothing finds. The first tile is the sharpest, and the game's own light reads the same ones.
float3 sky_from(float3 dir) { return environment.SampleLevel(tile_place(dir, 0), 0).rgb; }

// Light that comes straight from the sun and from lamps, and is reflected along the path.
#ifdef PATHS_MOVING_TREE
#include "lamp_tree.slangh"
#endif
float3 straight(Surface s, float3 at, float3 flat_n, uint pixel, uint use, uint most, inout uint seed)
{
    float3 sum = 0, from_ = leave(at, flat_n, 0);
    if (frame.sun_toward.w > 0) {
        float3 toward = toward_sun(frame.sun_toward.xyz, spread(PATH_INDEX, pixel, use));
        float3 f = dot(flat_n, toward) > 0 ? reflect_light(s, toward) : 0;
        if (any(f > 0) && open_to(ray(from_, toward))) sum += f * frame.sun_light.rgb * sun_left(frame, at);
    }
    if (mine.lamps == 0) return sum;
    // The first surface asks every lamp, when there are few. Where a strong lamp is hidden, the others are all the light there
    // is, and a choice by strength would hardly ever find them.
    if (most == LOOKS && mine.lamps <= ASKED) {
        [loop] for (uint j = 0; j < mine.lamps; j++) {
            float3 end;
            float3 f = lamp_from(lamps[j], s, at, flat_n, spread(PATH_INDEX, pixel, MOST_BOUNCES * 4 + j), end);
            if (any(f > 0) && open_lamp(lamps[j], ray_at(lamps[j], from_, end))) sum += f;
        }
        return sum;
    }
#ifdef PATHS_MOVING_TREE
    return sum + tree_lamp(s, at, flat_n, pixel, use, seed);
#else
    // One lamp, chosen among some by what each would give: Talbot and others, "Importance Resampling", 2005. With few
    // lamps it looks at all of them.
    uint looks = min(mine.lamps, most), chosen = 0;
    float whole = 0, best = 0;
    [loop] for (uint i = 0; i < looks; i++) {
        uint k = mine.lamps <= most ? i : min(uint(chance(seed) * mine.lamps), mine.lamps - 1);
        float w = worth(lamps[k], s, at, flat_n);
        whole += w;
        if (w > 0 && chance(seed) * whole <= w) { chosen = k; best = w; }
    }
    if (best <= 0) return sum;
    float3 point;
    float3 f = lamp_from(lamps[chosen], s, at, flat_n, spread(PATH_INDEX, pixel, use + 1), point) * (whole / best) * (float(mine.lamps) / looks);
    if (any(f > 0) && open_lamp(lamps[chosen], ray_at(lamps[chosen], from_, point))) sum += f;
    return sum;
#endif
}

// How likely `onward` chooses a direction.
float likely(Surface s, float mirrors, float3 dir)
{
    float nl = dot(s.normal, dir);
    if (nl <= 0) return 0;
    float a2 = s.roughness * s.roughness * s.roughness * s.roughness;
    float nh = saturate(dot(s.normal, normalize(s.view + dir)));
    float bottom = nh * nh * (a2 - 1) + 1;
    float d = a2 / (PI * bottom * bottom);
    // The mirror's chance is D * G1 / (4 * nv).
    float g = 2 * s.nv / (s.nv + sqrt(a2 + (1 - a2) * s.nv * s.nv));
    return mirrors * d * g / (4 * s.nv) + (1 - mirrors) * nl / PI;
}

// The share of the directions that are chosen for the mirror part.
float mirrors_of(Surface s)
{
    float coat, kept;
    float3 metal;
    gains(s, coat, metal, kept);
    float shiny = luminance((1 - s.metallic) * (0.04 * s.energy.x + s.energy.y) * coat + s.metallic * (s.base * s.energy.x + s.energy.y) * metal);
    float rough = luminance((1 - s.metallic) * s.base * kept);
    return rough <= 1e-5 ? 1 : clamp(shiny / (shiny + rough), 0.1, 0.9);
}

// The way that the path takes from a surface. The mirror's normals are those that the eye sees: Heitz, "Sampling the GGX
// Distribution of Visible Normals", 2018.
float3 onward(Surface s, float mirrors, float pick, float2 x)
{
    float3 u, v;
    sides_of(s.normal, u, v);
    float a, b;
    sincos(x.y * 2 * PI, a, b);
    if (pick >= mirrors) { float r = sqrt(x.x); return normalize(u * r * b + v * r * a + s.normal * sqrt(max(1 - x.x, 0))); }
    float alpha = s.roughness * s.roughness;
    float3 eye = float3(dot(s.view, u), dot(s.view, v), s.nv);
    float3 stretched = normalize(float3(alpha * eye.xy, eye.z));
    float len = dot(stretched.xy, stretched.xy);
    float3 t1 = len > 0 ? float3(-stretched.y, stretched.x, 0) / sqrt(len) : float3(1, 0, 0), t2 = cross(stretched, t1);
    float r = sqrt(x.x), p1 = r * b, p2 = r * a, half_ = 0.5 * (1 + stretched.z);
    p2 = (1 - half_) * sqrt(max(1 - p1 * p1, 0)) + half_ * p2;
    float3 h = p1 * t1 + p2 * t2 + sqrt(max(1 - p1 * p1 - p2 * p2, 0)) * stretched;
    h = normalize(float3(alpha * h.xy, max(h.z, 1e-6)));
    h = u * h.x + v * h.y + s.normal * h.z;
    return reflect(-s.view, h);
}

// A bump can turn a surface away from the eye that sees it.
float3 toward_eye(float3 n, float3 view) { return normalize(n + view * max(0, 0.001 - dot(n, view))); }

// All light along the path of one pixel, in nits.
float3 follow(uint2 pixel, uint id)
{
    float2 uv = (pixel + 0.5) * frame.size.zw;
    float d = depth.SampleLevel(uv, 0).r;
    float3 eye = frame.eye.xyz;
    if (d <= 0) return sky_from(normalize(world_at(frame, uv, 0.5) - eye));
    float4 g = surface.SampleLevel(uv, 0), paint = albedo.SampleLevel(uv, 0);
    float nits = glow_shown(frame) / max(frame.expose.x, 1e-9);
    // It shows its colour whatever the light.
    if (g.z < 0) return paint.rgb / max(frame.expose.x, 1e-9);
    float3 at = world_at(frame, uv, d), view = eye - at;
    float distance = length(view);
    view /= distance;
    float3 n = unfold(g.xy), flat_n = n, sum = 0;
    // What the renderer drew has its full textures, but not its glow nor which side is up. A ray finds both, where rays know
    // the thing. Its end is a little behind the surface.
    Ray r = ray(eye, at - eye);
    r.far = 1.01;
    r.spread = 2 / (length(frame.to_clip[1].xyz) * frame.size.y);
    Hit h = trace_closest(fair(r));
    if (met(h) && abs(h.far - 1) * distance < 0.002 + 0.002 * distance + rays_slack()) {
        Found f = surface_at(r, h);
        sum = f.glow * nits;
#ifdef PATHS_PRIMARY
        PATHS_PRIMARY(h, sum);
#endif
        flat_n = f.flat_normal;
        at = f.at;
    }
    Surface s = surface_of(paint.rgb, paint.a, g.z, toward_eye(n, view), view, energy);
    float3 through = 1;
    uint seed = stirred(id * 0x9E3779B9u ^ PATH_INDEX * 0x85EBCA77u);
    uint bounces = min(mine.bounces, MOST_BOUNCES);
    [loop] for (uint i = 0; i < bounces; i++) {
        uint use = i * 4;
        sum += through * straight(s, at, flat_n, id, use, i == 0 ? LOOKS : 4, seed);
        float mirrors = mirrors_of(s);
        float3 dir = onward(s, mirrors, spread(PATH_INDEX, id, use + 2).x, spread(PATH_INDEX, id, use + 3));
        float p = likely(s, mirrors, dir);
        if (p <= 0 || dot(flat_n, dir) <= 0) break;
        through *= reflect_light(s, dir) / p;
        // A dim path ends early, and one that goes on carries the light of those that ended.
        float most = max(through.r, max(through.g, through.b));
        if (i > 1) {
            float stays = clamp(most, 0.05, 0.95);
            if (chance(seed) >= stays) break;
            through /= stays;
        }
        if (most <= 0) break;
        Ray q = fair(ray(leave(at, flat_n, 0), dir));
        // What a rough surface sees is blurred, so it may take smaller copies of the pictures.
        q.spread = i == 0 ? max(s.roughness * s.roughness * 0.5, r.spread) : 0.25;
        if (q.steps == 0) break;
        h = trace_closest(q);
        if (!met(h)) { if (h.lost == 0) sum += through * sky_from(dir); break; }
        Found f = surface_at(q, h);
        if (f.unlit) { sum += through * f.base / max(frame.expose.x, 1e-9); break; }
        sum += through * f.glow * nits;
        at = f.at;
        flat_n = f.flat_normal;
        s = surface_of(f.base, f.metallic, f.roughness, toward_eye(f.normal, -dir), -dir, energy);
    }
    return sum;
}

// A path that finds a small bright thing by chance brings so much light that its pixel would be a white speck for thousands of
#ifndef PATHS_PRIMARY
// paths. So a pixel takes no more from one path than this many times what it has on average, a little more the more paths there
// were. What is above goes to its block of 8 by 8 pixels: `over.slang` makes the whole block a little brighter. No light is lost.
static const float ONE_PATH = 24, LATER = 0.03;

groupshared float2 shares[64];

// Follows the path of one pixel. The answer is how much light the pixel takes, and how much its block does.
float2 one_path(uint2 id)
{
    uint2 pixel;
    if (!rays_pixel(mine.tile, id, pixel)) return 0;
    uint at = pixel.x + pixel.y * mine.width;
    float3 light = follow(pixel, at);
    // One wrong number would stay in the sum for good.
    if (!all(isfinite(light))) light = 0;
    light = clamp(light, 0, 1e9);
    // This one was only followed to see how long it takes.
    if (mine.index == DRY) return 0;
    float4 sum = mine.index == 0 ? 0 : sums[at];
    // The first few cannot tell yet what is usual. For them it is at least half of what a screen shows as white.
    float usual = luminance(sum.rgb) / max(mine.index, 1) + (mine.index < 8 ? 0.5 : 0.02) / max(frame.expose.x, 1e-9);
    float y = luminance(light), most = min(y, usual * (ONE_PATH + LATER * mine.index));
    if (y > most) light *= most / y;
    sums[at] = sum + float4(light, most * most);
    return float2(most, y - most);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void paths_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint which : SV_GroupIndex)
{
    shares[which] = one_path(id.xy);
    GroupMemoryBarrierWithGroupSync();
    if (which != 0 || mine.index == DRY) return;
    float2 all = 0;
    [loop] for (uint i = 0; i < 64; i++) all += shares[i];
    uint2 block = mine.tile.xy / 8 + group.xy;
    uint at = block.x + block.y * ((mine.width + 7) / 8);
    blocks[at] = mine.index == 0 ? all : blocks[at] + all;
}
#endif
