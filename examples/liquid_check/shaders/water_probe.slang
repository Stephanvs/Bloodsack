#include "pass.slangh"
#include "veil.slangh"
#include "../../../engine/liquid/shaders/water_depth.slangh"
COMPUTE_FRAME;
COMPUTE_SAMPLED(WATER_DEPTH_MAP, scene_depth, 0);
COMPUTE_SAMPLED(Sampler2D, behind, 1);
COMPUTE_SAMPLED(Sampler3D, air, 2);
COMPUTE_READ(StructuredBuffer<float4>, queries, 3);
COMPUTE_WRITE(RWStructuredBuffer<float4>, answers, 0);
#include "../../../engine/liquid/shaders/water_screen.slangh"
[shader("compute")]
[numthreads(1,1,1)]
void water_probe_cs(uint3 id : SV_DispatchThreadID)
{
    if (id.x>=4) {
        uint sample=id.x-4;
        float3 face=float3((sample<32 ? -1 : 1)+(float(sample%8)/7-0.5)*0.6,0.2+float((sample%32)/8)*0.22,-4.5);
        float z;
        float2 uv=water_project(face,z);
        float3 at=world_at(frame,uv,WATER_DEPTH(scene_depth, uv));
        answers[sample+12]=float4(water_depth_normal(uv,at),1);
        return;
    }
    float4 q=queries[id.x*2];
    float3 n=normalize(queries[id.x*2+1].xyz);
    float3 view=normalize(frame.eye.xyz-q.xyz);
    float distance=-mul(frame.to_view,float4(q.xyz,1)).z;
    WaterHit hit=water_screen(q.xyz,n,view,q.w,distance,true);
    answers[id.x]=float4(hit.light,hit.trust);
    float3 way=reflect(-view,n);
    float probe_z;
    float2 probe=water_project(q.xyz+n*0.025+way*2.5,probe_z);
    answers[id.x+4]=float4(way.y,q.w,distance,frame.eye.y);
    answers[id.x+8]=float4(probe,WATER_DEPTH(scene_depth, probe),probe_z);
}
