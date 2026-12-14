#!/usr/bin/env bash
# Provision iverilog + yosys(+ABC) into a local prefix without root (WSL/Ubuntu).
# Usage: PREFIX=${1:-$HOME/.hermes/cache/scratch/hdl} bash setup_rootless_eda.sh
set -euo pipefail
PREFIX="${1:-$HOME/.hermes/cache/scratch/hdl}"
mkdir -p "$PREFIX/deb" && cd "$PREFIX/deb"
apt-get download iverilog yosys yosys-abc libtcl8.6
for d in *.deb; do dpkg-deb -x "$d" "$PREFIX/root"; done
# iverilog looks for ivl/ under <prefix>/usr/<multiarch> (no lib/ component):
ln -sfn "$PREFIX/root/usr/lib/x86_64-linux-gnu" "$PREFIX/root/usr/x86_64-linux-gnu"
cat <<EOF
Add to your environment:
  export PATH=$PREFIX/root/usr/bin:\$PATH
  export LD_LIBRARY_PATH=$PREFIX/root/usr/lib/x86_64-linux-gnu
Verify:
  iverilog -V | head -1 && yosys -h >/dev/null && echo EDA-OK
EOF
