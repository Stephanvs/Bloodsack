/* Takes the graphics card away from this process, as Windows does when a shader runs for seconds.
 *
 * Direct3D 12 has one device per card in a process. So `D3D12CreateDevice` gives the device that SDL uses, and
 * `ID3D12Device5::RemoveDevice` removes it. Other programs and the graphics driver notice nothing.
 *
 * `real_loss_tests.blood` has SDL call `lose_now` and `count_left`, and `lose.sh` builds this file. It is no part of a
 * game.
 */
#define COBJMACROS
#define INITGUID
#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>

/* The device that was lost, until `count_left` lets go of it. */
static ID3D12Device5 *lost;

/* Writes 1 to `told` when the device is gone, and 2 when it could not be removed. */
__declspec(dllexport) void __cdecl lose_now(void *told)
{
    IDXGIFactory6 *factory = NULL;
    IDXGIAdapter1 *adapter = NULL;
    ID3D12Device5 *device = NULL;
    LONG said = 2;

    /* SDL takes the same card: the fastest one. */
    if (SUCCEEDED(CreateDXGIFactory1(&IID_IDXGIFactory6, (void **)&factory)) &&
        SUCCEEDED(IDXGIFactory6_EnumAdapterByGpuPreference(factory, 0, DXGI_GPU_PREFERENCE_HIGH_PERFORMANCE, &IID_IDXGIAdapter1, (void **)&adapter)) &&
        SUCCEEDED(D3D12CreateDevice((IUnknown *)adapter, D3D_FEATURE_LEVEL_11_0, &IID_ID3D12Device5, (void **)&device))) {
        ID3D12Device5_RemoveDevice(device);
        if (FAILED(ID3D12Device5_GetDeviceRemovedReason(device))) said = 1;
    }
    lost = device;
    if (adapter) IDXGIAdapter1_Release(adapter);
    if (factory) IDXGIFactory6_Release(factory);
    InterlockedExchange((volatile LONG *)told, said);
}

/* Writes how many references to the lost device are left when this one is gone. While there is any, Direct3D 12 opens no
 * new device for that card. */
__declspec(dllexport) void __cdecl count_left(void *told)
{
    ULONG left = lost ? ID3D12Device5_Release(lost) : 0;
    lost = NULL;
    InterlockedExchange((volatile LONG *)told, (LONG)left);
}
