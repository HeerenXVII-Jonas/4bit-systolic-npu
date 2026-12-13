# Alpha 2: Sparsity-aware acceleration (zero-vector skipping + PE zero-gating)

## Idea

In the squeezed layer `features[27]` most of the MAC work multiplies by zero. The layer input comes right after a ReLU, and the 4x4 feature map is padded to 6x6. Measured on test image 0:

| Quantity (`features[27]`, test image 0) | Zeros / total | Sparsity |
|---|---:|---:|
| Padded input activations (6x6x8) | 238 / 288 | 82.6% |
| All-zero activation vectors (all 8 channels of one `nij` are 0) | 20 / 36 | 55.6% |
| Quantized 4-bit weights (8x8x9) | 81 / 576 | 14.1% |
| MAC operations with `a == 0` or `w == 0` | 17,594 / 20,736 | 84.8% |

Alpha 2 uses this sparsity at two levels. Both are RTL parameters that default to 0, which gives the vanilla design.

![Two-level sparsity architecture](figs/alpha2_arch.png)

**Level 2: zero-vector skipping (`zero_skip = 1`, in `corelet.v`).** At `kij = 0` the activations stream from XMEM through a 32-bit zero comparator. An all-zero vector is not written into L0, and `zero_skip_unit` records a 64-bit non-zero bitmap and a count in hardware. For `kij = 1..8` the controller reads only the 16 non-zero vectors. The array then runs 16 cycles per `kij` instead of 36, the OFIFO writes 144 psums instead of 324, and the SFU skips every tap that belongs to a zero vector (100 PMEM reads instead of 144). The enable uses `inst[4]`, which the vanilla testbench keeps at 0.

**Level 1: PE zero-gating (`zero_gate = 1`, in `mac_tile.v`).** Inside the 16 non-zero vectors, 65.9% of the products still have a zero operand. Each PE then isolates the activation input of the multiplier, clock-enables the product register and bypasses the adder:

```verilog
wire mul_en = inst_q[1] & (|a_q) & (|b_q);
wire signed [bw:0]   a_iso  = mul_en ? {1'b0, a_q} : 0; // isolate the activation only
wire signed [bw-1:0] b_s    = b_q;                      // keep the stationary weight un-gated
always @(posedge clk) if (mul_en) p_q <= a_iso * b_s;   // with pipe_mac = 1 (Alpha 1)
assign mac_out = nz_q ? (p_q + c_s) : c_s;              // adder bypass
```

Only the activation is gated. Gating the stationary weight to 0 as well would make it toggle every time the activation is zero (2,330 to 6,720 transitions), whereas in weight-stationary mode it otherwise stays constant for a whole `kij`.

## Type

Hardware only. There is no `software/` folder: the text files in `hardware/sim/` are the Part 1 ones (real VGG16 `features[27]`, test image 0).

## Files

```
alpha2/
├── README.md
├── figs/                    figures used below, and alpha2_figs.py that draws them
└── hardware/
    ├── verilog/             15 design files + core_tb.v
    ├── sim/                 filelist and the text files the testbench reads
    └── quartus/             setup.tcl and corelet.sdc for the FPGA project (not run yet, see Result)
```

- `verilog/corelet.v`: `zero_skip_unit` (zero-vector comparator, non-zero bitmap and count, L0 write gate).
- `verilog/mac_tile.v`: operand isolation, gated product register and adder bypass (`zero_gate`).
- `verilog/mac_array.v`, `mac_row.v`, `core.v`: pass the parameters down.
- `verilog/core_tb.v`: the Alpha 2 testbench. It drives the sparse control sequence (all 9 `kij` reuse the bitmap captured in hardware at `kij = 0`), checks the 144 computed psums and the 180 skipped ones against `psum.txt`, checks the 16 outputs against `out.txt`, and prints cycle and memory-access counts.
- The RTL is the same Alpha 1 + Alpha 2 design used by `Part3_Alphas/alpha3`. All parameters default to 0, so the vanilla Part 1 testbench still passes on it.

## How to run

```
cd Part3_Alphas/alpha2/hardware/sim
iveri filelist      # iverilog -o compiled -c filelist
irun                # vvp compiled
```

The default is Alpha 2 alone (`PIPE=0`, `ZERO_GATE=1`, `ZERO_SKIP=1`, `FUSED_RELU=0`). The combined Alpha 1 + Alpha 2 run is optional and not needed for grading:

```
iverilog -DPIPE=1 -DFUSED_RELU=1 -o compiled -c filelist && vvp compiled
```

FPGA mapping (Quartus Prime 19.1, `corelet` as top level, `pipe_*`, `zero_gate` and `zero_skip` set to 1, 5.25 ns clock constraint):

```
cd Part3_Alphas/alpha2/hardware/quartus
quartus_sh -t setup.tcl
quartus_sh --flow compile corelet
```

Figures: `python figs/alpha2_figs.py`.

## Result

Simulation (end of the `irun` output):

```
############ Hardware Zero-Vector Detector (kij=0): 16/36 non-zero, 20 skipped (55.6%) ############
############ psum check: 144/144 computed matched, 180/180 skipped verified zero #############
############ stored ReLU outputs in PMEM: all 16 matched #############
  total simulated cycles             :   1515
  Total on-chip dataflow SRAM ops    :    408  (baseline: 792, saved 48.5%)
  Active non-zero MAC multiplies     :   3142  (baseline: 20736, total gated/skipped 84.8%)
############ No error detected ##############
```

With `-DPIPE=1 -DFUSED_RELU=1` the same testbench prints 1,451 cycles and no error.

![Stage-by-stage cycle breakdown](figs/alpha2_breakdown.png)

| Metric | Vanilla | Alpha 2 (separate ReLU) | Alpha 1 + Alpha 2 (fused ReLU) | Change vs. vanilla |
|---|---:|---:|---:|---:|
| Active MAC multiplies | 20,736 | 3,142 | 3,142 | -84.8% |
| Multiplier input toggles (`a + b`) | 14,306 | 7,216 | 7,216 | -49.6% |
| MAC output toggles | 77,764 | 45,740 | 45,740 | -41.2% |
| On-chip dataflow SRAM accesses | 792 | 408 | 408 | -48.5% |
| Total simulated cycles | 2,078 | 1,515 | 1,451 | -30.2% (1.43x) |
| Layer latency* | 16.29 µs | 11.88 µs | 7.52 µs | 2.17x |

\*Latency = cycles / Fmax, using the Quartus slow-corner Fmax of the vanilla design (127.57 MHz) and of Alpha 1 (192.83 MHz). Toggle counts are exact bit toggles over all 64 MAC tiles, taken from the VCD of the real-data run.

![Sparsity-aware against baseline](figs/alpha2_cost_benefit.png)

Notes:

- The Alpha 2 design has not been through Quartus yet. The latency column assumes that the extra zero-detect and gating logic does not lower Fmax below the Alpha 1 value; this is not measured. Power savings are inferred from toggle counts in simulation, not from the Quartus power analyzer.
- The gain depends on the input: the skip count comes from the bitmap of each image. Alpha 3 (`Part3_Alphas/alpha3`) trains the model to make more vectors zero and runs this same RTL.
