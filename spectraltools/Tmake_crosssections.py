#!/usr/bin/env python3
# Turn the line sums of Tsum_lines.py into the netCDF file of a gas, for Tmake_spectralfile_lines.py

import argparse
import logging

import src.wings as wings

# Pressures of the spectral files [bar]
PRESSURES = [1e-5, 1e-4, 3.2e-4, 1e-3, 3.2e-3, 1e-2, 3.2e-2, 0.1, 0.32, 1.0, 3.2, 10.0, 32.0, 100.0, 320.0, 1e3, 3.2e3, 1e4]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make the cross-sections of a gas from its line sums")
    parser.add_argument("gas", choices=wings.GASES)
    parser.add_argument("sums", help="Line sums (.npz)")
    parser.add_argument("out", help="Result, output/<alias>_<gas>.nc")
    parser.add_argument("--threads", type=int, default=4, help="Temperatures that are done at the same time")
    parser.add_argument("--length", type=float, help="Other length of an exponential wing [cm-1]")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    wings.write_cross_sections(args.gas, args.sums, args.out, PRESSURES, threads=args.threads, length=args.length)
