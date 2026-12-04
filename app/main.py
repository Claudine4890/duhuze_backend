import requests
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from app.db import get_conn
from app.matching import match_providers
from app.ai.understanding import understand_request
from app.services.soil import get_soil
from app.services.weather import get_weather
from app.calls import router as calls_router  # NEW

app = FastAPI(title="Duhuze API", version="0.1")
app.include_router(calls_router)  # NEW


# Duhuze Demo Page
@app.get("/", response_class=FileResponse)
def home():
    html_file = Path(__file__).resolve().parent / "templates" / "index.html"
    return FileResponse(html_file)


# Health Check
@app.get("/health")
def health():
    return {"status": "ok"}


# AI Understanding
@app.get("/understand")
def understand(message: str):
    return understand_request(message)


# Get Sectors
@app.get("/sectors")
def sectors():
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT sector, district, latitude, longitude FROM locations ORDER BY sector"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# Get Available Services
@app.get("/services")
def services():
    conn = get_conn()
    try:
        return [
            r["name"]
            for r in conn.execute(
                "SELECT name FROM services ORDER BY id"
            )
        ]
    finally:
        conn.close()


# Match Agricultural Service Providers
@app.get("/providers/match")
def providers_match(
    service: str,
    sector: str,
    limit: int = Query(3, ge=1, le=10)
):
    conn = get_conn()
    try:
        return match_providers(conn, service, sector, limit)
    finally:
        conn.close()


# Weather Information
@app.get("/sector/{name}/weather")
def sector_weather(name: str):
    conn = get_conn()
    try:
        return get_weather(conn, name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Weather service unavailable"
        )
    finally:
        conn.close()


# Soil Information
@app.get("/sector/{name}/soil")
def sector_soil(name: str):
    conn = get_conn()
    try:
        return get_soil(conn, name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except requests.exceptions.RequestException:
        raise HTTPException(
            status_code=502,
            detail="Soil service unavailable"
        )
    finally:
        conn.close()