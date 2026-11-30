import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host="localhost", user="root", password="", database="academico"
    )


def _consultar(sql, params=(), uno=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone() if uno else cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def _modificar(sql, params=()):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


# ---------- Carreras ----------
def listar_carreras():
    return _consultar(
        """SELECT c.id, c.nombre, c.descripcion, COUNT(e.id) AS total_estudiantes
           FROM carreras c
           LEFT JOIN estudiantes e ON e.carrera_id = c.id
           GROUP BY c.id, c.nombre, c.descripcion
           ORDER BY c.nombre"""
    )


def obtener_carrera(id):
    return _consultar("SELECT * FROM carreras WHERE id = %s", (id,), uno=True)


def existe_nombre_carrera(nombre, excluir_id=None):
    fila = _consultar(
        "SELECT id FROM carreras WHERE nombre = %s AND id <> %s",
        (nombre, excluir_id or 0), uno=True,
    )
    return fila is not None


def insertar_carrera(nombre, descripcion):
    return _modificar(
        "INSERT INTO carreras (nombre, descripcion) VALUES (%s, %s)",
        (nombre, descripcion),
    )


def actualizar_carrera(id, nombre, descripcion):
    _modificar(
        "UPDATE carreras SET nombre = %s, descripcion = %s WHERE id = %s",
        (nombre, descripcion, id),
    )


def contar_estudiantes_de_carrera(id):
    fila = _consultar(
        "SELECT COUNT(*) AS total FROM estudiantes WHERE carrera_id = %s",
        (id,), uno=True,
    )
    return fila["total"]


def borrar_carrera(id):
    _modificar("DELETE FROM carreras WHERE id = %s", (id,))


def listar_estudiantes_de_carrera(carrera_id):
    return _consultar(
        """SELECT id, nombre, apellido, correo FROM estudiantes
           WHERE carrera_id = %s ORDER BY apellido, nombre""",
        (carrera_id,),
    )


# ---------- Estudiantes ----------
def _filtros(busqueda, carrera_id):
    condiciones, params = [], []
    if busqueda:
        condiciones.append("(e.apellido LIKE %s OR e.correo LIKE %s)")
        patron = f"%{busqueda}%"
        params += [patron, patron]
    if carrera_id:
        condiciones.append("e.carrera_id = %s")
        params.append(carrera_id)
    where = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
    return where, params


def contar_estudiantes(busqueda="", carrera_id=None):
    where, params = _filtros(busqueda, carrera_id)
    fila = _consultar(
        f"SELECT COUNT(*) AS total FROM estudiantes e {where}", params, uno=True
    )
    return fila["total"]


def listar_estudiantes(busqueda="", carrera_id=None, limite=5, desplazamiento=0):
    where, params = _filtros(busqueda, carrera_id)
    return _consultar(
        f"""SELECT e.id, e.nombre, e.apellido, e.correo, c.nombre AS carrera
            FROM estudiantes e
            JOIN carreras c ON c.id = e.carrera_id
            {where}
            ORDER BY e.apellido, e.nombre
            LIMIT %s OFFSET %s""",
        params + [limite, desplazamiento],
    )


def obtener_estudiante(id):
    return _consultar("SELECT * FROM estudiantes WHERE id = %s", (id,), uno=True)


def existe_correo(correo, excluir_id=None):
    fila = _consultar(
        "SELECT id FROM estudiantes WHERE correo = %s AND id <> %s",
        (correo, excluir_id or 0), uno=True,
    )
    return fila is not None


def insertar_estudiante(nombre, apellido, correo, carrera_id):
    return _modificar(
        """INSERT INTO estudiantes (nombre, apellido, correo, carrera_id)
           VALUES (%s, %s, %s, %s)""",
        (nombre, apellido, correo, carrera_id),
    )


def actualizar_estudiante(id, nombre, apellido, correo, carrera_id):
    _modificar(
        """UPDATE estudiantes SET nombre = %s, apellido = %s, correo = %s,
           carrera_id = %s WHERE id = %s""",
        (nombre, apellido, correo, carrera_id, id),
    )


def borrar_estudiante(id):
    _modificar("DELETE FROM estudiantes WHERE id = %s", (id,))
