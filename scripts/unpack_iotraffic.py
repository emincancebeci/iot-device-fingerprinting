"""Verify Dryad archive 4322593, extract device captures, and check each copy."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
NAME = "iotraffic-2017-v1"
PLAN = ROOT / f"configs/{NAME}.json"
RAW = ROOT / "data/raw" / NAME
PLAN_SHA = "61512bef9bf78d7a64ec83aeaebe5bafe1db5634680ff564dd3e8807f9bfaee8"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_plan():
    if hashlib.sha256(PLAN.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != PLAN_SHA:
        raise ValueError("Unexpected evaluation plan")
    return json.loads(PLAN.read_text(encoding="utf-8"))


def member_name(name):
    match = re.fullmatch(r"([A-Za-z0-9_-]+)_([0-9a-fA-F]{12})\.pcap(?:ng)?", Path(name).name, re.I)
    if not match:
        raise ValueError("Expected a device-specific PCAP")
    return match[1], bytes.fromhex(match[2])


def extract(archive, output, plan):
    expected = plan["archive"]
    if output.exists():
        raise FileExistsError("Preserve already extracted data")
    if archive.stat().st_size != expected["bytes"] or digest(archive) != expected["sha256"]:
        raise ValueError("Archive size or SHA-256 differs from Dryad")
    info = {"archive_sha256": expected["sha256"], "files": {}}
    with ZipFile(archive) as package, TemporaryDirectory(dir=output.parent) as folder:
        members = [m for m in package.infolist() if m.filename.lower().endswith((".pcap", ".pcapng"))
                   and "__MACOSX" not in Path(m.filename).parts and not Path(m.filename).name.startswith("._")]
        if len(members) != expected["pcap_count"]:
            raise ValueError("Incomplete capture set")
        if sum(m.file_size for m in members) > shutil.disk_usage(folder).free:
            raise OSError("Not enough free space for the captures")
        stage = Path(folder) / "captures"
        stage.mkdir()
        for member in members:
            name = Path(member.filename).name
            device, address = member_name(name)
            if device in info["files"] or member.file_size < 24:
                raise ValueError("Duplicate or empty capture")
            expected_id = plan["device_id_sha256"].get(device)
            if expected_id and hashlib.sha256(address).hexdigest() != expected_id:
                raise ValueError(f"Unexpected label mapping for {device}")
            path = stage / name
            sha = hashlib.sha256()
            with package.open(member) as src, path.open("xb") as dst:
                while block := src.read(1024 * 1024):
                    sha.update(block)
                    dst.write(block)
            if path.stat().st_size != member.file_size or digest(path) != sha.hexdigest():
                raise ValueError(f"Extracted copy mismatch for {device}")
            info["files"][device] = {"file": name, "sha256": sha.hexdigest(), "bytes": member.file_size}
            print(f"{len(info['files'])}/{len(members)} verified", flush=True)
        if not set(plan["device_id_sha256"]).issubset(info["files"]):
            raise ValueError("Required devices are missing")
        (stage / "manifest.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)


def unpack(archive, remove_verified_zip=False):
    plan = load_plan()
    if archive.is_symlink() or not archive.is_file():
        raise ValueError("Supply the downloaded pcaps.zip file")
    if remove_verified_zip and not re.fullmatch(r"pcaps(?: \(\d+\))?\.zip", archive.name, re.I):
        raise ValueError("Only a verified pcaps.zip download can be removed")
    original = archive.stat()
    extract(archive, RAW, plan)
    if remove_verified_zip:
        current = archive.stat()
        if (not original.st_ino or original.st_ino != current.st_ino or original.st_dev != current.st_dev
                or original.st_mtime_ns != current.st_mtime_ns or original.st_size != current.st_size):
            raise ValueError("The archive changed during extraction. Keeping it.")
        archive.unlink()
        print("Removed the verified ZIP only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--remove-verified-zip", action="store_true")
    args = parser.parse_args()
    unpack(args.archive, args.remove_verified_zip)
