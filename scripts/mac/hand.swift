// A hand and an eye for trying the window on a Mac by a script: it moves the pointer, clicks, types,
// carries files over the window, and reads what a screen reader gets.
//
//   swiftc -O scripts/mac/hand.swift -o build/hand
//   build/hand PID move|click|double|other X Y      places are from the window's upper left corner
//   build/hand PID drag X Y X2 Y2
//   build/hand PID wheel X Y LINES
//   build/hand PID key cmd+shift+a                  names: letters, enter, tab, escape, up, ..
//   build/hand PID type TEXT
//   build/hand PID files X Y FILE..                 carries files there from a window of its own
//   build/hand PID said                             the tree that a screen reader reads
//   build/hand PID press NAME                       presses what has this name, as a screen reader does
//   build/hand PID window                           where the window is: x y width height
//   build/hand PID pointer                          arrow, hand, text or other
//   build/hand PID shot FILE.png
import AppKit
import ApplicationServices

func stop(_ why: String) -> Never { FileHandle.standardError.write((why + "\n").data(using: .utf8)!); exit(1) }
var args = Array(CommandLine.arguments.dropFirst())
guard args.count >= 2, let pid = pid_t(args[0]) else { stop("usage: hand PID WHAT ..") }
let what = args[1]
args.removeFirst(2)

func window() -> (CGWindowID, CGRect) {
    let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
    for w in all where w[kCGWindowOwnerPID as String] as? pid_t == pid && w[kCGWindowLayer as String] as? Int == 0 {
        guard let b = w[kCGWindowBounds as String] as? NSDictionary, let r = CGRect(dictionaryRepresentation: b), r.height > 100 else { continue }
        return (w[kCGWindowNumber as String] as! CGWindowID, r)
    }
    stop("There is no window.")
}

func rest(_ ms: UInt32) { usleep(ms * 1000) }
func number(_ i: Int) -> CGFloat { guard i < args.count, let v = Double(args[i]) else { stop("a number is missing") }; return CGFloat(v) }
func place(_ i: Int) -> CGPoint { let r = window().1; return CGPoint(x: r.minX + number(i), y: r.minY + number(i + 1)) }
let source = CGEventSource(stateID: .hidSystemState)
func mouse(_ t: CGEventType, _ p: CGPoint, _ b: CGMouseButton = .left, _ count: Int64 = 1) {
    let e = CGEvent(mouseEventSource: source, mouseType: t, mouseCursorPosition: p, mouseButton: b)!
    e.setIntegerValueField(.mouseEventClickState, value: count)
    e.post(tap: .cghidEventTap)
    rest(30)
}
func walk(_ from: CGPoint, _ to: CGPoint, _ t: CGEventType) {
    for i in 1...20 { let k = CGFloat(i) / 20; mouse(t, CGPoint(x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k)) }
}

let codes: [String: CGKeyCode] = [
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23,
    "=": 24, "9": 25, "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "enter": 36, "l": 37, "j": 38, "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45,
    "m": 46, ".": 47, "tab": 48, "space": 49, "`": 50, "backspace": 51, "escape": 53, "f12": 111, "home": 115, "pageup": 116, "delete": 117, "end": 119, "pagedown": 121, "left": 123, "right": 124, "down": 125, "up": 126,
]

func name(_ e: AXUIElement, _ key: String) -> String {
    var v: CFTypeRef?
    AXUIElementCopyAttributeValue(e, key as CFString, &v)
    return v as? String ?? ""
}
func below(_ e: AXUIElement) -> [AXUIElement] {
    var v: CFTypeRef?
    AXUIElementCopyAttributeValue(e, kAXChildrenAttribute as CFString, &v)
    return v as? [AXUIElement] ?? []
}
func area(_ e: AXUIElement) -> CGRect {
    var p: CFTypeRef?, s: CFTypeRef?
    AXUIElementCopyAttributeValue(e, kAXPositionAttribute as CFString, &p)
    AXUIElementCopyAttributeValue(e, kAXSizeAttribute as CFString, &s)
    var at = CGPoint.zero, size = CGSize.zero
    if let p = p { AXValueGetValue(p as! AXValue, .cgPoint, &at) }
    if let s = s { AXValueGetValue(s as! AXValue, .cgSize, &size) }
    return CGRect(origin: at, size: size)
}
func all(_ e: AXUIElement, _ depth: Int, _ f: (AXUIElement, Int) -> Bool) -> Bool {
    if f(e, depth) { return true }
    if depth > 20 { return false }
    for k in below(e) { if all(k, depth + 1, f) { return true } }
    return false
}
func label(_ e: AXUIElement) -> String { let d = name(e, kAXDescriptionAttribute); return d.isEmpty ? name(e, kAXTitleAttribute) : d }
func windows() -> [AXUIElement] {
    let app = AXUIElementCreateApplication(pid)
    var v: CFTypeRef?
    let r = AXUIElementCopyAttributeValue(app, kAXWindowsAttribute as CFString, &v)
    guard r == .success, let w = v as? [AXUIElement] else { stop("A screen reader gets no windows: \(r.rawValue)") }
    return w
}

/// A window of its own that files are dragged out of.
final class Source: NSView, NSDraggingSource {
    var files: [URL] = []
    var over = false
    func draggingSession(_ s: NSDraggingSession, sourceOperationMaskFor c: NSDraggingContext) -> NSDragOperation { .copy }
    func draggingSession(_ s: NSDraggingSession, endedAt p: NSPoint, operation: NSDragOperation) { print(operation.contains(.copy) ? "taken" : "not taken"); over = true }
    override func acceptsFirstMouse(for e: NSEvent?) -> Bool { true }
    override func mouseDragged(with e: NSEvent) {
        if files.isEmpty { return }
        let items = files.map { u -> NSDraggingItem in
            let i = NSDraggingItem(pasteboardWriter: u as NSURL)
            i.setDraggingFrame(NSRect(x: 10, y: 10, width: 32, height: 32), contents: NSWorkspace.shared.icon(forFile: u.path))
            return i
        }
        files = []
        beginDraggingSession(with: items, event: e, source: self)
    }
    override func draw(_ r: NSRect) { NSColor.orange.setFill(); bounds.fill() }
}

switch what {
case "move": let p = place(0); mouse(.mouseMoved, CGPoint(x: p.x - 3, y: p.y - 3)); mouse(.mouseMoved, p)
case "click": let p = place(0); mouse(.mouseMoved, p); mouse(.leftMouseDown, p); mouse(.leftMouseUp, p)
case "double":
    let p = place(0)
    mouse(.mouseMoved, p)
    for n in 1...2 { mouse(.leftMouseDown, p, .left, Int64(n)); mouse(.leftMouseUp, p, .left, Int64(n)) }
case "other": let p = place(0); mouse(.mouseMoved, p); mouse(.rightMouseDown, p, .right); mouse(.rightMouseUp, p, .right)
case "drag":
    let a = place(0), b = place(2)
    mouse(.mouseMoved, a); mouse(.leftMouseDown, a); walk(a, b, .leftMouseDragged); mouse(.leftMouseUp, b)
case "wheel":
    mouse(.mouseMoved, place(0))
    CGEvent(scrollWheelEvent2Source: source, units: .line, wheelCount: 1, wheel1: Int32(number(2)), wheel2: 0, wheel3: 0)!.post(tap: .cghidEventTap)
case "key":
    for one in args {
        var parts = one.components(separatedBy: "+")
        let last = parts.removeLast()
        guard let code = codes[last] else { stop("There is no key \(last).") }
        var flags: CGEventFlags = []
        for m in parts { flags.insert(["cmd": .maskCommand, "shift": .maskShift, "ctrl": .maskControl, "alt": .maskAlternate][m] ?? []) }
        for down in [true, false] {
            let e = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: down)!
            e.flags = flags
            e.post(tap: .cghidEventTap)
            rest(30)
        }
    }
case "type", "send":
    for c in args.joined(separator: " ") {
        let s = Array(String(c).utf16)
        for down in [true, false] {
            let e = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: down)!
            e.flags = []
            e.keyboardSetUnicodeString(stringLength: s.count, unicodeString: s)
            // `send` goes to the program itself, whoever the system gives the keys to.
            if what == "send" { e.postToPid(pid) } else { e.post(tap: .cghidEventTap) }
            rest(8)
        }
    }
case "files":
    let to = place(0)
    let app = NSApplication.shared
    app.setActivationPolicy(.accessory)
    let w = NSWindow(contentRect: NSRect(x: 5, y: 60, width: 60, height: 60), styleMask: .borderless, backing: .buffered, defer: false)
    let v = Source()
    v.files = args.dropFirst(2).map { URL(fileURLWithPath: $0) }
    w.contentView = v
    w.level = .statusBar
    w.orderFrontRegardless()
    let high = NSScreen.screens[0].frame.height
    let from = CGPoint(x: 35, y: high - 90)
    DispatchQueue.global().async {
        rest(500)
        mouse(.mouseMoved, from); mouse(.leftMouseDown, from); rest(100)
        walk(from, to, .leftMouseDragged); rest(400)
        // A picture of it on its way.
        if let f = ProcessInfo.processInfo.environment["SHOT"] {
            let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture"); p.arguments = ["-x", f]; try? p.run(); p.waitUntilExit()
        }
        mouse(.leftMouseDragged, to); mouse(.leftMouseUp, to)
        for _ in 0..<40 { rest(100); if v.over { exit(0) } }
        stop("The drag never came to an end.")
    }
    app.run()
case "said":
    let r = window().1
    // The app names its things only once somebody asks.
    for w in windows() { _ = all(w, 0) { e, _ in _ = label(e); return false } }
    rest(400)
    for w in windows() {
        _ = all(w, 0) { e, depth in
            let a = area(e).offsetBy(dx: -r.minX, dy: -r.minY)
            let v = name(e, kAXValueAttribute)
            print(String(repeating: "  ", count: depth) + "\(name(e, kAXRoleAttribute)) \"\(label(e))\"\(v.isEmpty ? "" : " = \"\(v)\"") [\(Int(a.minX)) \(Int(a.minY)) \(Int(a.width)) \(Int(a.height))]")
            return false
        }
    }
case "press":
    let want = args.joined(separator: " ")
    for w in windows() {
        if all(w, 0, { e, _ in
            if label(e) != want { return false }
            return AXUIElementPerformAction(e, kAXPressAction as CFString) == .success
        }) { exit(0) }
    }
    stop("Nothing has the name \(want).")
case "window": let r = window().1; print(Int(r.minX), Int(r.minY), Int(r.width), Int(r.height))
case "keys":
    // Who has the keys, as a screen reader hears it.
    let app = AXUIElementCreateApplication(pid)
    for k in [kAXFrontmostAttribute, kAXFocusedWindowAttribute, kAXMainWindowAttribute, kAXFocusedUIElementAttribute] {
        var v: CFTypeRef?
        let r = AXUIElementCopyAttributeValue(app, k as CFString, &v)
        print(k, r.rawValue, v.map { CFGetTypeID($0) == AXUIElementGetTypeID() ? name($0 as! AXUIElement, kAXRoleAttribute) : "\($0)" } ?? "none")
    }
case "pointer":
    guard let now = NSCursor.currentSystem else { stop("There is no pointer.") }
    // A program without a window of its own gets no pictures to compare with, so they are told by where
    // they point.
    let known = ["arrow": NSPoint(x: 4, y: 4), "hand": NSPoint(x: 13, y: 8), "text": NSPoint(x: 4, y: 9)]
    print(known.first { $0.value == now.hotSpot }?.key ?? "other, at \(now.hotSpot) of \(now.image.size)")
case "shot":
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    p.arguments = ["-x", "-o", "-l", String(window().0), args[0]]
    try p.run()
    p.waitUntilExit()
default: stop("There is no \(what).")
}
