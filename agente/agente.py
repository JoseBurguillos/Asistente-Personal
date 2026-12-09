import asyncio
from datetime import datetime
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from datetime import date, datetime, timedelta

# --- Cómo arrancar TU servidor MCP (con SU propio .venv, el de MCP 2.3) ---
RAIZ = Path(__file__).parent.parent  # la carpeta Asistente-mcp
SERVIDOR = {
    "asistente": {
        "command": str(RAIZ / ".venv" / "Scripts" / "python.exe"),
        "args": [str(RAIZ / "servidor.py")],
        "transport": "stdio",
    }
}

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]

def calendario(num_dias: int = 14) -> str:
    """Lista de los próximos días con su fecha exacta, calculada por Python."""
    hoy = date.today()
    lineas = []
    for i in range(num_dias):
        dia = hoy + timedelta(days=i)
        etiqueta = " (hoy)" if i == 0 else " (mañana)" if i == 1 else ""
        lineas.append(f"- {DIAS[dia.weekday()]} {dia.strftime('%d/%m/%Y')} → {dia.isoformat()}{etiqueta}")
    return "\n".join(lineas)


PROMPT = """Eres el asistente personal del usuario. Gestionas su lista de tareas.
Hoy es {hoy}.

Calendario de los próximos días (usa SIEMPRE estas fechas, NO las calcules tú):
{calendario}

- Responde en español, breve y cercano.
- Para consultar o modificar tareas USA SIEMPRE las herramientas.
  Nunca digas que has hecho algo sin haber usado la herramienta.
- Si el usuario dice "el jueves", "el viernes"..., busca en el calendario el PRIMER
  día con ese nombre a partir de mañana y usa su fecha (la de después de la flecha).
"""


def construir_agente(herramientas):
    """Monta el grafo ReAct: agente → (herramientas → agente)* → fin."""
    modelo = ChatOllama(model="qwen3:8b", temperature=0, reasoning=False).bind_tools(herramientas)

    async def nodo_agente(state: MessagesState):
        ahora = datetime.now()
        hoy = f"{DIAS[ahora.weekday()]} {ahora.strftime('%d/%m/%Y')}"
        sistema = SystemMessage(PROMPT.format(hoy=hoy, calendario=calendario()))
        respuesta = await modelo.ainvoke([sistema] + state["messages"])
        return {"messages": [respuesta]}

    def decidir(state: MessagesState):
        return "tools" if state["messages"][-1].tool_calls else END

    grafo = StateGraph(MessagesState)
    grafo.add_node("agente", nodo_agente)
    grafo.add_node("tools", ToolNode(herramientas, handle_tool_errors=True))
    grafo.add_edge(START, "agente")
    grafo.add_conditional_edges("agente", decidir)
    grafo.add_edge("tools", "agente")
    return grafo.compile(checkpointer=MemorySaver())


async def main():
    cliente = MultiServerMCPClient(SERVIDOR)

    # La sesión mantiene tu servidor encendido mientras hablamos
    async with cliente.session("asistente") as sesion:
        herramientas = await load_mcp_tools(sesion)
        print("Herramientas:", [h.name for h in herramientas])

        agente = construir_agente(herramientas)
        config = {"configurable": {"thread_id": "terminal"}}

        while True:
            texto = await asyncio.to_thread(input, "\nTú: ")
            if texto.lower() in ("salir", "exit"):
                break
            resultado = await agente.ainvoke({"messages": [HumanMessage(texto)]}, config)
            print("🤖", resultado["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())