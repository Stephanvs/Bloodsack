// Reports the real runner's Metal device. This is a diagnostic tool, not engine code.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <stdio.h>

int main(void) {
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        if (!device) {
            fputs("FAIL: no default Metal device\n", stderr);
            return 1;
        }
        NSDictionary *description = @{
            @"name": device.name,
            @"class": NSStringFromClass([device class]),
            @"architecture": device.architecture.name ?: @"unknown",
            @"unified_memory": @(device.hasUnifiedMemory),
            @"mac_family_2": @([device supportsFamily:MTLGPUFamilyMac2]),
            @"metal_3": @([device supportsFamily:MTLGPUFamilyMetal3])
        };
        NSData *json = [NSJSONSerialization dataWithJSONObject:description options:NSJSONWritingPrettyPrinted error:NULL];
        if (!json) return 1;
        puts([[NSString alloc] initWithData:json encoding:NSUTF8StringEncoding].UTF8String);
        return 0;
    }
}
