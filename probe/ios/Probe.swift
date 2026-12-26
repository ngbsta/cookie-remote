import XCTest
final class Probe: XCTestCase {
    let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari"), home = XCUIApplication(bundleIdentifier: "com.apple.springboard"), web = XCUIApplication(bundleIdentifier: "com.apple.webapp")
    let ip = "__IP__"
    @discardableResult func ask(_ path: String, _ body: Data? = nil) -> String {
        let s = socket(AF_INET, SOCK_STREAM, 0); defer { close(s) }
        var a = sockaddr_in(); a.sin_len = UInt8(MemoryLayout<sockaddr_in>.size); a.sin_family = sa_family_t(AF_INET); a.sin_port = UInt16(2702).bigEndian; a.sin_addr.s_addr = inet_addr("127.0.0.1")
        guard withUnsafePointer(to: &a, { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(s, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }) == 0 else { return "" }
        var out = Data("\(body == nil ? "GET" : "POST") \(path) HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\nContent-Length: \(body?.count ?? 0)\r\n\r\n".utf8); out.append(body ?? Data())
        out.withUnsafeBytes { p in var n = 0; while n < p.count { let w = send(s, p.baseAddress! + n, p.count - n, 0); if w <= 0 { break }; n += w } }
        var tv = timeval(tv_sec: 3, tv_usec: 0); setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, socklen_t(MemoryLayout<timeval>.size))
        var back = Data(); var buf = [UInt8](repeating: 0, count: 65536), want = -1
        while true { let n = recv(s, &buf, buf.count, 0); if n <= 0 { break }; back.append(contentsOf: buf[0..<n])
            if want < 0, let r = back.range(of: Data("\r\n\r\n".utf8)) { let h = String(decoding: back[..<r.lowerBound], as: UTF8.self); let l = h.components(separatedBy: "Content-Length: ").last?.components(separatedBy: "\r\n").first ?? "0"; want = r.upperBound + (Int(l) ?? 0) }
            if want >= 0 && back.count >= want { break } }
        let t = String(decoding: back, as: UTF8.self); return t.range(of: "\r\n\r\n").map { String(t[$0.upperBound...]) } ?? ""
    }
    func enc(_ s: String) -> String { s.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "" }
    func note(_ s: String) { ask("/log?x=" + enc("TEST " + s)) }
    func shot(_ name: String) { ask("/shot?n=\(name)", XCUIScreen.main.screenshot().pngRepresentation) }
    func rest(_ s: Double) { RunLoop.current.run(until: Date(timeIntervalSinceNow: s)) }
    func until(_ s: Double, _ f: () -> Bool) -> Bool { let e = Date(timeIntervalSinceNow: s); while Date() < e { if f() { return true }; rest(0.25) }; return f() }
    func at(_ a: XCUIApplication, _ x: Double, _ y: Double) -> XCUICoordinate { a.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)) }
    func mid(_ e: XCUIElement) { e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap() }
    /// Everything with a word on it that can be pressed.
    func words(_ a: XCUIApplication) -> String { let l = (a.buttons.allElementsBoundByIndex + a.cells.allElementsBoundByIndex + a.alerts.staticTexts.allElementsBoundByIndex + a.sheets.staticTexts.allElementsBoundByIndex).prefix(60).map { $0.label }.filter { !$0.isEmpty }; return l.joined(separator: " | ") }
    func quiet() {
        ask("/open?u=" + enc("http://localhost:2702/nothing")); rest(12); safari.activate(); rest(4); for b in ["Continue", "Not Now", "OK", "Close"] where safari.buttons[b].firstMatch.exists { safari.buttons[b].firstMatch.tap(); rest(1) }
        ask("/open?u=" + enc("http://localhost:2702/nothing")); rest(4); if safari.staticTexts.matching(NSPredicate(format: "label BEGINSWITH 'View Bookmarks'")).firstMatch.exists { let x = safari.buttons["Close"].firstMatch; if x.exists { x.tap() } else { at(safari, 0.5, 0.2).tap() }; rest(1) }
    }
    func icon(_ name: String) -> XCUIElement {
        let bar = safari.buttons["More"].firstMatch.exists ? safari.buttons["More"].firstMatch : safari.buttons["MoreMenuButton"].firstMatch
        if bar.exists { mid(bar); rest(1.5) }
        let share = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'Share' OR identifier == 'ShareButton'")).firstMatch
        if share.waitForExistence(timeout: 3) { mid(share); rest(5) }
        let list = safari.otherElements["ActivityListView"].firstMatch, unfold = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'View More'")).firstMatch
        func item() -> XCUIElement? { let l = [safari.cells, safari.buttons].map { $0.matching(NSPredicate(format: "label == 'Add to Home Screen'")).firstMatch }.filter { $0.exists }; return l.first { $0.isHittable } ?? l.first }
        func yes() -> XCUIElement { safari.buttons["Add"].firstMatch.exists ? safari.buttons["Add"].firstMatch : home.buttons["Add"].firstMatch }
        _ = until(10) { unfold.exists || item() != nil }
        for n in 0..<4 where !yes().exists {
            if unfold.exists { unfold.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)).tap(); rest(2.5) }
            for _ in 0..<5 where !(item()?.isHittable ?? false) { if list.exists { list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.8)).press(forDuration: 0.05, thenDragTo: list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3))) } else { at(safari, 0.5, 0.8).press(forDuration: 0.05, thenDragTo: at(safari, 0.5, 0.35)) }; rest(0.8) }
            if n % 2 == 0 { if let i = item() { mid(i) } } else { item()?.tap() }
            _ = until(5) { yes().exists }
        }
        shot("icon-" + name); if yes().exists { _ = until(45) { yes().isEnabled }; yes().tap() }
        rest(3); _ = home.icons[name].firstMatch.waitForExistence(timeout: 20); return home.icons[name].firstMatch
    }
    func open(_ name: String) -> Bool {
        let icon = home.icons[name].firstMatch
        func seen() -> Bool { let f = icon.exists ? icon.frame : .zero; return f.width > 10 && f.minX >= 0 && f.maxX <= home.frame.width && f.minY >= 0 }
        XCUIDevice.shared.press(.home); rest(2); for _ in 0..<4 where !seen() { home.swipeLeft(); rest(1.2) }; for _ in 0..<5 where !seen() { home.swipeRight(); rest(1.2) }
        if seen() { mid(icon) }; return web.webViews.descendants(matching: .any).matching(NSPredicate(format: "label == 'AP'")).firstMatch.waitForExistence(timeout: 15)
    }
    func thing(_ a: XCUIApplication, _ label: String) -> XCUIElement { a.webViews.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch }
    func alive(_ a: XCUIApplication, _ name: String) -> Bool { let e = thing(a, "AP"); return e.exists && e.frame.width > 5 && e.frame.minY >= 0 && a.state == .runningForeground }
    /// One way: pressed, looked at, taken, and back again.
    func way(_ a: XCUIApplication, _ page: String, _ k: String, _ where_: String) {
        let e = thing(a, k); guard e.waitForExistence(timeout: 5) else { note("\(where_) \(k): not there"); return }
        note("\(where_) \(k) ----"); mid(e); rest(4.5); let n = "\(where_)-\(k)"; shot(n + "-1"); note("\(n) app in front \(a.state.rawValue) safari \(safari.state.rawValue): \(words(a))"); if safari.state == .runningForeground && a != safari { note("\(n) Safari: \(words(safari))"); print("TREE \(n)", safari.debugDescription) }; let sb = words(home); if sb.contains("Allow") || sb.contains("Open") { note("\(n) springboard: \(sb.prefix(300))") }; print("TREE \(n)", a.debugDescription)
        let now = safari.state == .runningForeground ? safari : a
        for b in ["Allow", "Open"] where home.alerts.buttons[b].exists { home.alerts.buttons[b].tap(); rest(3); shot(n + "-1b") }
        if k.hasPrefix("S") && k != "XS" { sharing(a, k, n); note("\(n) page still there: \(alive(a, page))"); return }
        for b in ["GETIT"] where thing(now, b).exists { mid(thing(now, b)); rest(3.5); shot(n + "-2-landing"); note("\(n) after the page in between: \(words(now))") }
        for b in ["Download"] { let d = now.buttons[b].firstMatch; if d.exists { d.tap(); rest(4); shot(n + "-2-download"); note("\(n) after Download: \(words(now))"); print("TREE \(n) after Download", now.debugDescription) } }
        for b in ["Done", "Close"] { let d = now.buttons[b].firstMatch; if a != safari && !alive(a, page) && d.exists { note("\(n) has \(b)"); d.tap(); rest(2.5); shot(n + "-3-\(b)") } }
        note("\(n) page still there: \(alive(a, page))")
    }
    func sharing(_ a: XCUIApplication, _ k: String, _ n: String) {
        // The sheet belongs to the app, on some systems to a process beside it.
        let l = a.cells.allElementsBoundByIndex.map { $0.label }; note("\(n) sheet: \(l.joined(separator: " | "))")
        let want = ["Save Image", "Save Video", "Save to Files", "Save 3 Images", "Save 2 Images", "Save 3 Items", "Save 2 Items"]
        var tapped = ""
        for w in want where tapped == "" { let c = a.descendants(matching: .any).matching(NSPredicate(format: "label == %@", w)).firstMatch; if c.exists { if c.frame.maxY > a.frame.maxY - 20 { a.swipeUp(); rest(1) }; mid(c); tapped = w; rest(3.5); shot(n + "-2-" + w.replacingOccurrences(of: " ", with: "_")); note("\(n) after \(w): \(words(a).prefix(500)) // \(words(home).prefix(200))") } }
        if tapped == "Save to Files" { for b in ["Save", "Open"] { let s = a.buttons[b].firstMatch; if s.exists && s.isEnabled { s.tap(); rest(3); break } }; shot(n + "-3-saved") }
        for b in ["Allow", "Allow Full Access", "OK"] where home.alerts.buttons[b].exists { home.alerts.buttons[b].tap(); rest(2) }
        for b in ["Close", "Cancel", "Done"] { let s = a.buttons[b].firstMatch; if s.exists && s.frame.minY >= 0 && !alive(a, "") { s.tap(); rest(1.5) } }
    }
    /// What can be done with it over there: the browser's own Share button, what stands behind it, and into the files with it.
    func taken(_ a: XCUIApplication, _ page: String, _ k: String) {
        let e = thing(a, k); for _ in 0..<4 where !(e.exists && e.isHittable) { at(a, 0.5, 0.7).press(forDuration: 0.05, thenDragTo: at(a, 0.5, 0.35)); rest(0.8) }
        guard e.waitForExistence(timeout: 5) else { note("\(k): not there"); return }
        note("\(k) ----"); mid(e); rest(6); shot("\(k)-1"); note("\(k) shows: \(words(a))")
        let s = a.buttons["Share"].firstMatch; note("\(k) share button \(s.exists) \(s.exists && s.isEnabled)")
        if s.exists && s.isEnabled { s.tap(); rest(4); shot("\(k)-2"); note("\(k) menu: \(a.cells.allElementsBoundByIndex.map { $0.label }.joined(separator: " | "))")
            var done = false
            for w in ["Save Image", "Save Video", "Save to Files"] where !done { let c = a.descendants(matching: .any).matching(NSPredicate(format: "label == %@", w)).firstMatch; if c.exists { mid(c); done = true; rest(3.5); note("\(k) after \(w): \(words(a).prefix(300))"); let v = a.buttons["Save"].firstMatch; if w == "Save to Files" && v.exists && v.isEnabled { v.tap(); rest(2.5) }; shot("\(k)-3") } }
        }
        for b in ["Close", "Done"] { let d = a.buttons[b].firstMatch; if !alive(a, page) && d.exists { d.tap(); rest(2) } }
        note("\(k) page still there: \(alive(a, page))")
    }
    func testWays() {
        continueAfterFailure = true; note("system \(UIDevice.current.systemVersion) \(UIDevice.current.model)"); quiet(); let part = ProcessInfo.processInfo.environment["PART"] ?? "V"
        if part == "M" {
            ask("/open?u=" + enc("http://localhost:2702/app?n=Safe")); rest(6); shot("M-tab")
            for n in [100, 200, 400, 800] {
                let b = thing(safari, "H\(n)"); for _ in 0..<3 where !(b.exists && b.isHittable) { at(safari, 0.5, 0.7).press(forDuration: 0.05, thenDragTo: at(safari, 0.5, 0.45)); rest(0.8) }
                guard b.exists else { note("H\(n) not there"); continue }; ask("/mem?n=before-\(n)"); mid(b); let ok = until(120) { self.ask("/logs").contains("held \(n) ") }; note("H\(n) \(ok)"); rest(2); ask("/mem?n=held-\(n)")
                let h = thing(safari, "HS"); if h.exists { mid(h); for i in 0..<6 { rest(2); ask("/mem?n=sharing-\(n)-\(i)") }; shot("M-\(n)"); note("H\(n) menu: \(safari.cells.allElementsBoundByIndex.map { $0.label }.prefix(12).joined(separator: " | "))"); let c = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'Save to Files'")).firstMatch; if c.exists { mid(c); rest(4); let v = safari.buttons["Save"].firstMatch; if v.exists && v.isEnabled { v.tap(); rest(6) }; shot("M-\(n)-saved"); note("H\(n) after saving: \(words(safari).prefix(200))") }; for b in ["Close", "Cancel"] { let d = safari.buttons[b].firstMatch; if d.exists { d.tap(); rest(1.5) } } }
                note("H\(n) page there \(thing(safari, "HS").exists)"); ask("/mem?n=after-\(n)")
            }
            return
        }
        if part == "X" {
            for n in 0..<3 { ask("/open?u=" + enc("http://\(ip):2702/app?n=Plainly")); rest(5); let i = icon("Plainly"); note("icon Plainly \(i.exists)"); if i.exists { break }; XCUIDevice.shared.press(.home); rest(2); safari.terminate(); rest(2); _ = n }
            for k in ["PT", "NM", "V6", "XL", "XB", "XG", "XP", "WO", "HT"] {
                safari.terminate(); web.terminate(); rest(1); guard open("Plainly") else { note("The icon did not open for \(k)"); shot("closed-\(k)"); continue }
                let e = thing(web, k); for _ in 0..<4 where !(e.exists && e.isHittable) { at(web, 0.5, 0.7).press(forDuration: 0.05, thenDragTo: at(web, 0.5, 0.35)); rest(0.8) }
                note("\(k) ----"); mid(e); rest(6); shot("X-\(k)-1"); note("\(k) app \(web.state.rawValue) safari \(safari.state.rawValue) home alerts: \(home.alerts.staticTexts.allElementsBoundByIndex.map { $0.label })")
                for b in ["Allow", "Open"] where home.alerts.buttons[b].exists { home.alerts.buttons[b].tap(); rest(4); shot("X-\(k)-1b") }
                let compass = web.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS 'Safari' OR label == 'Close' OR label == 'Done'")).allElementsBoundByIndex.prefix(8).map { $0.label }
                note("\(k) in the app: \(words(web)) ; \(compass)"); if safari.state == .runningForeground { note("\(k) Safari: \(words(safari))"); let d = safari.buttons["Download"].firstMatch; if d.waitForExistence(timeout: 6) { d.tap(); rest(4); shot("X-\(k)-2"); note("\(k) after Download: \(words(safari))") }; print("TREE \(k)", safari.debugDescription) }
                let c = web.buttons["Open in Safari"].firstMatch; if safari.state != .runningForeground && c.waitForExistence(timeout: 4) { c.tap(); _ = safari.wait(for: .runningForeground, timeout: 12); rest(5); shot("X-\(k)-3"); note("\(k) after the compass: safari \(safari.state.rawValue) \(safari.state == .runningForeground ? words(safari) : "")") }
                web.activate(); rest(3); shot("X-\(k)-4"); note("\(k) page still there: \(alive(web, "Plainly"))")
            }
            return
        }
        for n in 0..<3 { ask("/open?u=" + enc("http://\(ip):2702/app?n=Plainly")); rest(5); let i = icon("Plainly"); note("icon Plainly \(i.exists)"); if i.exists { break }; XCUIDevice.shared.press(.home); rest(2); safari.terminate(); rest(2); _ = n }
        let all = ["V": ["VZ", "VX", "VD", "VT", "VS", "VP", "VM", "VJ"], "Y": ["YZ", "YX", "UZ", "UX", "UD", "WZ", "WX", "GZ", "BL"]]
        for k in all[part] ?? [] { web.terminate(); rest(1); guard open("Plainly") else { note("The icon did not open for \(k)"); shot("closed-\(k)"); continue }; taken(web, "Plainly", k) }
    }
}
