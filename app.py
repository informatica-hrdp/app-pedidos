#-------------------------------------------------------------------
# MODULO DE PEDIDOS : APP.PY
#-------------------------------------------------------------------

import os
import html as html_mod
from decimal import Decimal
from typing import Any, Dict, List, Set, Tuple
from flask import Flask, render_template, request, jsonify, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import date, datetime, time, timedelta
from db import conectar
from flask import send_file
#from flask import request, jsonify


# PDF
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer,
    Image, KeepTogether, PageBreak
)

import pandas as pd
import io

app = Flask(__name__)
app.secret_key = "CLAVE_SEGURA_123"

# -------------------------
# LOGIN
# -------------------------
@app.route("/login")
def login_view():
    return render_template("login.html")


@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "No se recibió un JSON válido"}), 400

    usuario_input = data.get("usuario", "").strip()
    password_input = data.get("password", "").strip()

    if not usuario_input or not password_input:
        return jsonify({"error": "Debe ingresar usuario y clave"}), 400

    con = conectar()
    cur = con.cursor(dictionary=True)

    try:
        cur.execute("""
            SELECT ID_USUARIO, USUARIO, PASSWORD, NOMBRE, ID_SERVICIO, APLICACIONES
            FROM t_usuarios
            WHERE USUARIO=%s AND ESTADO=1
        """, (usuario_input,))

        user = cur.fetchone()

        if not user:
            return jsonify({"error": "Usuario o clave incorrecta"}), 401

        stored_password = str(user.get("PASSWORD") or "")

        # Verificación segura (soporta hashes y migración paulatina desde texto plano)
        is_valid = False
        if stored_password.startswith(("pbkdf2:", "scrypt:", "argon2:")):
            is_valid = check_password_hash(stored_password, password_input)
        else:
            # Comparación con contraseña histórica en texto plano
            if stored_password == password_input:
                is_valid = True
                try:
                    # Migración automática a Hash en la DB
                    new_hash = generate_password_hash(password_input)
                    cur_upd = con.cursor()
                    cur_upd.execute("""
                        UPDATE t_usuarios SET PASSWORD=%s WHERE ID_USUARIO=%s
                    """, (new_hash, user["ID_USUARIO"]))
                    con.commit()
                    cur_upd.close()
                except Exception as ex_mig:
                    app.logger.warning(f"No se pudo actualizar el hash de contraseña: {ex_mig}")

        if not is_valid:
            return jsonify({"error": "Usuario o clave incorrecta"}), 401

        session["user_id"] = user["ID_USUARIO"]
        session["usuario"] = user["USUARIO"]
        session["nombre"] = user["NOMBRE"]
        session["id_servicio"] = user["ID_SERVICIO"]
        session["aplicaciones"] = user["APLICACIONES"]
        return jsonify({"ok": True, "id_servicio": user["ID_SERVICIO"]})

    except Exception as e:
        app.logger.exception("Error en login")
        return jsonify({"error": "Error interno del servidor"}), 500
    finally:
        cur.close()
        con.close()


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


def login_required():
    return session.get("user_id")

# -------------------------
# HOME
# -------------------------
@app.route("/")
def home():

    if not login_required():
        return redirect("/login")

    # 🔹 SI PEDIDO SE ENCUENTRA EN EL USUARIA 
    if "PEDIDOS" in session.get("aplicaciones", ""):
    
        # 🔹 SI ES COMPRAS
        if session.get("nombre") == "COMPRAS":
            return render_template(
               "menu_compras.html",
                usuario=session.get("nombre"),
                aplicaciones=session.get("aplicaciones")
            )
        else :
        # 🔹 USUARIO NORMAL
            return render_template (
                "menu_usuario.html",
                usuario=session.get("nombre"),
                aplicaciones=session.get("aplicaciones")
            )
    else :
   
        return """
        <script>
            alert('Usted no está autorizado para ingresar a Pedidos');
            window.location='/login';
        </script>
        """




# -------------------------
# MENU COMPRAS
# -------------------------

@app.route("/menu_compras")
def menu_compras():
    return render_template(
        "menu_compras.html",
        usuario=session.get("nombre")
    )


# -------------------------
# PEDIDO
# -------------------------
@app.route("/pedido")
def receta():

    if not login_required():
        return redirect("/login")

    return render_template(
        "pedido.html",
        usuario=session.get("nombre")
    )


# -------------------------
# CONSULTAS DE PEDIDOS
# -------------------------
@app.route("/consulta_pedidos")
def consulta_pedidos():

    if not login_required():
       return redirect("/login")

    return render_template(
        "consulta_pedidos.html",
        usuario=session.get("nombre")
    )


# -------------------------
# IMPORTAR INSUMOS DESDE EL SIDICO CON EXCEL
# -------------------------
@app.route("/importar_insumos")
def importar_insumos():

    if not login_required():
        return redirect("/login")

    return render_template(
        "importar_insumos.html",
        usuario=session.get("nombre")
    )

# -------------------------------------------------------
# BUSCAR INSUMOS
# -------------------------------------------------------
@app.route("/buscar_insumos")
def buscar_insumos():

    texto = request.args.get("q", "")

    try:

        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        palabras = [p for p in texto.split() if p]
        if not palabras:
            cursor.close()
            conexion.close()
            return jsonify([])

        condiciones = []
        parametros = []
        for p in palabras:
            condiciones.append("(DESCRIPCI LIKE %s OR INSUMO LIKE %s)")
            parametros.extend([f"%{p}%", f"%{p}%"])

        sql = f"""
            SELECT
            ID_INSUMOS,
            INSUMO,
            SUBINS,
            DESCRIPCI,
            PRESENTACI,
            PRECIO_REF
            FROM t_insumos_todo
            WHERE {' AND '.join(condiciones)}
            ORDER BY
                CASE
                    WHEN DESCRIPCI LIKE %s THEN 1
                    WHEN DESCRIPCI LIKE %s THEN 2
                    ELSE 3
                END,
                DESCRIPCI ASC
            LIMIT 40
            """

        parametros.extend([f"{texto}%", f"%{texto}%"])
        cursor.execute(sql, tuple(parametros))

        datos = cursor.fetchall()

        cursor.close()
        conexion.close()

        return jsonify(datos)

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# -------------------------------------------------------
# GUARDAR PEDIDO
# -------------------------------------------------------
@app.route("/guardar_pedido", methods=["POST"])
def guardar_pedido():

    try:

        datos = request.json

        servicio = datos["servicio"]
        solicita = datos["solicita"]
        necesidad = datos["necesidad"]
        observacion = datos["observacion"]

        detalles = datos["detalles"]

        conexion = conectar()
        cursor = conexion.cursor()

        # -----------------------------------------
        # INSERT PEDIDO
        # -----------------------------------------
        sql_pedido = """
            INSERT INTO pedido
            (
                FECHA,
                HORA,
                SERVICIO,
                SOLICITA,
                NECESIDAD,
                OBSERVACION
            )
            VALUES
            (%s,%s,%s,%s,%s,%s)
        """

        fecha = datetime.now().date()
        hora = datetime.now().strftime("%H:%M:%S")

        cursor.execute(sql_pedido, (
            fecha,
            hora,
            servicio,
            solicita,
            necesidad,
            observacion
        ))

        id_pedido = cursor.lastrowid

        # -----------------------------------------
        # INSERT DETALLE
        # -----------------------------------------
        sql_detalle = """
            INSERT INTO pedido_detalle
            (
                ID_PEDIDO,
                CODIGO,
                SUBINS,
                DESCRIPCION,
                UNIDAD,
                PRESENTACION,
                CANTIDAD
            )
            VALUES
            (%s,%s,%s,%s,%s,%s,%s)
        """

        for item in detalles:

            cursor.execute(sql_detalle, (

                id_pedido,
                item["codigo"],
                item["subins"],
                item["descripcion"],
                item["unidad"],
                item["presentacion"],
                item["cantidad"]
            ))

        conexion.commit()

        cursor.close()
        conexion.close()

        return jsonify({
            "success": True,
            "id_pedido": id_pedido
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# -------------------------------------------------------
# VER PEDIDOS
# -------------------------------------------------------
@app.route("/pedidos")
def pedidos():

    try:

        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        sql = """
            SELECT *
            FROM pedido
            ORDER BY ID_PEDIDO DESC
        """

        cursor.execute(sql)

        datos = cursor.fetchall()

        cursor.close()
        conexion.close()

        return render_template("pedidos.html", pedidos=datos)

    except Exception as e:

        return f"ERROR: {str(e)}"


# -------------------------------------------------------
# VER DETALLE PEDIDO
# -------------------------------------------------------
@app.route("/pedido/<int:id_pedido>")
def ver_pedido(id_pedido):

    try:

        conexion = conectar()

        cursor = conexion.cursor(dictionary=True)

        # -------------------------------------
        # PEDIDO
        # -------------------------------------
        sql_pedido = """
            SELECT *
            FROM pedido
            WHERE ID_PEDIDO = %s
        """

        cursor.execute(sql_pedido, (id_pedido,))

        pedido = cursor.fetchone()

        # -------------------------------------
        # DETALLE
        # -------------------------------------
        sql_detalle = """
            SELECT *
            FROM pedido_detalle
            WHERE ID_PEDIDO = %s
        """

        cursor.execute(sql_detalle, (id_pedido,))

        detalles = cursor.fetchall()

        cursor.close()
        conexion.close()

        return render_template(
            "ver_pedido.html",
            pedido=pedido,
            detalles=detalles
        )

    except Exception as e:

        return f"ERROR: {str(e)}"


# -------------------------------------------------------
# EXPORTAR EXCEL
# -------------------------------------------------------
@app.route("/exportar_excel/<int:id_pedido>")
def exportar_excel(id_pedido):

    try:

        conexion = conectar()

        query = f"""
            SELECT
                p.ID_PEDIDO,
                p.FECHA,
                p.SERVICIO,
                p.SOLICITA,
                p.NECESIDAD,
                P.OBSERVACION,
                d.CODIGO,
                d.SUBINS,
                d.DESCRIPCION,
                d.UNIDAD,
                d.PRESENTACION,
                d.CANTIDAD
            FROM pedido p
            INNER JOIN pedido_detalle d
                ON p.ID_PEDIDO = d.ID_PEDIDO
            WHERE p.ID_PEDIDO = {id_pedido}
        """
        
        df = pd.read_sql(query, conexion)

        conexion.close()

        output = io.BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Pedido")

        output.seek(0)

        return send_file(
            output,
            download_name=f"pedido_{id_pedido}.xlsx",
            as_attachment=True
        )

    except Exception as e:

        return f"ERROR EXPORTAR EXCEL: {str(e)}"


# -------------------------------------------------------
# EXPORTAR PDF
# -------------------------------------------------------
@app.route("/exportar_pdf/<int:id_pedido>")
def exportar_pdf(id_pedido):

        try:

            conexion = conectar()
            cursor = conexion.cursor(dictionary=True)

            sql_pedido = """
                SELECT *
                FROM pedido
                WHERE ID_PEDIDO = %s
            """

            cursor.execute(sql_pedido, (id_pedido,))
            pedido = cursor.fetchone()

            sql_detalle = """
                SELECT *
                FROM pedido_detalle
                WHERE ID_PEDIDO = %s
            """

            cursor.execute(sql_detalle, (id_pedido,))
            detalles = cursor.fetchall()

            cursor.close()
            conexion.close()

            # -------------------------------------
            # CREAR PDF
            # -------------------------------------
            output = io.BytesIO()

            estilos = getSampleStyleSheet()

            def esc(text):
                if text is None:
                    return ""
                return html_mod.escape(str(text))

            # Estilos personalizados con colores hospitalarios
            estilos_pedido = ParagraphStyle(
                'PedidoPersonalizado',
                parent=estilos['BodyText'],
                fontSize=9,
                leading=12,
                textColor=colors.HexColor('#032533'),
            )

            titulo_style = ParagraphStyle(
                'TituloPersonalizado',
                parent=estilos['Title'],
                fontSize=16,
                leading=18,
                textColor=colors.HexColor('#09475d'),
                alignment=TA_CENTER,
                spaceAfter=12,
            )

            info_style = ParagraphStyle(
                'InfoPersonalizado',
                parent=estilos['BodyText'],
                fontSize=8.5,
                leading=11,
                textColor=colors.HexColor('#032533'),
                alignment=TA_LEFT,
            )

            doc = SimpleDocTemplate(
                output,
                pagesize=landscape(letter),
                leftMargin=20,
                rightMargin=20,
                topMargin=20,
                bottomMargin=20,
            )

            elementos = []

            # -------------------------------------
            # ENCABEZADO CON LOGO
            # -------------------------------------
            logo_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "static", "images", "LogoHospital-fondoTransp.png"
            )

            try:
                logo_img = Image(logo_path, width=120, height=36)
            except Exception:
                logo_img = Paragraph("Hospital Diego Paroissien", titulo_style)

            fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")

            encabezado = Table([
                [logo_img, Paragraph(f"<b>PEDIDO N° {id_pedido}</b>", titulo_style),
                 Paragraph(f"Emitido: {fecha_actual}<br/>Hospital Diego Paroissien", info_style)]
            ], colWidths=[140, 300, 160])
            encabezado.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'CENTER'),
                ('ALIGN', (2, 0), (2, 0), 'RIGHT'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ]))
            elementos.append(encabezado)
            elementos.append(Spacer(1, 10))

            # -------------------------------------
            # DATOS DEL PEDIDO
            # -------------------------------------
            fecha_str = pedido['FECHA'].strftime("%Y-%m-%d") if hasattr(pedido['FECHA'], 'strftime') else str(pedido['FECHA'])
            hora_str = str(pedido.get('HORA', ''))

            info_data = [
                [Paragraph("<b>Fecha</b>", info_style), Paragraph(esc(f"{fecha_str} {hora_str}"), info_style)],
                [Paragraph("<b>Servicio</b>", info_style), Paragraph(esc(pedido['SERVICIO'] or '-'), info_style)],
                [Paragraph("<b>Solicita</b>", info_style), Paragraph(esc(pedido['SOLICITA'] or '-'), info_style)],
                [Paragraph("<b>Necesidad</b>", info_style), Paragraph(esc(pedido['NECESIDAD'] or '-'), info_style)],
            ]

            info_table = Table(info_data, colWidths=[100, 400], hAlign='LEFT')
            info_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                ('LEFTPADDING', (1, 0), (1, -1), 8),
            ]))
            elementos.append(info_table)

            # Observación
            obs_text = esc(pedido.get('OBSERVACION', '') or 'Sin observaciones')
            elementos.append(Paragraph(f"<b>Observación:</b> {obs_text}", info_style))
            elementos.append(Spacer(1, 12))

            # -------------------------------------
            # TABLA DE DETALLE
            # -------------------------------------
            data = [[
                Paragraph("<b>Código</b>", info_style),
                Paragraph("<b>Subins</b>", info_style),
                Paragraph("<b>Descripción</b>", info_style),
                Paragraph("<b>Unidad</b>", info_style),
                Paragraph("<b>Presentación</b>", info_style),
                Paragraph("<b>Cantidad</b>", info_style)
            ]]

            for d in detalles:
                descripcion = Paragraph(esc(d["DESCRIPCION"]), info_style)
                data.append([
                    Paragraph(esc(d["CODIGO"]), info_style),
                    Paragraph(esc(d["SUBINS"]), info_style),
                    descripcion,
                    Paragraph(esc(d["UNIDAD"] or '-'), info_style),
                    Paragraph(esc(d["PRESENTACION"] or '-'), info_style),
                    Paragraph(esc(d["CANTIDAD"]), info_style)
                ])

            tabla = Table(
                data,
                colWidths=[60, 50, 330, 60, 90, 55]
            )

            tabla.setStyle(TableStyle([
                # Header row
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor('#09475d')),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),

                # Grid
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),

                # Data rows
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor('#f0f9fc')),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

                # Alt row coloring
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor('#f0f9fc'), colors.white]),
            ]))

            elementos.append(tabla)

            # -------------------------------------
            # PIE DE PÁGINA
            # -------------------------------------
            elementos.append(Spacer(1, 12))
            pie = Table([[
                Paragraph("<i>Documento interno - Hospital Diego Paroissien</i>", info_style),
                Paragraph(f"<i>Im preso el: {fecha_actual}</i>", info_style)
            ]], colWidths=[450, 180])
            pie.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#64748b')),
            ]))
            elementos.append(pie)

            # -------------------------------------
            # GENERAR PDF
            # -------------------------------------
            doc.build(elementos)

            output.seek(0)

            return send_file(
                output,
                download_name=f"pedido_{id_pedido}.pdf",
                as_attachment=True,
                mimetype="application/pdf"
            )

        except Exception as e:
            app.logger.exception("Error al exportar PDF")
            return f"ERROR PDF: {str(e)}"
    


# -------------------------------------------------------
# CONSULTA DE PEDIDOS POR PERIODO
# -------------------------------------------------------
@app.route("/api/consulta_pedidos")
def api_consulta_pedidos():

    desde = request.args.get("desde", "")
    hasta = request.args.get("hasta", "")
    necesidad = request.args.get("necesidad", "")

    conexion = conectar()
    cursor = conexion.cursor(dictionary=True)

    sql = """
        SELECT
            ID_PEDIDO,
            FECHA,
            HORA,
            SERVICIO,
            SOLICITA,
            NECESIDAD,
            OBSERVACION
        FROM pedido
        WHERE 1=1
    """

    parametros = []

    # ------------------------------------
    # SI ES COMPRAS PUEDE ELEGIR SERVICIO
    # ------------------------------------
    if session.get("nombre") == "COMPRAS":
        servicio = request.args.get("servicio", "")

        if servicio:
            sql += " AND SERVICIO LIKE %s"
            parametros.append(f"%{servicio}%")

    # ------------------------------------
    # USUARIO NORMAL SOLO SU SERVICIO
    # ------------------------------------
    else:

        servicio = session.get("nombre")

        sql += " AND SERVICIO = %s"
        parametros.append(servicio)

    if desde and hasta:
        sql += " AND FECHA BETWEEN %s AND %s"
        parametros.extend([desde, hasta])

    if necesidad:
        sql += " AND NECESIDAD LIKE %s"
        parametros.append(f"%{necesidad}%")

    sql += """
        ORDER BY FECHA DESC,
                 ID_PEDIDO DESC
    """

    cursor.execute(sql, parametros)

    datos = cursor.fetchall()

    for fila in datos:

        if fila["FECHA"]:
            fila["FECHA"] = fila["FECHA"].strftime("%Y-%m-%d")

        if fila["HORA"]:
            fila["HORA"] = str(fila["HORA"])

    cursor.close()
    conexion.close()

    return jsonify(datos)



#@app.route("/api/consulta_pedidos")
#def api_consulta_pedidos():
#
#    desde = request.args.get("desde", "")
#    hasta = request.args.get("hasta", "")
#    servicio = request.args.get("servicio", "")
#    necesidad = request.args.get("necesidad", "")
#
#    conexion = conectar()
#    cursor = conexion.cursor(dictionary=True)
#
#    sql = """
#        SELECT
#            ID_PEDIDO,
#            FECHA,
#            HORA,
#            SERVICIO,
#            SOLICITA,
#            NECESIDAD,
#            OBSERVACION
#        FROM pedido
#        WHERE 1=1
#    """
#
#    parametros = []
#
#    if desde and hasta:
#        sql += " AND FECHA BETWEEN %s AND %s"
#        parametros.extend([desde, hasta])
#
#    if servicio:
#        sql += " AND SERVICIO LIKE %s"
#        parametros.append(f"%{servicio}%")
#
#    if necesidad:
#        sql += " AND NECESIDAD LIKE %s"
#        parametros.append(f"%{necesidad}%")
#
#    sql += """
#        ORDER BY FECHA DESC,
#                 ID_PEDIDO DESC
#    """
#    cursor.execute(sql, parametros)
#
#    datos = cursor.fetchall()
#
#    for fila in datos:
#
#        if "HORA" in fila and fila["HORA"] is not None:
#            fila["HORA"] = str(fila["HORA"])
#
#        if "FECHA" in fila and fila["FECHA"] is not None:
#            fila["FECHA"] = fila["FECHA"].strftime("%Y-%m-%d")
#
#    cursor.close()
#    conexion.close()
#
#    return jsonify(datos)

# -------------------------------------------------------
# EXPORTRA A EXCEL AL CONSULTA DE PEDIDOS POR PERIODO
# -------------------------------------------------------
@app.route("/exportar_consulta_excel")
def exportar_consulta_excel():

    desde = request.args.get("desde", "")
    hasta = request.args.get("hasta", "")
    servicio = request.args.get("servicio", "")
    necesidad = request.args.get("necesidad", "")

    conexion = conectar()

    sql = """
        SELECT
            ID_PEDIDO,
            FECHA,
            HORA,
            SERVICIO,
            SOLICITA,
            NECESIDAD,
            OBSERVACION
        FROM pedido
        WHERE 1=1
    """

    parametros = []

    if desde and hasta:
        sql += " AND FECHA BETWEEN %s AND %s"
        parametros.extend([desde, hasta])

    if servicio:
        sql += " AND SERVICIO LIKE %s"
        parametros.append(f"%{servicio}%")

    if necesidad:
        sql += " AND NECESIDAD LIKE %s"
        parametros.append(f"%{necesidad}%")

    df = pd.read_sql(sql, conexion, params=parametros)

    conexion.close()

    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Pedidos"
        )

    output.seek(0)

    return send_file(
        output,
        download_name="consulta_pedidos.xlsx",
        as_attachment=True
    )


# -------------------------------------------------------
# IMPORTAR EXCEL SIDICO
# -------------------------------------------------------
@app.route("/api/importar_insumos", methods=["POST"])
def api_importar_insumos():

    try:

        if "archivoExcel" not in request.files:

            return jsonify({
                "success": False,
                "error": "No se recibió archivo"
            })

        archivo = request.files["archivoExcel"]

        if archivo.filename == "":

            return jsonify({
                "success": False,
                "error": "Debe seleccionar un archivo"
            })

        # LEER EXCEL
        df = pd.read_excel(archivo)
        print(df.columns)

        con = conectar()
        cursor = con.cursor()

        # CANTIDAD ACTUAL
        cursor.execute(
            "SELECT COUNT(*) FROM t_insumos_todo"
        )

        cantidad_anterior = cursor.fetchone()[0]

        # BORRAR TODO
        cursor.execute(
            "TRUNCATE TABLE t_insumos_todo"
        )

        sql = """
        INSERT INTO t_insumos_todo
        (
            INSUMO,
            SUBINS,
            DESCRIPCI,
            PRESENTACI,
            SOLICITADO,
            PRECIO_REF,
            ESTADO
        )
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        """

        contador = 0

        for _, row in df.iterrows():

            insumo = (
                str(row["Insumo"])
                if pd.notna(row["Insumo"])
                else ""
            )

            subins = (
                int(row["SubIns."])
                if pd.notna(row["SubIns."])
                else 0
            )

            descripcion = (
                str(row["Descripción Insumo"])
                if pd.notna(row["Descripción Insumo"])
                else ""
            )

            presentacion = (
                str(row["Presentación"])
                if pd.notna(row["Presentación"])
                else ""
            )

            solicitado = (
                str(row["Solicitado"])
                if pd.notna(row["Solicitado"])
                else ""
            )

            precio = (
                float(row["Precio Ref."])
                if pd.notna(row["Precio Ref."])
                else 0
            )

            estado = (
                str(row["Estado"])
                if pd.notna(row["Estado"])
                else ""
            )

            cursor.execute(sql, (
                insumo,
                subins,
                descripcion,
                presentacion,
                solicitado,
                precio,
                estado
            ))

            contador += 1

        con.commit()

        cursor.close()
        con.close()

        return jsonify({
            "success": True,
            "eliminados": cantidad_anterior,
            "importados": contador
        })

    except Exception as e:

        return jsonify({
            "success": False,
            "error": str(e)
        })
    
#------------------------------------------------------
# MAIN
# -------------------------------------------------------
if __name__ == "__main__":

    app.run(
        debug=True
    )

