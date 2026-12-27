#!/usr/bin/env python3
# Sum all lines of the ExoMol list of a gas on the wavenumber grid of the spectral files

import argparse
import logging

import src.lines as lines

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sum all lines of the ExoMol list of a gas and store the strengths")
    parser.add_argument("gas", choices=lines.LISTS)
    parser.add_argument("out", help="Result (.npz); a second run after a stop goes on from the files that are done")
    parser.add_argument("--processes", type=int, default=4, help="Files of the list that are read at the same time")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    lines.sum_list(lines.LISTS[args.gas], lines.TEMPERATURES, args.out, args.processes)
