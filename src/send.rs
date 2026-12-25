//! Files from this PC to a phone.
use std::path::PathBuf;

pub fn these(files: Vec<PathBuf>) {
    let folders = files.iter().filter(|f| f.is_dir()).count();
    crate::log::line("send", &format!("{} files, {folders} folders", files.iter().filter(|f| f.is_file()).count()));
}
