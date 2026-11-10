/* Alta de pedidos: búsqueda con debounce, modal de cantidad y detalle. */
(() => {
  "use strict";

  const ESPERA_BUSQUEDA = 300;
  const MAXIMO_DESCRIPCION = 300;

  function iniciar() {
    const form = document.getElementById("form-nuevo-pedido");
    const buscador = document.getElementById("buscador");
    const buscar = document.getElementById("buscar-insumos");
    const limpiar = document.getElementById("limpiar-busqueda");
    const spinner = document.getElementById("spinner-busqueda");
    const panel = document.getElementById("panel-resultados");
    const lista = document.getElementById("resultados-insumos");
    const estado = document.getElementById("resultados-estado");
    const vacio = document.getElementById("resultados-vacio");
    const mensaje = document.getElementById("mensaje-busqueda");
    const itemsInput = document.getElementById("items");
    const cuerpo = document.getElementById("detalle-cuerpo");
    const vacioEscritorio = document.getElementById("detalle-vacio-escritorio");
    const listaMovil = document.getElementById("detalle-movil-items");
    const vacioMovil = document.getElementById("detalle-vacio-movil");
    const total = document.getElementById("total-insumos");
    const totalEtiqueta = document.getElementById("total-etiqueta");
    const plantillaResultado = document.getElementById("plantilla-resultado");
    const plantillaFila = document.getElementById("plantilla-fila");
    const plantillaTarjeta = document.getElementById("plantilla-tarjeta");
    const servicio = document.getElementById("servicio");
    const necesidad = document.getElementById("necesidad");
    const resumen = document.getElementById("resumen-errores");
    const errorServicio = document.getElementById("error-servicio");
    const errorNecesidad = document.getElementById("error-necesidad");
    const errorItems = document.getElementById("error-items");
    const modal = document.getElementById("modal-insumo");
    const modalCerrar = document.getElementById("modal-cerrar");
    const modalCodigo = document.getElementById("modal-codigo");
    const modalSubins = document.getElementById("modal-subins");
    const modalDescripcion = document.getElementById("modal-descripcion");
    const modalPresentacion = document.getElementById("modal-presentacion");
    const cantidad = document.getElementById("modal-cantidad");
    const errorCantidad = document.getElementById("error-cantidad");
    const observacion = document.getElementById("modal-observacion");
    const ayudaObservacion = document.getElementById("modal-observacion-ayuda");
    const modalCancelar = document.getElementById("modal-cancelar");
    const modalAgregar = document.getElementById("modal-agregar");
    const avisoDuplicado = document.getElementById("aviso-duplicado");
    const avisoDuplicadoTexto = document.getElementById("aviso-duplicado-texto");
    const confirmado = document.getElementById("confirmado");
    const botonGuardar = document.getElementById("guardar-pedido");

    if (
      !form ||
      !buscador ||
      !buscar ||
      !panel ||
      !lista ||
      !itemsInput ||
      !plantillaResultado ||
      !plantillaFila ||
      !plantillaTarjeta ||
      !modal
    ) {
      return;
    }

    const urlBuscar = buscador.dataset.urlBuscar;
    const esCompras = form.dataset.esCompras === "1";
    const sinServicio = !esCompras && form.dataset.tieneServicio === "0";

    let detalles = [];
    let resultados = [];
    let indiceActivo = -1;
    let itemSeleccionado = null;
    let temporizador = null;
    let controlador = null;
    let enviando = false;

    function normalizarItem(item) {
      return {
        codigo: String(item.codigo ?? "").trim(),
        subins: Number(item.subins ?? 0) || 0,
        descripcion: String(item.descripcion ?? "").trim(),
        unidad: String(item.unidad ?? "").trim(),
        presentacion: String(item.presentacion ?? "").trim(),
        cantidad: String(item.cantidad ?? "").trim(),
        observacion: String(item.observacion ?? "").trim(),
      };
    }

    function leerItemsIniciales() {
      try {
        const inicial = JSON.parse(itemsInput.value || "[]");
        if (!Array.isArray(inicial)) return [];
        return inicial
          .filter((item) => item && typeof item === "object")
          .map(normalizarItem);
      } catch (error) {
        return [];
      }
    }

    function actualizarItems() {
      itemsInput.value = JSON.stringify(
        detalles.map((detalle) => ({
          codigo: detalle.codigo,
          subins: detalle.subins,
          descripcion: detalle.descripcion,
          unidad: detalle.unidad,
          presentacion: detalle.presentacion,
          cantidad: detalle.cantidad,
          observacion: detalle.observacion,
        }))
      );
    }

    function anunciar(texto, tipo) {
      if (!mensaje) return;
      mensaje.textContent = texto;
      mensaje.dataset.tipo = tipo || "ok";
      mensaje.classList.remove("hidden");
    }

    function limpiarMensaje() {
      if (!mensaje) return;
      mensaje.textContent = "";
      mensaje.classList.add("hidden");
    }

    function ocultarErrorItems() {
      if (!errorItems) return;
      errorItems.textContent = "";
      errorItems.classList.add("hidden");
      buscar.removeAttribute("aria-invalid");
    }

    function quitar(indice) {
      detalles.splice(indice, 1);
      reiniciarConfirmacion();
      render();
      anunciar("Insumo quitado del pedido.", "ok");
      buscar.focus();
    }

    function crearFila(detalle, indice) {
      const fila = plantillaFila.content.firstElementChild.cloneNode(true);
      fila.querySelector('[data-campo="codigo"]').textContent = detalle.codigo || "—";
      fila.querySelector('[data-campo="subins"]').textContent = String(detalle.subins);
      fila.querySelector('[data-campo="descripcion"]').textContent =
        detalle.descripcion || "Sin descripción";
      fila.querySelector('[data-campo="observacion"]').textContent = detalle.observacion
        ? ` - ${detalle.observacion}`
        : "";
      fila.querySelector('[data-campo="presentacion"]').textContent =
        detalle.presentacion || "—";
      fila.querySelector('[data-campo="cantidad"]').textContent = detalle.cantidad;
      const boton = fila.querySelector('[data-accion="quitar"]');
      boton.setAttribute("aria-label", `Quitar ${detalle.descripcion || "insumo"}`);
      boton.addEventListener("click", () => quitar(indice));
      return fila;
    }

    function crearTarjeta(detalle, indice) {
      const tarjeta = plantillaTarjeta.content.firstElementChild.cloneNode(true);
      tarjeta.querySelector('[data-campo="codigo"]').textContent = detalle.codigo || "—";
      tarjeta.querySelector('[data-campo="subins"]').textContent = String(detalle.subins);
      tarjeta.querySelector('[data-campo="descripcion"]').textContent =
        detalle.descripcion || "Sin descripción";
      tarjeta.querySelector('[data-campo="observacion"]').textContent = detalle.observacion
        ? ` - ${detalle.observacion}`
        : "";
      tarjeta.querySelector('[data-campo="presentacion"]').textContent =
        detalle.presentacion || "—";
      tarjeta.querySelector('[data-campo="cantidad"]').textContent = detalle.cantidad;
      const boton = tarjeta.querySelector('[data-accion="quitar"]');
      boton.setAttribute("aria-label", `Quitar ${detalle.descripcion || "insumo"}`);
      boton.addEventListener("click", () => quitar(indice));
      return tarjeta;
    }

    function render() {
      actualizarItems();
      cuerpo.replaceChildren();
      listaMovil.replaceChildren();
      detalles.forEach((detalle, indice) => {
        cuerpo.append(crearFila(detalle, indice));
        listaMovil.append(crearTarjeta(detalle, indice));
      });
      vacioEscritorio.classList.toggle("hidden", detalles.length > 0);
      vacioMovil.classList.toggle("hidden", detalles.length > 0);
      total.textContent = String(detalles.length);
      totalEtiqueta.textContent = detalles.length === 1 ? "insumo" : "insumos";
      ocultarErrorItems();
    }

    function abrirPanel() {
      panel.classList.remove("hidden");
      buscar.setAttribute("aria-expanded", "true");
    }

    function cerrarPanel() {
      panel.classList.add("hidden");
      buscar.setAttribute("aria-expanded", "false");
      buscar.removeAttribute("aria-activedescendant");
      indiceActivo = -1;
    }

    function activar(indice) {
      if (indice < 0 || indice >= resultados.length) return;
      const opciones = Array.from(lista.children);
      opciones.forEach((opcion, posicion) => {
        const activa = posicion === indice;
        opcion.setAttribute("aria-selected", activa ? "true" : "false");
        opcion.classList.toggle("bg-marca-50", activa);
        opcion.classList.toggle("ring-2", activa);
        opcion.classList.toggle("ring-inset", activa);
        opcion.classList.toggle("ring-marca-300", activa);
      });
      indiceActivo = indice;
      const activa = opciones[indice];
      if (activa) {
        buscar.setAttribute("aria-activedescendant", activa.id);
        activa.scrollIntoView({ block: "nearest" });
      }
    }

    function mostrarResultados(datos, textoVacio) {
      resultados = datos;
      indiceActivo = -1;
      lista.replaceChildren();
      if (!datos.length) {
        vacio.textContent = textoVacio || "No se encontraron insumos.";
        vacio.classList.remove("hidden");
        estado.textContent = "Sin coincidencias";
        abrirPanel();
        return;
      }
      vacio.classList.add("hidden");
      estado.textContent = `${datos.length} ${
        datos.length === 1 ? "insumo encontrado" : "insumos encontrados"
      }`;
      datos.forEach((item, indice) => {
        const opcion = plantillaResultado.content.firstElementChild.cloneNode(true);
        opcion.id = `resultado-${indice}`;
        opcion.dataset.indice = String(indice);
        opcion.querySelector('[data-campo="descripcion"]').textContent =
          item.descripcion || "Sin descripción";
        opcion.querySelector('[data-campo="codigo"]').textContent =
          `Cód. ${item.insumo || "—"} · Subins. ${item.subins ?? 0}`;
        const presentacion = String(item.presentacion || "").trim();
        opcion.querySelector('[data-campo="presentacion"]').textContent = presentacion
          ? `Presentación: ${presentacion}`
          : "Sin presentación";
        opcion.addEventListener("click", () => seleccionar(indice));
        opcion.addEventListener("mouseenter", () => activar(indice));
        lista.append(opcion);
      });
      abrirPanel();
    }

    function mostrarErrorBusqueda(texto) {
      resultados = [];
      indiceActivo = -1;
      lista.replaceChildren();
      vacio.textContent = texto;
      vacio.classList.remove("hidden");
      estado.textContent = "No se pudo buscar";
      abrirPanel();
    }

    async function buscarInsumos(texto) {
      const controladorActual = new AbortController();
      controlador = controladorActual;
      spinner.classList.remove("hidden");
      buscar.setAttribute("aria-busy", "true");
      estado.textContent = "Buscando insumos...";
      try {
        const respuesta = await fetch(`${urlBuscar}?q=${encodeURIComponent(texto)}`, {
          signal: controladorActual.signal,
          headers: { Accept: "application/json" },
        });
        if (!respuesta.ok) {
          if (respuesta.status === 403) throw new Error("sesion");
          throw new Error("servidor");
        }
        const datos = await respuesta.json();
        if (controlador !== controladorActual) return;
        mostrarResultados(
          Array.isArray(datos.resultados) ? datos.resultados : [],
          String(datos.mensaje || "")
        );
      } catch (error) {
        if (error.name === "AbortError") return;
        if (controlador !== controladorActual) return;
        mostrarErrorBusqueda(
          error.message === "sesion"
            ? "Tu sesión venció. Recargá la página e ingresá de nuevo."
            : "No se pudieron cargar los insumos. Intentá de nuevo."
        );
      } finally {
        if (controlador === controladorActual) {
          spinner.classList.add("hidden");
          buscar.setAttribute("aria-busy", "false");
        }
      }
    }

    function seleccionar(indice) {
      const item = resultados[indice];
      if (!item) return;
      const codigo = String(item.insumo ?? "").trim();
      const subins = Number(item.subins ?? 0) || 0;
      if (
        detalles.some(
          (detalle) => detalle.codigo === codigo && detalle.subins === subins
        )
      ) {
        cerrarPanel();
        anunciar("Ese insumo ya está en el pedido. Quitalo si querés cambiarlo.", "aviso");
        buscar.focus();
        return;
      }
      abrirModal(item);
    }

    function abrirModal(item) {
      itemSeleccionado = item;
      const codigo = String(item.insumo ?? "").trim();
      const subins = Number(item.subins ?? 0) || 0;
      const descripcion = String(item.descripcion ?? "").trim();
      const presentacion = String(item.presentacion ?? "").trim();
      modalCodigo.textContent = codigo || "—";
      modalSubins.textContent = String(subins);
      modalDescripcion.textContent = descripcion || "Sin descripción";
      modalPresentacion.textContent = presentacion || "Sin presentación";
      const maximo = Math.max(0, MAXIMO_DESCRIPCION - descripcion.length - 3);
      observacion.maxLength = maximo;
      observacion.disabled = maximo === 0;
      observacion.value = "";
      ayudaObservacion.textContent =
        maximo === 0
          ? "La descripción ya ocupa el máximo permitido; no se puede agregar una observación."
          : "Se agrega al final de la descripción, separada por un guion.";
      cantidad.value = "1";
      errorCantidad.textContent = "";
      errorCantidad.classList.add("hidden");
      cantidad.removeAttribute("aria-invalid");
      modal.classList.remove("hidden");
      modal.classList.add("flex");
      document.body.classList.add("overflow-hidden");
      cerrarPanel();
      window.setTimeout(() => {
        cantidad.focus();
        cantidad.select();
      }, 0);
    }

    function cerrarModal() {
      modal.classList.add("hidden");
      modal.classList.remove("flex");
      document.body.classList.remove("overflow-hidden");
      itemSeleccionado = null;
      buscar.focus();
    }

    function mostrarErrorCantidad(texto) {
      errorCantidad.textContent = texto;
      errorCantidad.classList.remove("hidden");
      cantidad.setAttribute("aria-invalid", "true");
      cantidad.focus();
      cantidad.select();
    }

    function confirmarCantidad() {
      if (!itemSeleccionado) return;
      const texto = cantidad.value.trim().replace(",", ".");
      const numero = Number(texto);
      if (!texto || !Number.isFinite(numero) || numero <= 0) {
        mostrarErrorCantidad("Ingresá una cantidad mayor que cero.");
        return;
      }
      const cantidadFinal = String(Math.round(numero * 1000) / 1000);
      if (Number(cantidadFinal) <= 0) {
        mostrarErrorCantidad("La cantidad debe ser al menos 0,001.");
        return;
      }
      const observacionFinal = observacion.disabled ? "" : observacion.value.trim();
      detalles.push({
        codigo: String(itemSeleccionado.insumo ?? "").trim(),
        subins: Number(itemSeleccionado.subins ?? 0) || 0,
        descripcion: String(itemSeleccionado.descripcion ?? "").trim(),
        unidad: "",
        presentacion: String(itemSeleccionado.presentacion ?? "").trim(),
        cantidad: cantidadFinal,
        observacion: observacionFinal,
      });
      render();
      cerrarModal();
      limpiarBusqueda();
      reiniciarConfirmacion();
      anunciar("Insumo agregado al pedido.", "ok");
      buscar.focus();
    }

    function limpiarBusqueda() {
      buscar.value = "";
      limpiar.classList.add("hidden");
      cerrarPanel();
      resultados = [];
      indiceActivo = -1;
      lista.replaceChildren();
      vacio.classList.add("hidden");
      spinner.classList.add("hidden");
      buscar.setAttribute("aria-busy", "false");
      clearTimeout(temporizador);
      if (controlador) {
        controlador.abort();
        controlador = null;
      }
      buscar.focus();
    }

    function ocultarErrores() {
      if (resumen) resumen.classList.add("hidden");
      [servicio, necesidad, buscar].forEach((campo) => {
        if (campo) campo.removeAttribute("aria-invalid");
      });
      [errorServicio, errorNecesidad, errorItems].forEach((error) => {
        if (!error) return;
        error.textContent = "";
        error.classList.add("hidden");
      });
    }

    function mostrarErrores(errores) {
      if (resumen) {
        resumen.textContent = "Revisá los datos marcados en el formulario.";
        resumen.classList.remove("hidden");
      }
      errores.forEach(({ campo, error, texto }) => {
        if (campo) campo.setAttribute("aria-invalid", "true");
        if (error) {
          error.textContent = texto;
          error.classList.remove("hidden");
        }
      });
      const primero = errores.find((error) => error.campo);
      if (primero) primero.campo.focus();
    }

    function reiniciarConfirmacion() {
      if (confirmado) confirmado.value = "";
      if (avisoDuplicado) avisoDuplicado.classList.add("hidden");
      if (botonGuardar) botonGuardar.textContent = "Guardar pedido";
    }

    function mostrarAvisoDuplicado(datos) {
      if (avisoDuplicadoTexto) {
        avisoDuplicadoTexto.textContent =
          datos.mensaje || "Ya existe un pedido duplicado de este servicio.";
      }
      if (avisoDuplicado) {
        avisoDuplicado.classList.remove("hidden");
        avisoDuplicado.focus();
      }
      if (confirmado) confirmado.value = "1";
      if (botonGuardar) botonGuardar.textContent = "Confirmar y guardar";
    }

    function mostrarErroresDelServidor(mensajes) {
      const lista =
        Array.isArray(mensajes) && mensajes.length
          ? mensajes
          : ["No se pudo guardar el pedido. Intentá de nuevo."];
      if (!resumen) return;
      resumen.textContent = lista.join(" ");
      resumen.classList.remove("hidden");
      resumen.focus();
    }

    async function enviarPedido() {
      if (enviando) return;
      enviando = true;
      if (botonGuardar) botonGuardar.disabled = true;

      let ventana = null;
      try {
        ventana = window.open("", "pdf-pedido");
        if (ventana) ventana.opener = null;
      } catch (error) {
        ventana = null;
      }

      try {
        const respuesta = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest" },
          credentials: "same-origin",
        });
        const datos = await respuesta.json().catch(() => ({}));

        if (respuesta.ok && datos.pdf_url) {
          const destino =
            datos.formulario_url || `${window.location.pathname}?guardado=1`;
          if (ventana) {
            ventana.location.href = datos.pdf_url;
            window.location.assign(destino);
          } else {
            window.location.assign(datos.pdf_url);
          }
          return;
        }

        if (ventana) ventana.close();

        if (respuesta.status === 409 && datos.mensaje) {
          mostrarAvisoDuplicado(datos);
          return;
        }

        mostrarErroresDelServidor(datos.errores);
      } catch (error) {
        if (ventana) ventana.close();
        mostrarErroresDelServidor([
          "No se pudo guardar el pedido. Revisá la conexión e intentá de nuevo.",
        ]);
      } finally {
        enviando = false;
        if (botonGuardar) botonGuardar.disabled = false;
      }
    }

    function validarFormulario() {
      if (sinServicio) {
        return [
          {
            campo: buscar,
            error: errorItems,
            texto:
              "No tenés un servicio asignado. Contactá a quien administra los usuarios.",
          },
        ];
      }
      const errores = [];
      if (esCompras && servicio && !servicio.value) {
        errores.push({
          campo: servicio,
          error: errorServicio,
          texto: "Elegí el servicio destinatario del pedido.",
        });
      }
      if (!detalles.length) {
        errores.push({
          campo: buscar,
          error: errorItems,
          texto: "Agregá al menos un insumo al pedido.",
        });
      }
      if (necesidad && !necesidad.value) {
        errores.push({
          campo: necesidad,
          error: errorNecesidad,
          texto: "Seleccioná la necesidad del pedido.",
        });
      }
      for (const detalle of detalles) {
        const numero = Number(String(detalle.cantidad).replace(",", "."));
        if (!Number.isFinite(numero) || numero <= 0) {
          errores.push({
            campo: buscar,
            error: errorItems,
            texto: `La cantidad de «${detalle.descripcion}» debe ser mayor que cero.`,
          });
          break;
        }
      }
      return errores;
    }

    buscar.addEventListener("input", () => {
      const texto = buscar.value.trim();
      limpiar.classList.toggle("hidden", texto.length === 0);
      limpiarMensaje();
      clearTimeout(temporizador);
      if (controlador) {
        controlador.abort();
        controlador = null;
      }
      cerrarPanel();
      resultados = [];
      lista.replaceChildren();
      vacio.classList.add("hidden");
      if (texto.length < 2) {
        spinner.classList.add("hidden");
        buscar.setAttribute("aria-busy", "false");
        return;
      }
      spinner.classList.remove("hidden");
      buscar.setAttribute("aria-busy", "true");
      estado.textContent = "Buscando insumos...";
      temporizador = setTimeout(() => buscarInsumos(texto), ESPERA_BUSQUEDA);
    });

    buscar.addEventListener("keydown", (evento) => {
      if (evento.key === "ArrowDown" || evento.key === "ArrowUp") {
        if (panel.classList.contains("hidden") || !resultados.length) return;
        evento.preventDefault();
        const paso = evento.key === "ArrowDown" ? 1 : -1;
        const siguiente =
          indiceActivo < 0
            ? paso === 1
              ? 0
              : resultados.length - 1
            : (indiceActivo + paso + resultados.length) % resultados.length;
        activar(siguiente);
        return;
      }
      if (evento.key === "Enter") {
        evento.preventDefault();
        if (!panel.classList.contains("hidden") && resultados.length) {
          if (indiceActivo >= 0) seleccionar(indiceActivo);
          else if (resultados.length === 1) seleccionar(0);
          return;
        }
        const texto = buscar.value.trim();
        if (texto.length >= 2) {
          clearTimeout(temporizador);
          buscarInsumos(texto);
        }
        return;
      }
      if (evento.key === "Escape") {
        cerrarPanel();
      }
    });

    buscar.addEventListener("focus", () => {
      if (
        buscar.value.trim().length >= 2 &&
        resultados.length &&
        panel.classList.contains("hidden")
      ) {
        abrirPanel();
      }
    });

    if (limpiar) {
      limpiar.addEventListener("click", () => {
        limpiarBusqueda();
        limpiarMensaje();
      });
    }

    document.addEventListener("click", (evento) => {
      if (!buscador.contains(evento.target)) cerrarPanel();
    });

    modal.addEventListener("click", (evento) => {
      if (evento.target === modal) cerrarModal();
    });

    modal.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape") {
        evento.preventDefault();
        cerrarModal();
        return;
      }
      if (
        evento.key === "Enter" &&
        (evento.target === cantidad || evento.target === observacion)
      ) {
        evento.preventDefault();
        confirmarCantidad();
        return;
      }
      if (evento.key !== "Tab") return;
      const enfocables = Array.from(
        modal.querySelectorAll(
          'button:not([disabled]), input:not([disabled]), [href], select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
        )
      ).filter((elemento) => elemento.offsetParent !== null);
      if (!enfocables.length) return;
      const primero = enfocables[0];
      const ultimo = enfocables[enfocables.length - 1];
      if (evento.shiftKey && document.activeElement === primero) {
        evento.preventDefault();
        ultimo.focus();
      } else if (!evento.shiftKey && document.activeElement === ultimo) {
        evento.preventDefault();
        primero.focus();
      }
    });

    if (modalCerrar) modalCerrar.addEventListener("click", cerrarModal);
    if (modalCancelar) modalCancelar.addEventListener("click", cerrarModal);
    if (modalAgregar) modalAgregar.addEventListener("click", confirmarCantidad);

    [servicio, necesidad].forEach((campo) => {
      if (!campo) return;
      campo.addEventListener("change", () => {
        campo.removeAttribute("aria-invalid");
        const error = campo === servicio ? errorServicio : errorNecesidad;
        if (error) {
          error.textContent = "";
          error.classList.add("hidden");
        }
        if (resumen) resumen.classList.add("hidden");
        reiniciarConfirmacion();
      });
    });

    form.addEventListener("submit", (evento) => {
      evento.preventDefault();
      actualizarItems();
      const errores = validarFormulario();
      ocultarErrores();
      if (errores.length) {
        mostrarErrores(errores);
        return;
      }
      enviarPedido();
    });

    detalles = leerItemsIniciales();
    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar, { once: true });
  } else {
    iniciar();
  }
})();
