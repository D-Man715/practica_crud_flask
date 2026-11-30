import re
from math import ceil

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from mysql.connector import Error

import db

app = Flask(__name__)
app.secret_key = "cambia-esta-clave"

POR_PAGINA = 5
REGEX_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def flash_error_bd(e):
    flash(f"Error de base de datos: {e}", "danger")


@app.route("/")
def inicio():
    return redirect(url_for("listar_carreras"))


# ================= CARRERAS =================
def validar_carrera(datos, excluir_id=None):
    errores = []
    if not datos["nombre"]:
        errores.append("El nombre de la carrera es obligatorio.")
    elif len(datos["nombre"]) > 100:
        errores.append("El nombre no puede superar 100 caracteres.")
    elif db.existe_nombre_carrera(datos["nombre"], excluir_id):
        errores.append("Ya existe una carrera con ese nombre.")
    if len(datos["descripcion"]) > 255:
        errores.append("La descripción no puede superar 255 caracteres.")
    return errores


def leer_carrera_form():
    return {
        "nombre": request.form.get("nombre", "").strip(),
        "descripcion": request.form.get("descripcion", "").strip(),
    }


@app.route("/carreras")
def listar_carreras():
    try:
        carreras = db.listar_carreras()
    except Error as e:
        flash_error_bd(e)
        carreras = []
    return render_template("carreras/lista.html", carreras=carreras)


@app.route("/carreras/nueva", methods=["GET", "POST"])
def crear_carrera():
    datos = {"nombre": "", "descripcion": ""}
    if request.method == "POST":
        datos = leer_carrera_form()
        try:
            errores = validar_carrera(datos)
            if not errores:
                db.insertar_carrera(datos["nombre"], datos["descripcion"])
                flash("Carrera creada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
            for err in errores:
                flash(err, "danger")
        except Error as e:
            flash_error_bd(e)
    return render_template("carreras/form.html", titulo="Nueva carrera", datos=datos)


@app.route("/carreras/<int:id>/editar", methods=["GET", "POST"])
def editar_carrera(id):
    try:
        carrera = db.obtener_carrera(id)
    except Error as e:
        flash_error_bd(e)
        return redirect(url_for("listar_carreras"))
    if carrera is None:
        abort(404)
    datos = carrera
    if request.method == "POST":
        datos = leer_carrera_form()
        try:
            errores = validar_carrera(datos, excluir_id=id)
            if not errores:
                db.actualizar_carrera(id, datos["nombre"], datos["descripcion"])
                flash("Carrera actualizada correctamente.", "success")
                return redirect(url_for("listar_carreras"))
            for err in errores:
                flash(err, "danger")
        except Error as e:
            flash_error_bd(e)
    return render_template("carreras/form.html", titulo="Editar carrera", datos=datos)


@app.route("/carreras/<int:id>/eliminar", methods=["POST"])
def eliminar_carrera(id):
    try:
        if db.obtener_carrera(id) is None:
            abort(404)
        if db.contar_estudiantes_de_carrera(id) > 0:
            flash("No se puede eliminar: la carrera tiene estudiantes.", "warning")
        else:
            db.borrar_carrera(id)
            flash("Carrera eliminada correctamente.", "success")
    except Error as e:
        flash_error_bd(e)
    return redirect(url_for("listar_carreras"))


@app.route("/carreras/<int:id>")
def detalle_carrera(id):
    try:
        carrera = db.obtener_carrera(id)
        if carrera is None:
            abort(404)
        estudiantes = db.listar_estudiantes_de_carrera(id)
    except Error as e:
        flash_error_bd(e)
        return redirect(url_for("listar_carreras"))
    return render_template(
        "carreras/detalle.html", carrera=carrera, estudiantes=estudiantes
    )


# ================= ESTUDIANTES =================
def leer_estudiante_form():
    return {
        "nombre": request.form.get("nombre", "").strip(),
        "apellido": request.form.get("apellido", "").strip(),
        "correo": request.form.get("correo", "").strip(),
        "carrera_id": request.form.get("carrera_id", "").strip(),
    }


def validar_estudiante(datos, excluir_id=None):
    errores = []
    if not datos["nombre"]:
        errores.append("El nombre es obligatorio.")
    elif len(datos["nombre"]) > 80:
        errores.append("El nombre no puede superar 80 caracteres.")
    if not datos["apellido"]:
        errores.append("El apellido es obligatorio.")
    elif len(datos["apellido"]) > 80:
        errores.append("El apellido no puede superar 80 caracteres.")
    if not datos["correo"]:
        errores.append("El correo es obligatorio.")
    elif len(datos["correo"]) > 120:
        errores.append("El correo no puede superar 120 caracteres.")
    elif not REGEX_CORREO.match(datos["correo"]):
        errores.append("El correo no tiene un formato válido.")
    elif db.existe_correo(datos["correo"], excluir_id):
        errores.append("Ya existe un estudiante con ese correo.")
    if not datos["carrera_id"].isdigit() or db.obtener_carrera(int(datos["carrera_id"])) is None:
        errores.append("Debe elegir una carrera válida.")
    return errores


@app.route("/estudiantes")
def listar_estudiantes():
    q = request.args.get("q", "").strip()
    carrera_id = request.args.get("carrera_id", type=int)
    pagina = max(request.args.get("pagina", 1, type=int), 1)
    estudiantes, carreras, total, total_paginas = [], [], 0, 1
    try:
        carreras = db.listar_carreras()
        total = db.contar_estudiantes(q, carrera_id)
        total_paginas = max(ceil(total / POR_PAGINA), 1)
        pagina = min(pagina, total_paginas)
        estudiantes = db.listar_estudiantes(
            q, carrera_id, POR_PAGINA, (pagina - 1) * POR_PAGINA
        )
    except Error as e:
        flash_error_bd(e)
    return render_template(
        "estudiantes/lista.html",
        estudiantes=estudiantes, carreras=carreras, q=q, carrera_id=carrera_id,
        pagina=pagina, total_paginas=total_paginas, total=total,
    )


@app.route("/estudiantes/nuevo", methods=["GET", "POST"])
def crear_estudiante():
    datos = {"nombre": "", "apellido": "", "correo": "", "carrera_id": ""}
    carreras = []
    try:
        carreras = db.listar_carreras()
        if request.method == "POST":
            datos = leer_estudiante_form()
            errores = validar_estudiante(datos)
            if not errores:
                db.insertar_estudiante(
                    datos["nombre"], datos["apellido"], datos["correo"],
                    int(datos["carrera_id"]),
                )
                flash("Estudiante creado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
            for err in errores:
                flash(err, "danger")
    except Error as e:
        flash_error_bd(e)
    return render_template(
        "estudiantes/form.html", titulo="Nuevo estudiante", datos=datos, carreras=carreras
    )


@app.route("/estudiantes/<int:id>/editar", methods=["GET", "POST"])
def editar_estudiante(id):
    try:
        estudiante = db.obtener_estudiante(id)
        if estudiante is None:
            abort(404)
        carreras = db.listar_carreras()
        datos = estudiante
        if request.method == "POST":
            datos = leer_estudiante_form()
            errores = validar_estudiante(datos, excluir_id=id)
            if not errores:
                db.actualizar_estudiante(
                    id, datos["nombre"], datos["apellido"], datos["correo"],
                    int(datos["carrera_id"]),
                )
                flash("Estudiante actualizado correctamente.", "success")
                return redirect(url_for("listar_estudiantes"))
            for err in errores:
                flash(err, "danger")
    except Error as e:
        flash_error_bd(e)
        return redirect(url_for("listar_estudiantes"))
    return render_template(
        "estudiantes/form.html", titulo="Editar estudiante", datos=datos, carreras=carreras
    )


@app.route("/estudiantes/<int:id>/eliminar", methods=["POST"])
def eliminar_estudiante(id):
    try:
        if db.obtener_estudiante(id) is None:
            abort(404)
        db.borrar_estudiante(id)
        flash("Estudiante eliminado correctamente.", "success")
    except Error as e:
        flash_error_bd(e)
    return redirect(url_for("listar_estudiantes"))


@app.errorhandler(404)
def pagina_no_encontrada(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
