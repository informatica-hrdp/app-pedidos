"""Consulta y detalle de pedidos con permisos y filtros."""

from datetime import date, time

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Servicio, Usuario
from cuentas.roles import ADMINISTRADOR, COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido, PedidoDetalle


class ConsultaBase(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.persona_a = self.crear("persona.alfa", SERVICIO, self.servicio_a)
        self.persona_b = self.crear("persona.beta", SERVICIO, self.servicio_b)
        self.compras = self.crear("persona.compras", COMPRAS)
        self.administrador = self.crear("persona.admin", ADMINISTRADOR, is_staff=True)
        self.pedido_a1 = self.pedido(self.servicio_a, date(2026, 11, 1), Necesidad.URGENTE)
        self.pedido_a2 = self.pedido(self.servicio_a, date(2026, 11, 3), Necesidad.POR_RECETA)
        self.pedido_b1 = self.pedido(self.servicio_b, date(2026, 11, 2), Necesidad.URGENTE)

    def crear(self, username, rol, servicio=None, is_staff=False):
        persona = Usuario.objects.create_user(
            username=username,
            password="clave-ficticia-01",
            servicio=servicio,
            is_staff=is_staff,
        )
        persona.groups.add(Group.objects.get(name=rol))
        return persona

    def pedido(self, servicio, fecha, necesidad, hora=time(9, 0)):
        pedido = Pedido.objects.create(
            servicio=servicio,
            necesidad=necesidad,
            firma=f"{servicio.pk}{fecha}".ljust(64, "0"),
            fecha=fecha,
            hora=hora,
            solicita="Persona Prueba",
        )
        PedidoDetalle.objects.create(
            pedido=pedido,
            codigo="0101",
            subins=0,
            descripcion="Guante de examen",
            unidad="caja",
            presentacion="Caja x 100",
            cantidad="2",
        )
        return pedido

    def consultar(self, **parametros):
        return self.client.get(reverse("consulta_pedidos"), parametros)


class ConsultaPermisosTests(ConsultaBase):
    def test_anonimo_va_al_login(self):
        respuesta = self.consultar()
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_servicio_ve_solo_los_pedidos_de_su_servicio(self):
        self.client.force_login(self.persona_a)
        respuesta = self.consultar()
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, f"Pedido {self.pedido_a1.pk}")
        self.assertContains(respuesta, f"Pedido {self.pedido_a2.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_b1.pk}")

    def test_compras_ve_todos_los_pedidos(self):
        self.client.force_login(self.compras)
        respuesta = self.consultar()
        for pedido in (self.pedido_a1, self.pedido_a2, self.pedido_b1):
            self.assertContains(respuesta, f"Pedido {pedido.pk}")

    def test_administrador_ve_la_consulta_vacia(self):
        self.client.force_login(self.administrador)
        respuesta = self.consultar()
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, f"Pedido {self.pedido_a1.pk}")


class ConsultaFiltrosTests(ConsultaBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.compras)

    def test_filtra_por_servicio_solo_para_compras(self):
        respuesta = self.consultar(servicio=self.servicio_b.pk)
        self.assertContains(respuesta, f"Pedido {self.pedido_b1.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_a1.pk}")

    def test_servicio_no_puede_filtrar_por_otro_servicio(self):
        self.client.force_login(self.persona_a)
        respuesta = self.consultar(servicio=self.servicio_b.pk)
        self.assertContains(respuesta, f"Pedido {self.pedido_a1.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_b1.pk}")

    def test_filtra_por_necesidad(self):
        respuesta = self.consultar(necesidad=Necesidad.POR_RECETA)
        self.assertContains(respuesta, f"Pedido {self.pedido_a2.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_a1.pk}")

    def test_filtra_por_rango_de_fechas_en_formato_argentino(self):
        respuesta = self.consultar(desde="02/11/2026", hasta="03/11/2026")
        self.assertContains(respuesta, f"Pedido {self.pedido_a2.pk}")
        self.assertContains(respuesta, f"Pedido {self.pedido_b1.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_a1.pk}")

    def test_filtra_por_rango_de_fechas_en_formato_iso(self):
        respuesta = self.consultar(desde="2026-11-03")
        self.assertContains(respuesta, f"Pedido {self.pedido_a2.pk}")
        self.assertNotContains(respuesta, f"Pedido {self.pedido_a1.pk}")

    def test_fechas_invalidas_se_ignoran(self):
        respuesta = self.consultar(desde="32/13/2026")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, f"Pedido {self.pedido_a1.pk}")

    def test_ordena_del_mas_nuevo_al_mas_viejo(self):
        respuesta = self.consultar()
        contenido = respuesta.content.decode()
        posicion_nuevo = contenido.index(f"Pedido {self.pedido_a2.pk}")
        posicion_viejo = contenido.index(f"Pedido {self.pedido_a1.pk}")
        self.assertLess(posicion_nuevo, posicion_viejo)


class DetallePedidoTests(ConsultaBase):
    def test_servicio_ve_el_detalle_de_su_pedido(self):
        self.client.force_login(self.persona_a)
        respuesta = self.client.get(
            reverse("detalle_pedido", args=[self.pedido_a1.pk])
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Guante de examen")
        self.assertContains(respuesta, "Urgente")

    def test_servicio_no_ve_el_pedido_de_otro_servicio(self):
        self.client.force_login(self.persona_a)
        respuesta = self.client.get(
            reverse("detalle_pedido", args=[self.pedido_b1.pk])
        )
        self.assertEqual(respuesta.status_code, 404)

    def test_compras_ve_cualquier_pedido(self):
        self.client.force_login(self.compras)
        respuesta = self.client.get(
            reverse("detalle_pedido", args=[self.pedido_b1.pk])
        )
        self.assertEqual(respuesta.status_code, 200)

    def test_pedido_inexistente_da_404(self):
        self.client.force_login(self.compras)
        respuesta = self.client.get(reverse("detalle_pedido", args=[9999]))
        self.assertEqual(respuesta.status_code, 404)

    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(reverse("detalle_pedido", args=[self.pedido_a1.pk]))
        self.assertEqual(respuesta.status_code, 302)

    def test_el_detalle_no_se_edita_ni_se_elimina(self):
        self.client.force_login(self.persona_a)
        url = reverse("detalle_pedido", args=[self.pedido_a1.pk])
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertTrue(Pedido.objects.filter(pk=self.pedido_a1.pk).exists())


class ConsultaInterfazTests(ConsultaBase):
    def test_la_consulta_incluye_filtros_y_exportacion(self):
        self.client.force_login(self.compras)
        respuesta = self.consultar()
        self.assertEqual(respuesta.status_code, 200)
        for fragmento in (
            'id="filtros-consulta"',
            'name="desde"',
            'name="hasta"',
            'name="servicio"',
            'name="necesidad"',
            'id="consulta-exportar"',
            'id="consulta-tabla"',
            'id="consulta-tarjetas"',
            'id="consulta-total"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)
        self.assertContains(respuesta, "Filtrar")
        self.assertContains(respuesta, "Limpiar")
        self.assertContains(respuesta, "Exportar Excel")
        self.assertContains(respuesta, "3 pedidos")

    def test_la_exportacion_conserva_los_filtros(self):
        self.client.force_login(self.compras)
        respuesta = self.consultar(
            desde="02/11/2026",
            hasta="03/11/2026",
            necesidad=Necesidad.URGENTE,
            servicio=self.servicio_b.pk,
        )
        self.assertContains(respuesta, "desde=02%2F11%2F2026")
        self.assertContains(respuesta, "hasta=03%2F11%2F2026")
        self.assertContains(respuesta, "necesidad=Urgente")
        self.assertContains(respuesta, f"servicio={self.servicio_b.pk}")
        self.assertContains(respuesta, "1 pedido")

    def test_la_exportacion_sin_filtros_no_agrega_consulta(self):
        self.client.force_login(self.persona_a)
        respuesta = self.consultar()
        self.assertContains(respuesta, 'href="/pedidos/excel"')

    def test_solo_compras_ve_el_filtro_de_servicio(self):
        self.client.force_login(self.persona_a)
        respuesta = self.consultar()
        self.assertNotContains(respuesta, 'name="servicio"')
        self.client.force_login(self.compras)
        respuesta = self.consultar()
        self.assertContains(respuesta, 'name="servicio"')

    def test_la_consulta_muestra_la_tabla_y_las_tarjetas(self):
        self.client.force_login(self.persona_a)
        respuesta = self.consultar()
        self.assertContains(respuesta, 'id="consulta-tabla"')
        self.assertContains(respuesta, 'id="consulta-tarjetas"')
        self.assertContains(respuesta, "Ver detalle")
        self.assertContains(respuesta, f"Pedido {self.pedido_a1.pk}", count=2)
        self.assertContains(respuesta, f"Pedido {self.pedido_a2.pk}", count=2)
        self.assertNotContains(respuesta, f"Pedido {self.pedido_b1.pk}")

    def test_la_consulta_sin_pedidos_muestra_el_estado_vacio(self):
        self.client.force_login(self.administrador)
        respuesta = self.consultar()
        self.assertContains(respuesta, 'id="consulta-vacia"')
        self.assertContains(respuesta, "No hay pedidos para mostrar")
        self.assertContains(respuesta, "0 pedidos")
        self.assertContains(respuesta, "Exportar Excel")


class DetalleInterfazTests(ConsultaBase):
    def test_el_detalle_incluye_exportaciones_tabla_y_tarjetas(self):
        self.client.force_login(self.persona_a)
        respuesta = self.client.get(
            reverse("detalle_pedido", args=[self.pedido_a1.pk])
        )
        for fragmento in (
            'id="detalle-exportar-excel"',
            'id="detalle-exportar-pdf"',
            'id="detalle-datos"',
            'id="detalle-tabla"',
            'id="detalle-tarjetas"',
            'id="detalle-total"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)
        self.assertContains(
            respuesta,
            f'href="{reverse("exportar_pedido_excel", args=[self.pedido_a1.pk])}"',
        )
        self.assertContains(
            respuesta,
            f'href="{reverse("exportar_pedido_pdf", args=[self.pedido_a1.pk])}"',
        )
        self.assertContains(respuesta, "Volver al listado")
        self.assertContains(respuesta, "Guante de examen", count=2)
        self.assertContains(respuesta, "Caja x 100", count=2)
        self.assertContains(respuesta, "Renglón 1")
        self.assertContains(respuesta, ">2<", count=2)
        self.assertContains(respuesta, "1 insumo")
        self.assertContains(respuesta, "Persona Prueba")
        self.assertContains(respuesta, "Urgente")

    def test_el_detalle_sin_solicita_muestra_guion(self):
        pedido = Pedido.objects.create(
            servicio=self.servicio_a,
            necesidad=Necesidad.URGENTE,
            fecha=date(2026, 11, 4),
            hora=time(9, 0),
            firma="9" * 64,
            solicita="",
        )
        PedidoDetalle.objects.create(
            pedido=pedido,
            codigo="0303",
            subins=0,
            descripcion="Venda de gasa",
            unidad="rollo",
            presentacion="Rollo x 10",
            cantidad="3",
        )
        self.client.force_login(self.persona_a)
        respuesta = self.client.get(reverse("detalle_pedido", args=[pedido.pk]))
        self.assertContains(respuesta, "Solicita")
        self.assertContains(respuesta, "—")
