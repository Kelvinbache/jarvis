import os
import io
import requests
import speech_recognition as sr
from faster_whisper import WhisperModel
# ... (Tus imports de ctypes y el supresor de errores de ALSA se mantienen igual) ...

class JarvisEarClient:
    def __init__(self, api_url):
        self.api_url = api_url
        self.model = WhisperModel("base", device="cpu", compute_type="int8")
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone(device_index=8, sample_rate=44100)
        self.session = requests.Session() # Optimiza la conexión HTTP

    def listen_and_send(self):
        with self.microphone as source:
            print("\n🎤 >>> ESCUCHANDO (Modo Online)... ")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
            try:
                audio_data = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)
                wav_data = io.BytesIO(audio_data.get_wav_data())
                
                # Transcripción local
                segments, _ = self.model.transcribe(wav_data, language="es")
                texto = " ".join([segment.text for segment in segments]).strip()
                
                if texto:
                    print(f"📡 Enviando al servidor: '{texto}'")
                    # Enviar al backend de FastAPI
                    response = self.session.post(
                        f"{self.api_url}/preguntar",
                        json={"texto": texto},
                        timeout=30 # Tiempo de espera para que CrewAI responda
                    )
                    return response.json()
                
            except Exception as e:
                print(f"❌ Error: {e}")
                return None

# Uso del cliente
if __name__ == "__main__":
    # Aquí pones la IP de tu servidor si no es local
    # Ejemplo: http://192.168.1.15:8000
    CLIENTE = JarvisEarClient(api_url="http://localhost:8000")
    
    while True:
        resultado = CLIENTE.listen_and_send()
        if resultado:
            print(f"🤖 Jarvis responde: {resultado['respuesta']}")