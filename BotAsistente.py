# gui.py - VERSIÓN FINAL COMPLETA
import sys
import os
import threading
import keyboard
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QPushButton,
    QTextEdit, QLabel, QVBoxLayout, QWidget, QHBoxLayout, QScrollArea, QLineEdit
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QPixmap, QIcon
from bot import obtener_respuesta, hablar, escuchar, cleanup
import logging

logger = logging.getLogger(__name__)

class AudioWorker(QThread):
    """Worker mejorado para audio con mejor manejo de errores"""
    
    # Señales
    texto_reconocido = pyqtSignal(str)
    respuesta_lista = pyqtSignal(str)
    error_audio = pyqtSignal(str)
    cambiar_estado = pyqtSignal(str)
    cambiar_avatar_signal = pyqtSignal(str)
    cerrar_app = pyqtSignal()
    toggle_manual_signal = pyqtSignal()
    
    def run(self):
        """Ejecuta el procesamiento de audio en el hilo separado"""
        try:
            # Escuchar audio
            texto_usuario = escuchar()
            
            if texto_usuario and texto_usuario != "Error de conexión.":
                self.texto_reconocido.emit(texto_usuario)
                
                # Verificar comando manual
                if "manual" in texto_usuario.lower():
                    self.toggle_manual_signal.emit()
                    self.respuesta_lista.emit("Manual de comandos activado/desactivado.")
                    return
                
                # Verificar comando de salida
                if any(cmd in texto_usuario.lower() for cmd in ["salir", "terminar"]):
                    self.respuesta_lista.emit("Hasta pronto.")
                    self.cambiar_avatar_signal.emit("hablando")
                    hablar("Hasta pronto.")
                    self.cambiar_avatar_signal.emit("normal")
                    self.cerrar_app.emit()
                    return
                
                # Obtener respuesta
                respuesta = obtener_respuesta(texto_usuario)
                
                if respuesta and respuesta != "salir":
                    self.respuesta_lista.emit(respuesta)
                    self.cambiar_avatar_signal.emit("hablando")
                    hablar(respuesta)
                    self.cambiar_avatar_signal.emit("normal")
                    
            elif texto_usuario == "Error de conexión.":
                self.error_audio.emit("Error de conexión al reconocimiento de voz.")
            else:
                self.error_audio.emit("No se pudo reconocer el audio.")
                
        except Exception as e:
            logger.error(f"Error en AudioWorker: {e}")
            import traceback
            traceback.print_exc()
            self.error_audio.emit(f"Error interno: {str(e)}")


class ResponseWorker(QThread):
    """Worker separado para procesar respuestas de texto"""
    
    respuesta_lista = pyqtSignal(str)
    cambiar_avatar_signal = pyqtSignal(str)
    cerrar_app = pyqtSignal()
    error_respuesta = pyqtSignal(str)
    
    def __init__(self, texto):
        super().__init__()
        self.texto = texto
    
    def run(self):
        try:
            # Verificar comando de salida
            if any(cmd in self.texto.lower() for cmd in ["salir", "terminar"]):
                self.respuesta_lista.emit("Hasta pronto.")
                self.cambiar_avatar_signal.emit("hablando")
                hablar("Hasta pronto.")
                self.cambiar_avatar_signal.emit("normal")
                self.cerrar_app.emit()
                return
            
            # Obtener respuesta
            respuesta = obtener_respuesta(self.texto)
            
            if respuesta:
                self.respuesta_lista.emit(respuesta)
                self.cambiar_avatar_signal.emit("hablando")
                hablar(respuesta)
                self.cambiar_avatar_signal.emit("normal")
            else:
                self.error_respuesta.emit("No se pudo procesar la solicitud.")
                
        except Exception as e:
            logger.error(f"Error en ResponseWorker: {e}")
            self.error_respuesta.emit(f"Error procesando respuesta: {str(e)}")


class BotAsistente(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🤖 Asistente Virtual")
        self.setGeometry(200, 200, 600, 500)
        self.setWindowIcon(QIcon("icon.png"))
        self.manual_visible = False
        
        # Workers
        self.audio_worker = None
        self.response_worker = None
        
        # Timer para timeout de operaciones
        self.timeout_timer = QTimer()
        self.timeout_timer.setSingleShot(True)
        self.timeout_timer.timeout.connect(self.on_timeout)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: #121212;
            }
            QLabel {
                color: #FFFFFF;
                font-size: 16px;
                margin: 10px;
                padding: 5px;
            }
            QTextEdit {
                background-color: #1e1e1e;
                border: 1px solid #3a3a3a;
                border-radius: 10px;
                padding: 10px;
                color: #f5f5f5;
                font-family: 'Segoe UI';
                font-size: 14px;
            }
            QPushButton {
                background-color: #03DAC6;
                color: #000000;
                border: none;
                padding: 10px 15px;
                border-radius: 10px;
                font-size: 15px;
                font-weight: bold;
                transition: background-color 0.3s;
            }
            QPushButton:hover {
                background-color: #018786;
                color: white;
            }
            QPushButton:pressed {
                background-color: #00c4b4;
                padding-left: 12px;
                padding-top: 12px;
            }
            QPushButton:disabled {
                background-color: #555555;
                color: #888888;
            }
            QScrollArea {
                background-color: #1e1e1e;
                border: 2px solid #03DAC6;
                border-radius: 10px;
            }
            QLineEdit {
                background-color: #2a2a2a;
                border: 2px solid #3a3a3a;
                border-radius: 8px;
                padding: 8px;
                color: #FFFFFF;
                font-size: 14px;
            }
            QLineEdit:focus {
                border-color: #03DAC6;
            }
            #manual {
                background-color: #1e1e1e;
                color: #FFFFFF;
                padding: 15px;
                font-size: 12px;
                line-height: 1.4;
            }
            #status_error {
                color: #FF6B6B;
                background-color: #2a1a1a;
                border-left: 4px solid #FF6B6B;
                padding: 8px;
                border-radius: 4px;
            }
            #status_success {
                color: #4ECDC4;
                background-color: #1a2a2a;
                border-left: 4px solid #4ECDC4;
                padding: 8px;
                border-radius: 4px;
            }
        """)

        self.initUI()
        
        # Conectar cleanup al cerrar
        self.destroyed.connect(cleanup)

    def on_timeout(self):
        """Maneja timeout de operaciones"""
        self.label.setText("⏰ Operación cancelada por timeout")
        self.btn_escuchar.setEnabled(True)

    def initUI(self):
        fuente = QFont("Segoe UI", 11)

        layout_principal = QHBoxLayout()
        panel_izquierdo = QVBoxLayout()
        
        self.avatar = QLabel()
        self.avatar.setAlignment(Qt.AlignCenter)
        self.cambiar_avatar("normal")

        self.label = QLabel("🎤 Bienvenido. Pulsa el botón para hablar.")
        self.label.setFont(fuente)
        self.label.setAlignment(Qt.AlignCenter)

        # Status bar para mostrar errores/info
        self.status_label = QLabel("")
        self.status_label.setFont(QFont("Segoe UI", 10))
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.hide()

        self.chat_area = QTextEdit()
        self.chat_area.setFont(fuente)
        self.chat_area.setReadOnly(True)
 
        # Campo de entrada para chat escrito
        entrada_layout = QHBoxLayout()
        self.input_chat = QLineEdit()
        self.input_chat.setFont(fuente)
        self.input_chat.setPlaceholderText("✍️ Escribe tu mensaje aquí...")
        self.input_chat.returnPressed.connect(self.procesar_texto)

        self.btn_enviar = QPushButton("Enviar")
        self.btn_enviar.setFont(fuente)
        self.btn_enviar.clicked.connect(self.procesar_texto)
        
        entrada_layout.addWidget(self.input_chat)
        entrada_layout.addWidget(self.btn_enviar)
        
        # Botones
        layout_botones = QHBoxLayout()
        self.btn_escuchar = QPushButton("🎤 Escuchar")
        self.btn_escuchar.setFont(fuente)
        self.btn_escuchar.clicked.connect(self.procesar_audio)

        self.btn_manual = QPushButton("📖 Manual")
        self.btn_manual.setFont(fuente)
        self.btn_manual.clicked.connect(self.toggle_manual)
        
        layout_botones.addWidget(self.btn_escuchar)
        layout_botones.addWidget(self.btn_manual)
        
        panel_izquierdo.addWidget(self.avatar)
        panel_izquierdo.addWidget(self.label)
        panel_izquierdo.addWidget(self.status_label)
        panel_izquierdo.addWidget(self.chat_area)
        panel_izquierdo.addLayout(entrada_layout) 
        panel_izquierdo.addLayout(layout_botones)

        # Manual
        self.manual_scroll = QScrollArea()
        self.manual_content = QLabel()
        self.manual_content.setObjectName("manual")
        self.manual_content.setAlignment(Qt.AlignTop)
        self.manual_content.setWordWrap(True)
        self.manual_content.setText(self.obtener_texto_manual())

        self.manual_scroll.setWidget(self.manual_content)
        self.manual_scroll.setWidgetResizable(True)
        self.manual_scroll.setFixedWidth(400)
        self.manual_scroll.hide()

        widget_izquierdo = QWidget()
        widget_izquierdo.setLayout(panel_izquierdo)
        
        layout_principal.addWidget(widget_izquierdo)
        layout_principal.addWidget(self.manual_scroll)
        
        contenedor = QWidget()
        contenedor.setLayout(layout_principal)
        self.setCentralWidget(contenedor)

    def obtener_texto_manual(self):
        return """
<div style='color: #03DAC6; font-size: 16px; font-weight: bold; margin-bottom: 15px;'>
📖 MANUAL DE COMANDOS
</div>

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🕐 FECHA Y HORA
</div>
• "¿Qué hora es?" / "Hora"
• "¿Qué día es?" / "Fecha"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🌤️ CLIMA
</div>
• "Clima en [ciudad]"
  Ejemplo: "Clima en Madrid"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🔍 BÚSQUEDAS
</div>
• "Busca en internet [término]"
• "Wikipedia [tema]"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🚀 ABRIR APLICACIONES
</div>
• "Abre Chrome"
• "Abre Brave"
• "Abre Visual" (Visual Studio Code)
• "Abre explorador"
• "Abre WhatsApp"
• "Abre Instagram"
• "Abre correo"
• "Configuración"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🎵 ENTRETENIMIENTO
</div>
• "Reproduce [canción/artista]"
• "Pausa la música"
• "Reanudar música"
• "Chiste"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🔊 CONTROL DE AUDIO
</div>
• "Sube el volumen"
• "Baja el volumen"
• "Silencia el sistema"
• "Activar volumen"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🌐 TRADUCCIONES
</div>
• "Traduce [texto] a [idioma]"
  Ejemplo: "Traduce hola a inglés"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
💻 SISTEMA
</div>
• "Uso del sistema"
• "Temperatura CPU"
• "IP local"
• "Captura de pantalla"
• "Bloquea el equipo"
• "Apaga el sistema"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
📝 NOTAS
</div>
• "Crear nota [contenido]"
• "Lee mis notas"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🤖 CONVERSACIÓN
</div>
• "¿Cómo estás?"
• "¿Qué haces?"
• "¿Qué opinas de...?"
• "Dime un hecho curioso"

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
ℹ️ AYUDA
</div>
• "¿Qué puedes hacer?"
• "Manual" - Mostrar/ocultar este manual

<div style='color: #FFD700; font-size: 14px; font-weight: bold; margin-top: 15px;'>
🚪 SALIR
</div>
• "Salir" / "Terminar"

<div style='color: #FF6B6B; font-size: 12px; margin-top: 20px; padding: 10px; background-color: #2a2a2a; border-radius: 5px;'>
💡 CONSEJO: Puedes usar Ctrl+B como atajo para activar el micrófono desde cualquier lugar.
</div>
        """
        
    def toggle_manual(self):
        if self.manual_visible:
            self.manual_scroll.hide()
            self.btn_manual.setText("📖 Manual")  
            self.resize(600, 500)
            self.manual_visible = False
        else:
            self.manual_scroll.show()
            self.btn_manual.setText("❌ Cerrar Manual")
            self.resize(1000, 600)
            self.manual_visible = True
            
    def cambiar_avatar(self, estado):
        base_dir = os.path.dirname(os.path.abspath(__file__))
        rutas = {
            "normal": os.path.join(base_dir, "avatar_normal.png"),
            "hablando": os.path.join(base_dir, "avatar_hablando.png")
        }
        ruta = rutas.get(estado, rutas["normal"])

        pixmap = QPixmap(ruta)
        if not pixmap.isNull():
            self.avatar.setPixmap(pixmap.scaled(400, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            # Mostrar avatar de texto si no encuentra la imagen
            texto_avatar = "🤖" if estado == "normal" else "🗣️"
            self.avatar.setText(f'<div style="font-size: 100px;">{texto_avatar}</div>')

    def mostrar_status(self, mensaje, tipo="info"):
        """Muestra mensaje de status temporal"""
        if tipo == "error":
            self.status_label.setObjectName("status_error")
        else:
            self.status_label.setObjectName("status_success")
        
        self.status_label.setText(mensaje)
        self.status_label.show()
        
        # Ocultar después de 3 segundos
        QTimer.singleShot(3000, self.status_label.hide)

    def procesar_texto(self):
        texto_usuario = self.input_chat.text().strip()
        if not texto_usuario:
            return
        
        self.input_chat.clear()
        self.input_chat.setEnabled(False)
        self.btn_enviar.setEnabled(False)

        # Mostrar lo que escribió el usuario
        self.chat_area.append(f"🧑 Tú: {texto_usuario}")

        # Crear worker para procesar respuesta
        self.response_worker = ResponseWorker(texto_usuario)
        
        # Conectar señales
        self.response_worker.respuesta_lista.connect(self.on_respuesta_lista)
        self.response_worker.cambiar_avatar_signal.connect(self.cambiar_avatar)
        self.response_worker.cerrar_app.connect(self.close)
        self.response_worker.error_respuesta.connect(self.on_error_respuesta)
        self.response_worker.finished.connect(self.on_texto_finished)
        
        # Iniciar worker
        self.response_worker.start()
        
        # Iniciar timeout (15 segundos para texto)
        self.timeout_timer.start(15000)

    def procesar_audio(self):
        """Inicia el procesamiento de audio usando QThread"""
        
        # Evitar múltiples hilos simultáneos
        if self.audio_worker and self.audio_worker.isRunning():
            return
            
        self.label.setText("🎧 Escuchando...")
        self.btn_escuchar.setEnabled(False)
        
        # Crear y configurar el worker
        self.audio_worker = AudioWorker()
        
        # Conectar señales con slots
        self.audio_worker.texto_reconocido.connect(self.on_texto_reconocido)
        self.audio_worker.respuesta_lista.connect(self.on_respuesta_lista)
        self.audio_worker.error_audio.connect(self.on_error_audio)
        self.audio_worker.cambiar_avatar_signal.connect(self.cambiar_avatar)
        self.audio_worker.cerrar_app.connect(self.close)
        self.audio_worker.toggle_manual_signal.connect(self.toggle_manual)
        self.audio_worker.finished.connect(self.on_audio_finished)
        
        # Iniciar el hilo
        self.audio_worker.start()
        
        # Iniciar timeout (30 segundos para audio)
        self.timeout_timer.start(30000)

    def on_texto_reconocido(self, texto):
        """Se ejecuta cuando se reconoce texto"""
        self.chat_area.append(f"🧑 Tú: {texto}")

    def on_respuesta_lista(self, respuesta):
        """Se ejecuta cuando la respuesta está lista"""
        self.chat_area.append(f"🤖 Bot: {respuesta}\n")

    def on_error_audio(self, mensaje):
        """Se ejecuta cuando hay error de audio"""
        self.chat_area.append(f"❌ {mensaje}")
        self.mostrar_status(mensaje, "error")

    def on_error_respuesta(self, mensaje):
        """Se ejecuta cuando hay error de respuesta"""
        self.chat_area.append(f"❌ {mensaje}")
        self.mostrar_status(mensaje, "error")

    def on_audio_finished(self):
        """Se ejecuta cuando termina el procesamiento de audio"""
        self.label.setText("🎤 Pulsa el botón para hablar.")
        self.btn_escuchar.setEnabled(True)
        self.timeout_timer.stop()

    def on_texto_finished(self):
        """Se ejecuta cuando termina el procesamiento de texto"""
        self.input_chat.setEnabled(True)
        self.btn_enviar.setEnabled(True)
        self.timeout_timer.stop()

    def closeEvent(self, event):
        """Maneja el cierre de la aplicación"""
        try:
            # Terminar workers si están corriendo
            if self.audio_worker and self.audio_worker.isRunning():
                self.audio_worker.terminate()
                self.audio_worker.wait(1000)  # Wait max 1 second
            
            if self.response_worker and self.response_worker.isRunning():
                self.response_worker.terminate()
                self.response_worker.wait(1000)
            
            # Limpiar recursos
            cleanup()
            
        except Exception as e:
            logger.error(f"Error al cerrar aplicación: {e}")
        
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ventana = BotAsistente()
    ventana.show()
    
    # Registrar hotkey global
    try:
        keyboard.add_hotkey("ctrl+b", lambda: ventana.btn_escuchar.click())
    except Exception as e:
        logger.error(f"Error registrando hotkey: {e}")

    sys.exit(app.exec_())