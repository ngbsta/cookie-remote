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
    func check(_ name: String, _ ok: Bool, _ info: String = "") { ask("/check?name=\(enc(name))&ok=\(ok ? 1 : 0)&info=\(enc(info))") }
    func shot(_ name: String) { ask("/shot?n=\(name)", XCUIScreen.main.screenshot().pngRepresentation) }
    func rest(_ s: Double) { RunLoop.current.run(until: Date(timeIntervalSinceNow: s)) }
    func until(_ s: Double, _ f: () -> Bool) -> Bool { let e = Date(timeIntervalSinceNow: s); while Date() < e { if f() { return true }; rest(0.2) }; return f() }

    // ---- the page ----
    func thing(_ label: String) -> XCUIElement { page.webViews.descendants(matching: .any).matching(NSPredicate(format: "label == %@", label)).firstMatch }
    func tap(_ label: String) -> Bool { let e = thing(label); guard e.waitForExistence(timeout: 6) else { return false }; e.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(0.6); return true }
    func at(_ x: Double, _ y: Double) -> XCUICoordinate { page.coordinate(withNormalizedOffset: CGVector(dx: x, dy: y)) }
    func drag(_ a: XCUICoordinate, _ b: XCUICoordinate) { a.press(forDuration: 0.03, thenDragTo: b, withVelocity: .default, thenHoldForDuration: 0.05) }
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
    func done() { for _ in 0..<2 where thing("Done").waitForExistence(timeout: 5) { _ = tap("Done"); rest(1) } }
    /// Moves the page until something can be touched.
    func show(_ label: String) {
        let e = thing(label), a = page.webViews.firstMatch.frame
        for _ in 0..<8 where e.exists && !(e.frame.midY > a.minY + a.height * 0.2 && e.frame.midY < a.minY + a.height * 0.7) { let up = e.frame.midY > a.midY; at(0.5, up ? 0.6 : 0.3).press(forDuration: 0.05, thenDragTo: at(0.5, up ? 0.42 : 0.48), withVelocity: .slow, thenHoldForDuration: 0.3); rest(0.5) }
    }

    func testPhone() {
        continueAfterFailure = true; quiet()
        print("OPENED", ask("/open?u=" + enc(ask("/link"))))
        check("connects", connected(), page.debugDescription); rest(2); shot("1-name")
        check("is asked for a name", thing("Done").exists); print("PAGE", page.webViews.firstMatch.debugDescription)
        done(); rest(1); shot("3-pad"); check("one more on the list", devices >= 2, "\(devices)")

        // the touchpad
        clear(); let y = pad ? 0.5 : 0.38
        drag(at(0.3, y), at(0.6, y + 0.1)); rest(0.5); check("a finger moves the pointer", seen("move") > 3, "\(log.suffix(5))")
        clear(); at(0.5, y).tap(); rest(0.6); check("a tap is a click", log.count > 0, "\(log)")
        turning("pad")

        // the real keyboard
        clear(); check("the keyboard button", tap("Keyboard")); let keys = page.keyboards.firstMatch
        check("the keyboard comes up", keys.waitForExistence(timeout: 5)); rest(1); shot("5-keyboard")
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
        if thing("Copy").exists && thing("From the PC").exists { _ = tap("Copy"); rest(1.5) }; print("CLIP", ask("/clip"))
        // What is on the phone's clipboard now goes back to the PC, by the other button.
        check("the other button", tap("To the PC")); rest(1.5); shot("c-paste"); let box = thing("Press and hold here, then tap Paste"); check("the box waits for it", box.exists)
        if box.exists { box.press(forDuration: 1.2); rest(1); shot("d-menu"); for q in [page.menuItems["Paste"], page.buttons["Paste"], page.collectionViews.buttons["Paste"]] where q.firstMatch.exists { q.firstMatch.tap(); break } }
        rest(1.5); shot("e-pasted"); let c = json("/get")["clip"] as? [Any] ?? []; check("the text of the PC was on the phone, and it is back on the PC", (c.last as? String) == words, "\(c)")
        check("settings", tap("Settings")); rest(1); shot("a-settings"); print("SETTINGS", page.webViews.firstMatch.debugDescription)
        check("still the same connection", (json("/get")["phones"] as? Int ?? 0) > 0)
    }

    // ---- not at home ----
    var far: Int { ((json("/state")["phones"] as? [[String: Any]]) ?? []).filter { ($0["road"] as? String) != "home" }.count }
    /// The page on the little page's address: through the introduction service, and then directly. After that its icon, which Safari's memory is closed to.
    func testRemote() {
        continueAfterFailure = true; let invitation = ask("/invite"); guard invitation.hasPrefix("http") else { return }
        quiet(); ask("/open?u=" + enc(invitation)); var digits = ""
        check("from afar: the PC asks", until(45) { digits = ((self.json("/state")["remote"] as? [String: Any])?["ask"] as? [String: Any])?["n"] as? String ?? ""; return digits != "" }); rest(1); shot("r1-number"); check("from afar: the same number on both", thing(digits).exists, digits)
        ask("/allow"); check("from afar: it is in", until(20) { self.far > 0 }, page.webViews.firstMatch.debugDescription); rest(2.5); shot("r2-in")
        if thing("Done").exists { _ = tap("Done") }; rest(1.5); shot("r3-icon"); check("from afar: the advice for the icon", thing("Add to Home Screen").exists)
        // Safari's own way to an icon
        let bar = safari.buttons["More"].firstMatch.exists ? safari.buttons["More"].firstMatch : safari.buttons["MoreMenuButton"].firstMatch
        if bar.exists { bar.tap(); rest(1.5); shot("r4-more") }
        let share = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'Share' OR identifier == 'ShareButton'")).firstMatch
        if share.waitForExistence(timeout: 3) { share.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(5) }; shot("r5-share")
        // Its list of things to do is folded away at first.
        let list = safari.otherElements["ActivityListView"].firstMatch, unfold = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'View More'")).firstMatch
        if unfold.exists { unfold.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3)).tap(); rest(2.5); shot("r5-unfolded") }; print("SHARE", safari.debugDescription)
        // The page says the same words, so only what lies outside it counts.
        let inside = safari.webViews.firstMatch.descendants(matching: .any).matching(NSPredicate(format: "label == 'Add to Home Screen'")).count
        let add = safari.descendants(matching: .any).matching(NSPredicate(format: "label == 'Add to Home Screen'")); func item() -> XCUIElement? { let l = (0..<add.count).map { add.element(boundBy: $0) }.filter { [.cell, .button].contains($0.elementType) }; return l.first { $0.isHittable } ?? l.first }
        print("ICON", inside, add.count)
        for _ in 0..<5 where !(item()?.isHittable ?? false) {
            if list.exists { list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.8)).press(forDuration: 0.05, thenDragTo: list.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.3))) } else { at(0.5, 0.8).press(forDuration: 0.05, thenDragTo: at(0.5, 0.35)) }
            rest(0.8)
        }
        item()?.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap(); rest(3.5); shot("r6-add"); print("ADD", safari.debugDescription)
        let yes = safari.buttons["Add"].firstMatch.exists ? safari.buttons["Add"].firstMatch : home.buttons["Add"].firstMatch; if yes.exists { yes.tap() }; rest(3); shot("r7-added")
        XCUIDevice.shared.press(.home); rest(2); let icon = home.icons["Cookimote"].firstMatch
        for _ in 0..<4 where !icon.isHittable { home.swipeLeft(); rest(1) }
        shot("r8-home"); check("from afar: there is an icon", icon.exists)
        if icon.exists {
            let before = devices; safari.terminate(); rest(6); icon.tap(); check("from afar: the icon is in without a question", until(25) { self.far > 0 }, "\(json("/state"))"); rest(3); shot("r9-web-app"); check("from afar:   … as the same phone", devices == before, "\(devices)")
            // Once more: now it lives from its own memory.
            let web = XCUIApplication(bundleIdentifier: "com.apple.webapp"); web.terminate(); rest(7); check("from afar: closed, and gone", far == 0, "\(json("/state")["phones"] ?? "")"); XCUIDevice.shared.press(.home); rest(1); icon.tap(); check("from afar: opened again it is in at once", until(20) { self.far > 0 }); rest(2); shot("ra-again")
        }
    }
    override class func tearDown() { Phones().ask("/end") }
    func turning(_ n: String) { turn(.landscapeLeft); shot("4-\(n)-sideways"); turn(.portrait) }
}
