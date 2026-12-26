extension Phones {
    @objc func testPress() {
        continueAfterFailure = true; quiet(); let ip = "IPIPIP"
        for way in ["plain", "css", "prevented", "both", "touch", "plain"] {
            ask("/open?u=" + enc("http://\(ip):2799/p/\(way)")); let there = until(20) { self.words().contains("page \(way)") }; rest(2); let i = page.webViews.images["Bild.png"].firstMatch; let has = i.waitForExistence(timeout: 10)
            i.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).press(forDuration: 1.6); let t0 = Date(); var at = -1.0
            let b = safari.descendants(matching: .any).matching(NSPredicate(format: "label IN {'Save to Photos', 'Add to Photos', 'Save Image', 'Copy', 'Copy Subject', 'Share…'}")).firstMatch
            while -t0.timeIntervalSinceNow < 25 { if b.exists { at = -t0.timeIntervalSinceNow; break }; rest(0.5) }
            shot("p-\(way)"); note("\(way): there \(there), picture \(has), menu after \(at) s: \(b.exists ? b.label : "none") | \(words(safari).prefix(420))")
            if at >= 0 { safari.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.05)).tap(); rest(2) }
        }
    }
}
