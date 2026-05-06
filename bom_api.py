from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional, List
from database import get_connection

router = APIRouter()


def init_bom_table():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS style_bom (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            style_id   INTEGER NOT NULL REFERENCES styles(id),
            fabric_id  INTEGER REFERENCES fabric_master(id),
            trim_id    INTEGER REFERENCES trims_master(id),
            quantity   REAL    NOT NULL DEFAULT 1.0,
            uom        TEXT    NOT NULL DEFAULT 'PCS',
            notes      TEXT,
            created_at TEXT    DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()

init_bom_table()


class BOMItem(BaseModel):
    style_id: int
    fabric_id: Optional[int] = None
    trim_id: Optional[int] = None
    quantity: float = 1.0
    uom: Optional[str] = "PCS"
    notes: Optional[str] = None


@router.post("/api/bom")
def insert_bom(items: List[BOMItem]):
    conn = get_connection()
    inserted = 0
    errors = []

    for item in items:
        if not item.fabric_id and not item.trim_id:
            errors.append({"error": "Each item needs fabric_id or trim_id", "item": item.dict()})
            continue
        try:
            conn.execute("""
                INSERT INTO style_bom (style_id, fabric_id, trim_id, quantity, uom, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (item.style_id, item.fabric_id, item.trim_id,
                  item.quantity, item.uom or "PCS", item.notes))
            inserted += 1
        except Exception as e:
            errors.append({"error": str(e), "item": item.dict()})

    conn.commit()
    conn.close()
    return JSONResponse({"status": "ok", "inserted": inserted, "errors": errors})


@router.get("/api/bom/{style_id}")
def get_bom(style_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            sb.id,
            sb.style_id,
            sb.fabric_id,
            fm.fabric_name,
            fm.composition,
            sb.trim_id,
            tm.trim_name,
            tm.trim_type,
            sb.quantity,
            sb.uom,
            sb.notes,
            sb.created_at
        FROM style_bom sb
        LEFT JOIN fabric_master fm ON sb.fabric_id = fm.id
        LEFT JOIN trims_master  tm ON sb.trim_id   = tm.id
        WHERE sb.style_id = ?
        ORDER BY sb.id
    """, (style_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.delete("/api/bom/{bom_id}")
def delete_bom_item(bom_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM style_bom WHERE id = ?", (bom_id,))
    conn.commit()
    conn.close()
    return JSONResponse({"status": "ok", "deleted_id": bom_id})
