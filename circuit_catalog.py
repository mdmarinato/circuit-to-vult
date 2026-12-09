"""Read local circuit records for the Studio example list."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RECORDS = ROOT / "database/circuits"
VALIDATION_GATES = ("pin_audit", "simulation", "studio", "automatic_topology", "paired_physical_audio")


def load_record(circuit_id):
    return json.loads((RECORDS / circuit_id / "record.json").read_text())


def listed_examples():
    records = (load_record(path.parent.name) for path in sorted(RECORDS.glob("*/record.json")))
    return [
        {
            "id": record["id"], "name": record["name"], "status": record["example"]["status"],
            "category": record["type"], "site": record["site"], "readme": record["readme"],
        }
        for record in records
        if record["example"]["listed"] and (
            record["example"]["status"] == "reference"
            or record["example"]["status"] == "validated"
            and all(record["validation"].get(gate, {}).get("status") == "passed"
                    for gate in VALIDATION_GATES)
        )
    ]
