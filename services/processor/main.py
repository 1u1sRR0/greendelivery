import os, time, psycopg2

N = int(os.getenv("N_CONSECUTIVOS", "3"))
TEMP_MAX = float(os.getenv("TEMP_MAXIMA", "8.0"))
G_THR = float(os.getenv("G_THRESHOLD", "2.5"))

def conn():
    return psycopg2.connect(
        host=os.getenv("DB_HOST","localhost"),
        port=os.getenv("DB_PORT","5432"),
        dbname=os.getenv("DB_NAME","greendelivery"),
        user=os.getenv("DB_USER","greendelivery"),
        password=os.getenv("DB_PASSWORD","greendelivery"),
    )

state = {}  # id_paquete -> count

def process_row(idp, ts, temp, g):
    bad = (temp > TEMP_MAX) or (g > G_THR)
    cnt = state.get(idp, 0)
    cnt = cnt + 1 if bad else 0
    state[idp] = cnt
    if cnt >= N:
        with conn() as c, c.cursor() as cur:
            cur.execute(
              "INSERT INTO alerts(id_paquete, ts_utc, tipo_alerta, valor) VALUES (%s,%s,%s,%s)",
              (idp, ts, "Alerta Sostenida", max(temp, g))
            )
        state[idp] = 0  # reset

def loop():
    last_id = 0
    while True:
        with conn() as c, c.cursor() as cur:
            cur.execute("SELECT id, id_paquete, ts_utc, temperatura, fuerza_g FROM telemetry WHERE id > %s ORDER BY id ASC", (last_id,))
            rows = cur.fetchall()
            for (i, idp, ts, temp, g) in rows:
                process_row(idp, ts, temp, g)
                last_id = i
        time.sleep(1)

if __name__ == "__main__":
    loop()
