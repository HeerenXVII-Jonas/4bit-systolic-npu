# ECE 284 FA26: Final Project (Group 6)

VGG16 (4-bit) on an 8×8 weight-stationary systolic array, CIFAR-10, mapped for Cyclone IV GX.
A group project by the 7 members of Group 6; each section below has its own README with full detail.

## Submission layout (course template)

Everything to be graded is in these four folders, the only folders at the top level. Each one has a README with the details.

| Folder | Content | Status |
|---|---|---|
| [`Part1_Vanilla/`](Part1_Vanilla/README.md) | Part 1, Steps 1 to 4: `software/` (training notebook, PDF export, model files) and `hardware/` (`verilog/`, `sim/`) | In place |
| [`Part2_Diff_Processing/`](Part2_Diff_Processing/README.md) | Part 2: `verilog/` and `sim/` | In place |
| [`Part3_Alphas/`](Part3_Alphas/README.md) | Part 1, Step 6: one folder per alpha | `alpha1/` to `alpha6/` in place |
| [`Part4_docs/`](Part4_docs/README.md) | FPGA report, poster, progress report, final report | All four PDFs in place (LaTeX source of the report in `Part4_docs/src/report/`) |

Every hardware folder runs on its own, from its `sim/` folder, with no other flags:

```
cd Part1_Vanilla/hardware/sim          # or Part2_Diff_Processing/sim, Part3_Alphas/alphaN/hardware/sim
iveri filelist                         # iverilog -o compiled -c filelist
irun                                   # vvp compiled
```

| Run | Result printed by the simulation |
|---|---|
| `Part1_Vanilla/hardware/sim` | 324 of 324 psum words and 16 of 16 outputs matched, 2,078 cycles, no error |
| `Part2_Diff_Processing/sim` | Both methods in one run, Y0 to Y3 matched in each. Differential: 5 passes, 67,946 cycles. Conventional: 8 passes, 105,356 cycles (1.55x). No error. The run takes about 10 minutes |
| `Part3_Alphas/alpha2/hardware/sim` | Alpha 2 alone on the Part 1 data: 16 of 36 vectors non-zero, 144 computed psums matched and 180 skipped ones verified zero, 16/16 outputs matched, 1,515 cycles (2,078 vanilla), no error |
| `Part3_Alphas/alpha1/hardware/sim` | Same checks with the three pipeline registers on, array latency 54 cycles (51 without), no error |
| `Part3_Alphas/alpha3/hardware/sim` | Alpha 1 + 2 design on the Alpha 3 model (λ = 1e-2), test image 0: 8 of 36 vectors non-zero, psums and 16/16 outputs matched, 1,197 cycles (1,451 with the original model), no error |

| `Part3_Alphas/alpha4/hardware/sim` | 16×16 layer tiled on the unmodified Part 1 RTL (Ti = 2, To = 2), bit-exact, 8,104 cycles |
| `Part3_Alphas/alpha5/hardware/sim` | Compressed activations of the group-lasso model through the decompressor, 324 psums and 16 outputs bit-exact |
| `Part3_Alphas/alpha6/hardware/sim` | One mode-switched core: WS reproduces Part 1 (2,078 cycles) and OS matches the same 16 outputs, both bit-exact |

Trained checkpoints are GitHub Releases (see [Part1_Vanilla/software/README.md](Part1_Vanilla/software/README.md)); `result/` folders are git-ignored.

## Submission tags

| Tag | Commit |
|---|---|
| `initial` | `cff2ce3`, the last commit of Dec 1, 2026, the day of our poster presentation |
| `final` | The graded submission |

Alphas 4 to 6 were finished or added after the poster session; the report says so in Sections 7.4 to 7.6.
