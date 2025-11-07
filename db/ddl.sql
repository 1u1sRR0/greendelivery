CREATE TABLE IF NOT EXISTS telemetry (
  id SERIAL PRIMARY KEY,
  id_paquete VARCHAR(64) NOT NULL,
  ts_utc TIMESTAMP WITH TIME ZONE NOT NULL,
  temperatura DOUBLE PRECISION NOT NULL,
  fuerza_g DOUBLE PRECISION NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_pkg_ts ON telemetry(id_paquete, ts_utc);

CREATE TABLE IF NOT EXISTS alerts (
  id SERIAL PRIMARY KEY,
  id_paquete VARCHAR(64) NOT NULL,
  ts_utc TIMESTAMP WITH TIME ZONE NOT NULL,
  tipo_alerta VARCHAR(64) NOT NULL,
  valor DOUBLE PRECISION
);
CREATE INDEX IF NOT EXISTS idx_alerts_pkg_ts ON alerts(id_paquete, ts_utc);
