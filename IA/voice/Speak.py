import os
import pygame
import asyncio
from gtts import gTTS # Cambiamos edge_tts por gTTS

class Mouth:
    def __init__(self):
        self.lang = "es"
        self.output_file = "response.mp3"

    async def speak(self, text):
        if not text or not str(text).strip():
            return

        clean_text = str(text).strip()
        print(f"🤖 JARVIS: {clean_text}")
        
        try:
            # 1. Generar audio con la herramienta de Google (Gratuita)
            # loop.run_in_executor para que no bloquee el sistema asíncrono
            loop = asyncio.get_event_loop()
            tts = gTTS(text=clean_text, lang=self.lang, slow=False)
            await loop.run_in_executor(None, tts.save, self.output_file)

            # 2. Reiniciar el mixer
            if pygame.mixer.get_init():
                pygame.mixer.quit()
            pygame.mixer.init(frequency=24000, size=-16, channels=2, buffer=512)
            
            # 3. Reproducción
            pygame.mixer.music.load(self.output_file)
            pygame.mixer.music.set_volume(1.0)
            pygame.mixer.music.play()

            while pygame.mixer.music.get_busy():
                await asyncio.sleep(0.1)
            
            # 4. Liberar hardware
            pygame.mixer.music.unload()
            pygame.mixer.quit() 

            if os.path.exists(self.output_file):
                os.remove(self.output_file)
                
        except Exception as e:
            print(f"❌ Error en Mouth (gTTS): {e}")