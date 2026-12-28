#import <UIKit/UIKit.h>
#import <CoreText/CoreText.h>
// Measures and draws every text the way React Native does on iOS (NSTextStorage, NSLayoutManager, NSTextContainer), and says which ones never come back.
static NSTextStorage *storage(NSAttributedString *s, CGSize size, int lines) {
  NSTextContainer *c = [[NSTextContainer alloc] initWithSize:size]; c.lineFragmentPadding = 0; c.lineBreakMode = lines > 0 ? NSLineBreakByTruncatingTail : NSLineBreakByClipping; c.maximumNumberOfLines = lines;
  NSLayoutManager *l = [NSLayoutManager new]; l.usesFontLeading = NO; [l addTextContainer:c];
  NSTextStorage *t = [[NSTextStorage alloc] initWithAttributedString:s]; [t addLayoutManager:l]; return t;
}
static CGSize work(NSAttributedString *s, CGFloat w, int lines) {
  NSTextStorage *t = storage(s, CGSizeMake(w, CGFLOAT_MAX), lines); NSLayoutManager *l = t.layoutManagers.firstObject; NSTextContainer *c = l.textContainers.firstObject;
  [l ensureLayoutForTextContainer:c]; NSRange g = [l glyphRangeForTextContainer:c]; __block int n = 0;
  [l enumerateLineFragmentsForGlyphRange:g usingBlock:^(CGRect r, CGRect u, NSTextContainer *k, NSRange q, BOOL *stop) { n++; }];
  CGSize z = [l usedRectForTextContainer:c].size; z = CGSizeMake(ceil(z.width * 3) / 3, ceil(z.height * 3) / 3);
  NSTextStorage *d = storage(s, z, lines); NSLayoutManager *m = d.layoutManagers.firstObject; NSTextContainer *e = m.textContainers.firstObject;   // and once more in the frame it got, to draw it
  UIGraphicsBeginImageContextWithOptions(CGSizeMake(MAX(1, z.width), MAX(1, z.height)), NO, 1); NSRange r = [m glyphRangeForTextContainer:e]; [m drawBackgroundForGlyphRange:r atPoint:CGPointZero]; [m drawGlyphsForGlyphRange:r atPoint:CGPointZero]; UIGraphicsEndImageContext();
  return z;
}
// the shrinking of one line texts, the same steps React Native takes
static int cmp(NSTextStorage *s, CGSize size) { NSLayoutManager *l = s.layoutManagers.firstObject; NSTextContainer *c = l.textContainers.firstObject; [l ensureLayoutForTextContainer:c]; NSRange g = [l glyphRangeForTextContainer:c];
  if ([l truncatedGlyphRangeInLineFragmentForGlyphAtIndex:g.length - 1].location != NSNotFound) return 2; CGSize m = [l usedRectForTextContainer:c].size; int r = size.width >= m.width && size.height >= m.height ? 1 : 2; if (ABS(m.width - size.width) < size.width * 0.01) r |= 4; return r; }
static void scale(NSTextStorage *s, CGFloat ratio, CGFloat lo) { [s beginEditing]; [s enumerateAttribute:NSFontAttributeName inRange:NSMakeRange(0, s.length) options:0 usingBlock:^(UIFont *f, NSRange r, BOOL *stop) { if (f) [s addAttribute:NSFontAttributeName value:[f fontWithSize:MAX(MIN(f.pointSize * ratio, 96), lo)] range:r]; }]; [s endEditing]; }
static void shrink(NSAttributedString *a, CGFloat w, CGFloat h, CGFloat lo) { if (!a.length) return; CGSize size = CGSizeMake(w, h); NSTextStorage *s = storage(a, size, 1); if (cmp(s, size) & 1) return; CGFloat bottom = 1.0 / 128, top = 128, ratio = 1, fits = 0.02; NSAttributedString *o = [s copy];
  while (true) { scale(s, ratio, lo); int c = cmp(s, size); if ((c & 4) && (c & 1)) return; if (c & 1) { bottom = ratio; fits = ratio; } else top = ratio; ratio = (top + bottom) / 2; BOOL end = ABS(top - bottom) < 0.005 || ABS(top - ratio) < 0.005 || ABS(bottom - ratio) < 0.005; [s replaceCharactersInRange:NSMakeRange(0, s.length) withAttributedString:o]; if (end) { scale(s, fits, lo); return; } } }
int main(int argc, char **argv) { @autoreleasepool {
  setvbuf(stdout, NULL, _IOLBF, 0); NSString *dir = @(argv[1]); double began = CFAbsoluteTimeGetCurrent(); NSMutableDictionary *real = [NSMutableDictionary new];
  for (NSString *f in [[NSFileManager defaultManager] contentsOfDirectoryAtPath:[dir stringByAppendingPathComponent:@"fonts"] error:nil]) {
    NSURL *u = [NSURL fileURLWithPath:[[dir stringByAppendingPathComponent:@"fonts"] stringByAppendingPathComponent:f]]; CTFontManagerRegisterFontsForURL((__bridge CFURLRef)u, kCTFontManagerScopeProcess, NULL);
    NSArray *ds = CFBridgingRelease(CTFontManagerCreateFontDescriptorsFromURL((__bridge CFURLRef)u)); for (id x in ds) real[[f stringByDeletingPathExtension]] = CFBridgingRelease(CTFontDescriptorCopyAttribute((__bridge CTFontDescriptorRef)x, kCTFontNameAttribute)); }
  printf("iOS %s fonts %s\n", UIDevice.currentDevice.systemVersion.UTF8String, [[real allValues] componentsJoinedByString:@" "].UTF8String);
  NSArray *cases = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:[dir stringByAppendingPathComponent:@"cases.json"]] options:0 error:nil];
  int hung = 0, done = 0, from = argc > 2 ? atoi(argv[2]) : 0, step = argc > 3 ? atoi(argv[3]) : 1; double slow = 0; __block double hungW = 0;
  for (NSUInteger i = from; i < cases.count && hung < 6; i += step) { NSDictionary *c = cases[i]; NSString *t = c[@"t"], *fam = c[@"f"]; CGFloat z = [c[@"z"] doubleValue], k = [c[@"k"] doubleValue];
    NSString *key = nil; for (NSString *q in real) if ([[q stringByReplacingOccurrencesOfString:@"-" withString:@""] hasSuffix:[[fam componentsSeparatedByString:@"-"] lastObject]] && ![fam hasPrefix:@"-apple"]) key = real[q];
    UIFont *font = (key ? [UIFont fontWithName:key size:z] : nil) ?: [UIFont systemFontOfSize:z]; NSMutableParagraphStyle *ps = [NSMutableParagraphStyle new]; if ([c[@"a"] isEqual:@"center"]) ps.alignment = NSTextAlignmentCenter;
    NSMutableDictionary *at = [@{NSFontAttributeName: font, NSParagraphStyleAttributeName: ps, NSForegroundColorAttributeName: UIColor.whiteColor} mutableCopy]; if (k) at[NSKernAttributeName] = @(k); CGFloat lh = [c[@"h"] doubleValue]; if (lh > 0) { ps.minimumLineHeight = lh; ps.maximumLineHeight = lh; if (lh >= font.lineHeight) at[NSBaselineOffsetAttributeName] = @((lh - font.lineHeight) / 2); }
    NSAttributedString *s = [[NSAttributedString alloc] initWithString:t attributes:at]; NSMutableOrderedSet *ws = [NSMutableOrderedSet orderedSetWithObjects:c[@"w"], c[@"pw"], nil]; for (int w = 56; w < 400; w += 9) [ws addObject:@(w + 0.33)];
    __block volatile double at_w = 0; dispatch_semaphore_t sem = dispatch_semaphore_create(0); double t0 = CFAbsoluteTimeGetCurrent(); int lines = [c[@"n"] intValue];
    NSThread *th = [[NSThread alloc] initWithBlock:^{ @autoreleasepool { for (NSNumber *w in ws) { at_w = w.doubleValue; work(s, w.doubleValue, lines); if (lines == 1) shrink(s, w.doubleValue, z * 1.4, z * 0.6); } } dispatch_semaphore_signal(sem); }]; th.stackSize = 4 << 20; th.name = [NSString stringWithFormat:@"case%lu", (unsigned long)i]; [th start];
    if (dispatch_semaphore_wait(sem, dispatch_time(DISPATCH_TIME_NOW, 8 * NSEC_PER_SEC))) { hung++; printf("HANG case %lu width %.2f kind=%s page=%s font=%s %.1f kern %.2f lines %d text=%s\n", (unsigned long)i, (hungW = at_w), [c[@"kind"] UTF8String], [c[@"p"] UTF8String], font.fontName.UTF8String, z, k, lines, [[t stringByReplacingOccurrencesOfString:@"\n" withString:@"\\n"] UTF8String]);
      NSArray *names = @[@"as it is", @"no U+2066 U+2069", @"no U+202F", @"no new lines", @"no spacing", @"system font", @"left aligned", @"only that width, fresh", @"one line", @"no shrinking", @"no line height"];
      for (NSUInteger v = 0; v < names.count; v++) { NSString *x = t; NSMutableDictionary *b = [at mutableCopy]; int ln = lines;
        if (v == 1) x = [[x stringByReplacingOccurrencesOfString:@"\u2066" withString:@""] stringByReplacingOccurrencesOfString:@"\u2069" withString:@""];
        if (v == 2) x = [x stringByReplacingOccurrencesOfString:@"\u202f" withString:@" "]; if (v == 3) x = [x stringByReplacingOccurrencesOfString:@"\n" withString:@" "];
        if (v == 4) [b removeObjectForKey:NSKernAttributeName]; if (v == 5) b[NSFontAttributeName] = [UIFont systemFontOfSize:z]; if (v == 6) { NSMutableParagraphStyle *q = [NSMutableParagraphStyle new]; b[NSParagraphStyleAttributeName] = q; } if (v == 8) ln = 1; if (v == 10) { NSMutableParagraphStyle *q = [NSMutableParagraphStyle new]; q.alignment = ps.alignment; b[NSParagraphStyleAttributeName] = q; [b removeObjectForKey:NSBaselineOffsetAttributeName]; }
        NSAttributedString *y = [[NSAttributedString alloc] initWithString:x attributes:b]; dispatch_semaphore_t sm = dispatch_semaphore_create(0); __block volatile double aw = 0; BOOL all = v != 0 && v != 7;
        NSThread *tv = [[NSThread alloc] initWithBlock:^{ @autoreleasepool { for (NSNumber *w in (all ? ws.array : @[@(hungW)])) { aw = w.doubleValue; work(y, w.doubleValue, ln); if (ln == 1 && v != 9) shrink(y, w.doubleValue, z * 1.4, z * 0.6); } } dispatch_semaphore_signal(sm); }]; [tv start];
        BOOL bad = dispatch_semaphore_wait(sm, dispatch_time(DISPATCH_TIME_NOW, 5 * NSEC_PER_SEC)) != 0; printf("   %s: %s%s\n", [names[v] UTF8String], bad ? "HANGS" : "fine", bad ? [NSString stringWithFormat:@" at %.2f", aw].UTF8String : ""); } }
    else { done++; slow = MAX(slow, CFAbsoluteTimeGetCurrent() - t0); } }
  printf("END done %d hung %d slowest case %.2fs in all %.0fs\n", done, hung, slow, CFAbsoluteTimeGetCurrent() - began); fflush(stdout); if (hung) sleep(6); _exit(0);
} }
