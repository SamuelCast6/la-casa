// La Casa · versión 1 del móvil (Web Bluetooth).

import { FrameAssembler, encode, splitFrames } from "./protocol.js";
import { AVATARES, TAMANO, dibujarAvatar } from "./sprites.js";
import { Escena } from "./escena.js";

// Deben coincidir con [ble] en pi/config.toml
const UUID = {
  servicio: "9ff9a9e5-5b08-4c56-98ee-c137dcb65d69",
  visitante: "dacc883b-9211-4652-a20a-ce0203e09735",
  eventos: "5b5615ce-06ce-4237-9e24-95e7b363bb8f",
  latido: "f1716fe9-b59e-4932-beba-f522f11b7122",
};

const LATIDO_MS = 2000;
const ESPERA_BIENVENIDA_MS = 6000;
const ESPERA_CONEXION_MS = 15000;
const ESPERA_NOTIFICACIONES_MS = 3000;
const AGOTADO = Symbol("agotado");

/** Espera una promesa como mucho `ms`; si se agota, devuelve AGOTADO. */
function conTiempo(promesa, ms) {
  let temporizador;
  const limite = new Promise((resolve) => {
    temporizador = setTimeout(() => resolve(AGOTADO), ms);
  });
  return Promise.race([promesa, limite]).finally(() => clearTimeout(temporizador));
}

const $ = (id) => document.getElementById(id);

// Perfil guardado en el móvil ----------------------------------------------

const almacen = {
  get(clave) {
    try {
      return localStorage.getItem(`la-casa:${clave}`);
    } catch {
      return null;
    }
  },
  set(clave, valor) {
    try {
      localStorage.setItem(`la-casa:${clave}`, valor);
    } catch {
      /* sin almacenamiento: el perfil dura lo que la página */
    }
  },
};

const perfil = {
  id: almacen.get("id") ?? crypto.randomUUID().slice(0, 8),
  nombre: almacen.get("nombre") ?? "",
  avatar: AVATARES[almacen.get("avatar")] ? almacen.get("avatar") : "zorro",
};
almacen.set("id", perfil.id);

// Pantallas -----------------------------------------------------------------

const PANTALLAS = ["inicio", "conectando", "dentro", "fuera"];

function mostrar(nombre) {
  for (const p of PANTALLAS) $(`pantalla-${p}`).hidden = p !== nombre;
}

function estado(texto) {
  $("estado-conexion").textContent = texto;
}

function avisar(texto) {
  const aviso = $("aviso");
  aviso.textContent = texto;
  aviso.hidden = !texto;
}

function explicarError(err) {
  const detalle = `(${err.name}: ${err.message})`;
  if (/permission|denied|blocked/i.test(err.message)) {
    return `Chrome no tiene permiso para usar el Bluetooth. Actívalo en Ajustes → Aplicaciones → Chrome → Permisos → Dispositivos cercanos, y comprueba que la ubicación está activada. ${detalle}`;
  }
  if (/adapter|not available|unavailable/i.test(err.message)) {
    return `El Bluetooth del móvil parece apagado. Enciéndelo y vuelve a intentarlo. ${detalle}`;
  }
  return `No se pudo entrar en la casa. ${detalle}`;
}

function mostrarFuera(titulo, motivo = "") {
  $("titulo-fuera").textContent = titulo;
  $("motivo-salida").textContent = motivo;
  mostrar("fuera");
}

// Selector de avatar ----------------------------------------------------------

function crearSelector() {
  const contenedor = $("avatares");
  for (const [id, avatar] of Object.entries(AVATARES)) {
    const boton = document.createElement("button");
    boton.type = "button";
    boton.className = "avatar";
    boton.setAttribute("role", "radio");
    boton.dataset.avatar = id;

    const lienzo = document.createElement("canvas");
    lienzo.width = lienzo.height = TAMANO;
    dibujarAvatar(lienzo.getContext("2d"), id, 0, 0);

    const etiqueta = document.createElement("span");
    etiqueta.textContent = avatar.nombre;

    boton.append(lienzo, etiqueta);
    boton.addEventListener("click", () => elegirAvatar(id));
    contenedor.append(boton);
  }
  elegirAvatar(perfil.avatar);
}

function elegirAvatar(id) {
  perfil.avatar = id;
  almacen.set("avatar", id);
  for (const boton of $("avatares").children) {
    boton.setAttribute("aria-checked", String(boton.dataset.avatar === id));
  }
}

// Bluetooth -------------------------------------------------------------------

let dispositivo = null;
let caracteristicas = {};
let eventos = null;
let colaGatt = Promise.resolve();
let latido = null;
let esperaBienvenida = null;
let saliendo = false;
const ensamblador = new FrameAssembler();
const escena = new Escena($("escena"), $("bocadillo"));

/** Escribe un mensaje troceado. Las escrituras van en cola: el GATT no admite dos a la vez. */
function escribir(caracteristica, datos) {
  const tramas = splitFrames(encode(datos));
  const tarea = colaGatt.then(async () => {
    for (const trama of tramas) await caracteristica.writeValueWithResponse(trama);
  });
  colaGatt = tarea.catch(() => {});
  return tarea;
}

async function entrar() {
  perfil.nombre = $("nombre").value.trim() || "Visitante";
  almacen.set("nombre", perfil.nombre);
  saliendo = false;
  avisar("");
  mostrar("conectando");
  estado("Elige «LaCasa» en la lista");

  try {
    dispositivo = await navigator.bluetooth.requestDevice({
      filters: [{ services: [UUID.servicio] }],
    });
    dispositivo.addEventListener("gattserverdisconnected", alDesconectar);

    estado("Llamando a la puerta…");
    const servidor = await conTiempo(dispositivo.gatt.connect(), ESPERA_CONEXION_MS);
    if (servidor === AGOTADO) throw new Error("La casa no abre la puerta (tiempo agotado)");
    const servicio = await servidor.getPrimaryService(UUID.servicio);
    const visitante = await servicio.getCharacteristic(UUID.visitante);
    eventos = await servicio.getCharacteristic(UUID.eventos);
    caracteristicas.latido = await servicio.getCharacteristic(UUID.latido);

    eventos.addEventListener("characteristicvaluechanged", alRecibirEvento);
    // En Android, Chrome a veces activa las notificaciones pero no lo confirma.
    // La Pi ya las tiene activas, así que si tarda seguimos igualmente.
    if ((await conTiempo(eventos.startNotifications(), ESPERA_NOTIFICACIONES_MS)) === AGOTADO) {
      console.warn("startNotifications no confirmó; continúo");
    }

    estado("Entrando…");
    await escribir(visitante, {
      id: perfil.id,
      nombre: perfil.nombre,
      avatar: perfil.avatar,
    });

    latido = setInterval(() => {
      escribir(caracteristicas.latido, {}).catch((err) => console.warn("Latido:", err));
    }, LATIDO_MS);
    esperaBienvenida = setTimeout(
      () => estado("La casa no contesta. ¿Está el servidor en marcha?"),
      ESPERA_BIENVENIDA_MS,
    );
  } catch (err) {
    limpiar();
    console.error(err);
    dispositivo?.gatt?.disconnect();
    mostrar("inicio");
    if (err.name === "NotFoundError" && /cancel/i.test(err.message)) return; // cerró la lista sin elegir
    avisar(explicarError(err));
  }
}

function alRecibirEvento(evento) {
  const valor = evento.target.value;
  const bytes = new Uint8Array(valor.buffer.slice(valor.byteOffset, valor.byteOffset + valor.byteLength));
  let mensaje;
  try {
    mensaje = ensamblador.feed(bytes);
  } catch (err) {
    console.warn("Evento no válido:", err);
    return;
  }
  if (mensaje?.tipo !== "bienvenida") return;

  clearTimeout(esperaBienvenida);
  $("casa-nombre").textContent = mensaje.casa;
  mostrar("dentro");
  escena.entrar(perfil.avatar, mensaje.habitante);
  setTimeout(() => escena.decir(mensaje.texto), 1000);
}

async function salir() {
  saliendo = true;
  $("btn-salir").disabled = true;
  await escena.salir();
  if (eventos) {
    await conTiempo(eventos.stopNotifications().catch(() => {}), 1500);
  }
  dispositivo?.gatt?.disconnect();
}

function alDesconectar() {
  limpiar();
  $("btn-salir").disabled = false;
  if (saliendo) mostrarFuera("Has salido de la casa", "Vuelve cuando quieras.");
  else mostrarFuera("Se cortó la conexión", "Acércate un poco más a la casa y vuelve a entrar.");
}

function limpiar() {
  eventos?.removeEventListener("characteristicvaluechanged", alRecibirEvento);
  eventos = null;
  dispositivo?.removeEventListener("gattserverdisconnected", alDesconectar);
  clearInterval(latido);
  clearTimeout(esperaBienvenida);
  caracteristicas = {};
  colaGatt = Promise.resolve();
}

// Arranque --------------------------------------------------------------------

function comprobarCompatibilidad() {
  if (navigator.bluetooth) return true;
  avisar("Este navegador no tiene Web Bluetooth. Abre la página en Chrome para Android.");
  $("btn-entrar").disabled = true;
  return false;
}

$("nombre").value = perfil.nombre;
crearSelector();
comprobarCompatibilidad();
$("btn-entrar").addEventListener("click", entrar);
$("btn-salir").addEventListener("click", salir);
// Cada visita empieza con la página recién cargada: Chrome no siempre deja
// volver a activar notificaciones sobre la misma conexión anterior.
$("btn-volver").addEventListener("click", () => location.reload());
