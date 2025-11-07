# GreenDelivery – IoT (MQTT → FastAPI → PostgreSQL → KPIs)

Pipeline funcional para monitorización de envíos farmacéuticos.
Arquitectura elegida: **MQTT/Mosquitto → Ingest API (FastAPI) → PostgreSQL → Processor (N consecutivos) → KPIs (SQL/Metabase)**.

## Arranque rápido

```bash
# 1) deps docker y compose
docker compose up -d

# 2) lanzar simulador en otra terminal
export MQTT_BROKER_HOST=localhost MQTT_BROKER_PORT=1883 MQTT_TOPIC=greendelivery/trackers/telemetry ID_PAQUETE=PKG123
python services/edge-simulator/simulator.py

# 3) comprobar datos en DB
docker exec -it $(docker ps -qf name=db) psql -U greendelivery -d greendelivery -c "select * from telemetry order by id desc limit 5;"
```

## Servicios
- **Mosquitto**: 1883
- **API (FastAPI)**: 8000 (`POST /ingest`)
- **DB (PostgreSQL)**: 5432
- **Node-RED** (opcional): 1880

## Variables de entorno
Ver `.env.example`

## Documentación
- `docs/cap1..cap5` – capítulos y evidencias
- `analytics/sql` – KPIs (SLA/MTTD/Falsos Positivos)
- `dashboards/sql` – consultas de panel
- `flows/nodered_export.json` – flujo Node-RED (suscripción MQTT → POST /ingest)

> Nota: Contenido cloud (GCP) original preservado en `docs/cap1/INGESTA_version_cloud` y `docs/cap3/PROCESADOR_version_cloud`.
