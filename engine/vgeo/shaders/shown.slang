// Fills the renderer's own buffers from the visibility buffer, with the renderer's materials. A pixel then holds what `solid.slang`
// would have written there, and every later pass takes it for an ordinary model.
#include "surface.slangh"
#include "taps.slangh"
#include "key.slangh"
// Both sides have something by these names.
#define Frame Seeing
#define fold fold_here
#define unfold unfold_here
#include "rebuild.slang"
#undef Frame
#undef fold
#undef unfold

// A row of `World.materials`: `piece.slangh` of the renderer.
struct Material
{
    float4 base;
    float4 glow;        // emitted colour, and its strength
    float4 kind;        // metallic, roughness, normal scale, occlusion strength
    uint4 thin;
    float4 place;       // scale and offset of texture places
    float cutoff;
    uint mode;
    uint flags;         // 2: has pictures
    uint sides;
};

struct Bin { uint set; uint sorted; uint tiles; uint across; };
COMPUTE_UNIFORM(Seeing, seeing, 0);
COMPUTE_UNIFORM(Bin, bin, 1);
COMPUTE_UNIFORM(Frame, frame, 2);
COMPUTE_SAMPLED(Sampler2D, base_map, 0);
COMPUTE_SAMPLED(Sampler2D, kind_map, 1);
COMPUTE_SAMPLED(Sampler2D, normal_map, 2);
COMPUTE_SAMPLED(Sampler2D, glow_map, 3);
COMPUTE_SAMPLED(Sampler2D, occlusion_map, 4);
COMPUTE_READ(StructuredBuffer<uint4>, visible, 5);
COMPUTE_READ(StructuredBuffer<float4>, inside, 6);
COMPUTE_READ(StructuredBuffer<float4>, things, 7);     // `World.instances`, ten rows each
COMPUTE_READ(StructuredBuffer<uint>, pages, 8);
COMPUTE_READ(StructuredBuffer<float4>, choices, 9);     // of each material of a mesh: in row 3 the renderer's material, in row 5 its set
COMPUTE_READ(StructuredBuffer<Material>, materials, 10);
COMPUTE_READ(StructuredBuffer<uint>, tiles, 11);
[[vk::image_format("r32ui")]] COMPUTE_WRITE(RWTexture2D<uint>, ids, 0);
[[vk::image_format("rgba16f")]] COMPUTE_WRITE(RWTexture2D<float4>, surface, 1);
[[vk::image_format("rgba8")]] COMPUTE_WRITE(RWTexture2D<float4>, albedo, 2);
[[vk::image_format("rgba16f")]] COMPUTE_WRITE(RWTexture2D<float4>, glow, 3);
[[vk::image_format("rg16f")]] COMPUTE_WRITE(RWTexture2D<float2>, motion, 4);

static const uint THING_ROWS = 10;

float3 turned_by(uint row, float3 v) { return float3(dot(things[row].xyz, v), dot(things[row + 1].xyz, v), dot(things[row + 2].xyz, v)); }
float3 moved_by(uint row, float3 p) { return float3(dot(things[row], float4(p, 1)), dot(things[row + 1], float4(p, 1)), dot(things[row + 2], float4(p, 1))); }

void leave(uint2 pixel)
{
    surface[pixel] = 0;
    albedo[pixel] = 0;
    glow[pixel] = 0;
    motion[pixel] = 0;
}

[shader("compute")]
[numthreads(8, 8, 1)]
void shown_cs(uint3 id : SV_DispatchThreadID, uint3 group : SV_GroupID, uint3 lane : SV_GroupThreadID)
{
    uint2 pixel = id.xy;
    if (bin.sorted != 0) {
        uint tile = tiles[128 + bin.set * bin.tiles + group.x];
        pixel = uint2(tile % bin.across * 8 + lane.x, tile / bin.across * 8 + lane.y);
    }
    float2 size = seeing.now.picture.xy;
    if (any(float2(pixel) >= size)) return;
    uint found = ids[pixel];
    if (found == 0) {
        if (bin.set == 0) leave(pixel);
        return;
    }
    uint4 entry = visible[(found >> 7) - 1];
    uint tri = found & 127;
    uint instance = instance_in(entry.x);
    uint seen = instance * INSIDE_ROWS;
    uint2 who = asuint(inside[seen + 17].xy);   // the renderer's copy, and the first material of the mesh
    uint choice = (who.y + (pages[entry.z + 8 + tri] >> 21)) * 6;
    if (bin.sorted != 0 && asuint(choices[choice + 5].w) != bin.set) return;
    Material m = materials[asuint(choices[choice + 3].x)];
    Source source = open_cluster(pages, entry.z, blend_in(entry.x), false);
    // Nothing here has joints, so any buffer does for them.
    Found f = found_at(pages, inside, inside, source, instance, tri, (float2(pixel) + 0.5) / size, size);

    uint thing = who.x * THING_ROWS;
    uint4 ids4 = asuint(things[thing + 7]);
    uint4 more = asuint(things[thing + 8]);
    float step = inside[seen + 16].y;
    float3 here = mul(f.share, f.place) * step;
    float3 at = moved_by(thing, here);
    float3 view = normalize(frame.eye.xyz - at);

    // The normal, as `turn_normal` in `solid.slang` turns it: an axis counts by one over its size.
    float3 n = f.n * inside[seen + 19].xyz * inside[seen + 19].xyz;
    n = turned_by(thing, n);
    n = dot(n, n) > 1e-30 ? normalize(n) : view;

    float2 uv = mul(f.share, f.uvs) * m.place.xy + m.place.zw;
    float2 uv_right = mul(f.share_right, f.uvs) * m.place.xy;
    float2 uv_down = mul(f.share_down, f.uvs) * m.place.xy;
    float part = exp2(frame.counts.y);
    Taps taps = taps_of(uv_right * part, uv_down * part);
    if ((m.flags & 2) == 0) taps.count = 1;
    float4 tint = things[thing + 9];
    float3 base = read(base_map, uv, taps).rgb * m.base.rgb * tint.rgb;
    float3 kind = read(kind_map, uv, taps).rgb;
    float3 mapped = read(normal_map, uv, taps).rgb * 2 - 1;
    float3 bump = float3(mapped.xy * m.kind.z, mapped.z);
    if (m.kind.z != 0 && asuint(choices[choice + 3].y) != 0) {
        // The directions in which u and v grow, from how the place and the texture place change.
        float3 go_right = turned_by(thing, mul(f.share_right, f.place) * step), go_down = turned_by(thing, mul(f.share_down, f.place) * step);
        float side = uv_right.x * uv_down.y - uv_right.y * uv_down.x < 0 ? -1 : 1;
        float3 t = (go_right * uv_down.y - go_down * uv_right.y) * side;
        float3 b = (go_down * uv_right.x - go_right * uv_down.x) * side;
        if (dot(t, t) > 0 && dot(b, b) > 0) {
            // As a tangent of the mesh: at right angles to the normal, and `b` only says to which side. A picture runs down, and a
            // normal map up.
            t = normalize(t - n * dot(n, t));
            float3 up = cross(n, t);
            if (dot(up, b) > 0) up = -up;
            n = normalize(t * bump.x + up * bump.y + n * bump.z);
        }
    }
    n = normalize(n + view * max(0, 0.001 - dot(n, view)));

    surface[pixel] = float4(fold(n), clamp(widened(m.kind.y * kind.g, mapped, m.kind.z), ROUGHNESS_FLOOR, 1), lerp(1, read(occlusion_map, uv, taps).r, m.kind.w) * -1 - 1);
    albedo[pixel] = float4(base, saturate(m.kind.x * kind.b));
    glow[pixel] = float4(read(glow_map, uv, taps).rgb * m.glow.rgb * m.glow.a, key_of(ids4));
    float3 now = mul(frame.to_clip_now, float4(at, 1)).xyw;
    float3 last = (more.z & 1) != 0 ? float3(now.xy + 16 * now.z, now.z) : mul(frame.to_clip_last, float4(moved_by(thing + 3, here), 1)).xyw;
    motion[pixel] = (last.xy / last.z - now.xy / now.z) * float2(0.5, -0.5);
}
