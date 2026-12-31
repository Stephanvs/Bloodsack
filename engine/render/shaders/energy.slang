// The energy table: what a mirror returns under even light, by view angle and roughness. The integral is
// `measure_energy` of `tools/reference/material.blood`.
#include "pass.slangh"
#include "output.slangh"

COMPUTE_OUTPUT_2D(float4, energy, 0, "rgba16f");

float3 facet(float3 view, float alpha, float a, float b)
{
    float3 v = normalize(float3(alpha * view.xy, view.z));
    float flat = dot(v.xy, v.xy);
    float3 t1 = flat > 1e-12 ? float3(-v.y, v.x, 0) / sqrt(flat) : float3(1, 0, 0);
    float3 t2 = cross(v, t1);
    float r = sqrt(a);
    float x = r * cos(b * 2 * PI);
    float s = 0.5 * (1 + v.z);
    float y = (1 - s) * sqrt(max(0, 1 - x * x)) + s * r * sin(b * 2 * PI);
    float3 n = t1 * x + t2 * y + v * sqrt(max(0, 1 - x * x - y * y));
    return normalize(float3(alpha * n.xy, max(1e-6, n.z)));
}

[shader("compute")]
[numthreads(8, 8, 1)]
void energy_cs(uint3 id : SV_DispatchThreadID)
{
    float root_nv = id.x / 31.0;
    float nv = max(root_nv * root_nv, 0.0001);
    float rough = 0.045 + id.y / 31.0 * 0.955;
    float alpha = rough * rough;
    float a2 = alpha * alpha;
    float3 view = float3(sqrt(1 - nv * nv), 0, nv);
    float root = sqrt(a2 + (1 - a2) * nv * nv);
    float2 sum = 0;
    float whole = 0;
    const uint STEPS = 64;
    for (uint i = 0; i < STEPS; i++) {
        float q = 1 - (i + 0.5) / STEPS;
        float step = 3 * q * q;
        for (uint j = 0; j < STEPS; j++) {
            whole += step;
            float3 h = facet(view, alpha, 1 - q * q * q, (j + 0.5) / STEPS);
            float vh = dot(view, h);
            float nl = 2 * vh * h.z - nv;
            if (nl <= 0) continue;
            float share = step * nl * (nv + root) / (nv * sqrt(a2 + (1 - a2) * nl * nl) + nl * root);
            float w = pow(1 - saturate(vh), 5);
            sum += share * float2(1 - w, w);
        }
    }
    COMPUTE_STORE(energy, id.xy, float4(sum / whole, 0, 1));
}
