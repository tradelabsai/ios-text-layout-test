// Runs inside the simulated iPhone Duo (xcrun simctl spawn) and says what Xcode's own Device Hub says when somebody moves the hinge or turns the phone:
//   fold angle 0..180      fold turn portrait|landscape-left|landscape-right|pud
// The message (page 0xFF61, usage 0x5B, a small table with provider, source, type, value) was worked out by others: artemnovichkov/hinge (MIT), skarol.dev.
#import <Foundation/Foundation.h>
#include <mach/mach_time.h>
extern CFTypeRef IOHIDEventCreateVendorDefinedEvent(CFAllocatorRef, uint64_t, uint32_t page, uint32_t usage, uint32_t version, const uint8_t *, CFIndex, uint32_t);
extern CFTypeRef IOHIDEventSystemClientCreateWithType(CFAllocatorRef, int, CFDictionaryRef);
extern void IOHIDEventSystemClientDispatchEvent(CFTypeRef, CFTypeRef);
extern CFDataRef IOCFSerialize(CFTypeRef, CFOptionFlags);
static void send(CFTypeRef to, NSString *source, NSString *type, id value) {
  NSDictionary *d = @{@"provider": @"com.apple.Virtualization.VirtualMachines", @"source": source, @"type": type, @"value": value};
  NSData *b = CFBridgingRelease(IOCFSerialize((__bridge CFTypeRef)d, 1));
  CFTypeRef e = IOHIDEventCreateVendorDefinedEvent(NULL, mach_absolute_time(), 0xFF61, 0x5B, 0, b.bytes, b.length, 0);
  if (e) { IOHIDEventSystemClientDispatchEvent(to, e); CFRelease(e); }
}
int main(int n, char **a) { @autoreleasepool {
  CFTypeRef c = IOHIDEventSystemClientCreateWithType(NULL, 4, NULL); if (n < 3 || !c) { puts("no way in"); return 1; }
  if (!strcmp(a[1], "turn")) send(c, @"orientation-picker-control", @"enum", @(a[2]));
  else { double to = atof(a[2]), from = n > 3 ? atof(a[3]) : to; for (int i = 0; i <= 30; i++) { send(c, @"hinge-slider-control", @"range", @(from + (to - from) * i / 30)); usleep(30000); } }
  usleep(50000); puts("sent"); return 0; } }
