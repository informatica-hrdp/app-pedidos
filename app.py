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
    Image, KeepTogether, PageBreak, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 7.5)
        self.setFillColor(colors.HexColor('#64748b'))
        # Línea inferior
        self.setStrokeColor(colors.HexColor('#cbd5e1'))
        self.setLineWidth(0.75)
        self.line(28, 28, 792 - 28, 28)
        # Pie izquierdo
        self.drawString(28, 17, 'Hospital Interzonal General de Agudos "Dr. Diego Paroissien" • Documento Oficial Interno • Sistema de Pedidos')
        # Pie derecho
        page_text = f"Página {self._pageNumber} de {page_count}"
        self.drawRightString(792 - 28, 17, page_text)
        self.restoreState()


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

    if not login_required():
        return redirect("/login")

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

    if not login_required():
        return jsonify({"error": "No autenticado"}), 401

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

    if not login_required():
        return jsonify({"success": False, "error": "No autenticado"}), 401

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

    if not login_required():
        return redirect("/login")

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

    if not login_required():
        return redirect("/login")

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

    if not login_required():
        return jsonify({"error": "No autenticado"}), 401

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

            if not login_required():
                return "No autenticado", 401

            conexion = conectar()
            cursor = conexion.cursor(dictionary=True)

            sql_pedido = """
                SELECT *
                FROM pedido
                WHERE ID_PEDIDO = %s
            """

            cursor.execute(sql_pedido, (id_pedido,))
            pedido = cursor.fetchone()

            if not pedido:
                cursor.close()
                conexion.close()
                return "Pedido no encontrado", 404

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

            PAGE_W = 792
            PAGE_H = 612
            MARGIN = 28

            doc = SimpleDocTemplate(
                output,
                pagesize=landscape(letter),
                leftMargin=MARGIN,
                rightMargin=MARGIN,
                topMargin=MARGIN,
                bottomMargin=36,
            )

            def esc(text):
                if text is None:
                    return ""
                return html_mod.escape(str(text))

            estilos = getSampleStyleSheet()

            # Estilos personalizados
            style_title = ParagraphStyle(
                'HeaderTitle',
                parent=estilos['Title'],
                fontName='Helvetica-Bold',
                fontSize=18,
                leading=22,
                textColor=colors.HexColor('#09475d'),
                alignment=TA_RIGHT,
                spaceAfter=3
            )

            style_subtitle = ParagraphStyle(
                'HeaderSubtitle',
                parent=estilos['Normal'],
                fontName='Helvetica-Bold',
                fontSize=8,
                leading=10,
                textColor=colors.HexColor('#0284c7'),
                alignment=TA_RIGHT,
                spaceAfter=3
            )

            style_emision = ParagraphStyle(
                'HeaderEmision',
                parent=estilos['Normal'],
                fontName='Helvetica',
                fontSize=8,
                leading=10.5,
                textColor=colors.HexColor('#475569'),
                alignment=TA_RIGHT
            )

            style_hosp_sub = ParagraphStyle(
                'HospSub',
                parent=estilos['Normal'],
                fontName='Helvetica',
                fontSize=7.5,
                leading=9.5,
                textColor=colors.HexColor('#64748b'),
                alignment=TA_LEFT
            )

            style_card_label = ParagraphStyle(
                'CardLabel',
                parent=estilos['Normal'],
                fontName='Helvetica-Bold',
                fontSize=8,
                leading=10,
                textColor=colors.HexColor('#09475d')
            )

            style_card_val = ParagraphStyle(
                'CardVal',
                parent=estilos['Normal'],
                fontName='Helvetica',
                fontSize=8.5,
                leading=11,
                textColor=colors.HexColor('#1e293b')
            )

            style_th = ParagraphStyle(
                'TableHeader',
                parent=estilos['Normal'],
                fontName='Helvetica-Bold',
                fontSize=8,
                leading=10,
                textColor=colors.white,
                alignment=TA_CENTER
            )

            style_td = ParagraphStyle(
                'TableCell',
                parent=estilos['Normal'],
                fontName='Helvetica',
                fontSize=8,
                leading=10.5,
                textColor=colors.HexColor('#1e293b')
            )

            style_td_center = ParagraphStyle(
                'TableCellCenter',
                parent=style_td,
                alignment=TA_CENTER
            )

            style_td_right = ParagraphStyle(
                'TableCellRight',
                parent=style_td,
                alignment=TA_RIGHT
            )

            style_firmas_title = ParagraphStyle(
                'FirmasTitle',
                parent=estilos['Normal'],
                fontName='Helvetica-Bold',
                fontSize=8,
                leading=10,
                textColor=colors.HexColor('#09475d'),
                alignment=TA_CENTER
            )

            style_firmas_sub = ParagraphStyle(
                'FirmasSub',
                parent=estilos['Normal'],
                fontName='Helvetica',
                fontSize=7,
                leading=9,
                textColor=colors.HexColor('#64748b'),
                alignment=TA_CENTER
            )

            elementos = []

            # -------------------------------------
            # 1. ENCABEZADO CON LOGO Y TÍTULO
            # -------------------------------------
            logo_path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "static", "images", "LogoHospital-fondoTransp.png"
            )
            try:
                logo_img = Image(logo_path, width=175, height=32.6)
            except Exception:
                logo_img = Paragraph("<b>HOSPITAL DIEGO PAROISSIEN</b>", style_card_label)

            header_left = [
                logo_img,
                Spacer(1, 3),
                Paragraph('Hospital Interzonal General de Agudos "Dr. Diego Paroissien"', style_hosp_sub)
            ]

            header_right = [
                Paragraph("SISTEMA DE GESTIÓN DE SUMINISTROS HOSPITALARIOS", style_subtitle),
                Paragraph(f"PEDIDO PARA COMPRA N° {id_pedido}", style_title),
                Paragraph(f"Fecha de Impresión: <b>{datetime.now().strftime('%d/%m/%Y %H:%M')}</b>", style_emision)
            ]

            header_table = Table([[header_left, header_right]], colWidths=[336, 400])
            header_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            elementos.append(header_table)

            # Línea divisoria decorativa
            elementos.append(HRFlowable(width="100%", thickness=2.5, color=colors.HexColor('#09475d'), spaceBefore=2, spaceAfter=8))

            # -------------------------------------
            # 2. TARJETA DE DATOS DEL PEDIDO
            # -------------------------------------
            if hasattr(pedido['FECHA'], 'strftime'):
                fecha_str = pedido['FECHA'].strftime("%d/%m/%Y")
            else:
                try:
                    fecha_str = datetime.strptime(str(pedido['FECHA']), "%Y-%m-%d").strftime("%d/%m/%Y")
                except Exception:
                    fecha_str = str(pedido['FECHA'])

            hora_val = pedido.get('HORA')
            if hasattr(hora_val, 'strftime'):
                hora_str = hora_val.strftime("%H:%M:%S")
            elif isinstance(hora_val, timedelta):
                total_sec = int(hora_val.total_seconds())
                h = total_sec // 3600
                m = (total_sec % 3600) // 60
                s = total_sec % 60
                hora_str = f"{h:02d}:{m:02d}:{s:02d}"
            else:
                hora_str = str(hora_val or '')

            necesidad_val = str(pedido.get('NECESIDAD', '') or 'Normal').strip()
            is_urgente = "urgente" in necesidad_val.lower()

            if is_urgente:
                necesidad_html = '<font color="#b91c1c"><b>URGENTE</b></font>'
            else:
                necesidad_html = f'<font color="#0284c7"><b>{esc(necesidad_val)}</b></font>'

            card_data = [
                [
                    Paragraph("<b>SERVICIO SOLICITANTE:</b>", style_card_label),
                    Paragraph(esc(pedido['SERVICIO'] or '-'), style_card_val),
                    Paragraph("<b>FECHA DEL PEDIDO:</b>", style_card_label),
                    Paragraph(esc(f"{fecha_str} {hora_str}"), style_card_val),
                ],
                [
                    Paragraph("<b>SOLICITADO POR:</b>", style_card_label),
                    Paragraph(esc(pedido['SOLICITA'] or 'Personal de Servicio'), style_card_val),
                    Paragraph("<b>PRIORIDAD / NECESIDAD:</b>", style_card_label),
                    Paragraph(necesidad_html, style_card_val),
                ],
                [
                    Paragraph("<b>OBSERVACIONES:</b>", style_card_label),
                    Paragraph(esc(pedido.get('OBSERVACION', '') or 'Sin observaciones.'), style_card_val),
                    "", ""
                ]
            ]

            card_table = Table(card_data, colWidths=[130, 238, 140, 228])
            card_table.setStyle(TableStyle([
                ('SPAN', (1, 2), (3, 2)),
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8fafc')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#cbd5e1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 4.5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4.5),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ]))
            elementos.append(card_table)
            elementos.append(Spacer(1, 10))

            # -------------------------------------
            # 3. TABLA DE DETALLE DE INSUMOS
            # -------------------------------------
            col_widths = [30, 75, 50, 355, 95, 60, 71]

            table_data = [[
                Paragraph("<b>N°</b>", style_th),
                Paragraph("<b>CÓDIGO</b>", style_th),
                Paragraph("<b>SUBINS</b>", style_th),
                Paragraph("<b>DESCRIPCIÓN DEL INSUMO / ARTÍCULO</b>", style_th),
                Paragraph("<b>PRESENTACIÓN</b>", style_th),
                Paragraph("<b>UNIDAD</b>", style_th),
                Paragraph("<b>CANTIDAD</b>", style_th),
            ]]

            total_cant = 0
            for idx, d in enumerate(detalles, start=1):
                cant = d.get("CANTIDAD", 0)
                try:
                    cant_float = float(cant)
                    cant_str = f"{cant_float:g}"
                    total_cant += cant_float
                except Exception:
                    cant_str = str(cant)

                table_data.append([
                    Paragraph(str(idx), style_td_center),
                    Paragraph(esc(d["CODIGO"]), style_td_center),
                    Paragraph(esc(d["SUBINS"]), style_td_center),
                    Paragraph(esc(d["DESCRIPCION"]), style_td),
                    Paragraph(esc(d["PRESENTACION"] or '-'), style_td_center),
                    Paragraph(esc(d["UNIDAD"] or '-'), style_td_center),
                    Paragraph(f"<b>{cant_str}</b>", style_td_center),
                ])

            table_data.append([
                Paragraph(f"<b>TOTAL RENGLONES: {len(detalles)}</b>", style_card_label),
                "", "", "", "",
                Paragraph("<b>TOTAL:</b>", style_td_right),
                Paragraph(f"<b>{total_cant:g}</b>", style_td_center)
            ])

            detalle_table = Table(table_data, colWidths=col_widths, repeatRows=1)
            last_row_idx = len(table_data) - 1

            t_style = [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#09475d')),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, 0), 6),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#09475d')),
                ('ROWBACKGROUNDS', (0, 1), (-1, last_row_idx - 1), [colors.white, colors.HexColor('#f8fafc')]),
                ('TOPPADDING', (0, 1), (-1, last_row_idx - 1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, last_row_idx - 1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 5),
                ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                ('SPAN', (0, last_row_idx), (4, last_row_idx)),
                ('BACKGROUND', (0, last_row_idx), (-1, last_row_idx), colors.HexColor('#e2e8f0')),
                ('TOPPADDING', (0, last_row_idx), (-1, last_row_idx), 5),
                ('BOTTOMPADDING', (0, last_row_idx), (-1, last_row_idx), 5),
            ]
            detalle_table.setStyle(TableStyle(t_style))
            elementos.append(detalle_table)

            # -------------------------------------
            # 4. BLOQUE DE FIRMAS Y AUTORIZACIÓN
            # -------------------------------------
            firmas_data = [
                [
                    Paragraph("<b>SOLICITANTE</b>", style_firmas_title),
                    Paragraph("<b>JEFE DE SERVICIO</b>", style_firmas_title),
                    Paragraph("<b>DEPARTAMENTO DE COMPRAS</b>", style_firmas_title),
                ],
                [
                    Paragraph("Firma y Aclaración", style_firmas_sub),
                    Paragraph("Firma y Sello", style_firmas_sub),
                    Paragraph("Recepción y Autorización", style_firmas_sub),
                ]
            ]

            inner_firmas = Table(firmas_data, colWidths=[220, 220, 220], rowHeights=[14, 12])
            inner_firmas.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LINEABOVE', (0, 0), (0, 0), 1, colors.HexColor('#64748b')),
                ('LINEABOVE', (1, 0), (1, 0), 1, colors.HexColor('#64748b')),
                ('LINEABOVE', (2, 0), (2, 0), 1, colors.HexColor('#64748b')),
                ('LEFTPADDING', (0, 0), (-1, -1), 20),
                ('RIGHTPADDING', (0, 0), (-1, -1), 20),
                ('TOPPADDING', (0, 0), (-1, 0), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ]))

            firmas_outer = Table([[inner_firmas]], colWidths=[736], hAlign='CENTER')
            firmas_outer.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('LEFTPADDING', (0, 0), (-1, -1), 30),
                ('RIGHTPADDING', (0, 0), (-1, -1), 30),
            ]))

            elementos.append(KeepTogether([
                Spacer(1, 24),
                firmas_outer
            ]))

            # -------------------------------------
            # 5. GENERAR PDF CON NUMERACIÓN DE PÁGINAS
            # -------------------------------------
            doc.build(elementos, canvasmaker=NumberedCanvas)

            output.seek(0)

            return send_file(
                output,
                download_name=f"pedido_compra_{id_pedido}.pdf",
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

    if not login_required():
        return jsonify({"error": "No autenticado"}), 401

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

    if not login_required():
        return jsonify({"error": "No autenticado"}), 401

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

