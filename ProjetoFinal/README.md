# Central de Comando de Gotham no Home Assistant

Projeto Final de IoT (2026.2): controle do Bat-Sinal com ESP32, MQTT e Home Assistant em contêineres Docker.

**Equipe:** Lucas Nogueira Aiello e Luiza Bruna Apolinario Ribeiro

## Arquitetura

```mermaid
flowchart LR
    A["Node A: Bat-Button<br/>ESP32 + botão"] <-->|MQTT| M["Mosquitto<br/>porta 1883"]
    B["Node B: Bat-Sinal<br/>ESP32 + LED"] <-->|MQTT| M
    M <-->|MQTT| H["Home Assistant<br/>porta 8123"]
    H --> D[("SQLite<br/>histórico")]
    U["Navegador"] --> H
```

| Componente | Função |
|---|---|
| Node A | Publica o acionamento do botão físico e o heartbeat |
| Node B | Atuador (LED) e heartbeat |
| Mosquitto | Broker MQTT |
| Home Assistant | Dashboard, histórico e automações |

## Tópicos MQTT

```
gotham/
└── dpgc/
    └── lucas&luiza/
        ├── batsignal   comando e estado do Bat-Sinal
        └── status      heartbeat dos dois nós
```

| Tópico | Publica | Assina | Payload |
|---|---|---|---|
| `gotham/dpgc/lucas&luiza/batsignal` | Node A, Home Assistant | Nós, Home Assistant | `BAT_SIGNAL_ON` / `BAT_SIGNAL_OFF` |
| `gotham/dpgc/lucas&luiza/status` | Node A, Node B | Home Assistant | JSON |

Exemplo de heartbeat, enviado a cada 30 segundos:

```json
{"device": "bat_button", "status": "ONLINE", "uptime_s": 120}
```

O campo `device` vale `bat_button` (Node A) ou `bat_led` (Node B). Um nó é considerado desconectado após 70 segundos sem heartbeat.

## Como executar

### 1. Subir os serviços

Configuração do broker (`mosquitto/config/mosquitto.conf`):

```
listener 1883
allow_anonymous true
persistence true
persistence_location /mosquitto/data/
```

Na pasta do `docker-compose.yml`:

```bash
docker compose up -d
docker compose ps
```

### 2. Configurar o Home Assistant

1. Acesse `http://localhost:8123` e crie o usuário.
2. Em **Configurações → Dispositivos e serviços**, adicione a integração **MQTT** (broker `mosquitto`, porta `1883`, sem usuário e senha).
3. As entidades estão definidas em `home-assistant/configuration.yaml`.

### 3. Gravar os ESP32

No `main.c` de cada nó, ajuste:

```c
#define WIFI_SSID     "NOME_DA_REDE"
#define WIFI_PASSWORD "SUA_SENHA"
#define MQTT_ADDRS    "mqtt://IP_DO_NOTEBOOK:1883"
```

Depois:

```bash
idf.py build flash monitor
```

Libere a porta 1883 no firewall do notebook.

## Entidades

| Entidade | Descrição |
|---|---|
| `switch.bat_sinal` | Liga e desliga o Bat-Sinal |
| `binary_sensor.node_a_bat_button` | Conectividade do Node A |
| `binary_sensor.node_b_bat_sinal` | Conectividade do Node B |
| `sensor.acionamentos_bat_sinal` | Acionamentos nas últimas 24 h |
| `sensor.tempo_ligado_bat_sinal` | Tempo ligado nas últimas 24 h |
| `sensor.bat_sinal_linha`, `sensor.node_a_linha`, `sensor.node_b_linha` | Valores 0/1 para os gráficos de linha |

O histórico é gravado pelo Recorder do Home Assistant em um banco SQLite.

## Automações

Definidas em `home-assistant/automations.yaml`:

```yaml
- id: gotham_desligamento_automatico
  alias: "Bat-Sinal - desligamento automático"
  triggers:
    - trigger: state
      entity_id: switch.bat_sinal
      to: "on"
      for: "00:00:30"
  actions:
    - action: switch.turn_off
      target:
        entity_id: switch.bat_sinal
  mode: restart

- id: gotham_alertas
  alias: "Bat-Sinal - alertas críticos"
  triggers:
    - trigger: state
      entity_id: switch.bat_sinal
      to: "on"
      id: acionado
    - trigger: state
      entity_id:
        - binary_sensor.node_a_bat_button
        - binary_sensor.node_b_bat_sinal
      to: "off"
      id: offline
  actions:
    - action: persistent_notification.create
      data:
        title: "Alerta de Gotham"
        message: >
          {% if trigger.id == 'acionado' %}
          O Bat-Sinal foi acionado.
          {% else %}
          {{ trigger.to_state.name }} está OFFLINE.
          {% endif %}
  mode: queued
```

## Testes

Acompanhar as mensagens:

```bash
docker compose exec mosquitto mosquitto_sub -h localhost -t "gotham/dpgc/lucas&luiza/#" -v
```
