//! Cookimote: a phone becomes the touchpad, keyboard, player remote and live touch screen of a Windows PC.
#![cfg_attr(windows, windows_subsystem = "windows")]

mod app;
mod asks;
mod before;
mod clip;
mod config;
mod cpu;
mod devices;
mod events;
mod files;
mod geom;
mod jpeg;
mod keys;
mod lang;
mod link;
mod local;
mod log;
mod media;
mod nets;
mod pages;
mod pcui;
mod power;
mod remote;
mod send;
mod session;
mod stream;
mod tally;
mod themes;
mod thrift;
mod tiles;
mod title;
mod touch;
mod util;
mod zip;

#[cfg(not(windows))]
#[path = "mock/mod.rs"]
mod plat;
#[cfg(windows)]
#[path = "win/mod.rs"]
mod plat;

/// Everything that does not depend on a window: settings, web server, network name, player and power threads.
/// `old` is where an older version kept its settings.
pub fn start(dir: std::path::PathBuf, old: Option<std::path::PathBuf>) -> std::io::Result<Vec<u16>> {
    let a = app::init(dir, old);
    // A failure ends only the part it happened in. The place is noted, so it can be found.
    std::panic::set_hook(Box::new(|i| app::app().events.add("fault", &[&i.location().map(|l| format!("{}:{}", l.file(), l.line())).unwrap_or_default()])));
    log::start(a);
    let ports = local::listen()?;
    log::line("network", &format!("ports {ports:?}"));
    util::forever("media", 512, || app::app().media.run())?;
    util::forever("power", 256, || app::app().power.run())?;
    util::forever("nets", 256, || app::app().nets.run())?;
    remote::start()?;
    if util::test_switch("COOKIMOTE_MDNS").as_deref() != Some("0") {
        util::forever("name", 256, local::mdns::run)?;
    }
    a.event("started", &[app::VERSION]);
    if !plat::touch_ready() {
        a.event("no-touch", &[]);
    }
    Ok(ports)
}

fn main() {
    plat::main();
}
