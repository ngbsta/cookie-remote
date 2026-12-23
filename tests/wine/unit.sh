cp "$1" /tmp/wp/drive_c/ut.exe; mkdir -p /tmp/xr
env -i HOME=/root PATH=/usr/bin:/bin DISPLAY=$DISPLAY XAUTHORITY=$XAUTHORITY WINEPREFIX=/tmp/wp WINEDEBUG=-all XDG_RUNTIME_DIR=/tmp/xr LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe timeout 100 /usr/lib/wine/wine64 "C:\\ut.exe" --test-threads=1 --nocapture 2>&1 | tail -45
