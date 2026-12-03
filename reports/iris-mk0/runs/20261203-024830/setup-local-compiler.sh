#!/usr/bin/env bash
set -euo pipefail
base=/home/kwakmw12/.iris-light/training/build-tools
cd "$base/debs"
for package in *.deb; do dpkg-deb -x "$package" "$base/root"; done
sed -i "s|/usr/lib/x86_64-linux-gnu/libc_nonshared.a|$base/root/usr/lib/x86_64-linux-gnu/libc_nonshared.a|" "$base/root/usr/lib/x86_64-linux-gnu/libc.so"
mkdir -p "$base/bin"
cat > "$base/bin/cc" <<'EOF'
#!/usr/bin/env bash
base=/home/kwakmw12/.iris-light/training/build-tools/root
export LD_LIBRARY_PATH="$base/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
exec "$base/usr/bin/x86_64-linux-gnu-gcc-13" -isystem "$base/usr/include" -isystem "$base/usr/include/x86_64-linux-gnu" -B"$base/usr/lib/x86_64-linux-gnu/" -L/usr/lib/x86_64-linux-gnu "$@"
EOF
chmod +x "$base/bin/cc"
sed 's/x86_64-linux-gnu-gcc-13/x86_64-linux-gnu-g++-13/' "$base/bin/cc" > "$base/bin/c++"
chmod +x "$base/bin/c++"
"$base/bin/cc" --version
printf '#include <stdio.h>\nint main(void) { puts("compiler PASS"); return 0; }\n' > "$base/check.c"
"$base/bin/cc" "$base/check.c" -o "$base/check"
"$base/check"
sha256sum ./*.deb
