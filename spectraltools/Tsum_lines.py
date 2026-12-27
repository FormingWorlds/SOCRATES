#!/usr/bin/env python3
# Sum all lines of a gas on the wavenumber grid of the spectral files, from its ExoMol list or, for O3, from HITRAN

import argparse
import logging

import src.lines as lines

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sum all lines of a gas and store the strengths")
    parser.add_argument("gas", choices=[*lines.LISTS, "O3"])
    parser.add_argument("out", help="Result (.npz); a second run after a stop goes on from the files that are done")
    parser.add_argument("--processes", type=int, default=4, help="Files of the list that are read at the same time")
    parser.add_argument("--hitran", nargs=2, metavar=("PAR", "Q"), help="Line file and partition function of O3")
    args = parser.parse_args()
    if (args.gas == "O3") != (args.hitran is not None):
        parser.error("O3 needs --hitran, and only O3")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if args.gas == "O3":
        lines.sum_hitran(*args.hitran, lines.TEMPERATURES, args.out)
    else:
        lines.sum_list(lines.LISTS[args.gas], lines.TEMPERATURES, args.out, args.processes)
