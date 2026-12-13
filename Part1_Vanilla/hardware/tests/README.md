# Part1_Vanilla/hardware/tests

Extra tests from development. They are not part of the TA run (`sim/` is), and neither file is in `sim/filelist`.

| File | Content |
|---|---|
| `gen_test_data.py` | Writes random 4-bit stimulus and expected-output files with the shapes of `features[27]` (36 input vectors, 9 kernel positions, 16 outputs). Pure Python. This is the "separate Python script" behind the random-data test described in `../README.md` and in Section 4 of the report |
| `core_smoke_tb.v` | Self-checking testbench for `core.v` that needs no input files: it generates random weights and activations, computes the expected results itself and checks all 7 stages |

`gen_test_data.py` writes the file names of the development layout (`activation_tile0.txt`, `weight_itile0_otile0_kij*.txt`); rename them to `activation.txt` and `weight_kij*.txt` before copying them into `sim/`.

To run the smoke test against the Part 1 RTL (the paths in `../sim/filelist` resolve the same way from this folder):

```
cd Part1_Vanilla/hardware/tests
iverilog -g2012 -o smoke $(grep -v core_tb.v ../sim/filelist) core_smoke_tb.v
vvp smoke
```
