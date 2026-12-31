// Rebuilds the surface under every pixel from the visibility buffer: the triangle, where the pixel is
// in it, its attributes and how they change from pixel to pixel, its material and its motion.
#include "rebuild.slang"
struct Bin { uint set; uint sorted; uint tiles; uint across; };
COMPUTE_UNIFORM(Frame, frame, 0);
COMPUTE_UNIFORM(Bin, bin, 1);
COMPUTE_SAMPLED(Sampler2DArray<float4>, colors, 0);
COMPUTE_SAMPLED(Sampler2DArray<float4>, normals, 1);
COMPUTE_SAMPLED(Sampler2DArray<float4>, mixes, 2);
COMPUTE_SAMPLED(Sampler2DArray<float4>, glows, 3);
COMPUTE_READ(StructuredBuffer<uint4>, visible, 4);
COMPUTE_READ(StructuredBuffer<float4>, inside, 5);
COMPUTE_READ(StructuredBuffer<float4>, instances, 6);
COMPUTE_READ(StructuredBuffer<uint>, models, 7);
COMPUTE_READ(StructuredBuffer<uint>, pages, 8);
COMPUTE_READ(StructuredBuffer<float4>, materials, 9);
COMPUTE_READ(StructuredBuffer<uint>, tiles, 10);
COMPUTE_READ(StructuredBuffer<float4>, joints, 11);
[[vk::image_format("r32ui")]] COMPUTE_WRITE(RWTexture2D<uint>, ids, 0);
[[vk::image_format("rgba8")]] COMPUTE_WRITE(RWTexture2D<float4>, g0, 1);
[[vk::image_format("rgba16f")]] COMPUTE_WRITE(RWTexture2D<float4>, g1, 2);
[[vk::image_format("rgba16f")]] COMPUTE_WRITE(RWTexture2D<float4>, g2, 3);
[[vk::image_format("rg16f")]] COMPUTE_WRITE(RWTexture2D<float2>, motion, 4);
[[vk::image_format("r8")]] COMPUTE_WRITE(RWTexture2D<float>, reactive, 5);
[[vk::image_format("r32ui")]] COMPUTE_WRITE(RWTexture2D<uint>, key, 6);

uint mix_key(uint h, uint x)
{
    uint k = (h ^ x) * 0x9E3779B1u;
    return k ^ (k >> 15);
}

float2 uv_of(float2 clip, float w) { return float2(clip.x, -clip.y) / w * 0.5 + 0.5; }

// Where this pixel was in the last frame, minus where it is now, for something infinitely far away.
float2 sky_motion(float2 here)
{
    if (frame.now.reach.y != 0) return 0;
    float2 ndc = float2(here.x * 2 - 1, 1 - here.y * 2);
    float3 d = frame.now.forward.xyz + frame.now.right.xyz * (ndc.x * frame.now.right.w) + frame.now.up.xyz * (ndc.y * frame.now.up.w);
    float z = dot(d, frame.before.forward.xyz);
    if (z <= 0) return 0;
    return uv_of(float2(dot(d, frame.before.right.xyz) / frame.before.right.w, dot(d, frame.before.up.xyz) / frame.before.up.w), z) - here;
}

void rebuild(uint3 pixel, uint3 group, uint3 lane, bool bends)
{
    // With several texture sets, `sort.slang` lists the tiles that show this one.
    if (bin.sorted != 0) {
        uint tile = tiles[128 + bin.set * bin.tiles + group.x];
        pixel = uint3(tile % bin.across * 8 + lane.x, tile / bin.across * 8 + lane.y, 0);
    }
    float2 size = frame.now.picture.xy;
    if (any(float2(pixel.xy) >= size)) return;
    float2 uv_here = (float2(pixel.xy) + 0.5) / size;
    // The picture may be jittered, and motion is between pictures that are not.
    float2 steady = uv_here - frame.now.picture.zw / size;
    uint id = ids[pixel.xy];
    if (id == 0) {
        if (bin.set != 0) return;
        g0[pixel.xy] = 0;
        g1[pixel.xy] = 0;
        g2[pixel.xy] = 0;
        motion[pixel.xy] = sky_motion(steady);
        reactive[pixel.xy] = 0;
        key[pixel.xy] = 0;
        return;
    }
    uint4 entry = visible[(id >> 7) - 1];
    uint tri = id & 127;
    uint at = entry.z;
    uint instance = instance_in(entry.x);
    uint material = material_of(instances, models, pages, at, instance, tri);
    uint m = material * 6;
    uint4 last = asuint(materials[m + 5]); // cutoff, 1 when it has one, 1 to turn the normals of backs, texture set
    if (bin.sorted != 0 && last.w != bin.set) return;
    Source source = open_cluster(pages, at, blend_in(entry.x), bends);
    uint seen = instance * INSIDE_ROWS;
    float step = inside[seen + 16].y;
    Found f = found_at(pages, joints, inside, source, instance, tri, uv_here, size);
    uint row = instance * INSTANCE_ROWS;
    float3 axis_x = instances[row].xyz, axis_y = instances[row + 1].xyz, axis_z = instances[row + 2].xyz;
    // A stretched surface turns its normal the other way.
    float3 n = f.n * inside[seen + 19].xyz;
    n = normalize(axis_x * n.x + axis_y * n.y + axis_z * n.z);
    // The back of a cut-out surface is lit like a front.
    if (last.y != 0 && last.z != 0 && f.sum < 0) n = -n;
    uint4 who = asuint(instances[row + 7]);
    uint4 more = asuint(instances[row + 8]);
    float4 color = materials[m] * instances[row + 9];
    float4 glow = materials[m + 1];
    float4 rough = materials[m + 2]; // metallic, roughness, normal scale, occlusion strength
    uint4 layers = asuint(materials[m + 3]);
    float4 turn = materials[m + 4];
    float2 uv = mul(f.share, f.uvs) * turn.xy + turn.zw;
    float2 uv_right = mul(f.share_right, f.uvs) * turn.xy;
    float2 uv_down = mul(f.share_down, f.uvs) * turn.xy;
    float occlusion = 1;
    if (layers.x != NONE) color *= colors.SampleGrad(float3(uv, layers.x), uv_right, uv_down);
    if (layers.z != NONE) {
        float3 orm = mixes.SampleGrad(float3(uv, layers.z), uv_right, uv_down).rgb;
        occlusion = lerp(1, orm.r, rough.w);
        rough.y *= orm.g;
        rough.x *= orm.b;
    }
    if (layers.w != NONE) glow.rgb *= glows.SampleGrad(float3(uv, layers.w), uv_right, uv_down).rgb;
    float3 bent = n;
    if (layers.y != NONE) {
        // The directions in which u and v grow, from how the position and the texture coordinate change.
        float3 longer = inside[seen + 18].xyz;
        float3 go_right = mul(f.share_right, f.place) * longer, go_down = mul(f.share_down, f.place) * longer;
        go_right = axis_x * go_right.x + axis_y * go_right.y + axis_z * go_right.z;
        go_down = axis_x * go_down.x + axis_y * go_down.y + axis_z * go_down.z;
        float3 across = cross(go_down, n), along = cross(n, go_right);
        float side = dot(go_right, across) < 0 ? -1 : 1;
        float3 tangent = (across * uv_right.x + along * uv_down.x) * side;
        float3 bitangent = (across * uv_right.y + along * uv_down.y) * side;
        float longest = max(dot(tangent, tangent), dot(bitangent, bitangent));
        if (longest > 0) {
            float3 t = normals.SampleGrad(float3(uv, layers.y), uv_right, uv_down).xyz * 2 - 1;
            t.xy *= rough.z;
            bent = normalize((tangent * t.x + bitangent * t.y) / sqrt(longest) + n * t.z);
        }
    }

    float4 p = float4(mul(f.share, f.place), 1);
    if (source.stride == 4) {
        // Where the joints of the last frame had this point.
        uint then = asuint(inside[seen + 19].w);
        p.xyz = steps_of(pages, joints, source, f.corner.x, then, step) * f.share.x + steps_of(pages, joints, source, f.corner.y, then, step) * f.share.y + steps_of(pages, joints, source, f.corner.z, then, step) * f.share.z;
    }
    uint old = instance * INSIDE_ROWS + 12;
    float before_w = dot(inside[old + 3], p);
    float2 before = float2(dot(inside[old], p), dot(inside[old + 1], p));
    g0[pixel.xy] = float4(color.rgb, rough.x);
    g1[pixel.xy] = float4(fold(bent), rough.y, occlusion);
    g2[pixel.xy] = float4(glow.rgb * glow.a, 0);
    motion[pixel.xy] = before_w > 0 ? uv_of(before, before_w) - steady : float2(0, 0);
    reactive[pixel.xy] = 0;
    // The triangle is left out, because it changes with the detail while the surface stays.
    key[pixel.xy] = max(mix_key(mix_key(mix_key(mix_key(17, who.z), who.w), more.z), material), 1);
}

// For scenes without joints.
[shader("compute")]
[numthreads(8, 8, 1)]
void resolve_cs(uint3 pixel : SV_DispatchThreadID, uint3 group : SV_GroupID, uint3 lane : SV_GroupThreadID) { rebuild(pixel, group, lane, false); }

[shader("compute")]
[numthreads(8, 8, 1)]
void resolve_bent_cs(uint3 pixel : SV_DispatchThreadID, uint3 group : SV_GroupID, uint3 lane : SV_GroupThreadID) { rebuild(pixel, group, lane, true); }
