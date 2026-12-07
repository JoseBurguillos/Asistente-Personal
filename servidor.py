from datetime import datetime
from typing import Literal

from mcp.server.mcpserver import MCPServer

from db import crear_tablas, guardar_tarea, obtener_tareas_pendientes, marcar_completada, eliminar_tarea

# Creamos el servidor MCP y le damos un nombre
servidor = MCPServer("Asistente")

crear_tablas()

# Días de la semana en español (weekday() devuelve 0 = lunes ... 6 = domingo)
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


@servidor.tool()
def fecha_actual() -> str:
    """Devuelve la fecha, la hora y el día de la semana actuales.

    Úsala siempre que el usuario mencione fechas relativas como
    "hoy", "mañana", "el jueves" o "la semana que viene",
    para poder calcular la fecha exacta.
    """
    ahora = datetime.now()
    dia_semana = DIAS[ahora.weekday()]
    return f"Hoy es {dia_semana}, {ahora.strftime('%d/%m/%Y')} y son las {ahora.strftime('%H:%M')}"



@servidor.tool()
def crear_tarea(titulo: str,fecha: str,hora: str | None = None,prioridad: Literal["baja", "media", "alta"] = "media",) -> str:
    """Guarda una tarea nueva en la lista del usuario.
        - fecha: formato AAAA-MM-DD. Si el usuario dice "mañana", "el jueves", etc.,
            usa antes la herramienta fecha_actual para calcular la fecha exacta.
        - hora: formato HH:MM (24 h). Déjala vacía si el usuario no dice hora.
        - prioridad: si el usuario la indica, usa la suya. Si no:
            "alta" para trabajo, entrevistas, salud, pagos y fechas límite;
            "media" para recados y compromisos con fecha;
            "baja" para cosas que no pasa nada si se retrasan.
    """
    id_tarea=guardar_tarea(titulo,fecha,hora,prioridad)
    
    fecha_bonita = datetime.strptime(fecha, "%Y-%m-%d").strftime("%d/%m/%Y")
    texto_hora = f" a las {hora}" if hora else ""
    
    return f"Tarea {id_tarea} guardada: {titulo} el {fecha_bonita}{texto_hora} (prioridad {prioridad})"
    
    
@servidor.tool()
def listar_tareas()->str:
    """Devuelve las tareas pendientes del usuario, cada una con su id entre corchetes.

    Úsala cuando el usuario pregunte qué tiene pendiente, y también ANTES de
    completar_tarea o borrar_tarea para averiguar el id de la tarea a la que se refiere.
    """
    
    tareas= obtener_tareas_pendientes()
    
    if not tareas:
        return "No tienes tareas pendientes"
    
    lineas = []
    for tarea in tareas:
        fecha_bonita = datetime.strptime(tarea["fecha"], "%Y-%m-%d").strftime("%d/%m/%Y")
        texto_hora = f" a las {tarea['hora']}" if tarea["hora"] else ""
        lineas.append(
            f"[{tarea['id']}] {tarea['titulo']} - {fecha_bonita}{texto_hora} (prioridad {tarea['prioridad']})"
        )

    return "\n".join(lineas)
    
    
@servidor.tool()
def completar_tarea(id_tarea:int)->str:
    """Marca una tarea como hecha.

    Si el usuario no dice el id (por ejemplo "ya hice lo de la entrevista"),
    usa antes listar_tareas para encontrar el id por el título.
    """
    if marcar_completada(id_tarea):
        return f"Tarea {id_tarea} completada"
    return f"No existe ninguna tarea pendiente con el id {id_tarea}"
    

@servidor.tool()
def borrar_tarea(id_tarea:int)->str:
    """Elimina una tarea de forma definitiva.

    Antes de usarla, confirma con el usuario qué tarea es y que quiere borrarla,
    porque no se puede deshacer. Si solo la ha terminado, usa completar_tarea.
    """
    if eliminar_tarea(id_tarea):
            return f"Tarea {id_tarea} eliminada"
    return f"No existe ninguna tarea con el id {id_tarea}"


if __name__ == "__main__":
    servidor.run()