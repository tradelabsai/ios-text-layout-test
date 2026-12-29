#import <UIKit/UIKit.h>
#import <stdatomic.h>
// iOS 27 on a phone has an observer of its own for this notification that waits for the main queue; a simulator has not. This adds the same one.
// It also counts, so that a walk can prove the stand-in was at work: all changes, those made away from the main thread (each is a chance for the lock), those the main thread has answered.
static _Atomic long all = 0, away = 0, done = 0; static dispatch_source_t keep;
__attribute__((constructor)) static void add(void) {
  NSNotificationCenter *c = [NSNotificationCenter defaultCenter];
  [c addObserverForName:NSTextStorageDidProcessEditingNotification object:nil queue:nil usingBlock:^(NSNotification *n) { atomic_fetch_add(&all, 1); if (![NSThread isMainThread]) atomic_fetch_add(&away, 1); }];
  [c addObserverForName:NSTextStorageDidProcessEditingNotification object:nil queue:[NSOperationQueue mainQueue] usingBlock:^(NSNotification *n) { atomic_fetch_add(&done, 1); }];
  const char *f = getenv("LAB_COUNT"); if (!f) return; NSString *p = @(f);
  keep = dispatch_source_create(DISPATCH_SOURCE_TYPE_TIMER, 0, 0, dispatch_get_global_queue(QOS_CLASS_UTILITY, 0));
  dispatch_source_set_timer(keep, dispatch_time(DISPATCH_TIME_NOW, NSEC_PER_SEC), NSEC_PER_SEC, NSEC_PER_SEC / 10);
  dispatch_source_set_event_handler(keep, ^{ [[NSString stringWithFormat:@"%ld %ld %ld", (long)all, (long)away, (long)done] writeToFile:p atomically:NO encoding:NSUTF8StringEncoding error:nil]; });
  dispatch_resume(keep);
}
