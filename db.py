import sqlite3
from pathlib import Path

# Ruta de la base de datos: SIEMPRE junto a este archivo,
# da igual desde qué carpeta se ejecute el programa
RUTA_DB = Path(__file__).parent / "asistente.db"


def conectar() -> sqlite3.Connection:
    """Abre una conexión con la base de datos y la devuelve."""
    conexion = sqlite3.connect(RUTA_DB)
    # Permite acceder a las columnas por nombre: fila["titulo"] en vez de fila[1]
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tablas() -> None:
    """Crea las tablas si todavía no existen y añade las columnas nuevas si faltan."""
    conexion = conectar()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS tareas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo      TEXT    NOT NULL,
            fecha       TEXT    NOT NULL,              -- formato AAAA-MM-DD
            hora        TEXT,                          -- formato HH:MM (opcional)
            prioridad   TEXT    NOT NULL DEFAULT 'media'
                        CHECK (prioridad IN ('baja', 'media', 'alta')),
            completada  INTEGER NOT NULL DEFAULT 0,    -- 0 = pendiente, 1 = hecha
            avisada     INTEGER NOT NULL DEFAULT 0     -- 0 = sin avisar, 1 = ya avisada
        )
    """)

    # Migración: si la tabla ya existía de antes, no tiene la columna "avisada"
    columnas = [fila["name"] for fila in conexion.execute("PRAGMA table_info(tareas)")]
    if "avisada" not in columnas:
        conexion.execute("ALTER TABLE tareas ADD COLUMN avisada INTEGER NOT NULL DEFAULT 0")

    conexion.commit()
    conexion.close()
    
    
def guardar_tarea(titulo: str, fecha: str, hora: str | None = None, prioridad: str = "media") -> int:
    """Guarda una tarea nueva y devuelve su id."""
    conexion = conectar()
    cursor = conexion.execute(
        "INSERT INTO tareas (titulo, fecha, hora, prioridad) VALUES (?, ?, ?, ?)",
        (titulo, fecha, hora, prioridad),
    )
    conexion.commit()
    nuevo_id = cursor.lastrowid
    conexion.close()
    return nuevo_id


def obtener_tareas_pendientes() -> list[dict]:
    """Devuelve las tareas sin completar, ordenadas por fecha y prioridad."""
    conexion = conectar()
    filas = conexion.execute("""
        SELECT id, titulo, fecha, hora, prioridad
        FROM tareas
        WHERE completada = 0
        ORDER BY fecha,
                 CASE prioridad WHEN 'alta' THEN 0 WHEN 'media' THEN 1 ELSE 2 END,
                 hora
    """).fetchall()
    conexion.close()
    return [dict(fila) for fila in filas]

def marcar_completada(id_tarea: int) -> bool:
    """Marca una tarea como hecha. Devuelve False si no existe o ya estaba hecha."""
    conexion = conectar()
    cursor = conexion.execute(
        "UPDATE tareas SET completada = 1 WHERE id = ? AND completada = 0",
        (id_tarea,),
    )
    conexion.commit()
    conexion.close()
    return cursor.rowcount > 0


def eliminar_tarea(id_tarea: int) -> bool:
    """Borra una tarea. Devuelve False si no existía."""
    conexion = conectar()
    cursor = conexion.execute("DELETE FROM tareas WHERE id = ?", (id_tarea,))
    conexion.commit()
    conexion.close()
    return cursor.rowcount > 0


def obtener_tarea(id_tarea: int) -> dict | None:
    """Devuelve una tarea por su id, o None si no existe."""
    conexion = conectar()
    fila = conexion.execute(
        "SELECT id, titulo, fecha, hora FROM tareas WHERE id = ?", (id_tarea,)
    ).fetchone()
    conexion.close()
    return dict(fila) if fila else None


def obtener_tareas_para_avisar(desde: str, hasta: str) -> list[dict]:
    """Tareas pendientes, con hora y sin avisar, que empiezan entre 'desde' y 'hasta'.

    'desde' y 'hasta' tienen el formato "AAAA-MM-DD HH:MM".
    """
    conexion = conectar()
    filas = conexion.execute("""
        SELECT id, titulo, fecha, hora
        FROM tareas
        WHERE completada = 0
          AND avisada = 0
          AND hora IS NOT NULL
          AND (fecha || ' ' || hora) BETWEEN ? AND ?
        ORDER BY fecha, hora
    """, (desde, hasta)).fetchall()
    conexion.close()
    return [dict(fila) for fila in filas]


def marcar_avisada(id_tarea: int) -> None:
    """Apunta que ya se ha avisado de esta tarea, para no repetir el aviso."""
    conexion = conectar()
    conexion.execute("UPDATE tareas SET avisada = 1 WHERE id = ?", (id_tarea,))
    conexion.commit()
    conexion.close()


if __name__ == "__main__":
    crear_tablas()
    print(f"Base de datos lista en: {RUTA_DB}")