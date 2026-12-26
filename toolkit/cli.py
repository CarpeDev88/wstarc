"""Tiny CLI for experimental toolkit. No network, no case storage."""
from __future__ import annotations

import argparse
import json
from datetime import date

from .deadline_simulator import Scenario, simulate
from .trusted_door_map import load, nearest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="toolkit")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sim = sub.add_parser("simulate", help="hypothetical deadline what-if")
    sim.add_argument("--trigger", required=True, help="YYYY-MM-DD")
    sim.add_argument("--days", type=int, required=True)
    sim.add_argument("--counting", choices=["calendar", "business"], default="calendar")
    sim.add_argument("--service-extra-days", type=int, default=0)
    sim.add_argument("--filing-delay-days", type=int, default=0)
    doors = sub.add_parser("doors", help="nearest permission-granted doors")
    doors.add_argument("--file", required=True)
    doors.add_argument("--lat", type=float, required=True)
    doors.add_argument("--lon", type=float, required=True)
    doors.add_argument("--category")
    args = parser.parse_args(argv)
    if args.cmd == "simulate":
        result = simulate(Scenario("cli", date.fromisoformat(args.trigger), args.days,
                                   args.counting, args.service_extra_days,
                                   args.filing_delay_days))
    else:
        result = nearest(load(args.file), args.lat, args.lon, args.category)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
