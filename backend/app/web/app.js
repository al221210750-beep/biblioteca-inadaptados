// Front de la Biblioteca Inadaptados: HTML, CSS y JavaScript sin build.
// Solo usa lo que dice docs/contrato-api.md. Las vistas cambian con el "#" de la dirección:
//   #/                      catálogo (acepta ?autor=1&pagina=2)
//   #/libro/5               detalle de un libro
//   #/entrar                login de la bibliotecaria
//   #/panel                 tabla de la bibliotecaria (acepta ?pagina=2)
//   #/panel/nuevo           formulario de alta
//   #/panel/editar/5        formulario para editar

"use strict";

// ===== Constantes =====

const TAMANO_PAGINA = 10;                 // la API trae de 10 en 10 por omisión
const CLAVE_TOKEN = "biblioteca_token";   // dónde guardamos el token en sessionStorage

// ===== Estado que se comparte entre vistas =====

const estado = {
  autores: null,        // lista de /autores, se pide una sola vez
  editoriales: null,    // lista de /editoriales, se pide una sola vez
  aviso: null,          // mensaje que se muestra arriba de la siguiente vista
  volver_a: null,       // a dónde regresar después de entrar
  numero_vista: 0,      // sube cada vez que cambia la vista (ver vista_vigente)
};

const contenido = document.getElementById("contenido");


// ===== Ayudantes para crear HTML sin innerHTML =====
// Los nombres de libros vienen de la base: siempre se ponen como texto, nunca como HTML.

function crear(etiqueta, atributos = {}, ...hijos) {
  const elemento = document.createElement(etiqueta);
  for (const [nombre, valor] of Object.entries(atributos)) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (nombre === "clase") elemento.className = valor;
    else if (nombre.startsWith("al_")) elemento.addEventListener(nombre.slice(3), valor);   // al_click, al_submit…
    else if (valor === true) elemento.setAttribute(nombre, "");
    else elemento.setAttribute(nombre, valor);
  }
  for (const hijo of hijos.flat()) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    elemento.append(hijo instanceof Node ? hijo : String(hijo));
  }
  return elemento;
}

// Cambia todo lo que hay en <main> por los elementos nuevos
function pintar(...elementos) {
  contenido.replaceChildren(...elementos.flat().filter(Boolean));
}

// Bloque de estado: vacío, sin resultados, 404, sin conexión…
function bloque_estado({ codigo, titulo, texto, acciones = [] }) {
  return crear("section", { clase: "estado" },
    codigo ? crear("div", { clase: "estado_codigo", "aria-hidden": "true" }, codigo) : null,
    crear("h2", {}, titulo),
    texto ? crear("p", {}, texto) : null,
    acciones.length ? crear("div", { clase: "acciones" }, acciones) : null,
  );
}

function bloque_cargando(texto) {
  return crear("div", { clase: "cargando", role: "status" }, texto);
}

function enlace_boton(texto, destino, clase = "boton") {
  return crear("a", { clase, href: destino }, texto);
}


// ===== Hablar con la API =====

// Error con el código HTTP y el "detail" que manda la API (0 = no hubo conexión)
class ErrorApi extends Error {
  constructor(codigo, detalle) {
    super(typeof detalle === "string" ? detalle : `Error ${codigo}`);
    this.codigo = codigo;
    this.detalle = detalle;
    this.ya_atendido = false;   // true cuando ya mandamos a la persona al login
  }
}

async function pedir_api(ruta, opciones = {}) {
  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new ErrorApi(0, "Sin conexión");
  }
  // 204 (dar de baja) no trae cuerpo
  if (respuesta.status === 204) return null;

  let cuerpo = null;
  try { cuerpo = await respuesta.json(); } catch { /* respuesta sin JSON */ }

  if (!respuesta.ok) throw new ErrorApi(respuesta.status, cuerpo && cuerpo.detail);
  return cuerpo;
}

// Igual que pedir_api, pero con el token. Si la API contesta 401, cierra la sesión
// y regresa al login con un aviso. Quien llama solo revisa error.ya_atendido.
async function pedir_con_token(ruta, opciones = {}) {
  const token = leer_token();
  if (!token) {
    mandar_a_login("Para hacer cambios necesitas entrar con tu cuenta de bibliotecaria.");
    const error = new ErrorApi(401, "Not authenticated");
    error.ya_atendido = true;
    throw error;
  }
  const encabezados = { ...(opciones.headers || {}), Authorization: `Bearer ${token}` };
  try {
    return await pedir_api(ruta, { ...opciones, headers: encabezados });
  } catch (error) {
    if (error.codigo === 401) {
      mandar_a_login("Tu sesión terminó (dura 30 minutos) o ya no es válida. Vuelve a entrar para seguir; lo que no se guardó hay que escribirlo otra vez.");
      error.ya_atendido = true;
    }
    throw error;
  }
}

// Autores y editoriales casi no cambian: se piden una vez y se reusan
async function cargar_autores_y_editoriales() {
  if (!estado.autores || !estado.editoriales) {
    const [autores, editoriales] = await Promise.all([pedir_api("/autores"), pedir_api("/editoriales")]);
    estado.autores = autores;
    estado.editoriales = editoriales;
  }
}

function olvidar_autores_y_editoriales() {
  estado.autores = null;
  estado.editoriales = null;
}

function nombre_de_autor(id) {
  const autor = (estado.autores || []).find((a) => a.id === id);
  return autor ? autor.nombre : "Autor desconocido";
}

function nombre_de_editorial(id) {
  const editorial = (estado.editoriales || []).find((e) => e.id === id);
  return editorial ? editorial.nombre : "Editorial desconocida";
}

// Pide una página de libros: pagina 1 → skip 0, pagina 2 → skip 10…
function pedir_pagina_de_libros(pagina, autor_id) {
  const consulta = new URLSearchParams({ skip: (pagina - 1) * TAMANO_PAGINA, limit: TAMANO_PAGINA });
  if (autor_id) consulta.set("autor_id", autor_id);
  return pedir_api(`/libros?${consulta}`);
}


// ===== Sesión =====

function leer_token() {
  return sessionStorage.getItem(CLAVE_TOKEN);
}

function guardar_token(token) {
  sessionStorage.setItem(CLAVE_TOKEN, token);
}

function cerrar_sesion() {
  sessionStorage.removeItem(CLAVE_TOKEN);
}

// Borra el token, guarda a dónde volver y abre el login con un aviso
function mandar_a_login(mensaje) {
  cerrar_sesion();
  estado.volver_a = location.hash.startsWith("#/panel") ? location.hash : "#/panel";
  estado.aviso = { tipo: "sesion", titulo: "Necesitas entrar otra vez", texto: mensaje };
  if (location.hash === "#/entrar") mostrar_vista();
  else location.hash = "#/entrar";
}


// ===== Avisos =====

function mostrar_aviso_pendiente() {
  if (!estado.aviso) return null;
  const aviso = estado.aviso;
  estado.aviso = null;
  return crear_aviso(aviso);
}

function crear_aviso({ tipo = "exito", titulo, texto }) {
  return crear("div", { clase: `aviso aviso_${tipo}`, role: tipo === "exito" ? "status" : "alert" },
    titulo ? crear("strong", {}, titulo) : null,
    texto,
  );
}


// ===== Traducir errores de la API a palabras de persona =====

// 422: FastAPI manda una lista; cada error dice en "loc" qué campo falló
function mensaje_de_campo(error, campo) {
  const msg = error.msg || "";
  if (msg.startsWith("Field required")) {
    const faltantes = {
      nombre: "Escribe el nombre del libro.",
      autor_id: "Elige un autor de la lista.",
      editorial_id: "Elige una editorial de la lista.",
      username: "Escribe tu correo.",
      password: "Escribe tu contraseña.",
    };
    return faltantes[campo] || "Este dato es obligatorio.";
  }
  if (msg.startsWith("String should have at least")) return "Escribe el nombre del libro.";
  if (msg.startsWith("String should have at most")) return "El nombre es demasiado largo: puede tener hasta 200 caracteres.";
  if (msg.startsWith("Value error, ")) return msg.replace("Value error, ", "") + ".";
  if (msg.startsWith("Input should be greater than") || msg.startsWith("Input should be a valid integer")) {
    if (campo === "autor_id") return "Elige un autor de la lista.";
    if (campo === "editorial_id") return "Elige una editorial de la lista.";
  }
  return "Revisa este dato.";
}

// 400: el autor o la editorial que se eligió ya no existe
function mensaje_400(detalle) {
  if (String(detalle).startsWith("No existe el autor")) {
    return { campo: "autor_id", texto: "El autor que elegiste ya no está en el catálogo. Actualicé la lista: elige otro." };
  }
  if (String(detalle).startsWith("No existe la editorial")) {
    return { campo: "editorial_id", texto: "La editorial que elegiste ya no está en el catálogo. Actualicé la lista: elige otra." };
  }
  return { campo: null, texto: "La biblioteca no aceptó estos datos. Revísalos e inténtalo otra vez." };
}

// Mensaje para errores que no esperábamos (500, sin conexión…)
function mensaje_general(error) {
  if (error.codigo === 0) return "No pudimos conectar con la biblioteca. Revisa tu conexión e inténtalo otra vez.";
  return `Algo falló del lado de la biblioteca (código ${error.codigo}). Inténtalo de nuevo en un momento.`;
}

function bloque_error_general(error, al_reintentar) {
  return bloque_estado({
    titulo: error.codigo === 0 ? "Sin conexión" : "Algo salió mal",
    texto: mensaje_general(error),
    acciones: [crear("button", { clase: "boton", type: "button", al_click: al_reintentar }, "Reintentar")],
  });
}


// ===== Navegación =====

function leer_ruta() {
  const hash = location.hash.slice(1) || "/";
  const [camino, consulta = ""] = hash.split("?");
  return {
    partes: camino.split("/").filter(Boolean),
    parametros: new URLSearchParams(consulta),
  };
}

// Un número entero positivo del texto, o null si no es válido
function entero_positivo(texto) {
  return /^\d+$/.test(texto || "") && Number(texto) > 0 ? Number(texto) : null;
}

// Si la persona cambia de vista mientras algo carga, la respuesta vieja ya no debe pintarse
function vista_vigente(numero) {
  return numero === estado.numero_vista;
}

function pintar_navegacion(seccion) {
  const nav = document.getElementById("navegacion");
  const actual = (nombre) => (seccion === nombre ? "page" : null);
  const elementos = [crear("a", { href: "#/", "aria-current": actual("catalogo") }, "Catálogo")];
  if (leer_token()) {
    elementos.push(crear("a", { href: "#/panel", "aria-current": actual("panel") }, "Panel"));
    elementos.push(crear("button", {
      type: "button",
      al_click: () => {
        cerrar_sesion();
        estado.aviso = { tipo: "exito", texto: "Saliste de tu cuenta." };
        if (location.hash === "#/") mostrar_vista(); else location.hash = "#/";
      },
    }, "Salir"));
  } else {
    elementos.push(crear("a", { href: "#/entrar", "aria-current": actual("entrar") }, "Entrar"));
  }
  nav.replaceChildren(...elementos);
}

function mostrar_vista() {
  estado.numero_vista += 1;
  const { partes, parametros } = leer_ruta();
  const [primera, segunda, tercera] = partes;

  if (partes.length === 0) vista_catalogo(parametros);
  else if (primera === "libro" && partes.length === 2) vista_detalle(segunda);
  else if (primera === "entrar" && partes.length === 1) vista_login();
  else if (primera === "panel" && partes.length === 1) vista_panel(parametros);
  else if (primera === "panel" && segunda === "nuevo" && partes.length === 2) vista_formulario(null);
  else if (primera === "panel" && segunda === "editar" && partes.length === 3) vista_formulario(tercera);
  else vista_no_encontrada();

  // Lleva el foco al contenido nuevo (ayuda a quien usa lector de pantalla)
  window.scrollTo(0, 0);
  contenido.focus({ preventScroll: true });
}

window.addEventListener("hashchange", mostrar_vista);
window.addEventListener("DOMContentLoaded", mostrar_vista);


// ===== Vista: catálogo =====

async function vista_catalogo(parametros) {
  const numero = estado.numero_vista;
  pintar_navegacion("catalogo");

  // Los parámetros vienen de la dirección: si no son números válidos, se ignoran
  const autor_id = entero_positivo(parametros.get("autor"));
  const pagina = entero_positivo(parametros.get("pagina")) || 1;

  const aviso = mostrar_aviso_pendiente();
  const titulo = crear("div", {},
    crear("h1", {}, "Catálogo"),
    crear("p", { clase: "subtitulo" }, "Todos los libros de la biblioteca, de 10 en 10."),
  );
  pintar(aviso, titulo, bloque_cargando("Cargando libros…"));

  let libros;
  try {
    [, libros] = await Promise.all([cargar_autores_y_editoriales(), pedir_pagina_de_libros(pagina, autor_id)]);
  } catch (error) {
    if (!vista_vigente(numero)) return;
    pintar(aviso, titulo, bloque_error_general(error, mostrar_vista));
    return;
  }
  if (!vista_vigente(numero)) return;

  // Filtro por autor: al cambiarlo se vuelve a la página 1
  const selector = crear("select", {
    id: "filtro_autor",
    al_change: (evento) => { location.hash = ruta_catalogo(evento.target.value, 1); },
  },
    crear("option", { value: "" }, "Todos los autores"),
    estado.autores.map((autor) => crear("option", { value: autor.id, selected: autor.id === autor_id }, autor.nombre)),
  );
  const cabeza = crear("div", { clase: "cabeza_vista" },
    titulo,
    crear("div", { clase: "filtro" }, crear("label", { for: "filtro_autor" }, "Autor"), selector),
  );

  if (libros.length === 0) {
    pintar(aviso, cabeza, estado_lista_vacia({ pagina, autor_id, ruta: (p) => ruta_catalogo(autor_id, p) }));
    return;
  }

  const lista = crear("ul", { clase: "lista_libros" },
    libros.map((libro) => crear("li", { clase: "libro" },
      crear("div", { clase: "libro_nombre" }, crear("a", { href: `#/libro/${libro.id}` }, libro.nombre)),
      crear("div", { clase: "libro_meta" },
        crear("span", {}, nombre_de_autor(libro.autor_id)),
        crear("span", {}, nombre_de_editorial(libro.editorial_id)),
      ),
      crear("span", { clase: "libro_id dato", "aria-label": `Registro ${libro.id}` }, `#${libro.id}`),
    )),
  );

  pintar(aviso, cabeza, lista, crear_paginacion(pagina, libros.length, (p) => ruta_catalogo(autor_id, p)));
}

function ruta_catalogo(autor_id, pagina) {
  const consulta = new URLSearchParams();
  if (autor_id) consulta.set("autor", autor_id);
  if (pagina > 1) consulta.set("pagina", pagina);
  const texto = consulta.toString();
  return texto ? `#/?${texto}` : "#/";
}

// Tres casos distintos cuando no llega ningún libro
function estado_lista_vacia({ pagina, autor_id, ruta, accion_extra = null }) {
  if (pagina > 1) {
    // Pasa cuando la página anterior traía justo 10 y ya no había más
    return bloque_estado({
      titulo: "Ya no hay más libros",
      texto: "Llegaste al final de la lista.",
      acciones: [enlace_boton("← Anterior", ruta(pagina - 1), "boton boton_secundario")],
    });
  }
  if (autor_id) {
    return bloque_estado({
      titulo: "Sin resultados",
      texto: `No hay libros de ${nombre_de_autor(autor_id)} en el catálogo.`,
      acciones: [enlace_boton("Ver todos los libros", ruta_catalogo(null, 1), "boton boton_secundario")],
    });
  }
  return bloque_estado({
    titulo: "El catálogo está vacío",
    texto: "Todavía no hay libros registrados en la biblioteca.",
    acciones: accion_extra ? [accion_extra] : [],
  });
}

// Anterior / Siguiente. Siguiente se apaga si llegaron menos de 10: ya no hay más.
function crear_paginacion(pagina, cuantos_llegaron, ruta) {
  const hay_anterior = pagina > 1;
  const hay_siguiente = cuantos_llegaron === TAMANO_PAGINA;

  const boton_pagina = (texto, activo, destino) => activo
    ? enlace_boton(texto, destino, "boton boton_secundario")
    : crear("button", { clase: "boton boton_secundario", type: "button", disabled: true }, texto);

  return crear("nav", { clase: "paginacion", "aria-label": "Páginas" },
    boton_pagina("← Anterior", hay_anterior, ruta(pagina - 1)),
    crear("span", { clase: "paginacion_numero" }, `Página ${pagina}`),
    boton_pagina("Siguiente →", hay_siguiente, ruta(pagina + 1)),
  );
}


// ===== Vista: detalle de un libro =====

async function vista_detalle(texto_id) {
  const numero = estado.numero_vista;
  pintar_navegacion("catalogo");
  const volver = crear("a", { clase: "volver", href: "#/" }, "← Volver al catálogo");

  // Un id que no es número no puede existir: se muestra el 404 sin preguntar a la API
  const libro_id = entero_positivo(texto_id);
  if (!libro_id) {
    pintar(volver, estado_libro_no_existe());
    return;
  }

  pintar(volver, bloque_cargando("Cargando libro…"));

  let libro;
  try {
    [libro] = await Promise.all([pedir_api(`/libros/${libro_id}`), cargar_autores_y_editoriales()]);
  } catch (error) {
    if (!vista_vigente(numero)) return;
    if (error.codigo === 404) pintar(volver, estado_libro_no_existe());
    else pintar(volver, bloque_error_general(error, mostrar_vista));
    return;
  }
  if (!vista_vigente(numero)) return;

  const tarjeta = crear("article", { clase: "tarjeta detalle" },
    crear("h1", {}, libro.nombre),
    crear("dl", {},
      crear("dt", {}, "Autor"), crear("dd", {}, nombre_de_autor(libro.autor_id)),
      crear("dt", {}, "Editorial"), crear("dd", {}, nombre_de_editorial(libro.editorial_id)),
      crear("dt", {}, "Registro"), crear("dd", { clase: "dato" }, `#${libro.id}`),
    ),
    leer_token()
      ? crear("div", { clase: "acciones" }, enlace_boton("Editar", `#/panel/editar/${libro.id}`, "boton boton_secundario"))
      : null,
  );
  pintar(volver, tarjeta);
}

function estado_libro_no_existe() {
  return bloque_estado({
    codigo: "404",
    titulo: "Ese libro no existe",
    texto: "No encontramos ningún libro con ese número. Puede que lo hayan dado de baja.",
    acciones: [enlace_boton("Ir al catálogo", "#/")],
  });
}

function vista_no_encontrada() {
  pintar_navegacion(null);
  pintar(bloque_estado({
    codigo: "404",
    titulo: "Esta página no existe",
    texto: "La dirección que abriste no lleva a ninguna parte de la biblioteca.",
    acciones: [enlace_boton("Ir al catálogo", "#/")],
  }));
}


// ===== Formularios: errores junto a cada campo =====

function crear_campo({ id, etiqueta, control, ayuda = null }) {
  control.id = id;
  control.name = id;
  control.setAttribute("aria-describedby", `${id}_error${ayuda ? ` ${id}_ayuda` : ""}`);
  return crear("div", { clase: "campo" },
    crear("label", { for: id }, etiqueta),
    control,
    ayuda ? crear("p", { clase: "ayuda", id: `${id}_ayuda` }, ayuda) : null,
    crear("p", { clase: "campo_error", id: `${id}_error` }),
  );
}

function limpiar_errores(formulario, zona_general) {
  formulario.querySelectorAll("[aria-invalid]").forEach((control) => control.removeAttribute("aria-invalid"));
  formulario.querySelectorAll(".campo_error").forEach((parrafo) => { parrafo.textContent = ""; });
  zona_general.replaceChildren();
}

function marcar_error(formulario, campo, texto) {
  const control = formulario.querySelector(`[name="${campo}"]`);
  const parrafo = formulario.querySelector(`#${campo}_error`);
  if (!control || !parrafo) return false;
  control.setAttribute("aria-invalid", "true");
  parrafo.textContent = texto;
  return true;
}

const TEXTO_DATOS_NO_ACEPTADOS = "Hay datos que la biblioteca no aceptó. Revísalos e inténtalo otra vez.";

// Pone cada error 422 junto a su campo. Lo que no tenga campo va arriba.
// con_resumen = true: además pone el aviso general arriba (así lo pide el diseño en el formulario de libros)
function mostrar_errores_422(formulario, zona_general, detalle, con_resumen = false) {
  let sin_campo = false;
  for (const error of Array.isArray(detalle) ? detalle : []) {
    const campo = (error.loc || []).at(-1);
    if (!marcar_error(formulario, campo, mensaje_de_campo(error, campo))) sin_campo = true;
  }
  if (sin_campo || con_resumen) {
    zona_general.replaceChildren(crear_aviso({ tipo: "error", texto: TEXTO_DATOS_NO_ACEPTADOS }));
  }
  enfocar_primer_error(formulario);
}

function enfocar_primer_error(formulario) {
  const primero = formulario.querySelector('[aria-invalid="true"]');
  if (primero) primero.focus();
}


// ===== Vista: login =====

function vista_login() {
  pintar_navegacion("entrar");
  const aviso = mostrar_aviso_pendiente();
  const zona_general = crear("div", { "aria-live": "polite" });

  const correo = crear("input", { type: "email", autocomplete: "username" });
  const contrasena = crear("input", { type: "password", autocomplete: "current-password" });
  const boton = crear("button", { clase: "boton", type: "submit" }, "Entrar");

  // novalidate: los errores los da la API (422) y se muestran junto al campo
  const formulario = crear("form", { clase: "tarjeta formulario", novalidate: true, al_submit: enviar },
    zona_general,
    crear_campo({ id: "username", etiqueta: "Correo", control: correo }),
    crear_campo({ id: "password", etiqueta: "Contraseña", control: contrasena }),
    crear("div", { clase: "acciones" }, boton),
  );

  pintar(
    aviso,
    crear("h1", {}, "Entrar"),
    crear("p", { clase: "subtitulo" }, "Solo para la bibliotecaria: con tu cuenta puedes dar de alta, editar y dar de baja libros."),
    formulario,
  );

  async function enviar(evento) {
    evento.preventDefault();
    limpiar_errores(formulario, zona_general);
    boton.disabled = true;
    boton.textContent = "Entrando…";

    // El login es un formulario urlencoded, no JSON (así lo pide OAuth2)
    const datos = new URLSearchParams({ username: correo.value.trim(), password: contrasena.value });
    try {
      const respuesta = await pedir_api("/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: datos,
      });
      guardar_token(respuesta.access_token);
      estado.aviso = { tipo: "exito", texto: "Entraste a tu cuenta." };
      const destino = estado.volver_a || "#/panel";
      estado.volver_a = null;
      location.hash = destino;
      return;
    } catch (error) {
      if (error.codigo === 401) {
        zona_general.replaceChildren(crear_aviso({ tipo: "error", titulo: "No pudimos entrar", texto: "El correo o la contraseña no coinciden. Revísalos e inténtalo otra vez." }));
        contrasena.value = "";
        contrasena.focus();
      } else if (error.codigo === 422) {
        mostrar_errores_422(formulario, zona_general, error.detalle);
      } else {
        zona_general.replaceChildren(crear_aviso({ tipo: "error", texto: mensaje_general(error) }));
      }
    }
    boton.disabled = false;
    boton.textContent = "Entrar";
  }
}


// ===== Vista: panel de la bibliotecaria =====

async function vista_panel(parametros) {
  const numero = estado.numero_vista;
  if (!leer_token()) {
    mandar_a_login("Entra con tu cuenta de bibliotecaria para ver el panel.");
    return;
  }
  pintar_navegacion("panel");

  const pagina = entero_positivo(parametros.get("pagina")) || 1;
  const ruta = (p) => (p > 1 ? `#/panel?pagina=${p}` : "#/panel");
  const boton_alta = enlace_boton("+ Dar de alta un libro", "#/panel/nuevo");

  const aviso = mostrar_aviso_pendiente();
  const cabeza = crear("div", { clase: "cabeza_vista" },
    crear("div", {},
      crear("h1", {}, "Panel de bibliotecaria"),
      crear("p", { clase: "subtitulo" }, "Da de alta, edita o da de baja libros del catálogo."),
    ),
    boton_alta,
  );
  pintar(aviso, cabeza, bloque_cargando("Cargando libros…"));

  let libros;
  try {
    [, libros] = await Promise.all([cargar_autores_y_editoriales(), pedir_pagina_de_libros(pagina, null)]);
  } catch (error) {
    if (!vista_vigente(numero)) return;
    pintar(aviso, cabeza, bloque_error_general(error, mostrar_vista));
    return;
  }
  if (!vista_vigente(numero)) return;

  if (libros.length === 0) {
    pintar(aviso, cabeza, estado_lista_vacia({
      pagina, autor_id: null, ruta,
      accion_extra: enlace_boton("Dar de alta el primero", "#/panel/nuevo"),
    }));
    return;
  }

  const tabla = crear("div", { clase: "tabla_contenedor" },
    crear("table", {},
      crear("caption", { clase: "solo_lectores" }, `Libros, página ${pagina}`),
      crear("thead", {}, crear("tr", {},
        crear("th", { scope: "col" }, "Registro"),
        crear("th", { scope: "col" }, "Nombre"),
        crear("th", { scope: "col" }, "Autor"),
        crear("th", { scope: "col" }, "Editorial"),
        crear("th", { scope: "col" }, crear("span", { clase: "solo_lectores" }, "Acciones")),
      )),
      crear("tbody", {}, libros.map((libro) => crear("tr", {},
        crear("td", { clase: "dato" }, `#${libro.id}`),
        crear("td", {}, crear("a", { href: `#/libro/${libro.id}` }, libro.nombre)),
        crear("td", {}, nombre_de_autor(libro.autor_id)),
        crear("td", {}, nombre_de_editorial(libro.editorial_id)),
        crear("td", { clase: "celda_acciones" },
          enlace_boton("Editar", `#/panel/editar/${libro.id}`, "boton boton_secundario boton_chico"),
          crear("button", {
            clase: "boton boton_peligro boton_chico",
            type: "button",
            "aria-label": `Dar de baja ${libro.nombre}`,
            al_click: () => confirmar_baja(libro),
          }, "Dar de baja"),
        ),
      ))),
    ),
  );

  pintar(aviso, cabeza, tabla, crear_paginacion(pagina, libros.length, ruta));
}

// Abre la ventana de confirmación y, si dicen que sí, borra el libro
function confirmar_baja(libro) {
  const dialogo = document.getElementById("dialogo_baja");
  document.getElementById("dialogo_baja_texto").textContent =
    `«${libro.nombre}» saldrá del catálogo. Esta acción no se puede deshacer.`;

  dialogo.returnValue = "";
  dialogo.addEventListener("close", async () => {
    if (dialogo.returnValue !== "confirmar") return;
    try {
      await pedir_con_token(`/libros/${libro.id}`, { method: "DELETE" });
      estado.aviso = { tipo: "exito", texto: `«${libro.nombre}» se dio de baja.` };
    } catch (error) {
      if (error.ya_atendido) return;   // 401: ya estamos en el login
      if (error.codigo === 409) {
        estado.aviso = {
          tipo: "error",
          titulo: `No se puede dar de baja «${libro.nombre}»`,
          texto: "Este libro tiene préstamos registrados, y un libro con préstamos tiene que quedarse en el catálogo. Si necesitas quitarlo, primero hay que resolver sus préstamos.",
        };
      } else if (error.codigo === 404) {
        estado.aviso = { tipo: "error", titulo: "Ese libro ya no estaba", texto: `«${libro.nombre}» ya no existe: alguien lo dio de baja antes. Actualizamos la tabla.` };
      } else {
        estado.aviso = { tipo: "error", texto: mensaje_general(error) };
      }
    }
    mostrar_vista();   // vuelve a pintar el panel con el aviso arriba
  }, { once: true });

  dialogo.showModal();
}


// ===== Vista: formulario de alta y de edición =====

async function vista_formulario(texto_id) {
  const numero = estado.numero_vista;
  if (!leer_token()) {
    mandar_a_login("Entra con tu cuenta de bibliotecaria para dar de alta o editar libros.");
    return;
  }
  pintar_navegacion("panel");

  const es_edicion = texto_id !== null;
  const libro_id = es_edicion ? entero_positivo(texto_id) : null;
  const volver = crear("a", { clase: "volver", href: "#/panel" }, "← Volver al panel");
  const titulo = crear("h1", {}, es_edicion ? "Editar libro" : "Dar de alta un libro");

  if (es_edicion && !libro_id) {
    pintar(volver, estado_libro_no_existe());
    return;
  }

  pintar(volver, titulo, bloque_cargando(es_edicion ? "Cargando el libro…" : "Cargando autores y editoriales…"));

  let libro = null;
  try {
    const pedidos = [cargar_autores_y_editoriales()];
    if (es_edicion) pedidos.push(pedir_api(`/libros/${libro_id}`));
    [, libro = null] = await Promise.all(pedidos);
  } catch (error) {
    if (!vista_vigente(numero)) return;
    if (error.codigo === 404) pintar(volver, estado_libro_no_existe());
    else pintar(volver, titulo, bloque_error_general(error, mostrar_vista));
    return;
  }
  if (!vista_vigente(numero)) return;

  const zona_general = crear("div", { "aria-live": "polite" });
  const nombre = crear("input", { type: "text", maxlength: "200", autocomplete: "off", value: libro ? libro.nombre : "" });
  const autor = crear("select", {});
  const editorial = crear("select", {});
  llenar_select(autor, estado.autores, "Elige un autor", libro && libro.autor_id);
  llenar_select(editorial, estado.editoriales, "Elige una editorial", libro && libro.editorial_id);
  const boton = crear("button", { clase: "boton", type: "submit" }, es_edicion ? "Guardar cambios" : "Dar de alta");

  const formulario = crear("form", { clase: "tarjeta formulario", novalidate: true, al_submit: enviar },
    zona_general,
    crear_campo({ id: "nombre", etiqueta: "Nombre del libro", control: nombre, ayuda: "Hasta 200 caracteres." }),
    crear_campo({ id: "autor_id", etiqueta: "Autor", control: autor }),
    crear_campo({ id: "editorial_id", etiqueta: "Editorial", control: editorial }),
    crear("div", { clase: "acciones" }, boton, enlace_boton("Cancelar", "#/panel", "boton boton_secundario")),
  );

  pintar(volver, titulo, es_edicion ? crear("p", { clase: "subtitulo dato" }, `Registro #${libro.id}`) : null, formulario);
  nombre.focus();

  async function enviar(evento) {
    evento.preventDefault();
    limpiar_errores(formulario, zona_general);
    boton.disabled = true;
    const texto_boton = boton.textContent;
    boton.textContent = "Guardando…";

    // La API pide los tres campos. Si no eligieron nada, mandamos null y la API contesta 422.
    const cuerpo = {
      nombre: nombre.value,
      autor_id: autor.value ? Number(autor.value) : null,
      editorial_id: editorial.value ? Number(editorial.value) : null,
    };

    try {
      const guardado = await pedir_con_token(es_edicion ? `/libros/${libro_id}` : "/libros", {
        method: es_edicion ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cuerpo),
      });
      estado.aviso = {
        tipo: "exito",
        texto: es_edicion ? `Se guardaron los cambios de «${guardado.nombre}».` : `«${guardado.nombre}» se dio de alta con el registro #${guardado.id}.`,
      };
      location.hash = "#/panel";
      return;
    } catch (error) {
      if (error.ya_atendido) return;   // 401: ya estamos en el login
      if (error.codigo === 422) {
        mostrar_errores_422(formulario, zona_general, error.detalle, true);
      } else if (error.codigo === 400) {
        // El autor o la editorial ya no existen: recargamos las listas y marcamos el campo
        const { campo, texto } = mensaje_400(error.detalle);
        await recargar_listas();
        if (campo && marcar_error(formulario, campo, texto)) {
          zona_general.replaceChildren(crear_aviso({ tipo: "error", texto: TEXTO_DATOS_NO_ACEPTADOS }));
        } else {
          zona_general.replaceChildren(crear_aviso({ tipo: "error", texto }));
        }
        enfocar_primer_error(formulario);
      } else if (error.codigo === 404) {
        zona_general.replaceChildren(crear_aviso({
          tipo: "error",
          titulo: "Este libro ya no existe",
          texto: "Alguien lo dio de baja mientras lo editabas, así que no hay dónde guardar los cambios.",
        }));
      } else {
        zona_general.replaceChildren(crear_aviso({ tipo: "error", texto: mensaje_general(error) }));
      }
    }
    boton.disabled = false;
    boton.textContent = texto_boton;
  }

  // Pide otra vez autores y editoriales y actualiza los select sin perder lo demás
  async function recargar_listas() {
    olvidar_autores_y_editoriales();
    try {
      await cargar_autores_y_editoriales();
      llenar_select(autor, estado.autores, "Elige un autor", Number(autor.value));
      llenar_select(editorial, estado.editoriales, "Elige una editorial", Number(editorial.value));
    } catch { /* si falla, se quedan las listas que había */ }
  }
}

function llenar_select(select, elementos, texto_vacio, elegido) {
  select.replaceChildren(
    crear("option", { value: "" }, texto_vacio),
    elementos.map((elemento) => crear("option", { value: elemento.id, selected: elemento.id === elegido }, elemento.nombre)),
  );
}
