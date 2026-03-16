import os
import io
import ctypes
from dotenv import load_dotenv
from faster_whisper import WhisperModel

ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p)

def py_error_handler(filename, line, function, err, fmt):
    pass

c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
asound = ctypes.cdll.LoadLibrary('libasound.so.2')
asound.snd_lib_error_set_handler(c_error_handler)

import speech_recognition as sr

load_dotenv()


class Ear:
    def __init__(self):
        self.model = WhisperModel("base", device="cpu", compute_type="int8")     
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone(device_index=8, sample_rate=44100)

    def listen(self):
        with self.microphone as source:
            print("\n🎤 >>> JARVIS ESCUCHANDO...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            
            try:
                audio_data = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)
                print("✅ ¡Audio capturado! Transcribiendo...")
                
                wav_data = io.BytesIO(audio_data.get_wav_data())
                segments, _ = self.model.transcribe(wav_data, language="es", beam_size=5)
                texto = " ".join([segment.text for segment in segments])
                
                return texto.strip()
                
            except Exception as e:
                print(f"❌ Error en transcripción: {e}")
                return None

ear = Ear()

while True:
        orden = ear.listen()   
        if orden:
            print(f"🔹 Has dicho: {orden}")
          