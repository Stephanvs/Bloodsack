// Standalone WGSL validation at native limits or WebGPU's default limits. No commands are submitted.
#include <webgpu/wgpu.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static WGPUAdapter adapter;
static WGPUDevice device;
static unsigned errors;
static char why[8192];
static WGPUStringView text(const char *s) {
    return (WGPUStringView){s, strlen(s)};
}
static void got_adapter(WGPURequestAdapterStatus status, WGPUAdapter value, WGPUStringView message, void *u, void *v) {
    adapter = value;
}
static void got_device(WGPURequestDeviceStatus status, WGPUDevice value, WGPUStringView message, void *u, void *v) {
    device = value;
}
static void error(WGPUDevice const *d, WGPUErrorType type, WGPUStringView message, void *u, void *v) {
    errors++;
    snprintf(why, sizeof why, "%.*s", (int)message.length, message.data);
    for (char *p = why; *p; p++)
        if (*p == '\n' || *p == '\r' || *p == '\t')
            *p = ' ';
}
int main(int argc, char **argv) {
    if (argc != 3)
        return 2;
    int native = strcmp(argv[1], "native") == 0;
    WGPUInstanceExtras extras = {.chain.sType = (WGPUSType)WGPUSType_InstanceExtras,
                                 .backends = WGPUInstanceBackend_Vulkan};
    WGPUInstanceDescriptor instance_desc = WGPU_INSTANCE_DESCRIPTOR_INIT;
    instance_desc.nextInChain = &extras.chain;
    WGPUInstance instance = wgpuCreateInstance(&instance_desc);
    WGPURequestAdapterOptions options = WGPU_REQUEST_ADAPTER_OPTIONS_INIT;
    options.powerPreference = WGPUPowerPreference_HighPerformance;
    wgpuInstanceRequestAdapter(
        instance, &options,
        (WGPURequestAdapterCallbackInfo){.mode = WGPUCallbackMode_AllowSpontaneous, .callback = got_adapter});
    if (!adapter)
        return 3;
    WGPUFeatureName want[] = {WGPUFeatureName_ShaderF16,
                              WGPUFeatureName_Float32Filterable,
                              WGPUFeatureName_TextureCompressionBC,
                              WGPUFeatureName_Depth32FloatStencil8,
                              WGPUFeatureName_IndirectFirstInstance,
                              WGPUFeatureName_RG11B10UfloatRenderable};
    WGPUFeatureName has[6];
    size_t count = 0;
    for (size_t i = 0; i < 6; i++)
        if (wgpuAdapterHasFeature(adapter, want[i]))
            has[count++] = want[i];
    WGPULimits limits = {0};
    wgpuAdapterGetLimits(adapter, &limits);
    WGPUDeviceDescriptor spec = WGPU_DEVICE_DESCRIPTOR_INIT;
    spec.requiredFeatures = has;
    spec.requiredFeatureCount = count;
    spec.requiredLimits = native ? &limits : NULL;
    spec.uncapturedErrorCallbackInfo.callback = error;
    wgpuAdapterRequestDevice(
        adapter, &spec,
        (WGPURequestDeviceCallbackInfo){.mode = WGPUCallbackMode_AllowSpontaneous, .callback = got_device});
    if (!device)
        return 4;
    wgpuDeviceGetLimits(device, &limits);
    printf("LIMITS\t%s\tstorage_textures=%u storage_buffers=%u samplers=%u uniforms=%u color_bytes=%u\n", argv[1],
           limits.maxStorageTexturesPerShaderStage, limits.maxStorageBuffersPerShaderStage,
           limits.maxSamplersPerShaderStage, limits.maxUniformBuffersPerShaderStage,
           limits.maxColorAttachmentBytesPerSample);
    FILE *manifest = fopen(argv[2], "r");
    if (!manifest)
        return 5;
    int compute;
    char entry[128], key[256], path[1024];
    while (fscanf(manifest, "%d %127s %255s %1023s", &compute, entry, key, path) == 4) {
        FILE *in = fopen(path, "rb");
        if (!in)
            return 6;
        fseek(in, 0, SEEK_END);
        long length = ftell(in);
        rewind(in);
        char *code = calloc(length + 1, 1);
        if (!code)
            return 7;
        if (fread(code, 1, length, in) != (size_t)length)
            return 8;
        fclose(in);
        unsigned before = errors;
        WGPUShaderSourceWGSL source = {.chain.sType = WGPUSType_ShaderSourceWGSL, .code = {code, (size_t)length}};
        WGPUShaderModuleDescriptor desc = WGPU_SHADER_MODULE_DESCRIPTOR_INIT;
        desc.nextInChain = &source.chain;
        desc.label = text(key);
        WGPUShaderModule module = wgpuDeviceCreateShaderModule(device, &desc);
        wgpuDevicePoll(device, 0, NULL);
        const char *phase = "module";
        if (compute && errors == before && module) {
            phase = "compute_pipeline";
            WGPUComputePipelineDescriptor pipeline = WGPU_COMPUTE_PIPELINE_DESCRIPTOR_INIT;
            pipeline.label = text(key);
            pipeline.compute.module = module;
            pipeline.compute.entryPoint = text(entry);
            WGPUComputePipeline made = wgpuDeviceCreateComputePipeline(device, &pipeline);
            wgpuDevicePoll(device, 0, NULL);
            if (made)
                wgpuComputePipelineRelease(made);
        }
        printf("%s\t%s\t%s\t%s\n", errors == before ? "PASS" : "FAIL", key, phase, errors == before ? "" : why);
        if (module)
            wgpuShaderModuleRelease(module);
        free(code);
    }
    fclose(manifest);
    wgpuDeviceRelease(device);
    wgpuAdapterRelease(adapter);
    wgpuInstanceRelease(instance);
    return 0;
}
