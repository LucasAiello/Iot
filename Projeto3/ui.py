import tkinter as tk
from tkinter import ttk
from datetime import datetime, timezone, timedelta
from influxdb import InfluxDBClient
import paho.mqtt.client as mqttClient

# Configurações do InfluxDB
DB_HOST = "localhost"
DB_PORT = 8086
DB_USER = "usuario"
DB_PASS = "senha"
DB_NAME = "dpgc"

# Configurações do Broker MQTT
BROKER_ADDRESS = "192.168.1.113"
BROKER_PORT = 1883
TOPIC = "gotham/dpgc/lucas&luiza/batsignal"

# Conexão com o InfluxDB
client = InfluxDBClient(
    host=DB_HOST,
    port=DB_PORT,
    username=DB_USER,
    password=DB_PASS,
    database=DB_NAME
)

def formatar_horario_brasilia(iso_str, apenas_hora=False):
    """Converte o timestamp ISO do InfluxDB (UTC) para o Horário de Brasília (UTC-3)."""
    if not iso_str:
        return ""
    try:
        clean_str = iso_str.rstrip('Z')
        if '.' in clean_str:
            date_part, nano_part = clean_str.split('.')
            clean_str = f"{date_part}.{nano_part[:6]}"
            
        dt_utc = datetime.fromisoformat(clean_str).replace(tzinfo=timezone.utc)
        brasilia_tz = timezone(timedelta(hours=-3))
        dt_br = dt_utc.astimezone(brasilia_tz)
        
        if apenas_hora:
            return dt_br.strftime("%H:%M:%S")
        return dt_br.strftime("%d/%m/%Y às %H:%M:%S")
    except Exception:
        return iso_str

def get_last_status():
    """Busca o último registro da medição 'bat_sinal'."""
    try:
        query = "SELECT * FROM bat_sinal ORDER BY time DESC LIMIT 1"
        result = client.query(query)
        points = list(result.get_points())
        
        if points:
            estado = str(points[0].get("estado", "")).strip().upper()
            raw_time = points[0].get("time")
            time_br = formatar_horario_brasilia(raw_time)
            return estado, time_br
        return "SEM_DADOS", None
    except Exception as e:
        return "ERRO", str(e)

def get_historico_10():
    """Busca os últimos 10 registros do banco."""
    try:
        query = "SELECT * FROM bat_sinal ORDER BY time DESC LIMIT 10"
        result = client.query(query)
        return list(result.get_points())
    except Exception:
        return []

def get_acionamentos_24h():
    """Conta exatamente os acionamentos 'BAT_SIGNAL_ON' nas últimas 24h."""
    try:
        query = "SELECT * FROM bat_sinal WHERE time > now() - 24h"
        result = client.query(query)
        points = list(result.get_points())
        
        # Filtra estritamente os eventos onde o estado foi ativado
        acionamentos = sum(
            1 for p in points 
            if str(p.get("estado", "")).strip().upper() in ["BAT_SIGNAL_ON", "ON", "LIGADO"]
        )
        return acionamentos
    except Exception:
        return 0

def toggle_batsignal():
    """Publica a troca de estado no broker MQTT de forma síncrona."""
    estado_atual, _ = get_last_status()
    
    if "ON" in estado_atual:
        novo_payload = "BAT_SIGNAL_OFF"
    else:
        novo_payload = "BAT_SIGNAL_ON"
        
    try:
        pub_client = mqttClient.Client(
            mqttClient.CallbackAPIVersion.VERSION2, 
            client_id="Tkinter_BatSignal_Toggle"
        )
        pub_client.connect(BROKER_ADDRESS, BROKER_PORT, keepalive=60)
        pub_client.loop_start()
        
        msg_info = pub_client.publish(TOPIC, novo_payload, qos=0, retain=True)
        msg_info.wait_for_publish(timeout=2.0)
        
        pub_client.loop_stop()
        pub_client.disconnect()
        print(f"Comando '{novo_payload}' enviado para o tópico '{TOPIC}'")
    except Exception as e:
        print(f"Erro ao enviar comando MQTT: {e}")

def update_ui():
    """Atualiza os elementos gráficos da interface."""
    estado, timestamp = get_last_status()

    # --- Lado Esquerdo (Status Visual) ---
    if "ON" in estado:
        canvas.itemconfig(glow_outer, fill="#003366", outline="")
        canvas.itemconfig(luz_circle, fill="#00E5FF", outline="#80D8FF")
        canvas.itemconfig(bat_symbol, fill="#080C14", outline="#002244")
        label_status.config(text="BAT-SINAL: LIGADO", fg="#00E5FF")
        btn_toggle.config(text="🌙 DESLIGAR BAT-SINAL", bg="#00E5FF", fg="#080C14")
    elif "OFF" in estado:
        canvas.itemconfig(glow_outer, fill="#0D111A", outline="")
        canvas.itemconfig(luz_circle, fill="#1A2233", outline="#0F1624")
        canvas.itemconfig(bat_symbol, fill="#2D384E", outline="#1E2638")
        label_status.config(text="BAT-SINAL: DESLIGADO", fg="#4A5A77")
        btn_toggle.config(text="💡 LIGAR BAT-SINAL", bg="#1E2A3A", fg="#80D8FF")
    elif estado == "SEM_DADOS":
        canvas.itemconfig(glow_outer, fill="#111")
        canvas.itemconfig(luz_circle, fill="#222", outline="#333")
        canvas.itemconfig(bat_symbol, fill="#444", outline="")
        label_status.config(text="Sem registros no banco", fg="#666")
        btn_toggle.config(text="⚡ LIGAR BAT-SINAL", bg="#1E2A3A", fg="#80D8FF")
    else:
        canvas.itemconfig(glow_outer, fill="#300")
        canvas.itemconfig(luz_circle, fill="#800", outline="#F00")
        canvas.itemconfig(bat_symbol, fill="#100", outline="")
        label_status.config(text="Erro de Conexão", fg="#F44")

    if timestamp and estado not in ["ERRO", "SEM_DADOS"]:
        label_time.config(text=f"Última atualização (Horário de Brasília):\n{timestamp}")
    elif estado == "ERRO":
        label_time.config(text=f"Detalhes: {timestamp}")

    # --- Lado Direito (Acionamentos 24h e Histórico) ---
    qtd_24h = get_acionamentos_24h()
    label_kpi_num.config(text=str(qtd_24h))

    # Atualização da tabela
    for item in tree.get_children():
        tree.delete(item)

    historico = get_historico_10()
    for point in historico:
        hora_formatada = formatar_horario_brasilia(point.get("time"), apenas_hora=True)
        msg = point.get("estado", "")
        tree.insert("", "end", values=(hora_formatada, msg))

    root.after(1000, update_ui)

# --- Janela Principal ---
root = tk.Tk()
root.title("GOTHAM CITY - PAINEL BAT-SINAL")
root.geometry("850x550")
root.resizable(False, False)
root.config(bg="#080C14")

# Estilização da Tabela Treeview
style = ttk.Style()
style.theme_use("default")
style.configure(
    "Treeview",
    background="#0F1624",
    foreground="#80D8FF",
    fieldbackground="#0F1624",
    rowheight=30,
    font=("Segoe UI", 10)
)
style.configure(
    "Treeview.Heading",
    background="#1A2233",
    foreground="#00E5FF",
    font=("Trebuchet MS", 10, "bold")
)
style.map("Treeview", background=[('selected', '#003366')])

# Divisão de Frames (Esquerda e Direita)
frame_esquerda = tk.Frame(root, bg="#080C14", width=400, height=550)
frame_esquerda.pack(side="left", fill="both", expand=True)

frame_direita = tk.Frame(root, bg="#080C14", width=450, height=550)
frame_direita.pack(side="right", fill="both", expand=True, padx=15, pady=10)

# --- PAINEL ESQUERDO ---
label_titulo = tk.Label(
    frame_esquerda, text="SISTEMA DE MONITORAMENTO DPGC", font=("Trebuchet MS", 11, "bold"),
    bg="#080C14", fg="#5A6D8C"
)
label_titulo.pack(pady=(15, 5))

canvas = tk.Canvas(frame_esquerda, width=280, height=240, bg="#080C14", highlightthickness=0)
canvas.pack(pady=5)

glow_outer = canvas.create_oval(15, 5, 265, 235, fill="#003366", outline="")
luz_circle = canvas.create_oval(30, 20, 250, 220, fill="#00E5FF", outline="#80D8FF", width=3)

bat_coords = [
    140, 103, 134, 89, 128, 102, 105, 96, 75, 90, 42, 110, 32, 139,
    55, 127, 75, 139, 96, 129, 116, 144, 128, 132, 140, 171, 152, 132,
    164, 144, 184, 129, 205, 139, 225, 127, 248, 139, 238, 110, 205, 90,
    175, 96, 152, 102, 146, 89
]
bat_symbol = canvas.create_polygon(bat_coords, fill="#080C14", outline="#002244", width=2)

label_status = tk.Label(
    frame_esquerda, text="CONECTANDO...", font=("Trebuchet MS", 15, "bold"),
    bg="#080C14", fg="#FFFFFF"
)
label_status.pack(pady=(5, 5))

btn_toggle = tk.Button(
    frame_esquerda,
    text="ALTERNAR BAT-SINAL",
    font=("Trebuchet MS", 11, "bold"),
    bg="#00E5FF",
    fg="#080C14",
    activebackground="#80D8FF",
    activeforeground="#080C14",
    bd=0,
    padx=20,
    pady=8,
    cursor="hand2",
    command=toggle_batsignal
)
btn_toggle.pack(pady=10)

label_time = tk.Label(
    frame_esquerda, text="", font=("Segoe UI", 9),
    bg="#080C14", fg="#4A5A77", justify="center"
)
label_time.pack(pady=5)

# --- PAINEL DIREITO ---
# Card KPI - Acionamentos nas Últimas 24h
frame_kpi = tk.Frame(frame_direita, bg="#0F1624", highlightbackground="#00E5FF", highlightthickness=1)
frame_kpi.pack(fill="x", pady=(15, 15), ipady=5)

label_kpi_titulo = tk.Label(
    frame_kpi, text="ACIONAMENTOS (ÚLTIMAS 24H)", font=("Trebuchet MS", 9, "bold"),
    bg="#0F1624", fg="#5A6D8C"
)
label_kpi_titulo.pack(pady=(5, 0))

label_kpi_num = tk.Label(
    frame_kpi, text="0", font=("Trebuchet MS", 26, "bold"),
    bg="#0F1624", fg="#00E5FF"
)
label_kpi_num.pack(pady=(0, 5))

# Tabela das últimas 10 mensagens
label_tabela_titulo = tk.Label(
    frame_direita, text="ÚLTIMAS 10 MENSAGENS", font=("Trebuchet MS", 10, "bold"),
    bg="#080C14", fg="#5A6D8C", anchor="w"
)
label_tabela_titulo.pack(fill="x", pady=(0, 5))

tree = ttk.Treeview(frame_direita, columns=("hora", "mensagem"), show="headings", height=10)
tree.heading("hora", text="Hora")
tree.heading("mensagem", text="Mensagem")
tree.column("hora", width=110, anchor="center")
tree.column("mensagem", width=250, anchor="center")  # Centralizado
tree.pack(fill="both", expand=True)

update_ui()
root.mainloop()