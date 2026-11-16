import time
from influxdb import InfluxDBClient
import paho.mqtt.client as mqttClient

db_host = "localhost"
db_port = 8086
db_username = "usuario"
db_password = "senha"
database = "dpgc"

broker_address = "192.168.1.113"
#broker_address = "192.168.1.113"
broker_port = 1883

def connect_2_influx():
    client = InfluxDBClient(
        host=db_host,
        port=db_port,
        username=db_username,
        password=db_password,
        database=database,
    )
    databases = client.get_list_database()
    if not any(db['name'] == database for db in databases):
        client.create_database(database)
    return client

def write_signal(payload):
    json_body = [
        {
            "measurement": "bat_sinal",
            "fields": {
                "estado": payload
            }
        }
    ]
    db_client.write_points(json_body)

def on_connect(mqtt_client, userdata, flags, rc):
    if rc == 0:
        print("Conectado ao broker MQTT")
        mqtt_client.subscribe("gotham/dpgc/lucas&luiza/batsignal")
    else:
        print(f"Falha na conexão. Código de erro: {rc}")

def on_message(mqtt_client, userdata, message):
    payload_str = message.payload.decode("utf-8")
    print(f"Mensagem recebida: {payload_str} no tópico {message.topic}")
    write_signal(payload_str)


db_client = connect_2_influx()

mqtt_client = mqttClient.Client(
    mqttClient.CallbackAPIVersion.VERSION1, 
    "Python"
)
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message
mqtt_client.connect(broker_address, port=broker_port)
mqtt_client.loop_start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Encerrando...")
    mqtt_client.disconnect()
    mqtt_client.loop_stop()