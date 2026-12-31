// Asks the card for the nearest triangle that each ray meets. `rays_tests.blood` checks the answers.
#include "sdl.slangh"

struct Ask
{
    uint rays;
    // How many triangles that must be asked about a ray may ask. Of those it takes the ones with an even number.
    uint most;
};
COMPUTE_UNIFORM(Ask, ask, 0);
#ifdef RAYS_HARDWARE
COMPUTE_READ(RaytracingAccelerationStructure, scene, 0);
#else
COMPUTE_READ(StructuredBuffer<float4>, scene, 0);
#endif
// Two rows a ray: from where and how far, and which way and what it meets.
COMPUTE_READ(StructuredBuffer<float4>, rays, 1);
// Two rows an answer: 0 for nothing, 1 for the front and 2 for the back, the thing, the part and the triangle. Then how
// far, and the weights of the second and the third corner.
COMPUTE_WRITE(RWStructuredBuffer<uint4>, answers, 0);

[shader("compute")]
[numthreads(64, 1, 1)]
void probe_rays(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= ask.rays) return;
    float4 a = rays[id.x * 2], b = rays[id.x * 2 + 1];
    uint4 what = 0, where_ = 0;
#ifdef RAYS_HARDWARE
    RayDesc d;
    d.Origin = a.xyz;
    d.TMin = 0;
    d.Direction = b.xyz;
    d.TMax = a.w;
    RayQuery<RAY_FLAG_NONE> q;
    q.TraceRayInline(scene, RAY_FLAG_NONE, asuint(b.w), d);
    uint asked = 0, most = min(ask.most, 512);
    [loop] while (q.Proceed())
    {
        if (asked++ >= most) { q.Abort(); break; }
        if (q.CandidateType() == CANDIDATE_NON_OPAQUE_TRIANGLE && (q.CandidatePrimitiveIndex() & 1) == 0) q.CommitNonOpaqueTriangleHit();
    }
    if (q.CommittedStatus() == COMMITTED_TRIANGLE_HIT)
    {
        what = uint4(q.CommittedTriangleFrontFace() ? 1 : 2, q.CommittedInstanceID(), q.CommittedGeometryIndex(), q.CommittedPrimitiveIndex());
        where_ = uint4(asuint(q.CommittedRayT()), asuint(q.CommittedTriangleBarycentrics().x), asuint(q.CommittedTriangleBarycentrics().y), 0);
    }
#else
    // Nothing answers here. It only shows that the other half of the shader ran.
    what = uint4(9, asuint(scene[0].x), 0, 0);
#endif
    answers[id.x * 2] = what;
    answers[id.x * 2 + 1] = where_;
}
