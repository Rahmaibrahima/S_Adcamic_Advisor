"""
export_results.py
-----------------
Repeatable 'reason and export' workflow (allowed by the project brief):
runs HermiT on the ontology and saves every inferred result to Dataset/inferred_results.json.

The app uses this file ONLY as an offline fallback when Java is not available.
Run:   python export_results.py
"""
import json
import datetime
from reasoner_service import reason, ROOT

if __name__ == "__main__":
    results = reason()
    results["_generated"] = f"{datetime.datetime.now():%Y-%m-%d %H:%M} by export_results.py (HermiT via Owlready2)"
    out = ROOT / "Dataset" / "inferred_results.json"
    out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Inferred results exported to {out}")
