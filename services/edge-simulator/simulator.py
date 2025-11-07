import os, json, time, random
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

BROKER = os.getenv("MQTT_BROKER_HOST", "localhost")
PORT   = int(os.getenv("MQTT_BROKER_PORT", "1883"))
TOPIC  = os.getenv("MQTT_TOPIC", "greendelivery/trackers/telemetry")
PAQUETE = os.getenv("ID_PAQUETE", "PKG123")

client = mqtt.Client()
client.connect(BROKER, PORT, 60)

def lectura():
    return {
        "id_paquete": PAQUETE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperatura": round(random.uniform(2.0, 9.5), 2),
        "fuerza_g": round(random.uniform(0.5, 3.5), 2)
    }

if __name__ == "__main__":
    print(f"Publicando en mqtt://{BROKER}:{PORT} topic={TOPIC} id_paquete={PAQUETE}")
    while True:
        payload = lectura()
        client.publish(TOPIC, json.dumps(payload))
        time.sleep(2)
