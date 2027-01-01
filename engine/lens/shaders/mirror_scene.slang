// The same GGX direction and screen march as rays.slang, with the shared scene for missing coverage.
#include "depth.slangh"
#include "output.slangh"
#include "color.slangh"
#include "reflection.slangh"
#include "../../light/shaders/field.slangh"
#include "../../render/shaders/lamp_maps.slangh"
#define RAYS_TEXTURES 12
#define RAYS_BUFFERS 18
#define RAYS_LOST 3
#include "../../rays/shaders/rays.slangh"
COMPUTE_FRAME;
COMPUTE_UNIFORM(Shadows, shadows, 1);
COMPUTE_UNIFORM(Field, bounce, 2);
struct Mine { float4 control; float4 history; uint4 tile; }; // field, lamp maps, lamp lists, spare; rays.Tile.words
COMPUTE_UNIFORM(Mine, mine, 3);
COMPUTE_SAMPLED(DEPTH_MAP, depth, 0);
COMPUTE_SAMPLED(Sampler2D, surface, 1);
COMPUTE_SAMPLED(Sampler2D, motion, 2);
COMPUTE_SAMPLED(Sampler2D, last, 3);
COMPUTE_SAMPLED(Sampler2D, albedo, 4);
COMPUTE_SAMPLED(Sampler2D, energy, 5);
COMPUTE_SAMPLED(Sampler2D, environment, 6);
COMPUTE_SAMPLED(Sampler2DArrayShadow, shadow, 7);
COMPUTE_SAMPLED(Sampler2DArrayShadow, far_map, 8);
COMPUTE_SAMPLED(DEPTH_MAP, lamp_raw, 9);
COMPUTE_SAMPLED(Sampler2D, field_map, 10);
COMPUTE_SAMPLED(Sampler2D, reach_map, 11);
REFLECTION_DATA(past_witness, 14);
COMPUTE_READ(StructuredBuffer<Light>, lamps, 15);
COMPUTE_READ(StructuredBuffer<Cube>, cubes, 16);
COMPUTE_READ(StructuredBuffer<uint>, lamp_steps, 17);
COMPUTE_OUTPUT_2D(float4, rays, 0, "rgba16f");
COMPUTE_OUTPUT_2D(float4, witness, 1, "rgba16f");
COMPUTE_OUTPUT_2D(float, freshness, 2, "r32f");
#include "ray_screen.slangh"

bool mirror_lamp_seen(Cube c, float3 at)
{
    float2 p; float major;
    uint side = cube_side(at - c.at.xyz, p, major);
    if (major < LAMP_NEAR || major >= c.at.w) return true;
    float held = DEPTH_LEVEL(lamp_raw, cube_place(c, side, p), 0).r;
    return held >= 1 || map_major(c.at.w, held) > major * 0.995 - 0.01;
}

// Pick one lamp by its contribution. One visibility ray remains an unbiased estimate of all the lamps,
// including GPU-added ones, without casting thousands of shadows in one pixel.
float3 scene_lamps(Found hit, Surface s, uint2 pixel, bool deterministic)
{
    uint count = uint(frame.counts.x), added = mine.control.z > 0 ? min(lamp_steps[ADDED_COUNT], MOST_ADDED) : 0;
    uint chosen = RAYS_NOBODY;
    float total = 0, selected = 0;
    float3 lit = 0;
    [loop] for (uint k = 0; k < count + added; k++) {
        uint at = k < count ? k : lamp_steps[ADDED_FIRST] + k - count;
        Light l = lamps[at];
        float3 value = lamp_direct(l, s, hit.at, hit.flat_normal);
        float weight = luminance(value);
        if (weight <= 0) continue;
        total += weight;
        float chance = noise(float2(pixel) + float2(k * 13.31, k * 7.17) + frame.expose.z * float2(0.75487767, 0.56984029));
        if (chosen == RAYS_NOBODY || (deterministic ? weight > selected : chance * total < weight)) { chosen = at; selected = weight; lit = value; }
    }
    if (chosen == RAYS_NOBODY) return 0;
    Light l = lamps[chosen];
    bool visible;
    if (mine.control.y > 0 && l.shadow != RAYS_NOBODY) visible = mirror_lamp_seen(cubes[l.shadow], hit.at + hit.flat_normal * 0.01);
    else {
        Ray asks = l.kind == 0 ? ray(leave(hit.at, hit.flat_normal, length(hit.at - frame.eye.xyz)), -l.toward.xyz) : ray_to(leave(hit.at, hit.flat_normal, length(hit.at - frame.eye.xyz)), l.at.xyz);
        asks.steps = rays_steps(mine.tile);
        visible = !trace_any(asks);
    }
    return visible ? lit * (total / max(selected, 1e-20)) : 0;
}

float3 scene_light(Ray ray, Hit at, uint2 pixel, bool deterministic)
{
    Found hit = surface_at(ray, at);
    float3 sum = hit.glow * glow_shown(frame);
    if (hit.unlit) return sum + hit.base * frame.expose.x;
    Surface s = surface_of(hit.base, hit.metallic, hit.roughness, hit.normal, -normalize(ray.way), energy);
    float distance = abs(mul(frame.to_view, float4(hit.at, 1)).z);
    float3 light = sun_direct(frame, shadows, shadow, far_map, s, hit.at, hit.flat_normal, distance);
    light += scene_lamps(hit, s, pixel, deterministic);
    if (mine.control.x > 0) {
        // The same borrowed field and response as the shared glass light. There is no second field or scene copy.
        float3 mirror = normalize(lerp(reflect(-s.view, s.normal), s.normal, s.roughness * s.roughness * 0.5));
        Two t = field_both(bounce, field_map, reach_map, environment, hit.at, hit.flat_normal, s.normal, mirror, true, s.view);
        float3 sky = even_light(environment, mirror);
        float sees = saturate(luminance(t.other) / max(luminance(sky), 1e-6));
        light += reflect_around(s, t.one, t.other + max(sharp_light(environment, mirror, s.roughness) - sky, -t.other) * sees);
    } else light += light_around(environment, s);
    return sum + light * frame.expose.x;
}

// Re-read a remembered source, with one stable lamp choice for the lighting key. A new random lamp
// sample must never look like a light being switched. Geometry and the strongest lamp's visibility are
// queried again; other lamps enter the key through their total unshadowed weight.
float scene_validate(ReflectionHit h, MirrorRay primary, uint2 pixel)
{
    if (h.kind == 0 || h.strength <= 0) return 0;
    float3 from_ = leave(primary.at, primary.normal, length(primary.at - frame.eye.xyz));
    Ray asks;
    float reach = 1000, tolerance = 0;
    if (h.kind == 2) asks = ray(from_, unfold(h.at.yz));
    else {
        float3 delta = h.at + frame.eye_last.xyz - from_;
        reach = length(delta);
        tolerance = max(0.03, reach * 0.004);
        if (reach < tolerance || !all(isfinite(delta))) return 1;
        asks = ray(from_, delta / reach);
        asks.far = reach + tolerance;
    }
    asks.steps = rays_steps(mine.tile);
    Hit met_ = trace_closest(asks);
    if (met_.lost != 0) return 1;
    float value;
    if (h.kind == 2) {
        if (met(met_)) return 1;
        value = luminance(sharp_light(environment, asks.way, 0) * frame.expose.x);
    } else {
        if (!met(met_) || abs(met_.far - reach) > tolerance) return 1;
        value = luminance(scene_light(asks, met_, pixel, true));
    }
    return reflection_reactivity(h.light * frame.expose.x / max(frame.expose.y, 1e-9), value);
}

// Four six-bit values fit exactly in an R32 float's integer range. The temporal pass consumes the one
// belonging to each accepted history tap; it still validates primary depth, normal and identity itself.
float scene_freshness(MirrorRay primary, uint2 pixel)
{
    if (mine.history.x <= 1 || frame.expose.w <= 0) return 16777215;
    int2 size = int2(ceil(frame.size.xy * 0.5));
    int2 p = min(int2(pixel) * 2, int2(frame.size.xy) - 1);
    float2 uv = (p + 0.5) * frame.size.zw;
    float2 then = uv + TEXEL(motion, p, frame.size.zw).xy + mine.history.yz - frame.lens.zw;
    int2 base = int2(floor(then * frame.size.xy * 0.5 - 0.25));
    uint bits = 0;
    [unroll] for (int ty = 0; ty < 2; ty++) [unroll] for (int tx = 0; tx < 2; tx++) {
        int2 q = base + int2(tx, ty);
        if (any(q < 0) || any(q >= size)) continue;
        ReflectionHit h = reflection_source_read(REFLECTION_FETCH(past_witness, q, 1.0 / float2(size)));
        uint changed = uint(round(saturate(scene_validate(h, primary, pixel)) * 63));
        bits |= changed << ((ty * 2 + tx) * 6);
    }
    return float(bits);
}

[shader("compute")]
[numthreads(8, 8, 1)]
void mirror_scene_cs(uint3 id : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!rays_pixel(mine.tile, id.xy, pixel) || any(pixel >= uint2(ceil(frame.size.xy * 0.5)))) return;
    COMPUTE_STORE(rays, pixel, 0);
    COMPUTE_STORE(witness, pixel, 0);
    COMPUTE_STORE(freshness, pixel, 16777215);
    MirrorRay direction;
    if (!reflection_ray(pixel, direction)) return;
    COMPUTE_STORE(freshness, pixel, scene_freshness(direction, pixel));
    ScreenSample screen = reflection_screen(direction, pixel);
    float4 result = screen.light;
    ReflectionHit hit = (ReflectionHit)0;
    hit.at = float3(screen.hit.xy, 0); hit.light = screen.hit.z; hit.strength = screen.hit.w;
    // Dynamic owns rough primary surfaces. The compositor uses the same soft handover.
    float fill = (1 - result.a) * saturate((ROUGHEST - direction.roughness) * 5);
    if (fill > 0 && !(mine.control.x > 0 && direction.roughness >= 0.5)) {
        Ray path = ray(leave(direction.at, direction.normal, length(direction.at - frame.eye.xyz)), direction.way);
        path.steps = rays_steps(mine.tile);
        path.wide = length(direction.at - frame.eye.xyz) * frame.lens.y / max(frame.size.y, 1);
        path.spread = direction.roughness * direction.roughness * 0.05;
        Hit found = trace_closest(path);
        if (found.lost == 0) {
            float3 source = met(found) ? scene_light(path, found, pixel, false) : sharp_light(environment, direction.way, 0) * frame.expose.x;
            float3 addition = min(max(source, 0) * direction.weight, 1000) * fill;
            result += float4(addition, fill);
            if (luminance(addition) > hit.strength) {
                hit.kind = met(found) ? 1u : 2u;
                hit.at = met(found) ? path.from_ + path.way * found.far - frame.eye.xyz : float3(0, fold(direction.way));
                hit.light = met(found) ? luminance(scene_light(path, found, pixel, true)) : luminance(source);
                hit.strength = luminance(addition);
            }
        }
    }
    COMPUTE_STORE(rays, pixel, reflection_half(reflection_positive(result)));
    if (hit.strength > 0) COMPUTE_STORE(witness, pixel, reflection_source_pack(hit));
}
