#import <UIKit/UIKit.h>
// iOS 27 on a phone has an observer of its own for this notification that waits for the main queue; a simulator has not. This adds the same one.
__attribute__((constructor)) static void add(void) { [[NSNotificationCenter defaultCenter] addObserverForName:NSTextStorageDidProcessEditingNotification object:nil queue:[NSOperationQueue mainQueue] usingBlock:^(NSNotification *n) {}]; }
