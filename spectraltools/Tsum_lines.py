#!/usr/bin/env python3
# Sum all lines of a gas on the wavenumber grid of the spectral files, from its ExoMol list, from HITRAN (O3) or from both (CH4)

import argparse
import logging

import src.lines as lines

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sum all lines of a gas and store the strengths")
    parser.add_argument("gas", choices=[*lines.LISTS, "O3"])
    parser.add_argument("out", help="Result (.npz); a second run after a stop goes on from the files that are done")
    parser.add_argument("--processes", type=int, default=4, help="Files of the list that are read at the same time")
    parser.add_argument("--hitran", nargs=2, metavar=("PAR", "Q"),
                        help="Line file in the format of HITRAN and partition function: O3 (HITRAN) and CH4 (HITEMP2020)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    lines.sum_gas(args.gas, lines.TEMPERATURES, args.out, args.processes, args.hitran)
