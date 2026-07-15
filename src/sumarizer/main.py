from __future__ import annotations

import argparse
import sys

from sumarizer.cli import main as cli_main


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--gui", action="store_true", help="Launch desktop UI")
    args, remaining = parser.parse_known_args()

    if args.gui or (len(sys.argv) == 1):
        from sumarizer.ui.app import run_app

        run_app()
    else:
        raise SystemExit(cli_main(remaining))


if __name__ == "__main__":
    main()
