#!/usr/bin/env python3
"""Compare repository stock hashes with files on a connected Android device."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DRIVERS = Path("kernel_development/drivers/reconstructed")
DEVICE_DIR = "/vendor_dlkm/lib/modules"
NAME = re.compile(r"[A-Za-z0-9_]+\Z")
HASH = re.compile(r"[0-9a-fA-F]{64}\Z")


def reference_hashes(directory):
    """Keep conflicting references visible instead of selecting one silently."""
    hashes = {}
    for filename in ("MICROTASKS.json", "reconstruction_map.json"):
        path = directory / filename
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        value = data.get("stock_sha256") or (data.get("stock") or {}).get("sha256")
        if isinstance(value, str) and HASH.fullmatch(value):
            hashes[filename] = value.lower()
    return hashes


def classify(references, observed):
    values = set(references.values())
    if not values:
        return "NO_REFERENCE"
    if len(values) != 1:
        return "REFERENCE_CONFLICT"
    if observed is None:
        return "NOT_AT_PATH"
    return "MATCH" if observed in values else "DIFFERENT"


def parse_observations(text, paths):
    """Require a response for every requested path, including absent files."""
    observations = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) != 2 or fields[1] not in paths or fields[1] in observations:
            raise ValueError("Resposta ADB inesperada")
        value, path = fields
        if value == "MISSING":
            observations[path] = None
        elif HASH.fullmatch(value):
            observations[path] = value.lower()
        else:
            raise ValueError("Hash ADB inválido")
    if observations.keys() != paths:
        raise ValueError("Resposta ADB incompleta")
    return observations


def run(args):
    process = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=180)
    if process.returncode:
        raise RuntimeError("Comando não concluído")
    return process.stdout.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--serial", help="Seletor ADB opcional, nunca incluído no relatório")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.exists():
            raise ValueError("O arquivo de saída já existe")
        directories = sorted(p for p in (args.root / DRIVERS).iterdir()
                             if p.is_dir() and NAME.fullmatch(p.name))
        if not directories:
            raise ValueError("Nenhum driver encontrado")
        adb = [args.adb] + (["-s", args.serial] if args.serial else [])
        if run(adb + ["get-state"]) != "device":
            raise RuntimeError("Dispositivo ADB indisponível")
        kernel = run(adb + ["shell", "uname", "-r"])
        paths = {f"{DEVICE_DIR}/{p.name}.ko" for p in directories}
        command = ('for p in ' + " ".join(sorted(paths)) +
                   '; do if [ -f "$p" ]; then sha256sum "$p" || exit 1; '
                   'else echo "MISSING $p"; fi; done')
        observed = parse_observations(run(adb + ["shell", command]), paths)
        rows = []
        for directory in directories:
            references = reference_hashes(directory)
            actual = observed[f"{DEVICE_DIR}/{directory.name}.ko"]
            rows.append({"driver": directory.name, "status": classify(references, actual),
                         "reference_sha256": references, "device_sha256": actual})
        config = json.loads((args.root / "kernel_development/config/target_kernel.json")
                            .read_text(encoding="utf-8-sig"))
        report = {
            "schema_version": "1.0",
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "repository_commit": run(["git", "-C", str(args.root), "rev-parse", "HEAD"]),
            "reference_kernel": config.get("kernel_release"),
            "device_kernel": kernel,
            "device_directory": DEVICE_DIR,
            "counts": dict(sorted(Counter(row["status"] for row in rows).items())),
            "drivers": rows,
            "limitations": [
                "NOT_AT_PATH indica ausência somente no diretório consultado.",
                "Hash igual não comprova ABI ou funcionamento no kernel ativo.",
                "Nenhum módulo foi carregado ou partição gravada."
            ]
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as output:
            json.dump(report, output, ensure_ascii=False, indent=2)
            output.write("\n")
        print(json.dumps(report["counts"], ensure_ascii=False))
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Auditoria não concluída: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
