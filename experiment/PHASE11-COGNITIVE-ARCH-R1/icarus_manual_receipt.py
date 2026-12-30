"""Record a bounded retrieval receipt for the public ICARUS manual, not the manual itself."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import urllib.request

HERE = Path(__file__).resolve().parent
OUT = HERE / "icarus_manual_receipt.json"
URL = "http://www.isle.org/~langley/papers/manual.pdf"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if OUT.is_file() and not args.refresh:
        receipt = json.loads(OUT.read_text(encoding="utf-8"))
        print("Using staged ICARUS retrieval receipt:", OUT)
        return 0 if receipt.get("http_status") == 200 else 1
    with urllib.request.urlopen(URL, timeout=30) as response:
        data = response.read()
        status = response.status
    receipt = {
        "artifact": "ICARUS public manual retrieval receipt",
        "url": URL,
        "http_status": status,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "manual_redistributed": False,
        "implementation_executed": False,
        "note": "Receipt records retrieval facts only; author documentation is not independent execution evidence.",
    }
    OUT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))
    return 0 if status == 200 else 1


if __name__ == "__main__":
    raise SystemExit(main())
