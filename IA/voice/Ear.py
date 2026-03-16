import os
import io
import requests
import asyncio 
import ctypes
import difflib 
import speech_recognition as sr
from faster_whisper import WhisperModel
from Speak import Mouth 

# --- 1. SILENCIADOR DE ERRORES ALSA/JACK ---
ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p)
def py_error_handler(filename, line, function, err, fmt): pass
c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
try:
    asound = ctypes.cdll.LoadLibrary('libasound.so.2')
    asound.snd_lib_error_set_handler(c_error_handler)
except:
    pass

os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = "hide"

class JarvisEarClient:
    def __init__(self, api_url):
        self.api_url = api_url
        self.model = WhisperModel("tiny", device="cpu", compute_type="int8")
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 900 
        self.recognizer.dynamic_energy_threshold = False
        self.device_index = 7 
        self.session = requests.Session()
        self.wake_word = "jarvis"

    def escuchar_microfono(self, t_out, p_limit):
        try:
            with sr.Microphone(device_index=self.device_index, sample_rate=16000) as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = self.recognizer.listen(source, timeout=t_out, phrase_time_limit=p_limit)
                return audio
        except:
            return None

    def procesar_texto(self, audio):
        if not audio: return ""
        try:
            wav_data = io.BytesIO(audio.get_wav_data())
            segments, _ = self.model.transcribe(wav_data, language="es")
            texto = " ".join([segment.text for segment in segments]).lower().strip()
            texto = texto.replace("!", "").replace("¡", "").replace(".", "").replace(",", "")
            if len(texto) > 2: 
                print(f"🔍 DEBUG (Whisper): '{texto}'")
                return texto
            return ""
        except:
            return ""

async def main():
    CLIENTE = JarvisEarClient(api_url="http://localhost:8000")
    VOZ = Mouth()
    print("🟢 [SISTEMA INICIADO]")

    while True:
        print("💤 Esperando activación...")
        loop = asyncio.get_event_loop()
        
        # Escuchar palabra de activación
        audio_act = await loop.run_in_executor(None, CLIENTE.escuchar_microfono, 5, 3)
        texto_act = await loop.run_in_executor(None, CLIENTE.procesar_texto, audio_act)
        
        similitud = difflib.SequenceMatcher(None, texto_act, CLIENTE.wake_word).ratio()
        
        if CLIENTE.wake_word in texto_act or similitud > 0.65:
            print(f"🚀 ACTIVADO (Match: {similitud:.2f})")
            
            # --- MODIFICACIÓN: Saludo de Jarvis ---
            await VOZ.speak("Dígame señor, le escucho.")
            
            # Escuchar la orden después del saludo
            print("👂 Escuchando instrucción...")
            audio_orden = await loop.run_in_executor(None, CLIENTE.escuchar_microfono, 7, 10)
            texto_orden = await loop.run_in_executor(None, CLIENTE.procesar_texto, audio_orden)
            
            if texto_orden:
                print(f"📡 Enviando al Backend: '{texto_orden}'")
                try:
                    resp = CLIENTE.session.post(f"{CLIENTE.api_url}/preguntar", json={"texto": texto_orden}, timeout=300)
                    data = resp.json()
                    if data and "respuesta" in data:
                        await VOZ.speak(data["respuesta"])
                except Exception as e:
                    print(f"❌ Error API: {e}")
        
        await asyncio.sleep(0.1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Jarvis fuera de línea.")