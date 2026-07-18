from __future__ import annotations

import argparse
import json

from app.llm import ProofInput, summarize_case, verify_proof


parser = argparse.ArgumentParser(description="Demo del módulo LLM OpenAI-compatible")
parser.add_argument("--narrative", default="Inundación en cocina con daños en muebles.")
parser.add_argument("--proof", required=True, help="Ruta a JPG, PNG o PDF")
parser.add_argument("--content-type", default="image/jpeg")
args = parser.parse_args()

verdict = verify_proof(args.narrative, ProofInput(path=args.proof, content_type=args.content_type, filename=args.proof))
summary = summarize_case({"answers": [{"label": "Descripción", "answer": args.narrative}], "proofs": [verdict.__dict__]})
print(json.dumps({"verdict": verdict.__dict__, "summary": summary.__dict__}, ensure_ascii=False, indent=2))
