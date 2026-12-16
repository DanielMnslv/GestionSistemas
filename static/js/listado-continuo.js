(() => {
    document.addEventListener("change", evento => {
        const campo = evento.target;
        if (!campo.matches("[data-tamano-listado] select")) return;
        const url = new URL(location.href);
        url.searchParams.set("pp", campo.value);
        url.searchParams.delete("page");
        location.assign(url);
    });

    document.addEventListener("submit", evento => {
        const form = evento.target;
        if (form.method !== "get" || form.hasAttribute("data-tamano-listado")) return;
        const pp = new URL(location.href).searchParams.get("pp");
        if (!pp || form.elements.namedItem("pp") || new URL(form.action).pathname !== location.pathname) return;
        const campo = document.createElement("input");
        campo.type = "hidden";
        campo.name = "pp";
        campo.value = pp;
        form.append(campo);
    }, true);

    const tabla = document.querySelector("[data-listado-tabla]");
    const pie = document.querySelector("[data-listado-pie]");
    let siguiente = pie?.querySelector("[data-listado-siguiente]")?.href;
    if (!tabla || !siguiente || typeof IntersectionObserver !== "function") return;

    const cuerpo = tabla.tBodies[0];
    const estado = document.createElement("div");
    estado.className = "jx-listado-continuacion";
    const aviso = document.createElement("span");
    aviso.setAttribute("role", "status");
    const enlace = document.createElement("a");
    enlace.textContent = "Cargar más";
    enlace.href = siguiente;
    estado.append(aviso, enlace);
    tabla.after(estado);
    pie.hidden = true;
    let cargando = false;

    const observador = new IntersectionObserver(entradas => {
        if (entradas.some(entrada => entrada.isIntersecting)) cargar();
    });

    async function cargar() {
        if (!siguiente || cargando) return;
        cargando = true;
        observador.disconnect();
        aviso.textContent = "Cargando registros…";
        try {
            const respuesta = await fetch(siguiente, {credentials: "same-origin"});
            if (!respuesta.ok) throw new Error(respuesta.status);
            const doc = new DOMParser().parseFromString(await respuesta.text(), "text/html");
            const nuevas = doc.querySelector("[data-listado-tabla] tbody");
            if (!nuevas) throw new Error("Listado no disponible");

            const filas = Array.from(nuevas.rows);
            const foco = document.activeElement === enlace;
            cuerpo.append(...filas);
            if (foco) {
                const primera = filas[0];
                if (primera) {
                    primera.tabIndex = -1;
                    primera.focus();
                }
            }
            const destino = doc.querySelector("[data-listado-pie] [data-listado-siguiente]")?.getAttribute("href");
            siguiente = destino ? new URL(destino, respuesta.url || siguiente).href : null;
            aviso.textContent = "";
            if (siguiente) {
                enlace.href = siguiente;
                observador.observe(estado);
            } else {
                estado.remove();
            }
        } catch {
            aviso.textContent = "No se pudieron cargar más registros. Puedes reintentar.";
        } finally {
            cargando = false;
        }
    }

    enlace.addEventListener("click", evento => {
        if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return;
        evento.preventDefault();
        cargar();
    });
    observador.observe(estado);
})();
