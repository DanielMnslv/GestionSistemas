(() => {
    const historial = document.querySelector(".mant-historial");
    if (!historial) return;

    const filtros = historial.querySelector(".mant-filtros form");
    const tabla = historial.querySelector(".mant-hist");
    const scroll = historial.querySelector(".mant-hist-scroll");
    const continuacion = historial.querySelector(".mant-continuacion");
    const dialogo = document.getElementById("mant-columna-dialogo");
    const texto = document.getElementById("mant-columna-texto");
    let columna;
    let revision = 0;
    let bloquePendiente = false;
    let reiniciando = false;

    const observador = typeof IntersectionObserver === "function"
        ? new IntersectionObserver(entradas => {
            if (entradas.some(entrada => entrada.isIntersecting)) agregarBloque();
        })
        : null;

    function observar() {
        observador?.disconnect();
        if (continuacion.querySelector("a")) observador?.observe(continuacion);
    }

    function destinoFiltros() {
        const url = new URL(location.href);
        const params = new URLSearchParams();
        new FormData(filtros).forEach((valor, clave) => {
            if (valor.trim()) params.set(clave, valor);
        });
        url.searchParams.forEach((valor, clave) => {
            if (clave === "pp" || clave === "orden" || clave === "direccion" || clave.startsWith("col_")) {
                params.set(clave, valor);
            }
        });
        url.search = params.toString();
        return url;
    }

    async function obtener(destino) {
        const respuesta = await fetch(destino, {
            headers: {"X-Requested-With": "XMLHttpRequest"},
            credentials: "same-origin",
        });
        if (!respuesta.ok) throw new Error(respuesta.status);
        const doc = new DOMParser().parseFromString(await respuesta.text(), "text/html");
        if (!doc.querySelector(".mant-historial")) throw new Error("Historial no disponible");
        return doc;
    }

    async function agregarBloque() {
        const enlace = continuacion.querySelector("a");
        if (!enlace || bloquePendiente || reiniciando) return;
        bloquePendiente = true;
        observador?.disconnect();
        const turno = revision;
        const aviso = continuacion.querySelector("p");
        aviso.hidden = false;
        aviso.textContent = "Cargando intervenciones…";
        try {
            const doc = await obtener(enlace.href);
            if (turno !== revision) return;
            const ids = new Set(Array.from(tabla.querySelectorAll("[data-fila]"), fila => fila.dataset.fila));
            const filas = Array.from(doc.querySelectorAll(".mant-hist [data-fila]"))
                .filter(fila => !ids.has(fila.dataset.fila));
            tabla.tBodies[0].append(...filas);
            const conservarFoco = document.activeElement === enlace;
            continuacion.innerHTML = doc.querySelector(".mant-continuacion").innerHTML;
            if (conservarFoco) filas[0]?.querySelector("a")?.focus();
            observar();
        } catch {
            if (turno === revision) aviso.textContent = "No se pudieron cargar más intervenciones. Puedes reintentar.";
        } finally {
            if (turno === revision) bloquePendiente = false;
        }
    }

    async function aplicar(destino) {
        const turno = ++revision;
        reiniciando = true;
        bloquePendiente = false;
        observador?.disconnect();
        scroll.setAttribute("aria-busy", "true");
        try {
            const doc = await obtener(destino);
            if (turno !== revision) return;
            const cabeceraActiva = document.activeElement?.dataset.columna;
            for (const selector of [".mant-resultado-cabeza", ".mant-hist thead", ".mant-hist tbody",
                ".mant-continuacion", ".mant-filtros .actions"]) {
                historial.querySelector(selector).innerHTML = doc.querySelector(selector).innerHTML;
            }
            scroll.scrollTop = 0;
            history.pushState(null, "", destino);
            if (cabeceraActiva) tabla.querySelector(`[data-columna="${cabeceraActiva}"]`)?.focus();
        } catch {
            if (turno === revision) location.assign(destino);
        } finally {
            if (turno === revision) {
                reiniciando = false;
                scroll.removeAttribute("aria-busy");
                observar();
            }
        }
    }

    function cambiarColumna(valores) {
        const url = destinoFiltros();
        for (const [clave, valor] of Object.entries(valores)) {
            if (valor) url.searchParams.set(clave, valor);
            else url.searchParams.delete(clave);
        }
        dialogo.close();
        aplicar(url);
    }

    filtros.addEventListener("submit", evento => {
        evento.preventDefault();
        aplicar(destinoFiltros());
    });
    filtros.addEventListener("change", evento => {
        if (evento.target.name && evento.target.name !== "q") aplicar(destinoFiltros());
    });
    tabla.addEventListener("click", evento => {
        const boton = evento.target.closest("[data-columna]");
        if (!boton) return;
        columna = boton.dataset.columna;
        dialogo.querySelector("h2").textContent = boton.dataset.titulo;
        texto.value = boton.dataset.filtro;
        dialogo.querySelector("[data-limpiar]").disabled = !boton.dataset.filtro;
        dialogo.showModal();
    });
    dialogo.addEventListener("click", evento => {
        const orden = evento.target.closest("[data-orden]");
        if (orden) {
            const direccion = orden.dataset.orden;
            cambiarColumna({orden: direccion && columna, direccion});
        } else if (evento.target.closest("[data-limpiar]")) {
            cambiarColumna({[`col_${columna}`]: ""});
        } else if (evento.target.closest("[data-cerrar]")) {
            dialogo.close();
        }
    });
    dialogo.querySelector("form").addEventListener("submit", evento => {
        evento.preventDefault();
        cambiarColumna({[`col_${columna}`]: texto.value.trim()});
    });
    continuacion.addEventListener("click", evento => {
        if (!evento.target.closest("a") || evento.ctrlKey || evento.metaKey || evento.shiftKey) return;
        evento.preventDefault();
        agregarBloque();
    });
    window.addEventListener("popstate", () => location.reload());
    observar();
})();
