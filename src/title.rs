//! What is on, in the words of people: film names without the technical part, and times the way players write them.
#![cfg_attr(not(windows), allow(dead_code))]

/// Endings of the files that players open.
const FILES: [&str; 33] = ["mkv", "mp4", "avi", "m4v", "mov", "wmv", "webm", "mpg", "mpeg", "m2ts", "mts", "vob", "flv", "ogv", "divx", "rmvb", "3gp", "asf", "iso", "mp3", "flac", "m4a", "aac", "ogg", "opus", "wav", "wma", "ape", "alac", "aiff", "mka", "m3u8", "m2v"];

/// The name of a film or song file without its ending; None if it is no such file.
pub fn stem(s: &str) -> Option<&str> {
    let (a, b) = s.trim().rsplit_once('.')?;
    (!a.is_empty() && FILES.iter().any(|f| b.eq_ignore_ascii_case(f))).then_some(a)
}

/// The file in a path of Windows, or the text itself if it is none.
pub fn file(s: &str) -> &str {
    let path = s.get(1..3).is_some_and(|x| x == ":\\" || x == ":/") || s.starts_with("\\\\") || s.contains("://");
    if path { s.rsplit(['\\', '/']).next().filter(|x| !x.is_empty()).unwrap_or(s) } else { s }
}

/// Words that only ever stand in the technical part of a name.
fn technical(w: &str) -> bool {
    const TAGS: [&str; 43] = [
        "bluray", "blu-ray", "bdrip", "brrip", "bdremux", "remux", "webrip", "web-rip", "web-dl", "webdl", "hdtv", "hdrip", "dvdrip", "dvdscr", "dvd5", "dvd9", "uhd", "4k", "x264", "x265", "h264", "h265", "hevc", "avc", "xvid", "divx", "av1", "10bit",
        "8bit", "hdr", "hdr10", "hdr10+", "aac", "ac3", "eac3", "dts", "dts-hd", "ddp5", "dd5", "truehd", "atmos", "hdcam", "hdts",
    ];
    let w = w.to_lowercase();
    let sharp = |w: &str| w.len() > 3 && w.len() < 6 && w.ends_with(['p', 'i']) && w[..w.len() - 1].bytes().all(|b| b.is_ascii_digit());
    let one = |w: &str| sharp(w) || TAGS.contains(&w);
    one(&w) || w.split_once('-').is_some_and(|(a, _)| one(a))
}
fn year(w: &str) -> bool {
    w.len() == 4 && (w.starts_with("19") || w.starts_with("20")) && w.bytes().all(|b| b.is_ascii_digit()) && w < "2040"
}
/// S01E02, s1e2, S01E02E03, 1x02
fn episode(w: &str) -> bool {
    let w = w.to_lowercase();
    let digits = |s: &str, n: usize| !s.is_empty() && s.len() <= n && s.bytes().all(|b| b.is_ascii_digit());
    match w.strip_prefix('s').and_then(|r| r.split_once('e')) {
        Some((s, e)) => digits(s, 2) && e.split(['e', '-']).all(|e| digits(e, 3)),
        None => w.split_once('x').is_some_and(|(s, e)| digits(s, 2) && e.len() > 1 && digits(e, 3)),
    }
}

/// "Die.Hard.1988.1080p.BluRay.x264" is "Die Hard (1988)". None if it is not clear what belongs to the name: then it stays as it is.
pub fn film(raw: &str) -> Option<String> {
    let name = stem(raw).unwrap_or(raw.trim());
    // The group that shared the file often signs in front of the name.
    let name = name.strip_prefix('[').and_then(|n| n.split_once(']')).map_or(name, |x| x.1).trim_start_matches(['.', '_', ' ', '-']);
    let tight = !name.contains(' ') && name.contains(['.', '_']);
    let mut words: Vec<(String, bool)> = Vec::new();
    for w in name.split(|c: char| c == ' ' || (tight && (c == '.' || c == '_'))) {
        let boxed = w.starts_with(['(', '[', '{']);
        let w = w.trim_matches(['(', ')', '[', ']', '{', '}', ',']);
        if !w.is_empty() {
            words.push((w.into(), boxed));
        }
    }
    let end = words.iter().position(|w| technical(&w.0));
    let to = end.unwrap_or(words.len());
    let ep = words[..to].iter().position(|w| episode(&w.0)).filter(|i| *i > 0);
    let yr = words[..ep.unwrap_or(to)].iter().rposition(|w| year(&w.0)).filter(|i| *i > 0);
    let last = |i: usize| i + 1 == words.len();
    let title = |l: &[(String, bool)]| {
        let mut o: Vec<String> = Vec::new();
        let mut letters = String::new();
        for (w, _) in l.iter().chain([&(String::new(), false)]) {
            // S.W.A.T. was not four words before the dots became spaces.
            if tight && w.len() == 1 && w.bytes().all(|b| b.is_ascii_uppercase()) {
                letters += w;
                continue;
            }
            match letters.len() {
                0 => {}
                1 => o.push(letters.clone()),
                _ => o.push(letters.chars().flat_map(|c| [c, '.']).collect()),
            }
            letters.clear();
            if !w.is_empty() && !(w == "-" && o.is_empty()) {
                o.push(w.clone());
            }
        }
        while o.last().is_some_and(|w| w == "-") {
            o.pop();
        }
        o.join(" ")
    };
    let named = |i: usize| match yr {
        Some(y) if y < i => format!("{} ({})", title(&words[..y]), words[y].0),
        _ => title(&words[..i]),
    };
    if let Some(e) = ep.filter(|_| end.is_some() || tight) {
        let rest = if end.is_some() || !tight { title(&words[e + 1..to]) } else { String::new() };
        let e = words[e].0.to_uppercase().replace('X', "x");
        return Some(format!("{} {e} {rest}", named(ep?)).trim().into());
    }
    let clear = |y: usize| end.is_some() || words[y].1 || (tight && last(y) && words[..y].iter().all(|w| w.0.starts_with(|c: char| c.is_uppercase() || c.is_ascii_digit()) || w.0.len() < 4));
    match (yr, end) {
        (Some(y), _) if clear(y) => Some(named(y + 1)),
        (None, Some(e)) if e > 0 => Some(title(&words[..e])).filter(|t| !t.is_empty()),
        _ => None,
    }
}

/// How a name that came as a file is shown.
pub fn shown(s: &str) -> String {
    let f = file(s.trim());
    film(f).unwrap_or_else(|| f.into())
}

/// Every time in a text such as "0:12:34 / 1:45:00", in milliseconds, and whether a minus stood before it.
pub fn clocks(s: &str) -> Vec<(bool, i64)> {
    let mut v = Vec::new();
    let mut minus = false;
    for w in s.split_inclusive(|c: char| !c.is_ascii_digit() && c != ':') {
        let t = w.trim_end_matches(|c: char| !c.is_ascii_digit());
        let p: Vec<&str> = t.split(':').collect();
        let good = (2..=3).contains(&p.len()) && !p[0].is_empty() && p[0].len() < 4 && p[1..].iter().all(|x| x.len() == 2 && x.as_bytes()[0] < b'6');
        if good {
            v.push((minus, p.iter().filter_map(|x| x.parse::<i64>().ok()).fold(0, |a, x| a * 60 + x) * 1000));
        }
        minus = w.ends_with(['-', '−', '–']);
    }
    v
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn films() {
        for (a, b) in [
            ("Die.Hard.1988.1080p.BluRay.x264", "Die Hard (1988)"),
            ("Die.Hard.1988.1080p.BluRay.x264.mkv", "Die Hard (1988)"),
            ("Die Hard (1988) [1080p] [BluRay]", "Die Hard (1988)"),
            ("Blade.Runner.2049.2017.2160p.UHD.BluRay.x265-GROUP.mkv", "Blade Runner 2049 (2017)"),
            ("2001.A.Space.Odyssey.1968.1080p.mkv", "2001 A Space Odyssey (1968)"),
            ("1917.2019.720p.WEB-DL.mp4", "1917 (2019)"),
            ("S.W.A.T.2003.1080p.BluRay.mkv", "S.W.A.T. (2003)"),
            ("Breaking.Bad.S05E14.Ozymandias.1080p.BluRay.x264.mkv", "Breaking Bad S05E14 Ozymandias"),
            ("Doctor.Who.2005.S01E01.720p.HDTV.x264.mkv", "Doctor Who (2005) S01E01"),
            ("the.office.us.s03e05.720p.web-dl.mkv", "the office us S03E05"),
            ("Friends.4x12.avi", "Friends 4x12"),
            ("Big_Buck_Bunny_1080p_h264.mov", "Big Buck Bunny"),
            ("Kis.Uykusu.2014.TURKISH.1080p.BluRay.x264.DTS.mkv", "Kis Uykusu (2014)"),
            ("Amélie.2001.mkv", "Amélie (2001)"),
            ("[Group] Paprika (2006) [BDRip 1080p].mkv", "Paprika (2006)"),
            ("Se7en (1995).mkv", "Se7en (1995)"),
            ("Heat.1995.DVDRip.XviD.avi", "Heat (1995)"),
        ] {
            assert_eq!(film(a).as_deref(), Some(b), "{a}");
        }
        // Better left alone.
        for a in ["Holiday 2019.mp4", "Track 01.mp3", "Berlin 1990 - live", "meeting.notes.final.2021.mp4", "2012", "1080p", "AC/DC - Thunderstruck", "", "video.mp4", "Interview with S. King"] {
            assert_eq!(film(a), None, "{a}");
        }
        assert_eq!(shown("D:\\Films\\Die.Hard.1988.1080p.BluRay.x264.mkv"), "Die Hard (1988)");
        assert_eq!(shown("D:\\Films\\holiday video.mkv"), "holiday video.mkv");
        assert_eq!(shown("AC/DC - Thunderstruck"), "AC/DC - Thunderstruck");
        assert_eq!((stem("a.b.MKV"), stem("a.txt"), stem(".mkv")), (Some("a.b"), None, None));
    }
    #[test]
    fn times() {
        let ms = |h: i64, m: i64, s: i64| ((h * 60 + m) * 60 + s) * 1000;
        assert_eq!(clocks("0:12:34 / 1:45:00"), [(false, ms(0, 12, 34)), (false, ms(1, 45, 0))]);
        assert_eq!(clocks(" 23:45 "), [(false, ms(0, 23, 45))]);
        assert_eq!(clocks("-01:02:03"), [(true, ms(1, 2, 3))]);
        assert_eq!(clocks("00:01/00:20"), [(false, 1000), (false, 20_000)]);
        for s in ["--:--", "12", "a:bc", "1:2", "12:75", "Volume 80 %", "2024-12-25"] {
            assert_eq!(clocks(s), [], "{s}");
        }
    }
}
