"""Repeat the main treatments at temperature 2 for selected model settings."""
import argparse

from main import temperature_2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setting", nargs=2, action="append", metavar=("MODEL", "REASONING"),
                        help="Select a subset of TEMPERATURE_2_SETTINGS from main.py. Repeat for each pair.")
    temperature_2(parser.parse_args().setting)
