#include "../../../engine/ground/shaders/layers.slang"
#ifndef SACK_WGSL
// Vulkan's baseline device supports ImageQuery; this native-only diagnostic reads sampler LOD.
#pragma warning (disable: 41012)
#endif

// Diagnostic only. Read raw material buffers; its synthetic surface is not used for lighting.
[shader("fragment")]
Out ground_sampling_fs(Seen i)
{
    float2 uv = i.grid.xy * material.grid.y * material.layers.w / material.tint[1].x;
    float2 dx = ddx(uv), dy = ddy(uv);
    // This one-layer fixture puts its known image side in the otherwise unused placement threshold.
    float2 a = dx * material.ranges.x, b = dy * material.ranges.x;
    float square = max(max(dot(a,a),dot(b,b)),1e-16);
    float area = abs(a.x*b.y-a.y*b.x);
    float major = sqrt(square), minor = area / major;
    Out o;
#ifdef SACK_WGSL
    float lod = log2(max(major,1e-8));
#else
    float lod = color0.CalculateLevelOfDetail(uv);
#endif
    o.surface = float4(lod,log2(max(200*max(length(dx),length(dy)),1)),minor,major);
    o.albedo = color0.SampleGrad(uv,dx,dy);
    o.glow = float4(scale_levels(dx,dy,material.ranges.xx),frame.lens.x); o.motion = 0;
    return o;
}
