import os
import json
import sqlite3
import uuid

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = (
    PROJECT_ROOT
    / "data"
    / "storage"
    / "wardrobe.sqlite3"
)


def get_mode():

    return (
        "local"
        if os.getenv("WARDROBE_MODE", "demo").lower() == "local"
        else "demo"
    )


def connect_db():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(DB_PATH)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS garments (
            garment_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            profile_json TEXT NOT NULL,
            image BLOB NOT NULL
        )
    """)

    conn.commit()

    return conn


def save_garment(profile, image_bytes):

    record = {
        "garment_id": str(uuid.uuid4()),
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "profile": profile,
        "image": image_bytes
    }

    if get_mode() == "demo":

        records = st.session_state.setdefault(
            "wardrobe_demo_records", []
        )

        records.insert(0, record)

    else:

        with closing(connect_db()) as conn, conn:

            conn.execute("""
                INSERT INTO garments (
                    garment_id,
                    created_at,
                    profile_json,
                    image
                )
                VALUES (?, ?, ?, ?)
            """, (
                record["garment_id"],
                record["created_at"],
                json.dumps(profile, ensure_ascii=False),
                image_bytes
            ))

    return record["garment_id"]


def load_garments():

    if get_mode() == "demo":

        return list(
            st.session_state.get(
                "wardrobe_demo_records", []
            )
        )

    with closing(connect_db()) as conn:

        rows = conn.execute("""
            SELECT
                garment_id,
                created_at,
                profile_json,
                image
            FROM garments
            ORDER BY created_at DESC
        """).fetchall()

    return [
        {
            "garment_id": row[0],
            "created_at": row[1],
            "profile": json.loads(row[2]),
            "image": row[3]
        }
        for row in rows
    ]


def delete_garment(garment_id):

    if get_mode() == "demo":

        records = st.session_state.get(
            "wardrobe_demo_records", []
        )

        st.session_state["wardrobe_demo_records"] = [
            record for record in records
            if record["garment_id"] != garment_id
        ]

    else:

        with closing(connect_db()) as conn, conn:

            conn.execute(
                "DELETE FROM garments WHERE garment_id = ?",
                (garment_id,)
            )