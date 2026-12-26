// A finger on a simulated iPhone or iPad: Safari, the real keyboard, turning, and the page on the home screen. serve.py is the PC.
import XCTest

final class Phones: XCTestCase {
    let safari = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari")
    let home = XCUIApplication(bundleIdentifier: "com.apple.springboard")
    lazy var page = safari
    let pad = UIDevice.current.userInterfaceIdiom == .pad

    // ---- the PC ----
    @discardableResult func ask(_ path: String, _ body: Data? = nil) -> String {
        let s = socket(AF_INET, SOCK_STREAM, 0); defer { close(s) }
        var a = sockaddr_in(); a.sin_len = UInt8(MemoryLayout<sockaddr_in>.size); a.sin_family = sa_family_t(AF_INET); a.sin_port = UInt16(2701).bigEndian; a.sin_addr.s_addr = inet_addr("127.0.0.1")
        guard withUnsafePointer(to: &a, { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(s, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }) == 0 else { return "" }
        var out = Data("\(body == nil ? "GET" : "POST") \(path) HTTP/1.0\r\nContent-Length: \(body?.count ?? 0)\r\n\r\n".utf8); out.append(body ?? Data())
        out.withUnsafeBytes { p in var n = 0; while n < p.count { let w = send(s, p.baseAddress! + n, p.count - n, 0); if w <= 0 { break }; n += w } }
        var back = Data(); var buf = [UInt8](repeating: 0, count: 65536)
        while true { let n = recv(s, &buf, buf.count, 0); if n <= 0 { break }; back.append(contentsOf: buf[0..<n]) }
        let t = String(decoding: back, as: UTF8.self); return t.range(of: "\r\n\r\n").map { String(t[$0.upperBound...]) } ?? ""
    }
    func enc(_ s: String) -> String { s.addingPercentEncoding(withAllowedCharacters: .alphanumerics) ?? "" }
    func json(_ path: String) -> [String: Any] { (try? JSONSerialization.jsonObject(with: Data(ask(path).utf8))) as? [String: Any] ?? [:] }
    var log: [Any] { ((json("/get")["log"] as? [[Any]]) ?? []).map { $0[1] } }
    func seen(_ kind: String) -> Int { log.filter { ($0 as? [String: Any])?[kind] != nil || ($0 as? String) == kind }.count }
    var text: String { json("/get")["text"] as? String ?? "" }
    var devices: Int { ((json("/state")["devices"] as? [Any]) ?? []).count }
    func clear() { ask("/set?j=" + enc("{\"text\":\"\",\"clear\":1}")) }
    func check(_ name: String, _ ok: Bool, _ info: @autoclosure () -> String = "") { ask("/check?name=\(enc(name))&ok=\(ok ? 1 : 0)&info=\(ok ? "" : enc(info()))") }
    func note(_ s: String) { ask("/note?s=" + enc(s)) }
    /// The last line of every test. A simulator that is too slow breaks one off in the middle, and what was not looked at cannot fail.
    func through() { ask("/through") }
    func shot(_ name: String) { ask("/shot?n=\(name)", XCUIScreen.main.screenshot().pngRepresentation) }
    func rest(_ s: Double) { RunLoop.current.run(until: Date(timeIntervalSinceNow: s)) }
    func until(_ s: Double, _ f: () -> Bool) -> Bool { let e = Date(timeIntervalSinceNow: s); while Date() < e { if f() { return true }; rest(0.2) }; return f() }

    // ---- the page ----
    func thing(_ label: String) -> XCUIElement { page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch }
    func tap(_ label: String) -> Bool { let e = thing(label); guard e.waitForExistence(timeout: 6) else { return false }; e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(0.6); return true }
    func at(_ x: Double, _ y: Double) -> XCUICoordinate { page.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)) }
    func drag(_ a: XCUICoordinate, _ b: XCUICoordinate) { a.press(forDuration: 0.03, thenDragTo: b, withVelocity: .default, thenHoldForDuration: 0.05) }
    /// What stands on the page, or on whatever else, in one line. Of one moment, as things may come and go while they are read.
    func words(_ of: XCUIElement? = nil) -> String {
        guard let all = try? (of ?? page.webViews.firstMatch).snapshot() else { return "nothing" }; var l = [String]()
        func walk(_ e: XCUIElementSnapshot) { if !e.label.isEmpty && l.last != e.label { l.append(e.label) }; e.children.forEach(walk) }
        walk(all); return l.joined(separator: " | ")
    }
    /// The four digits on the page, as somebody hears them who cannot see them: one after the other.
    func said(_ n: String) -> Bool { thing(n.map { String($0) }.joined(separator: " ")).waitForExistence(timeout: 8) }
    func connected() -> Bool { until(12) { (self.json("/get")["phones"] as? Int ?? 0) > 0 } }
    func turn(_ o: UIDeviceOrientation) { XCUIDevice.shared.orientation = o; rest(2) }

    /// A new Safari explains itself with a balloon over the first page.
    func quiet() {
        safari.launch(); rest(4); shot("0-safari")
        for b in ["Continue", "Not Now", "OK", "Close"] where safari.buttons[b].firstMatch.exists { safari.buttons[b].firstMatch.tap(); rest(1) }
        ask("/open?u=" + enc("http://127.0.0.1:2701/blank")); rest(4)
        if safari.staticTexts.matching(NSPredicate(format: "label BEGINSWITH 'View Bookmarks'")).firstMatch.exists {
            let x = safari.buttons["Close"].firstMatch; if x.exists { x.tap() } else { at(0.5, 0.2).tap() }; rest(1)
        }
        shot("0-quiet"); print("SAFARI", safari.debugDescription)
    }
    /// The question for a name, and the advice to put an icon on the home screen.
    /// The page may be on its way to another address just then, so it is touched where it was a moment ago.
    func done() {
        var still = 0; for _ in 0..<15 where still < 4 { if let f = (try? thing("Done").snapshot())?.frame, f.width > 0 { page.coordinate(withNormalizedOffset: CGVector(dx: 0, dy: 0)).withOffset(CGVector(dx: f.midX - page.frame.minX, dy: f.midY - page.frame.minY)).tap(); rest(0.6); still = 0 } else { still += 1 }; rest(1) }
    }
    /// Moves the page until something can be touched.
    func show(_ label: String) {
        let e = thing(label), a = page.webViews.firstMatch.frame
        for _ in 0..<8 where e.exists && !(e.frame.midY > a.minY + a.height * 0.2 && e.frame.midY < a.minY + a.height * 0.7) { let up = e.frame.midY > a.midY; at(0.5, up ? 0.6 : 0.3).press(forDuration: 0.05, thenDragTo: at(0.5, up ? 0.42 : 0.48), withVelocity: .slow, thenHoldForDuration: 0.3); rest(0.5) }
    }

    func testPhone() {
        continueAfterFailure = true; quiet()
        print("OPENED", ask("/open?u=" + enc(ask("/link"))))
        check("connects", connected(), words()); rest(2); shot("1-name")
        check("is asked for a name", thing("Done").exists); print("PAGE", page.webViews.firstMatch.debugDescription)
        done(); rest(1); shot("3-pad"); check("one more on the list", devices >= 2, "\(devices)")

        // the touchpad
        let y = pad ? 0.5 : 0.38; var went = false      // on a slow machine a sheet may still be in the way
        for _ in 0..<3 where !went { clear(); drag(at(0.3, y), at(0.6, y + 0.1)); went = until(4) { self.seen("move") > 3 }; if !went { done() } }
        check("a finger moves the pointer", went, "\(log.suffix(5)) \(words())"); rest(0.5)
        clear(); at(0.5, y).tap(); check("a tap is a click", until(4) { self.log.count > 0 }, "\(log)"); rest(0.3)
        turning("pad")

        // the real keyboard
        clear(); check("the keyboard button", tap("Keyboard")); let keys = page.keyboards.firstMatch
        check("the keyboard comes up", keys.waitForExistence(timeout: 12)); rest(1); shot("5-keyboard")
        if keys.exists {
            for k in ["Continue"] where page.buttons[k].exists { page.buttons[k].tap(); rest(1) }
            for c in "hello" { let k = keys.keys[String(c)]; if k.exists { k.tap() } else { keys.keys[String(c).uppercased()].tap() } }
            let space = { keys.keys["space"].exists ? keys.keys["space"].tap() : keys.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: self.pad ? 0.88 : 0.85)).tap() }
            space(); rest(0.6); check("letters arrive", text.lowercased() == "hello ", text)
            for c in "teh" { keys.keys[String(c)].tap() }; space(); rest(0.8)
            check("a correction arrives", text.lowercased() == "hello the ", text); print("TEXT", text)
            if keys.keys["delete"].exists { for _ in 0..<3 { keys.keys["delete"].tap() } }; rest(0.6); print("TEXT", text); shot("6-typed")
        }
        check("the keyboard goes", tap("Close") && until(4) { !keys.exists }); shot("7-closed")

        // the other views
        for (n, l) in [("play", "Player"), ("screen", "Screen"), ("more", "Shortcuts")] {
            check("opens \(l)", tap(l)); rest(2.5); shot("8-\(n)"); if n == "screen" { turning("screen"); shot("9-screen-again"); _ = tap("Leave the screen"); rest(1) } else { turning(n) }
        }
        // the clipboard, on a page Safari does not trust
        let words = "Grüße 🍪 こんにちは\nsecond line"; _ = tap("Shortcuts"); rest(1); show("To the PC"); clear()
        ask("/set?j=" + enc("{\"clip\":{\"text\":\"Grüße 🍪 こんにちは\\nsecond line\"}}")); check("the button for it", tap(pad ? "To this tablet" : "To this phone")); rest(1.5); shot("b-clip")
        // The answer may take longer than the finger. Then there is a button.
        if until(6, { self.thing("From the PC").exists }) {
            // The shortcuts behind the sheet have a "Copy" of their own.
            rest(0.6); let l = page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label == 'Copy'")), top = thing("From the PC").frame.maxY, low = page.webViews.firstMatch.frame.maxY
            (0..<l.count).map { l.element(boundBy: $0) }.first { $0.frame.midY > top && $0.frame.midY < low && $0.frame.width > 150 }?.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(1.5); check("the sheet is gone after a tap on Copy", !thing("From the PC").exists)
        }; print("CLIP", ask("/clip")); ask("/set?j=" + enc("{\"clip\":{\"text\":\"something else\"}}"))
        // What is on the phone's clipboard now goes back to the PC, by the other button.
        check("the other button", tap("To the PC")); rest(1.5); shot("c-paste"); let box = thing("Press and hold here, then tap Paste"); check("the box waits for it", box.exists)
        if box.exists { box.press(forDuration: 1.2); rest(1); shot("d-menu"); for q in [page.menuItems["Paste"], page.buttons["Paste"], page.collectionViews.buttons["Paste"]] where q.firstMatch.exists { q.firstMatch.tap(); break } }
        rest(1.5); shot("e-pasted"); let c = json("/get")["clip"] as? [Any] ?? []; check("the text of the PC was on the phone, and it is back on the PC", (c.last as? String) == words, "\(c)")
        check("settings", tap("Settings")); rest(1); shot("a-settings"); print("SETTINGS", page.webViews.firstMatch.debugDescription)
        check("still the same connection", (json("/get")["phones"] as? Int ?? 0) > 0)
        through()
    }

    // ---- not at home ----
    var far: Int { ((json("/state")["phones"] as? [[String: Any]]) ?? []).filter { ($0["road"] as? String) != "home" }.count }
    /// One code, one icon: the little page, the introduction service, and then directly. And its icon, for which Safari's memory is closed. It needs a phone that knows nothing yet: a page from the
    /// address at home, for example, goes over to this one by itself as soon as the service is there, and then this Safari is paired before the first question.
    func testRemote() {
        continueAfterFailure = true; guard ask("/invite").hasPrefix("http") else { return through() }
        let has = { (s: String) in self.page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", s)).firstMatch }; quiet()
        // Somebody got the link that is meant for an icon.
        let first = devices; ask("/open?u=" + enc(ask("/iconlink"))); check("the link for an icon in Safari: it is worth nothing there, and there is a way on", has("This invitation has expired").waitForExistence(timeout: 40) && thing("New connection").exists, words()); shot("r0-link"); check("  … and lets nobody in", far == 0 && devices == first, "\(json("/state")["phones"] ?? "") \(devices) \(first)")
        // A network nobody has said anything about: one question.
        ask("/trust?v=0"); let u = ask("/invite"); ask("/open?u=" + enc(u)); var digits = ""
        check("not on a trusted network: the PC asks", until(60) { digits = ((self.json("/state")["remote"] as? [String: Any])?["ask"] as? [String: Any])?["n"] as? String ?? ""; return digits != "" }, "\(u.prefix(40)) \(json("/state")["remote"] ?? "") \(words())"); rest(1); shot("r1-number"); check("  … the same number on both", digits != "" && said(digits), digits); ask("/deny"); rest(2); ask("/trust?v=1"); rest(1)
        // At home: the code is all.
        ask("/open?u=" + enc(ask("/invite"))); check("at home: in, without a question", until(40) { self.far > 0 }, words()); rest(3); shot("r2-in"); check("  … the way to an icon comes at once", thing("Add to Home Screen").exists, words()); let all = devices
        // With the instructions open.
        var a = icon("Cookimote", "r"); check("there is an icon", a.exists, words(home)); guard a.exists else { return }
        opened(a, "with the instructions open", all, "ra")
        web.terminate(); check("closed, and gone", until(30) { self.far == 0 }, "\(json("/state")["phones"] ?? "")"); open(a, "rb"); check("opened again it is in at once", until(20) { self.far > 0 }); _ = shows("rb"); web.terminate()
        // On an iPad the home screen of the simulator hangs when it is asked for its icons too often. testLater has the rest of it.
        if home.frame.width > 700 { return through() }
        // Taken off the home screen and made anew, without a look at the instructions; and Safari gets a new invitation before it is opened.
        check("the icon can be removed", away("Cookimote", "rc"), words(home)); shot("rc-gone")
        safari.activate(); rest(2); ask("/open?u=" + enc(ask("/door"))); check("Safari is in again", until(30) { self.far > 0 }); rest(3); done(); shot("rd-closed"); a = icon("Cookimote", "re"); check("there is an icon again", a.exists, words(home)); guard a.exists else { return }
        safari.activate(); rest(1); let old = ask("/iconlink"), new = ask("/iconlink?h=13"); check("  … the invitation is a new one now", old != new && new != ""); ask("/open?u=" + enc(ask("/door"))); rest(6); safari.terminate(); _ = until(30) { self.far == 0 }
        opened(a, "without the instructions, after Safari got a new one", all, "rf"); web.terminate(); _ = away("Cookimote", "rf"); _ = until(30) { self.far == 0 }
        // A phone that comes by the address at home, as all did before 3.2, goes to the page that works everywhere by itself.
        ask("/open?u=" + enc(ask("/homelink"))); check("by the address at home", until(75) { ((self.json("/state")["phones"] as? [Any]) ?? []).count > 0 }, words()); rest(2); done(); shot("rg-home"); ask("/wide")
        check("from the address at home to the one that works everywhere, by itself", until(40) { self.far > 0 }, "\(json("/state")["phones"] ?? "") \(words())"); rest(2); shot("rg-moved")
        through()
    }
    /// An icon that is made later, without a look at the instructions, and Safari gets a new invitation before it is opened.
    func testLater() {
        continueAfterFailure = true; guard ask("/invite").hasPrefix("http") else { return through() }; quiet()
        ask("/open?u=" + enc(ask("/invite"))); check("Safari is in", until(60) { self.far > 0 }, words()); rest(3); done(); shot("s1-closed"); let all = devices, a = icon("Cookimote", "s"); check("there is an icon", a.exists, words(home)); guard a.exists else { return }
        safari.activate(); rest(1); let old = ask("/iconlink"), new = ask("/iconlink?h=13"); check("  … the invitation is a new one now", old != new && new != ""); ask("/open?u=" + enc(ask("/door"))); rest(6); safari.terminate(); _ = until(30) { self.far == 0 }
        opened(a, "without the instructions, after Safari got a new one", all, "sf"); web.terminate(); check("closed, and gone", until(30) { self.far == 0 }); open(a, "sg"); check("opened again it is in at once", until(20) { self.far > 0 }); _ = shows("sg")
        through()
    }
    /// An icon that knows no PC, as one whose memory was emptied. The six digits let it in where it stands: nobody has to take it off the home screen and make it anew. Then it is taken off the list and asks
    /// to come back, and somebody disconnects it for a while.
    func testNew() {
        continueAfterFailure = true; guard ask("/invite").hasPrefix("http") else { return through() }; quiet(); let field = { self.page.webViews.textFields.firstMatch }
        ask("/open?u=" + enc(ask("/door"))); check("Safari knows no PC: a place for the digits", until(60) { self.thing("New connection").exists && field().exists }, words()); rest(1); shot("n0-new")
        let i = icon("Cookimote", "n"); check("there is an icon", i.exists, words(home)); guard i.exists else { return }; safari.terminate(); let all = devices; open(i, "n1"); page = web
        check("the icon knows none either", until(60) { self.thing("New connection").exists && field().exists }, words(web)); rest(2); shot("n1-new"); let d = ask("/digits"), keys = page.keyboards.firstMatch
        for _ in 0..<3 where !keys.exists { field().coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); _ = keys.waitForExistence(timeout: 8) }; check("the keyboard comes up", keys.exists); rest(1); shot("n2-keys"); let whole = home.frame, at = field().frame
        check("  … and leaves the field in sight", at.minY > 40 && at.maxY < keys.frame.minY + 1, "\(at) \(keys.frame) \(whole)"); for c in d { let k = keys.keys[String(c)]; if k.exists { k.tap() } else { field().typeText(String(c)) } }
        check("the digits let it in where it stands", d.count == 6 && until(40) { self.far > 0 }, "\(d) \(json("/state")["remote"] ?? "") \(words(web))"); check("  … without a question, as one more on the list", devices == all + 1, "\(devices) \(all)"); let t = shows("n3"); check("  … and the page is on the screen", t < 12, "\(t)"); rest(2); done(); shot("n3-in")
        web.terminate(); check("closed, and gone", until(30) { self.far == 0 }); open(i, "n4"); check("opened again it is in at once", until(30) { self.far > 0 }, words(web)); _ = shows("n4"); rest(2)
        ask("/remove"); check("taken off the list: it says so", until(20) { self.thing("Pairing removed").exists }, words(web)); rest(1); shot("n5-removed"); check("  … it asks for access", tap("Request access")); var n = ""
        check("  … the window asks", until(20) { n = ((self.json("/state")["remote"] as? [String: Any])?["ask"] as? [String: Any])?["n"] as? String ?? ""; return n != "" }, words(web)); rest(1); shot("n6-asks"); check("  … the same number on both", n != "" && said(n), "\(n) \(words())"); ask("/allow"); check("  … yes: it is in again", until(30) { self.far > 0 }, words(web)); rest(2); done()
        let on = { self.page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH 'Connected'")).firstMatch }; check("the word Connected can be touched", on().waitForExistence(timeout: 8), words(web)); on().coordinate(withNormalizedOffset: CGVector(dx: 0.3, dy: 0.5)).tap(); rest(1); shot("n7-menu")
        check("  … a small menu", tap("Disconnect"), words(web)); check("  … it is disconnected", until(12) { self.thing("Session ended").exists } && until(12) { self.far == 0 }, words(web)); rest(5); check("  … and stays so", far == 0); shot("n8-ended")
        web.terminate(); rest(1); open(i, "n9"); check("opened anew it connects by itself", until(30) { self.far > 0 }, words(web)); _ = shows("n9")
        through()
    }
    func opened(_ icon: XCUIElement, _ how: String, _ all: Int, _ tag: String) {
        safari.terminate(); _ = until(30) { self.far == 0 }; open(icon, tag); check("an icon made \(how): in, without a question", until(30) { self.far > 0 }, "\(json("/state")["remote"] ?? "") \(words(web))"); check("  … as the same phone", devices == all, "\(devices) \(all)")
        let t = shows(tag); check("  … and the page is on the screen", t < 12, "\(t)"); let f = web.webViews.firstMatch.frame, s = home.frame; check("  … on all of it", f.height > s.height * 0.92 && !web.buttons["Done"].exists, "\(f) \(s)")
    }
    /// Takes an icon off the home screen. An iPad shows it a second time among those that were used last, at the bottom, and that one can only be hidden.
    func away(_ name: String, _ tag: String) -> Bool {
        let all = home.icons.matching(NSPredicate(format: "label == %@", name)), low = home.frame.height * 0.86
        func mine() -> XCUIElement? { (0..<all.count).map { all.element(boundBy: $0) }.first { $0.exists && $0.frame.midY < low } }
        XCUIDevice.shared.press(.home); rest(2); for _ in 0..<4 where !(mine()?.isHittable ?? false) { home.swipeLeft(); rest(1) }; guard let i = mine(), i.isHittable else { return false }; i.press(forDuration: 1.4); rest(1.5); shot(tag + "-menu")
        for n in 0..<3 where mine() != nil {
            let b = ["Delete Bookmark", "Delete Web App", "Remove Bookmark", "Delete App", "Remove App", "Delete from Home Screen", "Delete", "Remove"].map { home.buttons[$0].firstMatch }.last { $0.exists && $0.isHittable }
            if let b { b.tap() } else { print("NO BUTTON", words(home)) }; rest(1.8); shot("\(tag)-menu\(n)")
        }
        return until(6) { mine() == nil }
    }
    // ---- icons on the home screen ----
    lazy var web = XCUIApplication(bundleIdentifier: "com.apple.webapp")
    /// Safari's own way to an icon for the page it shows. On a slow Mac one of its menus may close again under the finger, so it is tried more than once.
    func icon(_ name: String, _ tag: String) -> XCUIElement {
        for n in 0..<3 where !home.icons[name].firstMatch.exists {
            if n > 0 { print("  once more:", words().prefix(400)); shot("\(tag)-again\(n)"); XCUIDevice.shared.press(.home); rest(2); safari.activate(); rest(3) }
            add(name, tag)
        }
        return home.icons[name].firstMatch
    }
    func add(_ name: String, _ tag: String) {
        let bar = safari.buttons["More"].firstMatch.exists ? safari.buttons["More"].firstMatch : safari.buttons["MoreMenuButton"].firstMatch
        if bar.exists { bar.tap(); rest(1.5) }
        let share = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'Share' OR identifier == 'ShareButton'")).firstMatch
        if share.waitForExistence(timeout: 3) { share.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(5) }; shot(tag + "4-share")
        // Its list of things to do is folded away at first.
        let list = safari.otherElements["ActivityListView"].firstMatch, unfold = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'View More'")).firstMatch
        // The page may say the same words, so what lies on top of it counts.
        func item() -> XCUIElement? { let l = [safari.cells, safari.buttons].map { $0.matching(NSPredicate(format: "label == 'Add to Home Screen'")).firstMatch }.filter { $0.exists }; return l.first { $0.isHittable } ?? l.first }
        func yes() -> XCUIElement { safari.buttons["Add"].firstMatch.exists ? safari.buttons["Add"].firstMatch : home.buttons["Add"].firstMatch }
        _ = until(10) { unfold.exists || item() != nil }
        for n in 0..<4 where !yes().exists {
            if unfold.exists { unfold.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)).tap(); rest(2.5); shot(tag + "5-unfolded") }
            for _ in 0..<5 where !(item()?.isHittable ?? false) {
                if list.exists { list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.8)).press(forDuration: 0.05, thenDragTo: list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3))) } else { at(0.5, 0.8).press(forDuration: 0.05, thenDragTo: at(0.5, 0.35)) }
                rest(0.8)
            }
            // Now and then the first touch goes nowhere.
            if n % 2 == 0 { item()?.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap() } else { item()?.tap() }
            _ = until(5) { yes().exists }; shot(tag + "6-add")
        }
        if yes().exists { _ = until(45) { yes().isEnabled }; yes().tap() }      // a slow Mac takes its time to fill that sheet
        rest(3); _ = home.icons[name].firstMatch.waitForExistence(timeout: 20)
    }
    func open(_ icon: XCUIElement, _ tag: String) {
        XCUIDevice.shared.press(.home); rest(2); for _ in 0..<5 where !icon.isHittable { home.swipeLeft(); rest(1) }; for _ in 0..<5 where !icon.isHittable { home.swipeRight(); rest(1) }
        shot(tag + "-home"); if icon.isHittable { icon.tap() }
    }
    /// How bright the middle of the screen is, 0…1. As long as a page is not there it is white.
    func light() -> Double {
        guard let i = XCUIScreen.main.screenshot().image.cgImage, let part = i.cropping(to: CGRect(x: i.width / 4, y: i.height / 3, width: i.width / 2, height: i.height / 3)) else { return -1 }
        var p = [UInt8](repeating: 0, count: 4); let c = CGContext(data: &p, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
        c?.interpolationQuality = .medium; c?.draw(part, in: CGRect(x: 0, y: 0, width: 1, height: 1)); return (Double(p[0]) + Double(p[1]) + Double(p[2])) / 765
    }
    /// Seconds until the page of an icon, a dark one, is on the screen; 60 if it never comes.
    func shows(_ tag: String) -> Double { let t0 = Date(); var n = 0; while -t0.timeIntervalSinceNow < 40 { let l = light(); if n % 4 == 0 { shot("\(tag)-\(n)") }; if l >= 0 && l < 0.45 { rest(1); shot(tag + "-there"); return -t0.timeIntervalSinceNow }; n += 1; rest(1) }; return 60 }
    /// What a page may do to itself while the icon opens, and still be seen: plain pages that stand there, are written anew, or get another body.
    func testIcons() {
        continueAfterFailure = true; guard ask("/icons") == "yes" else { return through() }; quiet()
        for n in ["Plain", "Written", "Early", "Swapped"] {
            ask("/open?u=" + enc("http://127.0.0.1:2701/\(n.lowercased())")); rest(5); let i = icon(n, "i\(n)"); guard i.exists else { check("icon: \(n)", false, "no icon"); continue }
            open(i, "i\(n)8"); let t = shows("i\(n)9"); check("icon: \(n) is on the screen", t < 12, "\(t)"); web.terminate(); rest(2); open(i, "i\(n)a"); let u = shows("i\(n)b"); check("icon: \(n) again", u < 12, "\(u)"); web.terminate(); rest(1); safari.activate(); rest(2)
        }
        through()
    }

    // ---- files from the PC ----
    /// A word on the small page that Safari shows over the app. It belongs to another process, and iOS 26 leaves it out of what is read in one go.
    func says(_ w: String) -> Bool { web.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", w)).firstMatch.waitForExistence(timeout: 12) }
    /// Names and sizes of what the phone has kept, in its photos and in its folders.
    var kept: [(String, Int)] { ((json("/kept")["l"] as? [[Any]]) ?? []).map { ($0[0] as? String ?? "", $0[1] as? Int ?? 0) } }
    func give(_ l: String...) { ask("/send?l=" + enc(l.joined(separator: "|"))) }
    /// The page is there, and the PC hears from it.
    func alive(_ name: String) { check("\(name): the page is still there and connected", until(15) { self.page.state == .runningForeground && self.thing("Touchpad").exists && ((self.json("/state")["phones"] as? [Any]) ?? []).count > 0 }, words(page)) }
    /// Something in the phone's own menu, which may be folded away.
    func pick(_ l: [String]) -> String {
        for n in 0..<7 {
            for w in l { let e = page.descendants(matching: .any).matching(NSPredicate(format: "label == %@", w)).allElementsBoundByIndex.last { $0.exists && $0.isHittable && $0.frame.maxY < page.frame.maxY - 8 }; if let e { e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); return w } }
            let more = page.descendants(matching: .any).matching(NSPredicate(format: "label == 'View More'")).firstMatch
            if more.exists && n == 0 { more.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)).tap() } else { at(0.5, 0.85).press(forDuration: 0.05, thenDragTo: at(0.5, 0.45)) }
            rest(1.3)
        }
        return ""
    }
    /// Whether the phone's own menu is there. An iPad shows it as a bubble in the middle of the page.
    var menu: Bool { page.descendants(matching: .any).matching(NSPredicate(format: "label IN {'Save to Files', 'Copy', 'View More'}")).firstMatch.exists }
    /// Away with it, without having chosen anything.
    func shut() {
        for n in 0..<5 where menu {
            let b = ["Close", "Cancel"].map { page.buttons[$0].firstMatch }.first { $0.exists && $0.isHittable && $0.frame.midY > home.frame.height * 0.3 }
            if n % 2 == 0, let b { b.tap() } else { at(0.93, 0.33).tap() }; rest(2)
        }
    }
    /// The Files app asks where to. "Save" is at the top there, and the first touch may come too early. The first time a slow machine takes long to get there at all.
    func save() {
        let keep = { self.page.buttons.matching(NSPredicate(format: "label == 'Save'")).allElementsBoundByIndex.first { $0.exists && $0.isHittable && $0.frame.midY < 150 } }; _ = until(45) { keep() != nil }; rest(1)
        for _ in 0..<7 {
            guard let s = keep() else { return }
            if !s.isEnabled, let i = page.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH 'On My'")).allElementsBoundByIndex.first(where: { $0.isHittable }) { i.tap(); rest(2) }
            s.tap(); rest(2.5)
        }
    }
    /// One tap on "Get", one in the menu, and it is where it belongs.
    func take(_ tag: String, _ what: String, _ files: [String], _ how: [String], _ more: Int) {
        let was = kept.count; ask("/send?l=" + enc(files.joined(separator: "|"))); check("\(what): the notice", thing("Get").waitForExistence(timeout: 12), words()); rest(1.5); shot(tag + "1-notice"); _ = tap("Get"); _ = until(45) { self.menu }; rest(1.5); shot(tag + "2-menu")      // the first one takes long on a slow machine
        let w = pick(how); check("  … one tap, and the menu has \(how[0])", w != "", words(page)); rest(3)
        if w == "Save to Files" { shot(tag + "3-where"); save() }
        for b in ["Allow", "Allow Full Access", "Allow Access to All Photos", "OK"] where home.alerts.buttons[b].firstMatch.exists { home.alerts.buttons[b].firstMatch.tap(); rest(2) }
        check("  … and the phone has kept it", until(20) { self.kept.count >= was + more }, "\(kept.suffix(5)) \(was)"); shot(tag + "4-after"); if menu { note("its menu is still open"); shut(); if thing("Done").exists { _ = tap("Done") } }; alive(what)
    }
    func testFiles() {
        continueAfterFailure = true; guard ask("/invite").hasPrefix("http") else { return through() }; quiet()
        ask("/open?u=" + enc(ask("/invite"))); check("Safari is in", until(150) { self.far > 0 }, words()); rest(3); done(); rest(1)
        take("fa", "a photo, in Safari", ["Fotoğraf ığü 写真.png"], ["Save Image"], 1)
        // The menu is closed without saving.
        let n = kept.count; give("Nicht jetzt.pdf"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); _ = until(12) { self.menu }; shot("fb1-menu"); shut(); rest(1); shot("fb2-after")
        check("closed without saving: nothing is kept", !menu && kept.count == n); alive("closed without saving")
        // An iPad says "called off" when its bubble has closed before the photo is kept. Then that one goes on waiting too: the page does not know better.
        let wait = page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH 'Shortcuts, '")).firstMatch; check("  … and it waits among the shortcuts", wait.waitForExistence(timeout: 5) && (pad || wait.label == "Shortcuts, 1 file waiting"), words()); _ = tap(wait.label); rest(1.5); check("  …   with its name", words().contains("Nicht jetzt.pdf"), words()); shot("fb3-list")
        _ = tap("Touchpad"); rest(1); let i = icon("Cookimote", "f"); check("there is an icon", i.exists, words(home)); guard i.exists else { return }; safari.terminate(); _ = until(30) { self.far == 0 }; open(i, "fc"); check("the icon is in", until(40) { self.far > 0 }, words(web)); page = web; rest(3); done()
        _ = tap("Later"); rest(1)
        take("fd", "a photo, from the icon", ["IMG_0001.png"], ["Save Image"], 1)
        take("fe", "30 photos at once", (1...30).map { "Bild \($0).png" }, ["Save 30 Images", "Save 30 Items"], 30)
        take("ff", "a film", ["Film.mp4"], ["Save Video", "Save to Files"], 1)
        // One that its photos refuse. The menu offers to put it there, nothing comes of it, and the phone may not even say so. That holds up neither the page nor the next file.
        let had = kept.count; give("YouTube.mp4"); check("a film in VP9: it says that Photos does not support it", says("Photos does not support"), words()); rest(1); shot("fv1-notice"); _ = tap("Get"); _ = until(45) { self.menu }; rest(1.5); shot("fv2-menu"); let v = pick(["Save Video"]); note("the menu offered '\(v)'"); rest(4)
        for b in ["OK", "Cancel", "Close"] where web.alerts.buttons[b].firstMatch.exists { note("the phone says: \(words(web.alerts.firstMatch))"); web.alerts.buttons[b].firstMatch.tap(); rest(1) }
        if menu { note("its menu is still open"); shut() }; rest(1); shot("fv3-after"); let ask1 = thing("Done").exists, busy = thing("Cancel").exists; note("kept \(kept.count - had), asks how it was: \(ask1)"); check("  … and nobody is left waiting", !busy, words())
        if ask1 { _ = tap("Save"); _ = until(20) { self.menu }; let w = pick(["Save to Files"]); check("  … once more, into the files", w != "", words(page)); rest(3); save(); check("  … and the phone has kept it", until(20) { self.kept.contains { $0.0.contains("YouTube") } }, "\(kept.suffix(3))"); rest(2); if thing("Done").exists { _ = tap("Done") } } else if thing("Later").exists { _ = tap("Later") }
        take("fw", "a photo after it", ["IMG_0009.png"], ["Save Image"], 1)
        take("fg", "a document", ["-Vertrag & Anlage %20 (2).pdf"], ["Save to Files"], 1)
        take("fh", "a kind nobody knows", ["ohne Namen.xyzq"], ["Save to Files"], 1)
        // As much as the page takes into its hands, and then more than that.
        note("memory before: \(json("/kept")["mem"] ?? "")"); give("190M gross.bin"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); var top = [String: Int](), taps = 0; let t0 = Date()
        let look = { for (k, v) in (self.json("/kept")["mem"] as? [String: Int]) ?? [:] { top[k] = max(top[k] ?? 0, v) } }
        while -t0.timeIntervalSinceNow < 150 && !menu { look(); if thing("Save").exists && taps < 4 { taps += 1; note("ready after \(Int(-t0.timeIntervalSinceNow)) s"); _ = tap("Save"); _ = until(20) { self.menu } }; rest(0.6) }
        shot("fi1-large"); check("190 MB: the menu opens", menu, words(page)); check("  … after one more tap at most", taps < 2, "\(taps)"); let w = pick(["Save to Files"]); check("  … and can save it", w != "", words(page)); look(); rest(3); save(); check("  … and the phone has kept it", until(60) { look(); return self.kept.contains { $0.0.contains("gross") && $0.1 == 190 << 20 } }, "\(kept.suffix(3))"); note("memory at most: \(top), \(Int(-t0.timeIntervalSinceNow)) s"); alive("190 MB")
        // The browser of the phone fetches it by itself, however large it is.
        give("210M Urlaub.mp4"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); rest(6); shot("fj1-page"); let b = web.buttons["Open in Safari"].firstMatch; check("210 MB: a small page says how it goes on", says("compass"), words(web)); check("  … and the button is there", b.waitForExistence(timeout: 5), words(web))
        let back = { for b in ["Done", "Close"] where self.web.buttons[b].firstMatch.exists { self.web.buttons[b].firstMatch.tap(); self.rest(2); return } }
        if b.exists { b.tap(); rest(6); shot("fj2-safari"); page = safari; let d = until(75) { self.safari.buttons["Download"].firstMatch.exists }; check("  … Safari asks whether it may download it", d, words(safari)); if d { safari.buttons["Download"].firstMatch.tap() }; check("  … and has it, all of it", until(180) { self.kept.contains { $0.0.contains("Urlaub") && $0.1 == 210 << 20 } }, ask("/find?n=Urlaub")); shot("fj3-there"); web.activate(); rest(3); page = web }
        shot("fj4-back"); back(); alive("back from there"); _ = tap("Later"); rest(1)
        // While it is being decided the touchpad works, and what is on its way can be called off.
        give("190M doch nicht.bin"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); _ = thing("Cancel").waitForExistence(timeout: 5); shot("fk1-busy"); _ = tap("Cancel"); rest(1); check("called off on its way: it waits", !menu && words().contains("waiting"), words()); alive("called off")
        through()
    }
    /// The page at the address of the PC, as people have it who made their icon before 3.2 or came with the code. There is no menu for it to open.
    func testHome() {
        continueAfterFailure = true; quiet()
        // The browser fetches it by itself. From an icon a small page in between says how: over to Safari, which asks and keeps it.
        let fetched = { (w: String, name: String, size: Int) in
            let icon = self.page == self.web; if icon { self.rest(6); self.shot("h\(w.prefix(1))3-page"); let b = self.web.buttons["Open in Safari"].firstMatch; self.check("  … from the icon: a small page says how it goes on", self.says("compass"), self.words(self.web)); self.check("  … and the button is there", b.waitForExistence(timeout: 5), self.words(self.web)); if b.exists { b.tap(); self.rest(6) } }
            let d = self.safari.buttons["Download"].firstMatch; self.check("  … Safari asks whether it may download it", d.waitForExistence(timeout: 75), self.words(self.safari)); self.shot("h\(w.prefix(1))4-asks"); if d.exists { d.tap() }
            self.check("  … and has it", self.until(40) { self.kept.contains { $0.0.hasPrefix(name) && (size == 0 || $0.1 == size) } }, "\(self.kept.suffix(3)) \(self.ask("/find?n=" + self.enc(name)))")
            if icon { self.web.activate(); self.rest(3); for b in ["Done", "Close"] where self.web.buttons[b].firstMatch.exists { self.web.buttons[b].firstMatch.tap(); self.rest(2); break } }
            self.alive("\(w), \(name)")
        }
        let photo = { (n: String, w: String) in
            self.give(n); self.check("\(w), a photo: the notice", self.thing("Get").waitForExistence(timeout: 15), self.words()); self.rest(1.5); _ = self.tap("Get"); self.check("  … it is shown, with what to do", self.thing(n).waitForExistence(timeout: 8) && self.words().contains("hold a photo"), self.words()); self.rest(1); self.shot("h\(w.prefix(1))1-shown")
            // A long press keeps it, but no picture on any page gets that menu in this simulator, however plain the page is. So here it goes the other way.
            _ = self.tap("Save to Files"); fetched(w, String(n.prefix(8)), 0)
        }
        ask("/open?u=" + enc(ask("/link"))); check("by the address of the PC", until(60) { ((self.json("/state")["phones"] as? [Any]) ?? []).count > 0 }, words()); rest(3); done(); rest(1); photo("IMG_0077.png", "Safari")
        give("Vertrag ü.pdf"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); note("Safari, a PDF"); fetched("Safari", "Vertrag", 192)
        let i = icon("Cookimote", "h"); check("there is an icon", i.exists, words(home)); guard i.exists else { return }; safari.terminate(); rest(8); open(i, "hI"); check("the icon is in", until(60) { ((self.json("/state")["phones"] as? [Any]) ?? []).count > 0 }, words(web)); page = web; rest(3); done(); rest(1)
        // A network that knows no other name of the PC. If the phone puts the small page in the place of this one, that has a way back of its own.
        give("Notiz.pdf"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); rest(4); let bare = thing("‹ Cookimote").exists, over = !bare && says("compass") && web.buttons["Open in Safari"].firstMatch.waitForExistence(timeout: 5); shot("hI2-page"); note(bare ? "in the place of this page" : "over this page")
        check("from the icon, no other name of the PC: a small page, and a way on or back", bare || over, words()); if bare { _ = tap("‹ Cookimote") } else { for b in ["Done", "Close"] where web.buttons[b].firstMatch.exists { web.buttons[b].firstMatch.tap(); break } }
        rest(3); alive("Icon, back from there"); if thing("Later").exists { _ = tap("Later") }
        ask("/name"); web.terminate(); rest(2); open(i, "hJ"); check("the icon is in, and the PC has a name", until(60) { ((self.json("/state")["phones"] as? [Any]) ?? []).count > 0 }, words(web)); rest(5); done(); if thing("Later").exists { _ = tap("Later"); rest(1) }; photo("IMG_0088.png", "Icon")      // the page may say that this icon has an address that does not last
        give("Anlage & %20.pdf"); _ = thing("Get").waitForExistence(timeout: 12); rest(1.5); _ = tap("Get"); note("the icon, a PDF"); fetched("Icon", "Anlage", 192); shot("hI6-app")
        through()
    }
    override class func tearDown() { Phones().ask("/end") }
    func turning(_ n: String) { turn(.landscapeLeft); shot("4-\(n)-sideways"); turn(.portrait) }
}
