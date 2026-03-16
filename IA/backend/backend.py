import os
import sys
import uvicorn
import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ruta_backend = os.path.dirname(os.path.abspath(__file__))
ruta_raiz_ia = os.path.dirname(ruta_backend)

sys.path.insert(0, ruta_raiz_ia)

from agent.jarvis_agent import JarvisAI

app = FastAPI(title="Jarvis Strategic Intelligence API")

# Inicializamos el cerebro de investigación una sola vez
JARVIS = JarvisAI()

class Consulta(BaseModel):
    texto: str

@app.get("/")
async def root():
    return {"status": "online", "agente": "Jarvis Analista Senior"}

@app.post("/preguntar")
async def preguntar(consulta: Consulta):
    """
    Ejecuta la investigación y devuelve el contenido del archivo generado.
    """
    if not consulta.texto:
        raise HTTPException(status_code=400, detail="No se recibió ninguna instrucción.")

    print(f"📡 Orden recibida: '{consulta.texto}'")
    
    try:
        # Ejecutamos en un hilo separado para no bloquear el loop de FastAPI
        loop = asyncio.get_event_loop()
        resultado_memoria = await loop.run_in_executor(None, JARVIS.ejecutar, consulta.texto)
        
        # --- CAMBIO CLAVE: Lectura del archivo físico ---
        ruta_archivo = JARVIS.output_path
        
        if os.path.exists(ruta_archivo):
            with open(ruta_archivo, "r", encoding="utf-8") as f:
                contenido_final = f.read()
            print(f"✅ Informe leído desde: {ruta_archivo}")
        else:
            # Respaldo en caso de que el archivo no se haya creado a tiempo
            contenido_final = str(resultado_memoria)
            print("⚠️ Archivo no encontrado, enviando respuesta desde memoria.")

        return {
            "status": "success",
            "orden": consulta.texto,
            "respuesta": contenido_final
        }
        
    except Exception as e:
        print(f"❌ Error en el procesamiento: {e}")
        return {
            "status": "error",
            "respuesta": f"Señor, ocurrió un error en el núcleo: {str(e)}"
        }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)