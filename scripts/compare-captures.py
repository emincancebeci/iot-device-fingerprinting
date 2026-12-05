import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Compare labelled MAC activity across capture reports.")
    parser.add_argument("reports", nargs="+", type=Path)
    parser.add_argument("--csv", required=True, type=Path)
    args = parser.parse_args()
    if args.csv.resolve() in {path.resolve() for path in args.reports}:
        parser.error("Output must not overwrite an input report")

    captures, names, widths = {}, {}, set()
    metrics = ("active_windows", "windows_ge_5_packets", "windows_ge_10_packets")
    try:
        for path in args.reports:
            capture = path.stem.removesuffix("-devices")
            if capture in captures:
                raise ValueError(f"Duplicate capture identifier: {capture}")
            captures[capture] = {}
            with path.open(encoding="utf-8-sig", newline="") as source:
                for row in csv.DictReader(source):
                    widths.add(int(row["window_seconds"]))
                    name, mac = row["device_or_address_type"], row["mac"]
                    if name in {"Broadcast", "Multicast", "Unlisted"}:
                        continue
                    if mac in captures[capture]:
                        raise ValueError(f"Duplicate MAC in {path}: {mac}")
                    if mac in names and names[mac] != name:
                        raise ValueError(f"Conflicting labels for {mac}")
                    names[mac] = name
                    captures[capture][mac] = [int(row[field]) for field in metrics]
        if len(widths) != 1:
            raise ValueError("Reports must use the same window duration")
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["device", "mac"] + [
                f"{capture}_{metric}" for capture in captures for metric in metrics
            ])
            for mac in sorted(names, key=lambda address: (names[address], address)):
                values = [value for data in captures.values() for value in data.get(mac, [0, 0, 0])]
                writer.writerow([names[mac], mac, *values])
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"Compared {len(captures)} captures, {len(names)} labelled MACs: {args.csv}")


if __name__ == "__main__":
    main()
