// What a pixel of the visibility buffer shows: the triangle, where the pixel is in it, and how its attributes change from pixel to pixel.
#include "common.slang"

struct Found
{
    uint3 corner;
    float3x3 place;       // the corners in steps of the mesh
    float3 share;         // how much each corner counts here, and how that changes to the next pixels
    float3 share_right;
    float3 share_down;
    float sum;            // below 0 where the back of the triangle shows
    float3 n;             // in the mesh, not normalized
    float3x2 uvs;         // of the corners
};

Found found_at(StructuredBuffer<uint> pages, StructuredBuffer<float4> joints, StructuredBuffer<float4> inside, Source source, uint instance, uint tri, float2 uv_here, float2 size)
{
    uint at = source.at;
    uint3 corner = corners_of(pages, at, tri);
    uint seen = instance * INSIDE_ROWS;
    float step = inside[seen + 16].y;
    uint pose = asuint(inside[seen + 18].w);
    float3x3 place = float3x3(steps_of(pages, joints, source, corner.x, pose, step), steps_of(pages, joints, source, corner.y, pose, step), steps_of(pages, joints, source, corner.z, pose, step));

    // Barycentric coordinates in homogeneous space, seen from the middle of the pixel. They hold for
    // triangles that reach behind the eye too.
    uint rows = instance * INSIDE_ROWS + 8;
    float3 x, y, w;
    for (uint i = 0; i < 3; i++) {
        float4 p = float4(place[i], 1);
        x[i] = dot(inside[rows], p);
        y[i] = dot(inside[rows + 1], p);
        w[i] = dot(inside[rows + 3], p);
    }
    float2 ndc = float2(uv_here.x * 2 - 1, 1 - uv_here.y * 2);
    x -= ndc.x * w;
    y -= ndc.y * w;
    float3 b = x.yzx * y.zxy - x.zxy * y.yzx;
    float3 b_right = (w.zxy * y.yzx - w.yzx * y.zxy) * (2 / size.x);
    float3 b_down = (x.yzx * w.zxy - x.zxy * w.yzx) * (2 / size.y);
    float sum = b.x + b.y + b.z;
    float3 share = float3(1, 1, 1) / 3;
    float3 share_right = 0;
    float3 share_down = 0;
    // A triangle seen exactly from its edge has no answer. It takes its middle and the sharpest mip.
    if (abs(sum) > 1e-30) {
        share = b / sum;
        share_right = (b_right - share * (b_right.x + b_right.y + b_right.z)) / sum;
        share_down = (b_down - share * (b_down.x + b_down.y + b_down.z)) / sum;
    }

    uint uv_word = pages[at + 7];
    float uv_step = asfloat((((uv_word >> 16) & 255) - 1) << 23);
    int2 uv_origin = int2(pages[at + 4], pages[at + 5]);
    float3 n = 0;
    float3x2 uvs;
    for (uint k = 0; k < 3; k++) {
        uint word = source.attributes + corner[k] * source.stride;
        float3 direction = normal_at(pages, joints, source, corner[k], pose);
        uint packed = pages[word + 1];
        float2 steps = float2(packed & 0xFFFF, packed >> 16);
        if (source.blend > 0) {
            uint end = end_of(pages, source, corner[k]);
            uint to = source.attributes + end * source.stride;
            uint far = pages[to + 1];
            direction = lerp(direction, normal_at(pages, joints, source, end, pose), source.blend);
            steps = lerp(steps, float2(far & 0xFFFF, far >> 16), source.blend);
        }
        n += direction * share[k];
        uvs[k] = (float2(uv_origin) + steps) * uv_step;
    }

    Found f;
    f.corner = corner;
    f.place = place;
    f.share = share;
    f.share_right = share_right;
    f.share_down = share_down;
    f.sum = sum;
    f.n = n;
    f.uvs = uvs;
    return f;
}
