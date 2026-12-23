//! Puts the icon, the version and the manifest into the exe.
use std::{env, fs, path::Path, process::Command};

fn main() {
    println!("cargo:rerun-if-changed=assets/cookie.ico");
    println!("cargo:rerun-if-changed=src");
    println!("cargo:rerun-if-changed=web");
    let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).unwrap().as_secs();
    println!("cargo:rustc-env=BUILD_ID={now}");
    if env::var("CARGO_CFG_TARGET_OS").as_deref() != Ok("windows") {
        return;
    }
    let out = env::var("OUT_DIR").unwrap();
    let v = env::var("CARGO_PKG_VERSION").unwrap();
    let commas = format!("{},0", v.replace('.', ","));
    fs::write(Path::new(&out).join("app.manifest"), r#"<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<assemblyIdentity type="win32" name="CookieRemote" version="1.0.0.0"/>
<dependency><dependentAssembly><assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0" processorArchitecture="*" publicKeyToken="6595b64144ccf1df" language="*"/></dependentAssembly></dependency>
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"><security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security></trustInfo>
<compatibility xmlns="urn:schemas-microsoft-com:compatibility.v1"><application><supportedOS Id="{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}"/></application></compatibility>
<application xmlns="urn:schemas-microsoft-com:asm.v3"><windowsSettings><dpiAwareness xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">PerMonitorV2</dpiAwareness><longPathAware xmlns="http://schemas.microsoft.com/SMI/2016/WindowsSettings">true</longPathAware></windowsSettings></application>
</assembly>"#).unwrap();
    fs::copy("assets/cookie.ico", Path::new(&out).join("cookie.ico")).unwrap();      // next to the script, so its path never matters
    fs::write(Path::new(&out).join("app.rc"), format!(r#"#include <windows.h>
1 ICON "cookie.ico"
1 24 "app.manifest"
1 VERSIONINFO
FILEVERSION {commas}
PRODUCTVERSION {commas}
BEGIN
 BLOCK "StringFileInfo" BEGIN BLOCK "040904b0" BEGIN
  VALUE "FileDescription", "Cookie Remote"
  VALUE "CompanyName", "ngbsta"
  VALUE "Comments", "https://github.com/ngbsta/cookie-remote"
  VALUE "ProductName", "Cookie Remote"
  VALUE "FileVersion", "{v}"
  VALUE "ProductVersion", "{v}"
  VALUE "OriginalFilename", "Cookie Remote.exe"
 END END
 BLOCK "VarFileInfo" BEGIN VALUE "Translation", 0x409, 1200 END
END
"#)).unwrap();
    let tool = env::var("WINDRES").unwrap_or_else(|_| if cfg!(windows) { "windres" } else { "x86_64-w64-mingw32-windres" }.into());
    let ok = Command::new(tool).current_dir(&out).args(["app.rc", "-O", "coff", "-o", "app.res.o"]).status().map(|s| s.success()).unwrap_or(false);
    assert!(ok, "windres could not build the resources");
    println!("cargo:rustc-link-arg-bins={out}/app.res.o");
}
