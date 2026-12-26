extension Phones {
    /// What Safari does with a file on a page without https, by the kind of the file and the way there.
    @objc func testTabs() {
        continueAfterFailure = true; quiet(); let ip = ask("/ip")
        for f in ["pdf", "bad.pdf", "zip", "docx", "png", "mp4", "txt"] {
            for way in ["direct", "nocsp", "octet", "dl", "blank"] {
                ask("/open?u=" + enc("http://\(ip):2799/one/\(way)/\(f)")); let there = until(20) { self.words().contains("still here \(way) \(f)") }; rest(1); let e = thing("go"); if e.exists { e.tap() }; rest(5)
                let w = words(safari), b = ["Download", "View", "Cancel", "Open in", "Done"].filter { safari.buttons[$0].firstMatch.exists }.joined(separator: ",")
                note("\(there ? "" : "NOT THERE ")\(f) \(way): buttons [\(b)] page \(w.contains("still here") ? "stays" : w.contains("in between") ? "in between" : "GONE") | \(w.prefix(260))"); shot("t-\(f)-\(way)")
                for b in ["Cancel", "Close"] where safari.buttons[b].firstMatch.exists && safari.buttons["Download"].firstMatch.exists { safari.buttons[b].firstMatch.tap(); rest(1); break }
            }
        }
    }
}
