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

    func testPhone() {
        continueAfterFailure = true
        safari.launch(); rest(4); shot("0-safari")
        for b in ["Continue", "Not Now", "OK", "Close"] where safari.buttons[b].firstMatch.exists { safari.buttons[b].firstMatch.tap(); rest(1) }
        print("OPENED", ask("/open?u=" + enc(ask("/link"))))
        check("connects", connected(), page.debugDescription); rest(2); shot("1-name")
        check("is asked for a name", thing("Done").exists || thing("Save").exists || thing("OK").exists); print("PAGE", page.webViews.firstMatch.debugDescription)
        for b in ["Done", "Save", "OK"] where thing(b).exists { _ = tap(b); break }
        rest(1); shot("2-after-name"); check("one more on the list", devices >= 2, "\(devices)")
        for b in ["Got it", "Later", "Close", "OK"] where thing(b).exists { _ = tap(b); break }
        rest(1); shot("3-pad")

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
            keys.keys["space"].exists ? keys.keys["space"].tap() : page.buttons["space"].tap()
            rest(0.6); check("letters arrive", text.lowercased() == "hello ", text)
            for c in "teh" { keys.keys[String(c)].tap() }; keys.keys["space"].exists ? keys.keys["space"].tap() : page.buttons["space"].tap(); rest(0.8)
            check("a correction arrives", text.lowercased() == "hello the ", text); print("TEXT", text)
            if keys.keys["delete"].exists { for _ in 0..<3 { keys.keys["delete"].tap() } }; rest(0.6); print("TEXT", text); shot("6-typed")
        }
        check("the keyboard goes", tap("Close") && until(4) { !keys.exists }); shot("7-closed")

        // the other views
        for (n, l) in [("play", "Player"), ("screen", "Screen"), ("more", "Shortcuts")] {
            check("opens \(l)", tap(l)); rest(2.5); shot("8-\(n)"); if n == "screen" { turning("screen"); shot("9-screen-again"); _ = tap("Leave the screen"); rest(1) } else { turning(n) }
        }
        // the clipboard, on a page Safari does not trust
        let words = "Grüße 🍪 こんにちは\nsecond line"; _ = tap("Shortcuts"); page.swipeUp(); rest(1.5); clear()
        ask("/set?j=" + enc("{\"clip\":{\"text\":\"Grüße 🍪 こんにちは\\nsecond line\"}}")); check("the button for it", tap(pad ? "To this tablet" : "To this phone")); rest(1.5); shot("b-clip"); let got = ask("/clip"); check("one tap and the text of the PC is on the phone", got == words, got)
        ask("/clip?t=" + enc("from the phone 🍪")); check("the other button", tap("To the PC")); rest(1.5); shot("c-paste"); let box = thing("Press and hold here, then tap Paste"); check("the box waits for it", box.exists)
        if box.exists { box.press(forDuration: 1.2); rest(1); shot("d-menu"); for q in [page.menuItems["Paste"], page.buttons["Paste"], page.collectionViews.buttons["Paste"]] where q.firstMatch.exists { q.firstMatch.tap(); break } }
        rest(1.5); shot("e-pasted"); let c = json("/get")["clip"] as? [Any] ?? []; check("pasted there it is on the PC", (c.last as? String) == "from the phone 🍪", "\(c)")
        check("settings", tap("Settings")); rest(1); shot("a-settings"); print("SETTINGS", page.webViews.firstMatch.debugDescription)
        check("still the same connection", (json("/get")["phones"] as? Int ?? 0) > 0)
        ask("/end")
    }
    func turning(_ n: String) { turn(.landscapeLeft); shot("4-\(n)-sideways"); turn(.portrait) }
}
