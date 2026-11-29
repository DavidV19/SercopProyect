from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile, File, Form, FastAPI, HTTPException

import json

import subprocess
import sys
import pandas as pd


app = FastAPI(
    title="TenderVision AI Service",
    description="Motor de evaluación técnica biomédica",
    version="0.1.0"
)

ROOT = Path(__file__).resolve().parent


@app.get("/api/v1/health")
def health():
    return {
        "application": "TenderVision AI Service",
        "status": "UP",
        "version": "0.1.0"
    }


@app.post("/api/v1/analyze/demo")
def analyze_demo():

    expediente = "SIE-HGSF-2025-058"

    analysis_id = str(uuid4())

    output_dir = ROOT / "outputs" / "api" / analysis_id

    command = [
        sys.executable,
        "-m",
        "tendervision.cli",
        "--expediente",
        expediente,
        "--requisitos",
        "auto",
        "--out",
        str(output_dir)
    ]

    process = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True
    )

    if process.returncode != 0:
        print(process.stderr)

        raise HTTPException(
            status_code=500,
            detail="Error al ejecutar TenderVision AI"
        )

    csv_path = output_dir / "matriz_verificacion.csv"

    if not csv_path.exists():
        raise HTTPException(
            status_code=500,
            detail="No se encontraron los resultados"
        )

    df = pd.read_csv(csv_path)

    results = df.fillna("").to_dict(orient="records")

    summary = df["final"].value_counts().to_dict()

    return {
        "analysis_id": analysis_id,
        "expediente": expediente,
        "total_results": len(results),
        "summary": summary,
        "results": results
    }

WORKSPACES = ROOT / "workspaces"

MAX_FILE_SIZE = 25 * 1024 * 1024


def save_pdf(upload, destination):

    content = upload.file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="El archivo supera los 25 MB"
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="El archivo no contiene una cabecera PDF válida"
        )

    destination.write_bytes(content)


@app.post("/api/v1/analyze")
def analyze(
    expediente: str = Form(...),
    entidad: str = Form(...),
    familia: str = Form(...),
    proveedor: str = Form(...),
    pliego: UploadFile = File(...),
    oferta: UploadFile = File(...)
):

    analysis_id = str(uuid4())

    workspace = WORKSPACES / analysis_id

    internal_id = f"EXP-{analysis_id}"

    raw_dir = workspace / "data" / "raw" / internal_id

    raw_dir.mkdir(parents=True, exist_ok=True)

    cache_dir = workspace / "data" / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    save_pdf(pliego, raw_dir / "pliego.pdf")
    save_pdf(oferta, raw_dir / "oferta.pdf")

    manifest = {
        "expedientes": [
            {
                "expediente": internal_id,
                "entidad": entidad,
                "objeto": expediente,
                "familia": familia,
                "documentos": [
                    {
                        "doc_id": "DOC001",
                        "file": "pliego.pdf",
                        "role": "PLIEGO"
                    },
                    {
                        "doc_id": "DOC002",
                        "file": "oferta.pdf",
                        "role": "PROFORMA",
                        "offer_id": "OFFER001",
                        "supplier": proveedor
                    }
                ]
            }
        ]
    }

    manifest_path = workspace / "data" / "manifest.json"

    manifest_path.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    command = [
        sys.executable,
        str(ROOT / "analysis_runner.py"),
        str(workspace),
        internal_id
    ]

    try:
        process = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=300
        )

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="El análisis superó el tiempo máximo"
        )

    if process.returncode != 0:

        print(process.stderr)

        raise HTTPException(
            status_code=500,
            detail="Error al procesar los documentos"
        )

    csv_path = (
        workspace
        / "outputs"
        / "matriz_verificacion.csv"
    )

    if not csv_path.exists():
        raise HTTPException(
            status_code=500,
            detail="No se generaron resultados"
        )

    df = pd.read_csv(
        csv_path,
        keep_default_na=False,
        dtype={"evidence_doc": str}
    )

    results = df.to_dict(orient="records")

    for result in results:
        result["expediente"] = expediente
        result["supplier"] = proveedor

    return {
        "analysis_id": analysis_id,
        "expediente": expediente,
        "proveedor": proveedor,
        "total_results": len(results),
        "summary": df["final"].value_counts().to_dict(),
        "results": results
    }