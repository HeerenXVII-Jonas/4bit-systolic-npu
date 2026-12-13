"""Generate core_tb.v stimulus + expected-output files (pure Python, no numpy/torch).

Random 4-bit data with the exact shapes of features[27] (8 in / 8 out channels,
4x4 input padded to 6x6, 3x3 kernel, 4x4 output). The real VGG export from the
notebook must write the SAME formats, so core_tb.v works unchanged with either.

Usage (from hardware/):  python3 gen_test_data.py [--seed N] [--out data]

File formats (every line is MSB-first binary):
  activation_tile0.txt           3 header lines, then 36 lines (nij = 0..35 of the
                                 padded 6x6 input), 32 bits = row7..row0, 4-bit
                                 unsigned each (row r = input channel r)
  weight_itile0_otile0_kij{k}.txt 3 header lines, then 8 lines (line c = output
                                 channel c = array column c), 32 bits = row7..row0,
                                 4-bit two's complement W[c][r][kij]
  psum.txt                       3 header lines, then 9*36 lines, line kij*36+nij,
                                 128 bits = col7..col0, 16-bit two's complement
                                 (expected PMEM content after the OFIFO stage)
  acc_add.txt                    NO header (core_tb.v reads it without skipping),
                                 16*9 lines of 11-bit PMEM addresses: for each onij,
                                 the 9 psum addresses kij*36 + nij(onij, kij)
  out.txt                        3 header lines, then 16 lines (onij), 128 bits =
                                 col7..col0, 16-bit ReLU(sum over kij)
Header lines must be single tokens (no spaces): core_tb.v skips them with %s.
"""
import argparse
import os
import random

ROW = COL = 8          # array size = in channels = out channels
IN_DIM = 4             # unpadded input height/width
PAD = 1
KDIM = 3
PAD_DIM = IN_DIM + 2 * PAD          # 6
NIJ = PAD_DIM * PAD_DIM             # 36
KIJ = KDIM * KDIM                   # 9
O_DIM = PAD_DIM - KDIM + 1          # 4
ONIJ = O_DIM * O_DIM                # 16
PSUM_BW = 16


def bits(v, w):
    """w-bit two's complement, MSB first."""
    assert -(1 << (w - 1)) <= v < (1 << w), (v, w)
    return format(v & ((1 << w) - 1), f"0{w}b")


def nij_of(onij, kij):
    """Padded-input position read by output position onij at kernel offset kij."""
    return ((onij // O_DIM) + kij // KDIM) * PAD_DIM + (onij % O_DIM) + kij % KDIM


def compute(a_pad, w):
    """a_pad[r][nij] (unsigned), w[c][r][kij] (signed) -> psum[kij][nij][c], out[onij][c]."""
    psum = [[[sum(w[c][r][k] * a_pad[r][n] for r in range(ROW)) for c in range(COL)]
             for n in range(NIJ)] for k in range(KIJ)]
    out = [[sum(psum[k][nij_of(o, k)][c] for k in range(KIJ)) for c in range(COL)]
           for o in range(ONIJ)]
    return psum, out


def write_files(outdir, a_pad, w):
    """Write all files core_tb.v needs. Shared with the real-data export."""
    psum, out = compute(a_pad, w)
    for o in out:
        for v in o:
            assert -(1 << (PSUM_BW - 1)) <= v < (1 << (PSUM_BW - 1)), "psum overflows 16 bits"
    os.makedirs(outdir, exist_ok=True)

    def dump(name, header, lines):
        with open(os.path.join(outdir, name), "w") as f:
            for h in header:
                f.write(h + "\n")
            f.write("\n".join(lines) + "\n")

    dump("activation_tile0.txt",
         ["#time0row7[msb-lsb],time0row6[msb-lsb],....,time0row0[msb-lsb]#",
          "#time1row7[msb-lsb],time1row6[msb-lsb],....,time1row0[msb-lsb]#",
          "#................#"],
         ["".join(bits(a_pad[r][n], 4) for r in reversed(range(ROW))) for n in range(NIJ)])
    for k in range(KIJ):
        dump(f"weight_itile0_otile0_kij{k}.txt",
             ["#col0row7[msb-lsb],col0row6[msb-lsb],....,col0row0[msb-lsb]#",
              "#col1row7[msb-lsb],col1row6[msb-lsb],....,col1row0[msb-lsb]#",
              "#................#"],
             ["".join(bits(w[c][r][k], 4) for r in reversed(range(ROW))) for c in range(COL)])
    dump("psum.txt",
         ["#kij0nij0col7[msb-lsb],....,col0[msb-lsb]#",
          "#line=kij*36+nij#",
          "#................#"],
         ["".join(bits(psum[k][n][c], PSUM_BW) for c in reversed(range(COL)))
          for k in range(KIJ) for n in range(NIJ)])
    dump("acc_add.txt", [],
         [bits(k * NIJ + nij_of(o, k), 11) for o in range(ONIJ) for k in range(KIJ)])
    dump("out.txt",
         ["#onij0col7[msb-lsb],onij0col6[msb-lsb],....,onij0col0[msb-lsb]#",
          "#onij1col7[msb-lsb],onij1col6[msb-lsb],....,onij1col0[msb-lsb]#",
          "#................#"],
         ["".join(bits(max(0, out[o][c]), PSUM_BW) for c in reversed(range(COL)))
          for o in range(ONIJ)])
    return psum, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=284)
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    rng = random.Random(args.seed)

    # 4x4 unsigned activations per channel, zero-padded to 6x6 (like the real layer)
    a_pad = [[0] * NIJ for _ in range(ROW)]
    for r in range(ROW):
        for i in range(IN_DIM):
            for j in range(IN_DIM):
                a_pad[r][(i + PAD) * PAD_DIM + (j + PAD)] = rng.randint(0, 15)
    # the trained weights are in -7..7 (notebook asserts it)
    w = [[[rng.randint(-7, 7) for _ in range(KIJ)] for _ in range(ROW)] for _ in range(COL)]

    _, out = write_files(args.out, a_pad, w)
    neg = sum(1 for o in out for v in o if v < 0)
    print(f"wrote {args.out}/: seed={args.seed}, {ONIJ * COL} outputs, "
          f"{neg} negative before ReLU, range {min(min(o) for o in out)}..{max(max(o) for o in out)}")


if __name__ == "__main__":
    main()
