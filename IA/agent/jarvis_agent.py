import os
import yaml
import litellm
import logging
from dotenv import load_dotenv
from crewai import Agent, Task, Crew, LLM, Process
from crewai_tools import SerperDevTool

# Silenciar logs ruidosos de LiteLLM que causan el error de fastapi_sso
logging.getLogger('litellm').setLevel(logging.CRITICAL)

class JarvisAI:
    def __init__(self):
        # 1. MANEJO DE RUTAS ABSOLUTAS
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.root_dir = os.path.dirname(self.base_dir)
        
        load_dotenv()
        
        # 2. DESACTIVAR LOGS PROBLEMÁTICOS
        litellm.set_verbose = False
        litellm.suppress_debug_info = True
        os.environ["OPENAI_API_KEY"] = "NA" 
        
        # CAMBIO: Ahora la salida principal es .txt para el backend
        self.output_path = os.path.join(self.root_dir, "output", "report.txt")
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

        # 3. CONFIGURACIÓN DEL MODELO (Optimizado para evitar desconexiones)
        self.llm = LLM(
            model="ollama/llama3.2",
            base_url="http://localhost:11434",
            num_ctx=4096,
            temperature=0.1,
            timeout=600, # Aumentado a 10 min para tareas pesadas
            extra_headers={"Connection": "keep-alive"}
        )

        self.agents_config = self._load_yaml(os.path.join(self.root_dir, 'config', 'agents.yaml'))
        self.tasks_config = self._load_yaml(os.path.join(self.root_dir, 'config', 'tasks.yaml'))

    def _load_yaml(self, path):
        if not os.path.exists(path):
            raise FileNotFoundError(f"❌ Error: No existe {path}")
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)

    def crear_agente(self):
        return Agent(
            config=self.agents_config['sistema_inteligencia'],
            llm=self.llm,
            tools=[SerperDevTool()],
            verbose=False, # Terminal limpia
            allow_delegation=False,
            max_iter=5,    # Reducido para evitar bucles infinitos y desconexiones
            cache=True
        )

    def ejecutar(self, orden_especifica):
        print(f"🧠 JARVIS: Iniciando investigación profunda de: {orden_especifica}")
        
        try:
            jarvis_agente = self.crear_agente()
            fragmentos = [i.strip() for i in orden_especifica.replace(" luego ", " y ").split(" y ") if i]
            
            lista_tareas = []
            for i, frag in enumerate(fragmentos):
                # CAMBIO: Forzamos texto plano en la descripción de la tarea
                tarea = Task(
                  description=self.tasks_config['tarea_ejecucion_dinamica']['description'].format(instruccion_usuario=frag),
                  expected_output=self.tasks_config['tarea_ejecucion_dinamica']['expected_output'],
                  agent=jarvis_agente,
                  output_file=os.path.join(self.root_dir, "output", f"fase_{i+1}.txt")
                )
                lista_tareas.append(tarea)

            crew = Crew(
                agents=[jarvis_agente],
                tasks=lista_tareas,
                process=Process.sequential,
                verbose=False,
                max_rpm=10 # Control de velocidad para no saturar Ollama
            )
            
            resultado = crew.kickoff()

            # 4. EXTRACCIÓN LIMPIA PARA EL BACKEND
            if hasattr(resultado, 'raw'):
                respuesta_final = str(resultado.raw)
            else:
                respuesta_final = str(resultado)

            # Limpiar posibles restos de formato que el modelo incluya por hábito
            respuesta_final = respuesta_final.replace("```", "").replace("#", "").strip()

            self._guardar_reporte(respuesta_final)
            print("✅ JARVIS: Informe generado en TXT y enviado al backend.")
            return respuesta_final

        except Exception as e:
            error_msg = f"Señor, ocurrió un error en el núcleo de análisis: {str(e)}"
            print(f"❌ {error_msg}")
            return error_msg

    def _guardar_reporte(self, contenido):
        try:
            with open(self.output_path, "w", encoding="utf-8") as f:
                f.write(str(contenido))
        except Exception as e:
            print(f"⚠️ No se pudo guardar el archivo TXT: {e}")