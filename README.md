# 🧠 Asistente Personal con MCP

Un asistente personal al que le hablas en lenguaje natural para gestionar tus tareas, y que **te avisa en el móvil por Telegram** antes de cada una.

Está construido como un **servidor MCP** ([Model Context Protocol](https://modelcontextprotocol.io)) en Python: el servidor le da herramientas a una IA (Claude) y la IA decide cuándo usarlas.

```
Tú: "Apúntame que el jueves tengo una entrevista de trabajo a las 10"

Claude → fecha_actual()                     → "Hoy es lunes, 07/12/2026..."
       → crear_tarea("Entrevista de trabajo", "2026-12-10", "10:00", "alta")
       → "Hecho: entrevista el jueves 10/12 a las 10:00, prioridad alta."

… y a las 9:00 → 📱 Telegram: "⏰ Entrevista de trabajo a las 10:00 (dentro de 60 min)"
```

<!-- Demo: añade aquí un GIF o vídeo, por ejemplo: ![Demo](docs/demo.gif) -->

---

## ✨ Qué hace

- **Gestiona tareas hablando normal**: crear, listar, completar y borrar.
- **Entiende fechas relativas** ("mañana", "el jueves") gracias a una herramienta que le da la fecha actual.
- **Decide la prioridad** (baja / media / alta) según unos criterios definidos en el servidor, salvo que el usuario indique la suya.
- **Pide confirmación de verdad antes de borrar**: el servidor pregunta directamente al usuario, sin depender de la IA.
- **Avisa por Telegram** de las tareas que empiezan en la próxima hora, una sola vez por tarea.

## 🏗️ Arquitectura

```mermaid
flowchart LR
    U([👤 Usuario]) -->|lenguaje natural| C[🧠 Claude<br/>cliente MCP]
    C -->|tools MCP| S[🖐️ servidor.py<br/>servidor MCP]
    S --> D[(💾 SQLite<br/>db.py)]
    V[⏰ vigilante.py] -->|cada minuto| D
    V -->|Bot API| T[📱 Telegram]
    T --> U
```

| Archivo | Responsabilidad |
|---|---|
| `servidor.py` | Servidor MCP: define las herramientas que puede usar la IA. |
| `db.py` | Capa de datos: todo el SQL vive aquí (tabla, consultas, migraciones). |
| `vigilante.py` | Proceso independiente que revisa las tareas cada minuto y envía los avisos por Telegram. |

La lógica de datos está separada de MCP a propósito: el servidor y el vigilante comparten `db.py`, y cualquier cliente futuro (una web, un bot) puede reutilizarla.

## 🛠️ Herramientas MCP

| Herramienta | Qué hace |
|---|---|
| `fecha_actual` | Devuelve fecha, hora y día de la semana (en español) para que la IA calcule fechas relativas. |
| `crear_tarea` | Guarda una tarea con fecha, hora opcional y prioridad. |
| `listar_tareas` | Lista las pendientes con su id, ordenadas por fecha y prioridad. |
| `completar_tarea` | Marca una tarea como hecha. |
| `borrar_tarea` | Elimina una tarea **tras confirmación explícita del usuario** (elicitation). |

## 🧩 Decisiones técnicas

**La IA interpreta, el código decide.**
El modelo entiende lo que dice el usuario y elige qué herramienta usar, pero las reglas que deben cumplirse siempre están en el código o en la base de datos: tipos con `Literal`, restricciones `CHECK` en SQLite y consultas parametrizadas con `?` para evitar inyección SQL.

**El prompt no es un control de seguridad.**
La primera versión de `borrar_tarea` pedía en el docstring que la IA confirmara con el usuario. Al probarlo, el modelo a veces se lo saltaba. La solución fue mover la confirmación al servidor con **elicitation de MCP**: el servidor muestra un formulario al usuario, la IA ni siquiera ve ese parámetro y, si el cliente no soporta formularios, la operación **falla de forma segura** (no se borra nada).

**Fechas en formato ISO (`AAAA-MM-DD`).**
Se guardan así para que ordenarlas y compararlas como texto sea ordenarlas como fechas (`fecha || ' ' || hora BETWEEN ? AND ?`). Se convierten a `DD/MM/AAAA` solo al mostrarlas.

**Avisos sin duplicados y con reintento.**
Cada tarea tiene una columna `avisada`. El vigilante solo la marca **después** de que Telegram confirme el envío: si falla, se reintenta en la siguiente vuelta.

**Migraciones sin perder datos.**
Al añadir la columna `avisada`, `crear_tablas()` comprueba las columnas existentes con `PRAGMA table_info` y la añade con `ALTER TABLE` si falta.

**Secretos fuera del código.**
El token del bot y el chat de destino se leen de un archivo `.env` que no se sube al repositorio.

## 🧰 Stack

- **Python 3.13**
- **MCP Python SDK 2.x** (`MCPServer`, `Resolve` + `Elicit` para la confirmación)
- **SQLite** (`sqlite3`, sin dependencias)
- **Telegram Bot API** con `requests`
- **python-dotenv** para la configuración
- **Claude** como cliente MCP

## 🚀 Puesta en marcha

### 1. Clonar e instalar

```bash
git clone https://github.com/JoseBurguillos/Asistente-Personal.git
cd Asistente-Personal
python -m venv .venv
```

Activa el entorno (Windows: `.\.venv\Scripts\Activate.ps1` · Linux/Mac: `source .venv/bin/activate`) e instala las dependencias:

```bash
pip install -r requirements.txt
```

### 2. Crear la base de datos

```bash
python db.py
```

### 3. Conectar el servidor a Claude

El archivo `.mcp.json` le indica a Claude Code cómo arrancar el servidor. **Cambia las rutas por las de tu equipo**:

```json
{
  "mcpServers": {
    "asistente": {
      "command": "RUTA/AL/PROYECTO/.venv/Scripts/python.exe",
      "args": ["RUTA/AL/PROYECTO/servidor.py"]
    }
  }
}
```

Abre una sesión de Claude Code en la carpeta del proyecto y acepta el servidor `asistente` cuando te lo pida. Claude arranca el servidor por su cuenta; no hace falta lanzarlo a mano.

> Para probar las herramientas sin IA puedes usar el MCP Inspector: `mcp dev servidor.py:servidor`

### 4. Avisos por Telegram (opcional)

1. Crea un bot con [@BotFather](https://t.me/BotFather) y guarda el token.
2. Escríbele cualquier mensaje a tu bot y obtén tu `chat_id` en `https://api.telegram.org/bot<TOKEN>/getUpdates`.
3. Copia `.env.example` como `.env` y rellena los dos valores.
4. Arranca el vigilante:

```bash
python vigilante.py
```

## 💬 Ejemplos

- *"Apúntame que mañana tengo que comprar pan"*
- *"Tengo dentista el viernes a las 17:30"*
- *"¿Qué tengo pendiente esta semana?"*
- *"Ya compré el pan"*
- *"Borra lo del dentista"* → aparece el formulario de confirmación

## 🗺️ Próximos pasos

- [ ] Hablar con el asistente desde Telegram (texto) con un agente propio en LangGraph como cliente MCP
- [ ] Notas de voz con Whisper
- [ ] Módulo de hábitos con rachas
- [ ] Resumen matutino diario por Telegram (tiempo + tareas + hábitos)
- [ ] Dashboard web para ver tareas y estadísticas
- [ ] Tests con `pytest` y Docker

---

Hecho por **José Burguillos** como proyecto de aprendizaje de agentes de IA y MCP.
