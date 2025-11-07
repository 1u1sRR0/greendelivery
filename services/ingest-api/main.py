from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Tuple
from datetime import datetime, timezone
import os
import psycopg2

app = FastAPI(title="GreenDelivery Ingest API")

# --------------------------------------------------------------------
# MODELO DE ENTRADA (coincide con lo que envía Node-RED/simulador)
# --------------------------------------------------------------------
class Telemetry(BaseModel):
    id_paquete: str = Field(..., min_length=1, max_length=64)
    timestamp: str
    temperatura: Optional[float] = None
    fuerza_g: Optional[float] = None

    @validator("temperatura")
    def v_temp(cls, v):
        if v is None:
            return v
        if not (-30.0 <= v <= 50.0):
            raise ValueError("temperatura fuera de rango [-30, 50]")
        return float(v)

    @validator("fuerza_g")
    def v_g(cls, v):
        if v is None:
            return v
        if not (0.0 <= v <= 10.0):
            raise ValueError("fuerza_g fuera de rango [0, 10]")
        return float(v)

# --------------------------------------------------------------------
# CONEXIÓN A BD (valores por defecto para docker compose)
# --------------------------------------------------------------------
def get_conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "db"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "greendelivery"),
        user=os.getenv("DB_USER", "greendelivery"),
        password=os.getenv("DB_PASSWORD", "greendelivery"),
    )

# --------------------------------------------------------------------
# UTIL: parseo de timestamps a UTC (acepta "Z")
# --------------------------------------------------------------------
def parse_ts_utc(ts_str: str) -> datetime:
    ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
    return ts.astimezone(timezone.utc)

# --------------------------------------------------------------------
# LÓGICA DE ALERTA (umbral simple alineado con el informe)
#   - Temperatura > 8 °C  -> TIPO_ALERTA = "TEMPERATURA"
#   - Fuerza G > 2.5      -> TIPO_ALERTA = "G_FORCE"
# Devuelve lista de (tipo_alerta, valor)
# --------------------------------------------------------------------
def evaluar_alertas(t: Telemetry) -> List[Tuple[str, float]]:
    razones: List[Tuple[str, float]] = []
    if t.temperatura is not None and t.temperatura > 8.0:
        razones.append(("TEMPERATURA", float(t.temperatura)))
    if t.fuerza_g is not None and t.fuerza_g > 2.5:
        razones.append(("G_FORCE", float(t.fuerza_g)))
    return razones

# --------------------------------------------------------------------
# HEALTHCHECK
# --------------------------------------------------------------------
@app.get("/health")
def health():
    try:
        with get_conn() as c, c.cursor() as cur:
            cur.execute("SELECT 1;")
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"db_unavailable: {e}")

# --------------------------------------------------------------------
# ENDPOINT PRINCIPAL
# Inserta en telemetry y, si procede, crea filas en alerts
# --------------------------------------------------------------------
@app.post("/ingest")
def ingest(t: Telemetry):
    try:
        ts_utc = parse_ts_utc(t.timestamp)
    except Exception:
        raise HTTPException(status_code=422, detail="timestamp inválido (ISO-8601, ej: 2025-11-07T01:58:00Z)")

    # 1) Insertar en telemetry
    try:
        with get_conn() as c, c.cursor() as cur:
            cur.execute(
                """
                INSERT INTO telemetry(id_paquete, ts_utc, temperatura, fuerza_g)
                VALUES (%s, %s, %s, %s)
                """,
                (t.id_paquete, ts_utc, t.temperatura, t.fuerza_g),
            )
    except ValueError as e:
        # Errores de validación de Pydantic
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"storage unavailable: {e}")

    # 2) Evaluar reglas y crear alertas si aplica
    razones = evaluar_alertas(t)
    if razones:
        try:
            with get_conn() as c, c.cursor() as cur:
                for tipo_alerta, valor in razones:
                    cur.execute(
                        """
                        INSERT INTO alerts(id_paquete, ts_utc, tipo_alerta, valor)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (t.id_paquete, ts_utc, tipo_alerta, valor),
                    )
        except Exception as e:
            # No romper la ingesta si falla la alerta
            # (queda constancia en logs del contenedor)
            print(f"[WARN] No se pudo insertar alerta: {e}")

    return {
        "status": "ok",
        "id_paquete": t.id_paquete,
        "ts_utc": ts_utc.isoformat(),
        "alertas_creadas": [{"tipo": a, "valor": v} for a, v in razones],
    }

