# Part2_Diff_Processing/sim/dev

Records from development, kept as evidence. The submission is run from `..` (`iveri filelist`, `irun`), not from here.

| File | Content |
|---|---|
| `diff.log`, `conv.log` | Full simulation output of the differential (5 passes, 67,946 cycles) and conventional (8 passes, 105,356 cycles) methods. Both end with "No error detected" |
| `part1_regression.log` | The Part 1 testbench run on the Part 2 RTL, showing the design still behaves as in Part 1 with the new instruction bits at zero. Ends with "No error detected" |
| `run_sim.sh`, `run_part1_regression.sh` | The scripts that produced these logs |

The scripts were written for the development layout (testbench `core_tb_part2.v`, Part 1 files in the old `hardware/` folder), so they do not run from this folder as they are. Both files are in git history at commit `6d1071a`.
