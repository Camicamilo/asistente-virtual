import requests
import json
import logging
import pyautogui

pyautogui.FAILSAFE = False

logger = logging.getLogger(__name__)

API_URL = "https://xke9ltd2ci.execute-api.us-east-1.amazonaws.com/chat"

def interceptar_comandos_locales(mensaje: str) -> dict | None:
    """
    Intercepta comandos locales (telemetría de hardware, consumo eléctrico en vatios,
    capturas de pantalla y control multimedia en Windows) antes de realizar la llamada a AWS API Gateway.
    """
    if not mensaje:
        return None
        
    msg = mensaje.lower().strip()
    
    # 1. Métricas generales de hardware (CPU, RAM, Batería completa)
    kw_hardware = [
        "cómo está el pc", "como esta el pc", "estado del pc", "hardware",
        "uso de ram", "uso de cpu", "batería", "bateria", "estado de la batería", "estado de la bateria"
    ]
    if any(k in msg for k in kw_hardware):
        try:
            import bot
            res_hw = bot.obtener_estado_hardware()
            return {
                "respuesta": res_hw,
                "accion": "telemetria_hardware",
                "parametro": "estado_hardware"
            }
        except Exception as e:
            logger.error(f"Error obteniendo telemetría de hardware: {e}")

    # 2. Consumo eléctrico en Vatios (DischargeRate root/wmi)
    kw_vatios = [
        "vatios", "watts", "cuántos vatios consume", "cuantos vatios consume",
        "consumo de energía", "consumo de energia", "consumo eléctrico", "consumo electrico"
    ]
    if any(k in msg for k in kw_vatios) or (msg == "consumo"):
        try:
            import bot
            res_watts = bot.obtener_consumo_vatios()
            return {
                "respuesta": f"⚡ Consumo Eléctrico Actual: {res_watts}",
                "accion": "telemetria_hardware",
                "parametro": "consumo_vatios"
            }
        except Exception as e:
            logger.error(f"Error obteniendo consumo de vatios: {e}")

    # 3. Captura de pantalla (screenshot)
    if "captura de pantalla" in msg or "screenshot" in msg:
        try:
            import bot
            res_cap = bot.captura_pantalla()
            return {
                "respuesta": res_cap,
                "accion": "captura_pantalla",
                "parametro": ""
            }
        except Exception as e:
            logger.error(f"Error realizando captura de pantalla: {e}")

    # 4. Multimedia: Subir volumen (volumeup)
    if any(k in msg for k in ["subir volumen", "sube el volumen", "subir el volumen", "mas volumen", "más volumen"]):
        try:
            pyautogui.press("volumeup")
            return {
                "respuesta": "Volumen subido.",
                "accion": "control_multimedia_local",
                "parametro": "volumeup"
            }
        except Exception as e:
            logger.error(f"Error ejecutando volumeup: {e}")

    # 5. Multimedia: Bajar volumen (volumedown)
    elif any(k in msg for k in ["bajar volumen", "baja el volumen", "bajar el volumen", "menos volumen"]):
        try:
            pyautogui.press("volumedown")
            return {
                "respuesta": "Volumen bajado.",
                "accion": "control_multimedia_local",
                "parametro": "volumedown"
            }
        except Exception as e:
            logger.error(f"Error ejecutando volumedown: {e}")

    # 6. Multimedia: Silenciar / Desilenciar (volumemute)
    elif any(k in msg for k in ["silenciar sistema", "silenciar", "silencio", "mute", "desilenciar"]):
        try:
            pyautogui.press("volumemute")
            return {
                "respuesta": "Sonido silenciado/activado.",
                "accion": "control_multimedia_local",
                "parametro": "volumemute"
            }
        except Exception as e:
            logger.error(f"Error ejecutando volumemute: {e}")

    # 7. Multimedia: Pausar / Reanudar música (playpause)
    elif msg in ["pausar", "pausa", "play", "pause", "playpause", "reanudar", "pausar musica", "pausar música", "pausa la musica", "pausa la música", "reanudar musica", "reanudar música"]:
        try:
            pyautogui.press("playpause")
            return {
                "respuesta": "Reproducción alternada (pausa/play).",
                "accion": "control_multimedia_local",
                "parametro": "playpause"
            }
        except Exception as e:
            logger.error(f"Error ejecutando playpause: {e}")

    # 8. Multimedia: Siguiente pista (nexttrack)
    elif any(k in msg for k in ["siguiente pista", "siguiente canción", "siguiente cancion", "siguiente tema", "nexttrack", "next track", "pasa cancion", "pasa canción"]):
        try:
            pyautogui.press("nexttrack")
            return {
                "respuesta": "Siguiente pista.",
                "accion": "control_multimedia_local",
                "parametro": "nexttrack"
            }
        except Exception as e:
            logger.error(f"Error ejecutando nexttrack: {e}")

    # 9. Multimedia: Anterior pista (prevtrack)
    elif any(k in msg for k in ["anterior pista", "anterior canción", "anterior cancion", "anterior tema", "prevtrack", "prev track", "canción anterior", "cancion anterior", "pista anterior"]):
        try:
            pyautogui.press("prevtrack")
            return {
                "respuesta": "Pista anterior.",
                "accion": "control_multimedia_local",
                "parametro": "prevtrack"
            }
        except Exception as e:
            logger.error(f"Error ejecutando prevtrack: {e}")

    return None


def enviar_mensaje_api(mensaje: str, timeout: int = 10) -> dict:
    """
    Envía un mensaje al backend Serverless en AWS API Gateway.
    Intercepta previamente los comandos de telemetría de hardware, consumo en vatios y control multimedia local.
    """
    if not mensaje or not mensaje.strip():
        return {
            "respuesta": "Por favor escribe o di algo.",
            "accion": "ninguna",
            "parametro": ""
        }
        
    # Interceptar comandos locales ANTES de hacer la llamada a AWS
    res_local = interceptar_comandos_locales(mensaje)
    if res_local:
        logger.info(f"Comando local interceptado: {res_local['parametro']}")
        return res_local

    # Si no es un comando local, consultar a AWS API Gateway
    payload = {"mensaje": mensaje.strip()}
    headers = {"Content-Type": "application/json"}
    
    try:
        response = requests.post(API_URL, json=payload, headers=headers, timeout=timeout)
        if response.status_code == 200:
            data = response.json()
            respuesta = data.get("respuesta", data.get("response", "Sin respuesta del servidor."))
            accion = data.get("accion", data.get("action", "ninguna"))
            parametro = data.get("parametro", data.get("parameter", data.get("detalles", "")))
            
            return {
                "respuesta": respuesta,
                "accion": accion,
                "parametro": parametro
            }
        else:
            logger.error(f"Error HTTP en API Gateway: {response.status_code} - {response.text}")
            return {
                "respuesta": f"Error en la respuesta del servidor (Código {response.status_code}).",
                "accion": "ninguna",
                "parametro": ""
            }
    except requests.exceptions.Timeout:
        logger.error("Timeout al conectar con AWS API Gateway")
        return {
            "respuesta": "El servidor en la nube no respondió a tiempo. Intenta de nuevo.",
            "accion": "ninguna",
            "parametro": ""
        }
    except requests.exceptions.RequestException as e:
        logger.error(f"Error de conexión con AWS API Gateway: {e}")
        return {
            "respuesta": "No se pudo conectar con el servidor en la nube. Revisa tu conexión a internet.",
            "accion": "ninguna",
            "parametro": ""
        }
    except Exception as e:
        logger.error(f"Error inesperado en api_client: {e}")
        return {
            "respuesta": f"Ocurrió un error inesperado al procesar la respuesta.",
            "accion": "ninguna",
            "parametro": ""
        }
