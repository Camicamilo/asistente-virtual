# bot.py - VERSIÓN SERVERLESS AWS + CONTROL OS LOCAL
import os
import sys
import json
import datetime
import random
import time
import logging
import subprocess
import webbrowser
import tempfile
import asyncio
import io
import traceback
import edge_tts
import pyttsx3
import speech_recognition as sr
import pyautogui
import psutil
import pygame

pyautogui.FAILSAFE = False
import pygetwindow as gw
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
import pythoncom
from dotenv import load_dotenv

# Importar cliente HTTP para el backend en AWS
from api_client import enviar_mensaje_api

# Configuración de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configurar encoding UTF-8 para consola en Windows
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Cargar variables de entorno
load_dotenv()

# Inicializar pygame mixer para sonidos
try:
    pygame.mixer.init()
except Exception as e:
    logger.warning(f"No se pudo inicializar pygame mixer: {e}")


# Voz por defecto para Edge-TTS
VOICE_TTS = "es-CO-GonzaloNeural"

# Rutas de navegadores locales
chrome_path = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
brave_path = "C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe"

if os.path.exists(chrome_path):
    webbrowser.register('chrome', None, webbrowser.BackgroundBrowser(chrome_path))
if os.path.exists(brave_path):
    webbrowser.register('brave', None, webbrowser.BackgroundBrowser(brave_path))


async def _generar_audio_edge(texto: str, output_file: str):
    communicate = edge_tts.Communicate(texto, VOICE_TTS)
    await communicate.save(output_file)


def hablar(texto: str):
    """Función de reproducción por voz (TTS) usando Edge-TTS neuronal y Pygame mixer"""
    if not texto:
        return
    print(f"🗣️ {texto}")
    temp_mp3_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_mp3:
            temp_mp3_path = temp_mp3.name

        try:
            asyncio.run(_generar_audio_edge(texto, temp_mp3_path))
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_generar_audio_edge(texto, temp_mp3_path))
            finally:
                loop.close()

        if not pygame.mixer.get_init():
            pygame.mixer.init()

        pygame.mixer.music.load(temp_mp3_path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
    except Exception as e:
        logger.error(f"Error en TTS: {e}")
        print(f">> El texto sería: {texto}")
    finally:
        if temp_mp3_path and os.path.exists(temp_mp3_path):
            try:
                os.remove(temp_mp3_path)
            except Exception as e:
                logger.warning(f"No se pudo eliminar archivo audio temporal: {e}")


def escuchar():
    """Función de reconocimiento de voz local (STT) optimizada con speech_recognition"""
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 0.6  # Pausa corta para respuesta rápida
    recognizer.non_speaking_duration = 0.4
    recognizer.energy_threshold = 300
    recognizer.dynamic_energy_threshold = True

    try:
        with sr.Microphone() as source:
            print("Ajustando ruido ambiente...")
            recognizer.adjust_for_ambient_noise(source, duration=0.3)
            print("🎤 Escuchando...")
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)

        print("Transcribiendo...")
        texto = recognizer.recognize_google(audio, language="es-ES")
        print(f"Usuario dijo: {texto}")
        return texto
    except sr.WaitTimeoutError:
        print("Tiempo de espera agotado.")
        return None
    except sr.UnknownValueError:
        print("No se entendió el audio.")
        return None
    except Exception as e:
        print(f"Error en reconocimiento: {e}")
        return None







def abrir_aplicacion_local(app_nombre: str) -> str:
    """Abre aplicaciones instaladas localmente en el sistema operativo"""
    app = app_nombre.lower().strip()
    
    # Rutas por defecto
    user_home = os.path.expanduser("~")
    vscode_path = os.path.join(user_home, "AppData\\Roaming\\Microsoft\\Windows\\Start Menu\\Programs\\Visual Studio Code\\Visual Studio Code.lnk")

    apps = {
        "chrome": lambda: os.startfile("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe") if os.path.exists("C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe") else webbrowser.open("https://www.google.com"),
        "brave": lambda: os.startfile("C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe") if os.path.exists("C:\\Program Files\\BraveSoftware\\Brave-Browser\\Application\\brave.exe") else webbrowser.open("https://www.google.com"),
        "visual": lambda: os.startfile(vscode_path) if os.path.exists(vscode_path) else os.system("code"),
        "code": lambda: os.system("code"),
        "explorador": lambda: os.startfile("C:\\"),
        "whatsapp": lambda: webbrowser.open("https://web.whatsapp.com"),
        "instagram": lambda: webbrowser.open("https://www.instagram.com"),
        "correo": lambda: webbrowser.open("https://mail.google.com")
    }

    # Coincidencias parciales o directas
    for clave, accion_func in apps.items():
        if clave in app:
            try:
                accion_func()
                return f"Abriendo {clave}."
            except Exception as e:
                logger.error(f"Error al abrir {clave}: {e}")
                return f"No se pudo abrir {clave}."

    # Intentar ejecutar con el shell del sistema como fallback
    try:
        os.system(f"start {app}")
        return f"Intentando abrir {app}."
    except Exception as e:
        logger.error(f"Error al abrir {app}: {e}")
        return f"No reconozco la aplicación {app}."


def reproducir_musica_local(cancion: str) -> str:
    """Busca y reproduce una canción en YouTube usando el navegador predeterminado"""
    if not cancion:
        cancion = "música"
    query = cancion.strip()
    url = f"https://www.youtube.com/results?search_query={query}"
    webbrowser.open(url)
    return f"Reproduciendo {query} en YouTube."


def captura_pantalla() -> str:
    """Toma una captura de pantalla y la guarda en la carpeta local"""
    try:
        nombre = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        pyautogui.screenshot().save(nombre)
        return f"Captura de pantalla guardada como {nombre}."
    except Exception as e:
        logger.error(f"Error al capturar pantalla: {e}")
        return "No se pudo realizar la captura de pantalla."


def subir_volumen() -> str:
    """Sube el volumen del sistema usando la tecla multimedia volumeup"""
    try:
        pyautogui.press("volumeup")
        return "Volumen subido."
    except Exception as e:
        logger.error(f"Error al subir volumen: {e}")
        return "No se pudo subir el volumen."


def bajar_volumen() -> str:
    """Baja el volumen del sistema usando la tecla multimedia volumedown"""
    try:
        pyautogui.press("volumedown")
        return "Volumen bajado."
    except Exception as e:
        logger.error(f"Error al bajar volumen: {e}")
        return "No se pudo bajar el volumen."


def silenciar_sistema() -> str:
    """Silencia o activa el sonido del sistema usando la tecla multimedia volumemute"""
    try:
        pyautogui.press("volumemute")
        return "Sonido silenciado/activado."
    except Exception as e:
        logger.error(f"Error al silenciar sistema: {e}")
        return "No se pudo silenciar el sistema."


def pausar_reproducir_musica() -> str:
    """Pausa o reanuda la reproducción multimedia usando la tecla playpause"""
    try:
        pyautogui.press("playpause")
        return "Reproducción alternada (pausa/play)."
    except Exception as e:
        logger.error(f"Error en playpause: {e}")
        return "No se pudo controlar la reproducción."


def siguiente_pista() -> str:
    """Avanza a la siguiente pista de audio/video usando la tecla nexttrack"""
    try:
        pyautogui.press("nexttrack")
        return "Siguiente pista."
    except Exception as e:
        logger.error(f"Error en nexttrack: {e}")
        return "No se pudo pasar a la siguiente pista."


def anterior_pista() -> str:
    """Vuelve a la pista anterior de audio/video usando la tecla prevtrack"""
    try:
        pyautogui.press("prevtrack")
        return "Pista anterior."
    except Exception as e:
        logger.error(f"Error en prevtrack: {e}")
        return "No se pudo volver a la pista anterior."


def obtener_consumo_vatios() -> str:
    """
    Consulta mediante PowerShell la propiedad DischargeRate de BatteryStatus
    en el espacio de nombres root/wmi y convierte de miliwatts a Watts (W = mW / 1000).
    """
    try:
        cmd = [
            'powershell', '-Command',
            'Get-WmiObject -Namespace root/wmi -Class BatteryStatus | Select-Object Charging, Discharging, DischargeRate | ConvertTo-Json'
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if res.returncode == 0 and res.stdout.strip():
            try:
                data = json.loads(res.stdout.strip())
                if isinstance(data, list) and len(data) > 0:
                    data = data[0]
                
                rate_mw = data.get('DischargeRate', 0) or 0
                charging = data.get('Charging', False)
                
                if rate_mw > 0:
                    watts = round(rate_mw / 1000.0, 2)
                    return f"{watts} W ({rate_mw} mW)."
                elif charging:
                    return "0 W (Equipo conectado a la corriente AC, cargando batería)."
                else:
                    return "0 W (Equipo conectado a la corriente eléctrica)."
            except Exception as e:
                logger.error(f"Error parseando JSON de BatteryStatus: {e}")
        
        return "Conectado a la corriente eléctrica o batería sin descarga activa."
    except Exception as e:
        logger.error(f"Error obteniendo consumo en vatios: {e}")
        return "No se pudo consultar el consumo en vatios."


def obtener_estado_hardware() -> str:
    """
    Monitoreo completo del sistema usando psutil:
    - Uso actual de CPU (%)
    - Uso de RAM (GB en uso, GB totales y porcentaje)
    - Estado de batería (%, conexión a CA y tasa de descarga en vatios si aplica)
    """
    try:
        cpu_usage = psutil.cpu_percent(interval=0.5)
        mem = psutil.virtual_memory()
        used_gb = round(mem.used / (1024**3), 2)
        total_gb = round(mem.total / (1024**3), 2)
        ram_percent = mem.percent
        
        batt = psutil.sensors_battery()
        if batt:
            batt_pct = batt.percent
            plugged_str = "Sí (Conectado a AC)" if batt.power_plugged else "No (Uso de Batería)"
            consumo_str = obtener_consumo_vatios()
            batt_info = f"Batería: {batt_pct}% | Corriente AC: {plugged_str} | Consumo: {consumo_str}"
        else:
            batt_info = "Batería: No detectada (Equipo de escritorio)"
            
        return (
            f"📊 Estado y Telemetría del Hardware:\n"
            f"• USO DE CPU: {cpu_usage}%\n"
            f"• USO DE RAM: {used_gb} GB / {total_gb} GB ({ram_percent}% en uso)\n"
            f"• {batt_info}"
        )
    except Exception as e:
        logger.error(f"Error obteniendo estado del hardware: {e}")
        return "Error al consultar las métricas de hardware."


def obtener_lista_comandos() -> str:
    """Devuelve la lista de comandos disponibles"""
    return """
🤖 COMANDOS DISPONIBLES (CONECTADO A BACKEND AWS SERVERLESS):

📅 FECHA Y HORA / CONSULTAS GENERALES:
• Preguntas generales procesadas con AWS Bedrock en la nube.
• DynamoDB para persistencia de contexto.

🚀 APLICACIONES LOCALES:
• "Abre Chrome / Brave / Visual Studio / Explorador"
• "Abre WhatsApp / Instagram / Correo"

🎵 ENTRETENIMIENTO:
• "Reproduce [canción]"
• "Pausa/reanudar música"

🔊 AUDIO Y SISTEMA LOCAL:
• "Sube/baja el volumen"
• "Silencia el sistema" / "Activar volumen"
• "Captura de pantalla"
• "Uso del sistema"
• "IP local"

❓ AYUDA:
• "Manual" / "Ayuda"
• "Salir" / "Terminar"
"""


def obtener_respuesta(mensaje: str) -> str:
    """
    Función principal llamada por la GUI.
    Consulta el backend en AWS API Gateway y ejecuta las acciones locales si corresponde.
    """
    if not mensaje:
        return "Por favor ingresa un mensaje."
        
    mensaje_clean = mensaje.lower().strip()
    
    # 1. Comando de salida
    if any(cmd == mensaje_clean for cmd in ["salir", "terminar"]):
        return "salir"
        
    # 2. Consultar al backend Serverless en AWS
    res_api = enviar_mensaje_api(mensaje)
    text_respuesta = res_api.get("respuesta", "")
    accion = res_api.get("accion", "ninguna")
    parametro = res_api.get("parametro", "")

    # 3. Ejecutar acciones locales si las devuelve el backend
    if accion == "abrir_app":
        app_target = parametro if parametro else mensaje_clean.replace("abre", "").strip()
        abrir_aplicacion_local(app_target)
    elif accion == "reproducir_musica":
        song_target = parametro if parametro else mensaje_clean.replace("reproduce", "").strip()
        reproducir_musica_local(song_target)
        
    # 4. Fallbacks de comandos de control local (OS local) si la intención es directa
    if "captura de pantalla" in mensaje_clean or "screenshot" in mensaje_clean:
        captura_pantalla()
    elif "sube el volumen" in mensaje_clean or "subir volumen" in mensaje_clean:
        subir_volumen()
    elif "baja el volumen" in mensaje_clean or "bajar volumen" in mensaje_clean:
        bajar_volumen()
    elif "silencia el sistema" in mensaje_clean or "silencio" in mensaje_clean:
        silenciar_sistema()
    elif "pausa la música" in mensaje_clean or "detén la música" in mensaje_clean or "reanudar música" in mensaje_clean or "pausar" in mensaje_clean:
        pausar_reproducir_musica()
    elif "siguiente" in mensaje_clean or "next" in mensaje_clean:
        siguiente_pista()
    elif "anterior" in mensaje_clean or "prev" in mensaje_clean:
        anterior_pista()
    elif "uso del sistema" in mensaje_clean or "estado del sistema" in mensaje_clean:
        uso_cpu = psutil.cpu_percent(interval=0.5)
        uso_memoria = psutil.virtual_memory().percent
        text_respuesta += f"\n[OS Info] CPU: {uso_cpu}% | Memoria: {uso_memoria}%"
    elif "ip local" in mensaje_clean:
        import socket
        try:
            ip = socket.gethostbyname(socket.gethostname())
            text_respuesta += f"\n[OS Info] Tu dirección IP local es {ip}"
        except Exception:
            pass

    return text_respuesta


def cleanup():
    """Limpia recursos al cerrar"""
    logger.info("Recursos limpiados correctamente")

import atexit
atexit.register(cleanup)