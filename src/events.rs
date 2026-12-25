//! What happened, as message ids with arguments. The text is made in the window, so a language switch rewrites old lines too.
use crate::util::{unix_ms, Lock};
use serde_json::{json, Value};
use std::collections::VecDeque;
use std::sync::Mutex;

const KEEP: usize = 80;

#[derive(Default)]
pub struct Events {
    list: Mutex<(u64, VecDeque<Value>)>,
}

impl Events {
    pub fn add(&self, id: &str, args: &[&str]) {
        crate::log::event(id, args);
        let mut l = self.list.get();
        // A phone that drops and returns every few seconds should not push everything else out.
        if let Some(b) = l.1.back_mut() {
            if b["id"] == id && b["a"] == json!(args) {
                b["n"] = json!(b["n"].as_u64().unwrap_or(1) + 1);
                b["t"] = json!(unix_ms());
                l.0 += 1;
                return;
            }
        }
        l.1.push_back(json!({"id": id, "a": args, "t": unix_ms(), "n": 1}));
        if l.1.len() > KEEP {
            l.1.pop_front();
        }
        l.0 += 1;
    }
    /// Change counter and the newest lines first.
    pub fn list(&self) -> (u64, Vec<Value>) {
        let l = self.list.get();
        (l.0, l.1.iter().rev().cloned().collect())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn repeats_fold() {
        let e = Events::default();
        e.add("on", &["iPhone"]);
        e.add("on", &["iPhone"]);
        e.add("off", &["iPhone"]);
        let (s, l) = e.list();
        assert_eq!((s, l.len()), (3, 2));
        assert_eq!((l[0]["id"].as_str(), l[1]["n"].as_u64()), (Some("off"), Some(2)));
        for i in 0..200 {
            e.add("x", &[&i.to_string()]);
        }
        assert_eq!(e.list().1.len(), KEEP);
    }
}
