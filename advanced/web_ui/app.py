from __future__ import annotations

import json
import socket
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# --- Imports projet (server/*) ---
# web_ui/ -> annuaire-sockets/
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from server.auth import get_admin_password  # noqa: E402
from server.dao import MembersDAO  # noqa: E402
from server.models import validate_member_data  # noqa: E402

app = FastAPI(title="Annuaire Web UI", version="1.0")

# Static files (HTML/JS/CSS)
STATIC_DIR = PROJECT_ROOT / "web_ui" / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# DAO partagé (SQLite)
DAO = MembersDAO()


def _ok(data: Any = None) -> Dict[str, Any]:
    return {"ok": True, "data": data}


def _err(message: str) -> Dict[str, Any]:
    return {"ok": False, "error": message}


def require_admin(
    x_admin_password: Optional[str] = Header(default=None, alias="X-Admin-Password")
) -> None:
    expected = get_admin_password()
    if not x_admin_password:
        raise HTTPException(
            status_code=401,
            detail="Mot de passe administrateur requis (header X-Admin-Password)",
        )
    if x_admin_password != expected:
        raise HTTPException(
            status_code=403,
            detail="Mot de passe administrateur incorrect",
        )


@app.get("/")
def home() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    return FileResponse(str(index_path))


@app.get("/api/ping")
def ping() -> Dict[str, Any]:
    return _ok("pong")


@app.get("/health")
def health() -> Dict[str, Any]:
    # Vérification DB
    db_status = "ok"
    try:
        _ = DAO.list_members_brief()
    except Exception:
        db_status = "error"

    # Vérification serveur socket
    socket_status = "down"
    try:
        with socket.create_connection(("127.0.0.1", 5001), timeout=0.3) as s:
            s.settimeout(0.5)
            s.sendall((json.dumps({"op": "PING"}) + "\n").encode("utf-8"))
            data = s.recv(4096).decode("utf-8", errors="ignore")
            if "pong" in data.lower():
                socket_status = "ok"
    except Exception:
        socket_status = "down"

    return {
        "web": "ok",
        "db": db_status,
        "socket_server": socket_status,
    }


@app.get("/api/domains")
def list_domains() -> Dict[str, Any]:
    try:
        domains = DAO.list_distinct_domains_for_professors()
        return _ok(domains)
    except Exception as e:
        return _err(f"Erreur domains: {e}")


@app.get("/api/members")
def list_members_by_category(
    category: str = Query(..., description="professeur|auxiliaire|etudiant")
) -> Dict[str, Any]:
    if category not in {"professeur", "auxiliaire", "etudiant"}:
        raise HTTPException(status_code=400, detail="Catégorie invalide")

    try:
        members = DAO.list_by_category(category)
        return _ok(members)
    except Exception as e:
        return _err(f"Erreur list members: {e}")


@app.get("/api/professors")
def list_professors_by_domain(domain: str = Query(...)) -> Dict[str, Any]:
    try:
        members = DAO.list_professors_by_domain(domain)
        return _ok(members)
    except Exception as e:
        return _err(f"Erreur list professors: {e}")


@app.get("/api/find")
def find(q: str = Query(..., min_length=1)) -> Dict[str, Any]:
    try:
        members = DAO.find_member(q)
        return _ok(members)
    except Exception as e:
        return _err(f"Erreur find: {e}")


# ------------------- ADMIN -------------------


@app.get("/api/admin/members")
def admin_list_members(_: None = Depends(require_admin)) -> Dict[str, Any]:
    try:
        members = DAO.list_all_members()
        return _ok(members)
    except Exception as e:
        return _err(f"Erreur admin list: {e}")


@app.post("/api/admin/members")
def admin_add_member(
    payload: Dict[str, Any] = Body(...),
    _: None = Depends(require_admin),
) -> Dict[str, Any]:
    valid, error = validate_member_data(payload)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        member_id = DAO.add_member(payload)
        return _ok({"id": member_id, "message": "Membre ajouté"})
    except Exception as e:
        return _err(f"Erreur add: {e}")


@app.put("/api/admin/members/{member_id}")
def admin_update_member(
    member_id: str,
    payload: Dict[str, Any] = Body(...),
    _: None = Depends(require_admin),
) -> Dict[str, Any]:
    valid, error = validate_member_data(payload)
    if not valid:
        raise HTTPException(status_code=400, detail=error)

    try:
        success = DAO.update_member(member_id, payload)
        if not success:
            raise HTTPException(status_code=404, detail="Membre introuvable")
        return _ok({"message": "Membre mis à jour"})
    except HTTPException:
        raise
    except Exception as e:
        return _err(f"Erreur update: {e}")


@app.delete("/api/admin/members/{member_id}")
def admin_delete_member(
    member_id: str,
    _: None = Depends(require_admin),
) -> Dict[str, Any]:
    try:
        success = DAO.delete_member(member_id)
        if not success:
            raise HTTPException(status_code=404, detail="Membre introuvable")
        return _ok({"message": "Membre supprimé"})
    except HTTPException:
        raise
    except Exception as e:
        return _err(f"Erreur delete: {e}")


@app.post("/api/admin/members/{member_id}/redlist")
def admin_set_redlist(
    member_id: str,
    body: Dict[str, Any] = Body(
        ...,
        examples={
            "activation": {
                "summary": "Activer la redlist",
                "value": {"redlisted": True},
            },
            "desactivation": {
                "summary": "Désactiver la redlist",
                "value": {"redlisted": False},
            },
        },
    ),
    _: None = Depends(require_admin),
) -> Dict[str, Any]:
    redlisted = bool(body.get("redlisted", False))

    try:
        success = DAO.set_redlist(member_id, redlisted)
        if not success:
            raise HTTPException(status_code=404, detail="Membre introuvable")
        return _ok({"message": f"redlist={'ON' if redlisted else 'OFF'}"})
    except HTTPException:
        raise
    except Exception as e:
        return _err(f"Erreur redlist: {e}")