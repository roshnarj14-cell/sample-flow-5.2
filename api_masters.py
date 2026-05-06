"""
API endpoints for bulk inserting Fabric Master and Trim Master data.
Standalone file — does not touch any existing routes or logic.
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
from database import get_connection

router = APIRouter(prefix="/api")


# ── MODELS ────────────────────────────────────────────────────────────────────

class FabricItem(BaseModel):
    fabric_name: str
    composition: Optional[str] = None
    gsm: Optional[float] = None
    width_cm: Optional[float] = None
    supplier: Optional[str] = None
    cost_per_mtr: Optional[float] = None
    weave_type: Optional[str] = None
    certifications: Optional[str] = None
    notes: Optional[str] = None


class TrimItem(BaseModel):
    trim_name: str
    type: Optional[str] = None
    size: Optional[str] = None
    supplier: Optional[str] = None
    cost_per_unit: Optional[float] = None
    uom: Optional[str] = "PCS"
    notes: Optional[str] = None


# ── POST /api/fabrics ─────────────────────────────────────────────────────────

@router.post("/fabrics")
def insert_fabrics(items: List[FabricItem]):
    conn = get_connection()
    inserted = 0
    skipped = 0
    errors = []

    for item in items:
        # Duplicate check
        existing = conn.execute(
            "SELECT id FROM fabric_master WHERE LOWER(fabric_name) = LOWER(?)",
            (item.fabric_name,)
        ).fetchone()

        if existing:
            skipped += 1
            continue

        try:
            # Auto-generate fabric_code from name
            code = "FAB" + str(
                conn.execute("SELECT COUNT(*) FROM fabric_master").fetchone()[0] + 1
            ).zfill(3)

            conn.execute("""
                INSERT INTO fabric_master
                    (fabric_code, fabric_name, composition, gsm, width_cm,
                     supplier, cost_per_mtr, weave_type, certifications, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                code,
                item.fabric_name,
                item.composition,
                item.gsm,
                item.width_cm,
                item.supplier,
                item.cost_per_mtr,
                item.weave_type,
                item.certifications,
                item.notes,
            ))
            inserted += 1
        except Exception as e:
            errors.append({"fabric_name": item.fabric_name, "error": str(e)})

    conn.commit()
    conn.close()

    return JSONResponse({
        "status": "ok",
        "inserted": inserted,
        "skipped_duplicates": skipped,
        "errors": errors
    })


# ── POST /api/trims ───────────────────────────────────────────────────────────

@router.post("/trims")
def insert_trims(items: List[TrimItem]):
    conn = get_connection()
    inserted = 0
    skipped = 0
    errors = []

    for item in items:
        # Duplicate check
        existing = conn.execute(
            "SELECT id FROM trims_master WHERE LOWER(trim_name) = LOWER(?)",
            (item.trim_name,)
        ).fetchone()

        if existing:
            skipped += 1
            continue

        try:
            # Auto-generate trim_code
            code = "TRM" + str(
                conn.execute("SELECT COUNT(*) FROM trims_master").fetchone()[0] + 1
            ).zfill(3)

            conn.execute("""
                INSERT INTO trims_master
                    (trim_code, trim_name, trim_type, size_spec,
                     supplier, cost_per_unit, uom, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                code,
                item.trim_name,
                item.type,
                item.size,
                item.supplier,
                item.cost_per_unit,
                item.uom or "PCS",
                item.notes,
            ))
            inserted += 1
        except Exception as e:
            errors.append({"trim_name": item.trim_name, "error": str(e)})

    conn.commit()
    conn.close()

    return JSONResponse({
        "status": "ok",
        "inserted": inserted,
        "skipped_duplicates": skipped,
        "errors": errors
    })


# ── GET /api/fabrics  (optional — view all) ───────────────────────────────────

@router.get("/fabrics")
def get_fabrics():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM fabric_master WHERE active=1 ORDER BY fabric_code").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/trims")
def get_trims():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM trims_master WHERE active=1 ORDER BY trim_code").fetchall()
    conn.close()
    return [dict(r) for r in rows]
