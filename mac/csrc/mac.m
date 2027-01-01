// What Blood's `ui` leaves out on a Mac, put onto the window that it made: the menu bar, files that
// are carried over the window, keys with Option that the program has a use for, and names for a
// screen reader. What happens is kept until the program asks for it (`ch_mac_next`). Everything here
// is called on the main thread, as AppKit wants it.
#import <Cocoa/Cocoa.h>
#include <objc/message.h>
#include <objc/runtime.h>
#include <stdint.h>
#include <string.h>

enum { TOLD_MENU = 1, TOLD_OVER = 2, TOLD_AWAY = 3, TOLD_DROPPED = 4, TOLD_PRESS = 5, TOLD_KEY = 6, TOLD_LOOKS = 7 };

@interface ChTold : NSObject
@property (nonatomic) int32_t kind;
@property (nonatomic) uint32_t number;
@property (nonatomic) NSPoint at;
@property (nonatomic, copy) NSData *words;
@end
@implementation ChTold
@end

static NSMutableArray<ChTold *> *told;
static NSString *option_keys = @"";
static __weak NSWindow *dressed;
static NSRect before_full;

static NSString *text_of(const uint8_t *b, size_t n) {
    return n ? [[NSString alloc] initWithBytes:b length:n encoding:NSUTF8StringEncoding] ?: @"" : @"";
}

// Keeps what happened, and has the program look.
static void tell(int32_t kind, uint32_t number, NSPoint at, NSData *words) {
    if (!told) told = [NSMutableArray array];
    // Only the last place of files on their way counts.
    if (kind == TOLD_OVER && told.lastObject.kind == TOLD_OVER) [told removeLastObject];
    ChTold *t = [[ChTold alloc] init];
    t.kind = kind;
    t.number = number;
    t.at = at;
    t.words = words;
    [told addObject:t];
    NSEvent *wake = [NSEvent otherEventWithType:NSEventTypeApplicationDefined location:NSZeroPoint modifierFlags:0 timestamp:0 windowNumber:0 context:nil subtype:0 data1:0 data2:0];
    if (wake) [NSApp postEvent:wake atStart:NO];
}

// ------------------------------------------------------------ the window

static Class page_class(void) { return NSClassFromString(@"UiMetalView"); }

static NSView *page_in(NSView *v) {
    if (page_class() && [v isMemberOfClass:page_class()]) return v;
    for (NSView *k in v.subviews) {
        NSView *found = page_in(k);
        if (found) return found;
    }
    return nil;
}

static NSWindow *window_now(void) {
    NSWindow *w = dressed;
    if (w) return w;
    for (NSWindow *one in NSApp.windows) if (page_in(one.contentView)) return one;
    return nil;
}

// The upper edge of the main screen, from which places are told as other systems do: downwards.
static CGFloat upper_edge(void) { return NSScreen.screens.count ? NSMaxY(NSScreen.screens[0].frame) : 0; }

// Where a window as large as this has its lower left corner, if it can be seen there.
int32_t ch_mac_origin(float x, float y, float w, float h, float *out, size_t n) {
    if (n < 2) return 0;
    NSRect want = NSMakeRect(x, upper_edge() - y - h, w, h);
    for (NSScreen *s in NSScreen.screens) {
        if (!NSIntersectsRect(want, s.visibleFrame)) continue;
        out[0] = (float)want.origin.x;
        out[1] = (float)want.origin.y;
        return 1;
    }
    return 0;
}

// Where the window stands: x, y, its size, and whether it fills the screen, in which case the rest is
// what it goes back to.
int32_t ch_mac_place(float *out, size_t n) {
    NSWindow *w = window_now();
    if (!w || n < 5) return 0;
    BOOL full = (w.styleMask & NSWindowStyleMaskFullScreen) != 0;
    NSRect f = full && !NSIsEmptyRect(before_full) ? before_full : w.frame;
    out[0] = (float)f.origin.x;
    out[1] = (float)(upper_edge() - NSMaxY(f));
    out[2] = (float)f.size.width;
    out[3] = (float)f.size.height;
    out[4] = full ? 1 : 0;
    return 1;
}

// Puts the window there, once it shows: AppKit has a place of its own for it until then. 0 until it
// shows.
int32_t ch_mac_put(float x, float y, float w, float h) {
    NSWindow *it = window_now();
    if (!it || !it.isVisible) return 0;
    float at[2];
    if (ch_mac_origin(x, y, w, h, at, 2)) [it setFrame:NSMakeRect(at[0], at[1], w, h) display:YES];
    return 1;
}

// The shape that the pointer has over the page. macOS 27 asks the view for it after each move, and what
// answers for a view that doesn't say is the arrow, whatever was set before.
static NSCursor *shape_now;
static void shape_asked(NSView *me, SEL _cmd, NSEvent *e) { (void)me; (void)_cmd; (void)e; [shape_now ?: NSCursor.arrowCursor set]; }

// Gives the pointer its shape: 0 the arrow, 1 a hand, 2 the bar of a text, 3 to drag sideways.
void ch_mac_pointer(int32_t shape) {
    @autoreleasepool {
        NSCursor *c = shape == 1 ? NSCursor.pointingHandCursor : shape == 2 ? NSCursor.IBeamCursor : shape == 3 ? NSCursor.resizeLeftRightCursor : NSCursor.arrowCursor;
        shape_now = c;
        NSWindow *w = window_now();
        if (w.isKeyWindow && NSPointInRect(NSEvent.mouseLocation, w.frame)) [c set];
    }
}

void ch_mac_zoom(void) {
    NSWindow *w = window_now();
    if (w && !w.isZoomed) [w zoom:nil];
}

// ------------------------------------------------------------ files

static NSArray<NSURL *> *files_in(id<NSDraggingInfo> it) {
    return [it.draggingPasteboard readObjectsForClasses:@[NSURL.class] options:@{NSPasteboardURLReadingFileURLsOnlyKey: @YES}] ?: @[];
}

static NSDragOperation files_over(NSView *me, SEL _cmd, id<NSDraggingInfo> it) {
    (void)_cmd;
    if (!files_in(it).count) return NSDragOperationNone;
    tell(TOLD_OVER, 0, [me convertPoint:it.draggingLocation fromView:nil], nil);
    return NSDragOperationCopy;
}
static void files_away(NSView *me, SEL _cmd, id<NSDraggingInfo> it) { (void)me; (void)_cmd; (void)it; tell(TOLD_AWAY, 0, NSZeroPoint, nil); }
static BOOL files_wanted(NSView *me, SEL _cmd, id<NSDraggingInfo> it) { (void)me; (void)_cmd; (void)it; return YES; }
static BOOL files_let_go(NSView *me, SEL _cmd, id<NSDraggingInfo> it) {
    (void)_cmd;
    NSMutableData *all = [NSMutableData data];
    for (NSURL *u in files_in(it)) {
        // The Finder may name a file by its number.
        const char *path = (u.filePathURL ?: u).fileSystemRepresentation;
        if (path) [all appendBytes:path length:strlen(path) + 1];
    }
    if (!all.length) return NO;
    tell(TOLD_DROPPED, 0, [me convertPoint:it.draggingLocation fromView:nil], all);
    [NSApp activateIgnoringOtherApps:YES];
    [me.window makeKeyAndOrderFront:nil];
    return YES;
}

// Before all other windows, also out of the Dock.
void ch_mac_front(void) {
    NSWindow *w = window_now();
    [NSApp activateIgnoringOtherApps:YES];
    if (w.miniaturized) [w deminiaturize:nil];
    [w makeKeyAndOrderFront:nil];
}

// ------------------------------------------------------------ keys

// The keys that write are given to the input method before the program hears of them, so Option-M is a
// letter by then. Those with Option that the program has a use for come first.
static void keys_come(NSView *me, SEL _cmd, NSArray<NSEvent *> *events) {
    NSEvent *e = events.firstObject;
    NSEventModifierFlags held = e.modifierFlags & (NSEventModifierFlagOption | NSEventModifierFlagCommand | NSEventModifierFlagControl);
    if (e.type == NSEventTypeKeyDown && held == NSEventModifierFlagOption && ![(id<NSTextInputClient>)me hasMarkedText]) {
        NSString *key = [e charactersByApplyingModifiers:0].lowercaseString;
        if (key.length == 1 && [option_keys rangeOfString:key].location != NSNotFound) {
            uint32_t how = ((e.modifierFlags & NSEventModifierFlagShift) ? 1u : 0u) | (e.isARepeat ? 2u : 0u);
            tell(TOLD_KEY, how, NSZeroPoint, [key dataUsingEncoding:NSUTF8StringEncoding]);
            return;
        }
    }
    struct objc_super up = {.receiver = me, .super_class = class_getSuperclass(page_class())};
    ((void (*)(struct objc_super *, SEL, NSArray *))objc_msgSendSuper)(&up, _cmd, events);
}

void ch_mac_option_keys(const uint8_t *b, size_t n) { @autoreleasepool { option_keys = text_of(b, n); } }

// ------------------------------------------------------------ the screen reader

@interface ChThing : NSAccessibilityElement
@property (nonatomic, weak) NSView *page;
@property (nonatomic) uint32_t number;
@property (nonatomic) unichar sort;
@property (nonatomic) BOOL on;
@property (nonatomic) BOOL focused;
@property (nonatomic) NSRect at;
@property (nonatomic, copy) NSString *name;
@property (nonatomic, copy) NSString *value;
@property (nonatomic) NSUInteger caret;
@end

@implementation ChThing
- (BOOL)isAccessibilityElement { return YES; }
- (NSAccessibilityRole)accessibilityRole {
    switch (self.sort) {
        case 'b': return NSAccessibilityButtonRole;
        case 'f': return NSAccessibilityTextAreaRole;
        case 'l': return NSAccessibilityLinkRole;
        default: return NSAccessibilityStaticTextRole;
    }
}
- (NSString *)accessibilityRoleDescription { return NSAccessibilityRoleDescription(self.accessibilityRole, nil); }
- (NSString *)accessibilityLabel { return self.sort == 't' ? nil : self.name; }
- (id)accessibilityValue { return self.sort == 't' ? self.name : self.sort == 'f' ? self.value : nil; }
- (NSInteger)accessibilityNumberOfCharacters { return self.sort == 'f' ? (NSInteger)self.value.length : 0; }
- (NSInteger)accessibilityInsertionPointLineNumber { return 0; }
- (NSRange)accessibilitySelectedTextRange { return NSMakeRange(MIN(self.caret, self.value.length), 0); }
- (NSString *)accessibilityStringForRange:(NSRange)r { return NSMaxRange(r) <= self.value.length ? [self.value substringWithRange:r] : nil; }
- (BOOL)isAccessibilityFocused { return self.focused; }
- (BOOL)isAccessibilitySelected { return self.on; }
- (id)accessibilityParent { return self.page; }
- (NSRect)accessibilityFrame { return self.page.window ? [self.page.window convertRectToScreen:[self.page convertRect:self.at toView:nil]] : NSZeroRect; }
- (BOOL)accessibilityPerformPress {
    if (self.sort == 't') return NO;
    tell(TOLD_PRESS, self.number, NSZeroPoint, nil);
    return YES;
}
@end

static NSArray<ChThing *> *things;
static double asked_at;

static void was_asked(void) {
    double now = NSProcessInfo.processInfo.systemUptime;
    BOOL first = now - asked_at > 30;
    asked_at = now;
    if (first) tell(0, 0, NSZeroPoint, nil);
}

static NSArray *things_there(NSView *me, SEL _cmd) { (void)me; (void)_cmd; was_asked(); return things ?: @[]; }
static id thing_with_keys(NSView *me, SEL _cmd) {
    (void)_cmd;
    was_asked();
    for (ChThing *t in things) if (t.focused) return t;
    return me;
}
static id thing_at(NSView *me, SEL _cmd, NSPoint p) {
    (void)_cmd;
    was_asked();
    for (ChThing *t in things.reverseObjectEnumerator) if (NSPointInRect(p, t.accessibilityFrame)) return t;
    return me;
}

// Whether a screen reader asked for names within the last half minute.
int32_t ch_mac_is_read(void) { return asked_at > 0 && NSProcessInfo.processInfo.systemUptime - asked_at < 30; }

// What there is to read, one thing after another: its sort, number, whether it is on and has the keys,
// its place, where the caret is, its name and what is in it. 0x1f stands between those, and 0x1e after
// each thing.
void ch_mac_names(const uint8_t *b, size_t n) {
    @autoreleasepool {
        NSWindow *w = window_now();
        NSView *page = w ? page_in(w.contentView) : nil;
        if (!page) return;
        // A screen reader stays at a thing for as long as that is the same object.
        NSMutableDictionary<NSString *, NSMutableArray<ChThing *> *> *known = [NSMutableDictionary dictionary];
        for (ChThing *t in things) {
            NSString *key = [NSString stringWithFormat:@"%C%@", t.sort, t.name];
            if (!known[key]) known[key] = [NSMutableArray array];
            [known[key] addObject:t];
        }
        NSMutableArray<ChThing *> *all = [NSMutableArray array];
        ChThing *had = nil, *has = nil, *wrote = nil;
        for (ChThing *t in things) if (t.focused) had = t;
        for (NSString *one in [text_of(b, n) componentsSeparatedByString:@"\x1e"]) {
            NSArray<NSString *> *p = [one componentsSeparatedByString:@"\x1f"];
            if (p.count != 11 || !p[0].length) continue;
            NSString *key = [NSString stringWithFormat:@"%C%@", [p[0] characterAtIndex:0], p[9]];
            ChThing *t = known[key].firstObject;
            if (t) [known[key] removeObjectAtIndex:0]; else t = [[ChThing alloc] init];
            t.page = page;
            t.sort = [p[0] characterAtIndex:0];
            t.number = (uint32_t)p[1].longLongValue;
            t.on = p[2].boolValue;
            t.focused = p[3].boolValue;
            t.at = NSMakeRect(p[4].doubleValue, p[5].doubleValue, p[6].doubleValue, p[7].doubleValue);
            t.caret = (NSUInteger)p[8].longLongValue;
            t.name = p[9];
            if (t.value && ![t.value isEqualToString:p[10]]) wrote = t;
            t.value = p[10];
            if (t.focused) has = t;
            [all addObject:t];
        }
        BOOL same = [things isEqualToArray:all];
        things = all;
        if (!same) NSAccessibilityPostNotificationWithUserInfo(page, NSAccessibilityLayoutChangedNotification, @{NSAccessibilityUIElementsKey: all});
        if (has && has != had) NSAccessibilityPostNotification(has, NSAccessibilityFocusedUIElementChangedNotification);
        if (wrote) NSAccessibilityPostNotification(wrote, NSAccessibilityValueChangedNotification);
    }
}

// ------------------------------------------------------------ the menu bar

// What the system does by itself when an item is picked. The program knows nothing of these.
static BOOL of_system(SEL does) {
    static NSSet<NSString *> *all;
    if (!all) all = [NSSet setWithObjects:@"hide:", @"hideOtherApplications:", @"unhideAllApplications:", @"performMiniaturize:", @"performZoom:", @"toggleFullScreen:", @"arrangeInFront:", @"orderFrontStandardAboutPanel:", nil];
    return does && [all containsObject:NSStringFromSelector(does)];
}

// `ui` gives the keys with Cmd to the menu first. Those of what the program does are only shown here: it
// has them all, with what they mean where the keys are. What the system does it does by its key too.
// Other windows, such as the panel for a folder, have none of their own for copying, so those get them
// from here.
@interface ChMenu : NSMenu
@end
@implementation ChMenu
- (BOOL)performKeyEquivalent:(NSEvent *)e {
    if (!e.window || e.window != window_now()) return [super performKeyEquivalent:e];
    NSEventModifierFlags held = e.modifierFlags & (NSEventModifierFlagCommand | NSEventModifierFlagShift | NSEventModifierFlagOption | NSEventModifierFlagControl);
    for (NSMenuItem *i in self.itemArray) {
        if (i.submenu) { if ([i.submenu isKindOfClass:ChMenu.class] && [i.submenu performKeyEquivalent:e]) return YES; continue; }
        if (!of_system(i.action) || !i.keyEquivalent.length || held != i.keyEquivalentModifierMask) continue;
        if ([i.keyEquivalent isEqualToString:e.charactersIgnoringModifiers.lowercaseString]) return [NSApp sendAction:i.action to:i.target from:i];
    }
    return NO;
}
@end

@interface ChPicked : NSObject <NSMenuItemValidation>
@end
@implementation ChPicked
- (void)picked:(NSMenuItem *)i { tell(TOLD_MENU, (uint32_t)i.tag, NSZeroPoint, nil); }
// What can't be done now says so in what it holds.
- (BOOL)validateMenuItem:(NSMenuItem *)i { return ![i.representedObject isEqual:@"off"]; }
@end
static ChPicked *picker;
// The items as they were put there, by the lines that made them. The system adds some of its own.
static NSMutableArray<NSMenuItem *> *placed;
static NSArray<NSString *> *placed_as;

// What an item is, whatever it is called now.
static NSString *sort_of(NSArray<NSString *> *p) {
    if (p.count == 7) return [NSString stringWithFormat:@"%@ %@ %@", p[0], p[4], p[5]];
    return p.count > 1 ? [NSString stringWithFormat:@"%@ %@", p[0], p[1]] : p[0];
}

static void call_it(NSMenuItem *i, NSArray<NSString *> *p) {
    NSInteger with = p[3].integerValue;
    if (![i.title isEqualToString:p[1]]) i.title = p[1];
    i.keyEquivalent = p[2];
    i.keyEquivalentModifierMask = ((with & 1) ? NSEventModifierFlagCommand : 0) | ((with & 2) ? NSEventModifierFlagShift : 0) | ((with & 4) ? NSEventModifierFlagOption : 0) | ((with & 8) ? NSEventModifierFlagControl : 0);
    i.representedObject = [p[6] isEqualToString:@"1"] ? nil : @"off";
}

// The menus, a line each: `menu`, `line`, `item` or `edit`, then the title, the key and what is held
// with it (1 Cmd, 2 Shift, 4 Option, 8 Control), the number that is told, the action of AppKit, and
// whether it can be done now.
void ch_mac_menus(const uint8_t *b, size_t n) {
    @autoreleasepool {
        if (!picker) picker = [[ChPicked alloc] init];
        NSMutableArray<NSArray<NSString *> *> *lines = [NSMutableArray array];
        NSMutableArray<NSString *> *sorts = [NSMutableArray array];
        for (NSString *one in [text_of(b, n) componentsSeparatedByString:@"\n"]) {
            if (!one.length) continue;
            NSArray<NSString *> *p = [one componentsSeparatedByString:@"\t"];
            [lines addObject:p];
            [sorts addObject:sort_of(p)];
        }
        if (NSApp.mainMenu && placed && [placed_as isEqualToArray:sorts]) {
            for (NSUInteger k = 0; k < lines.count; k++) if (lines[k].count == 7) call_it(placed[k], lines[k]);
            return;
        }
        placed = [NSMutableArray array];
        placed_as = sorts;
        NSMenu *bar = [[ChMenu alloc] initWithTitle:@""];
        NSMenu *menu = nil, *window = nil, *help = nil, *services = nil;
        for (NSArray<NSString *> *p in lines) {
            NSMenuItem *i = nil;
            if ([p[0] isEqualToString:@"menu"] && p.count > 1) {
                menu = [[ChMenu alloc] initWithTitle:p[1]];
                i = [[NSMenuItem alloc] initWithTitle:p[1] action:nil keyEquivalent:@""];
                i.submenu = menu;
                [bar addItem:i];
                if ([p[1] isEqualToString:@"Window"]) window = menu;
                if ([p[1] isEqualToString:@"Help"]) help = menu;
            } else if ([p[0] isEqualToString:@"line"]) {
                i = NSMenuItem.separatorItem;
                [menu addItem:i];
            } else if (p.count == 7) {
                BOOL serves = [p[5] isEqualToString:@"services:"];
                SEL does = serves ? nil : p[5].length ? NSSelectorFromString(p[5]) : @selector(picked:);
                i = [[NSMenuItem alloc] initWithTitle:p[1] action:does keyEquivalent:@""];
                call_it(i, p);
                i.tag = p[4].integerValue;
                // What a text takes goes to whatever has the keys, also in a panel.
                if (!p[5].length) i.target = picker;
                if (serves) i.submenu = services = [[NSMenu alloc] initWithTitle:p[1]];
                [menu addItem:i];
            }
            [placed addObject:i ?: NSMenuItem.separatorItem];
        }
        NSApp.mainMenu = bar;
        // The system adds the windows, the search in the menus and the services of other programs.
        NSApp.servicesMenu = services;
        NSApp.windowsMenu = window;
        NSApp.helpMenu = help;
    }
}

// ------------------------------------------------------------ from the program

// Puts all of this onto the window. Says whether there is one.
int32_t ch_mac_dress(void) {
    @autoreleasepool {
        if (dressed) return 1;
        NSWindow *w = window_now();
        if (!w) return 0;
        NSView *page = page_in(w.contentView);
        static dispatch_once_t once;
        dispatch_once(&once, ^{
            // A letter that is held is written again and again, and doesn't open the list of its accents. Who
            // wants that list sets it for the app with `defaults`, which counts more than this.
            [NSUserDefaults.standardUserDefaults registerDefaults:@{@"ApplePressAndHoldEnabled": @NO}];
            Class c = page_class();
            class_replaceMethod(c, @selector(draggingEntered:), (IMP)files_over, "Q@:@");
            class_replaceMethod(c, @selector(draggingUpdated:), (IMP)files_over, "Q@:@");
            class_replaceMethod(c, @selector(draggingExited:), (IMP)files_away, "v@:@");
            class_replaceMethod(c, @selector(prepareForDragOperation:), (IMP)files_wanted, "B@:@");
            class_replaceMethod(c, @selector(performDragOperation:), (IMP)files_let_go, "B@:@");
            class_replaceMethod(c, @selector(cursorUpdate:), (IMP)shape_asked, "v@:@");
            class_replaceMethod(c, @selector(interpretKeyEvents:), (IMP)keys_come, "v@:@");
            class_replaceMethod(c, @selector(accessibilityChildren), (IMP)things_there, "@@:");
            class_replaceMethod(c, @selector(accessibilityFocusedUIElement), (IMP)thing_with_keys, "@@:");
            class_replaceMethod(c, @selector(accessibilityHitTest:), (IMP)thing_at, "@@:{CGPoint=dd}");
        });
        // A click with the right button on the title would offer to show the icons with their names.
        if (@available(macOS 15.0, *)) w.toolbar.allowsDisplayModeCustomization = NO;
        [page registerForDraggedTypes:@[NSPasteboardTypeFileURL]];
        [NSNotificationCenter.defaultCenter addObserverForName:NSWindowWillEnterFullScreenNotification object:w queue:nil usingBlock:^(NSNotification *note) {
            before_full = ((NSWindow *)note.object).frame;
        }];
        // One that its screen had no room for would come back as large as it was asked for once.
        [NSNotificationCenter.defaultCenter addObserverForName:NSWindowDidExitFullScreenNotification object:w queue:nil usingBlock:^(NSNotification *note) {
            NSWindow *it = note.object;
            if (!NSIsEmptyRect(before_full) && !NSEqualRects(it.frame, before_full)) [it setFrame:before_full display:YES];
        }];
        [NSDistributedNotificationCenter.defaultCenter addObserverForName:@"AppleInterfaceThemeChangedNotification" object:nil queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note) {
            (void)note;
            tell(TOLD_LOOKS, 0, NSZeroPoint, nil);
        }];
        dressed = w;
        return 1;
    }
}

// The room that the words of the next thing take, and one more; 0 where nothing happened.
uint64_t ch_mac_waits(void) {
    while (told.count && !told[0].kind) [told removeObjectAtIndex:0];
    return told.count ? (uint64_t)told[0].words.length + 1 : 0;
}

// The next thing that happened, or 0: what it is, its number and place, and its words with how long
// they are. Words that `out` has no room for are cut.
int32_t ch_mac_next(uint32_t *number, float *x, float *y, uint8_t *out, size_t room, uint64_t *len) {
    @autoreleasepool {
        if (!ch_mac_waits()) return 0;
        ChTold *t = told[0];
        [told removeObjectAtIndex:0];
        *number = t.number;
        *x = (float)t.at.x;
        *y = (float)t.at.y;
        *len = MIN((uint64_t)t.words.length, (uint64_t)room);
        if (*len) memcpy(out, t.words.bytes, (size_t)*len);
        return t.kind;
    }
}

// Whether the user wants less to move.
int32_t ch_mac_is_still(void) {
    @autoreleasepool { return NSWorkspace.sharedWorkspace.accessibilityDisplayShouldReduceMotion ? 1 : 0; }
}

// Whether the system's colors are dark.
int32_t ch_mac_is_dark(void) {
    @autoreleasepool { return [[NSUserDefaults.standardUserDefaults stringForKey:@"AppleInterfaceStyle"] isEqualToString:@"Dark"] ? 1 : 0; }
}
