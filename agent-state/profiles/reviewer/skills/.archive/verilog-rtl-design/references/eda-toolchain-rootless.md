# Rootless EDA toolchain on WSL/Ubuntu (no sudo, no bison/flex)

When iverilog/verilator/yosys are absent and there is no root or autotools, extract distro debs into a local prefix instead of building from source:

```bash
PREFIX=$HOME/.hermes/cache/scratch/hdl        # any writable dir
mkdir -p $PREFIX/deb && cd $PREFIX/deb
apt-get download iverilog yosys yosys-abc libtcl8.6   # download works without root
for d in *.deb; do dpkg-deb -x "$d" $PREFIX/root; done
export PATH=$PREFIX/root/usr/bin:$PATH
export LD_LIBRARY_PATH=$PREFIX/root/usr/lib/x86_64-linux-gnu
# iverilog resolves its ivl/ dir to <prefix>/usr/<multiarch> WITHOUT the lib/ component:
ln -sfn $PREFIX/root/usr/lib/x86_64-linux-gnu $PREFIX/root/usr/x86_64-linux-gnu
```

Required extra debs (each causes a distinct failure if missing):
- `yosys-abc` — Ubuntu splits ABC out of the yosys package; without it yosys dies with `ABC: execution ... return code 127`.
- `libtcl8.6` — yosys needs `libtcl8.6.so`; the `tcl8.6` metapackage does NOT contain the library, grab `libtcl8.6`.

Smoke test after setup:
```bash
echo 'module t; initial $display("sim ok"); endmodule' > /tmp/t.v
iverilog -o /tmp/t.vvp /tmp/t.v && vvp /tmp/t.vvp
yosys -l /tmp/y.log -p "read_verilog /tmp/t.v; synth -top t; stat" >/dev/null 2>&1; echo rc=$?
```

Gate-count recipe (2-input gate equivalents, comparable across designs):
```bash
yosys -l synth.log -p "read_verilog rtl.v; hierarchy -top <mod>; proc; check; opt; flatten; opt; techmap; opt; abc -g AND,OR,NAND,NOR,XOR,XNOR,MUX; stat"
```
`check` proves no latches / no combinational loops — the evidence to cite when asked "is it synthesizable".
