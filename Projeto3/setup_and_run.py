import os
import platform
import subprocess
import sys
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / "venv"
DEPENDENCIAS = ["influxdb", "paho-mqtt"]
SCRIPT_BACKEND = BASE_DIR / "script.py"
SCRIPT_UI = BASE_DIR / "ui.py"


def detectar_sistema():
    sistema = platform.system()
    print(f"[INFO] Sistema operacional detectado: {sistema} ({platform.release()})")
    return sistema


def obter_executaveis_venv(sistema):
    if sistema == "Windows":
        python_venv = VENV_DIR / "Scripts" / "python.exe"
        pip_venv = VENV_DIR / "Scripts" / "pip.exe"
    else:  # Linux / macOS
        python_venv = VENV_DIR / "bin" / "python"
        pip_venv = VENV_DIR / "bin" / "pip"
    return python_venv, pip_venv


def criar_venv():
    if not VENV_DIR.exists():
        print(f"[INFO] Criando ambiente virtual em: {VENV_DIR}...")
        subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
        print("[OK] Ambiente virtual criado com sucesso.")
    else:
        print("[INFO] Ambiente virtual já existe. Pulando criação.")


def instalar_dependencias(python_venv):
    print("[INFO] Atualizando pip e instalando dependências...")
    subprocess.run(
        [str(python_venv), "-m", "pip", "install", "--upgrade", "pip"],
        check=True
    )
    subprocess.run(
        [str(python_venv), "-m", "pip", "install", *DEPENDENCIAS],
        check=True
    )
    print(f"[OK] Dependências instaladas: {', '.join(DEPENDENCIAS)}")


def verificar_arquivos():
    for arquivo in (SCRIPT_BACKEND, SCRIPT_UI):
        if not arquivo.exists():
            raise FileNotFoundError(f"Arquivo não encontrado: {arquivo}")


def executar_scripts(python_venv):
    print(f"[INFO] Iniciando {SCRIPT_BACKEND.name} em segundo plano...")
    proc_backend = subprocess.Popen([str(python_venv), str(SCRIPT_BACKEND)])

    time.sleep(2)

    print(f"[INFO] Iniciando interface gráfica ({SCRIPT_UI.name})...")
    proc_ui = subprocess.Popen([str(python_venv), str(SCRIPT_UI)])

    try:
        proc_ui.wait()
    except KeyboardInterrupt:
        print("\n[INFO] Interrupção manual detectada.")
    finally:
        print("[INFO] Encerrando processos...")
        if proc_ui.poll() is None:
            proc_ui.terminate()
        if proc_backend.poll() is None:
            proc_backend.terminate()
            proc_backend.wait()
        print("[OK] Todos os processos foram finalizados.")


def main():
    try:
        verificar_arquivos()
        sistema = detectar_sistema()
        criar_venv()
        python_venv, _ = obter_executaveis_venv(sistema)
        instalar_dependencias(python_venv)
        executar_scripts(python_venv)
    except subprocess.CalledProcessError as e:
        print(f"[ERRO] Falha ao executar comando do sistema: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[ERRO] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()