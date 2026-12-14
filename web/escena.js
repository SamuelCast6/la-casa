// La habitación que ve el visitante en el móvil (160 × 90, pixel art).

import { TAMANO, dibujarAvatar } from "./sprites.js";

const ANCHO = 160;
const ALTO = 90;
const ESCALA = 2;
const SUELO_Y = 62;
const PIES_Y = SUELO_Y + 6;
const HABITANTE_X = 44;
const SITIO_X = 92;
const PUERTA_X = 134;
const VELOCIDAD = 45; // píxeles por segundo

const C = {
  pared: "#3b3358",
  paredRaya: "#41395f",
  zocalo: "#2b2640",
  suelo: "#8a5a3c",
  sueloLinea: "#74492f",
  alfombra: "#c0566b",
  alfombraBorde: "#9c4257",
  marco: "#2b2640",
  cielo: "#1f3b73",
  estrella: "#ffe7a3",
  puerta: "#6b3e26",
  puertaPanel: "#5a321e",
  pomo: "#ffb84d",
  lampara: "#ffb84d",
  luz: "rgba(255, 184, 77, 0.10)",
  sombra: "rgba(0, 0, 0, 0.25)",
};

export class Escena {
  constructor(canvas, bocadillo) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.ctx.imageSmoothingEnabled = false;
    this.bocadillo = bocadillo;
    this.habitante = "gato";
    this.visitante = null;
    this.ultimo = performance.now();
    this.reducido = matchMedia("(prefers-reduced-motion: reduce)").matches;
    requestAnimationFrame((t) => this.#frame(t));
  }

  entrar(avatar, habitante) {
    this.habitante = habitante;
    this.visitante = { avatar, x: PUERTA_X, destino: SITIO_X, alLlegar: null };
    this.callar();
  }

  salir() {
    this.callar();
    return new Promise((resolve) => {
      if (!this.visitante) return resolve();
      this.visitante.destino = PUERTA_X;
      this.visitante.alLlegar = resolve;
    });
  }

  decir(texto) {
    this.bocadillo.textContent = texto;
    this.bocadillo.hidden = false;
  }

  callar() {
    this.bocadillo.hidden = true;
  }

  #frame(ahora) {
    const dt = Math.min(0.1, (ahora - this.ultimo) / 1000);
    this.ultimo = ahora;
    this.#mover(dt);
    this.#dibujar(ahora);
    requestAnimationFrame((t) => this.#frame(t));
  }

  #mover(dt) {
    const v = this.visitante;
    if (!v || v.x === v.destino) return;
    const paso = VELOCIDAD * dt;
    const falta = v.destino - v.x;
    v.x = Math.abs(falta) <= paso ? v.destino : v.x + Math.sign(falta) * paso;
    if (v.x === v.destino && v.alLlegar) {
      const alLlegar = v.alLlegar;
      v.alLlegar = null;
      alLlegar();
    }
  }

  #dibujar(ahora) {
    const ctx = this.ctx;
    this.#habitacion(ctx);

    const respira = this.reducido ? 0 : Math.round(Math.sin(ahora / 400));
    this.#personaje(this.habitante, HABITANTE_X, respira);

    const v = this.visitante;
    if (v) {
      const andando = v.x !== v.destino;
      const salto = andando && !this.reducido ? -Math.abs(Math.round(Math.sin(ahora / 90) * 2)) : 0;
      this.#personaje(v.avatar, Math.round(v.x), salto);
    }
  }

  #personaje(avatar, x, dy) {
    const ctx = this.ctx;
    const lado = TAMANO * ESCALA;
    ctx.fillStyle = C.sombra;
    ctx.fillRect(x + 3, PIES_Y - 1, lado - 6, 3);
    dibujarAvatar(ctx, avatar, x, PIES_Y - lado + dy, ESCALA);
  }

  #habitacion(ctx) {
    // Pared con rayas
    ctx.fillStyle = C.pared;
    ctx.fillRect(0, 0, ANCHO, SUELO_Y);
    ctx.fillStyle = C.paredRaya;
    for (let x = 4; x < ANCHO; x += 12) ctx.fillRect(x, 0, 4, SUELO_Y);

    // Ventana con estrellas
    ctx.fillStyle = C.marco;
    ctx.fillRect(14, 12, 36, 28);
    ctx.fillStyle = C.cielo;
    ctx.fillRect(16, 14, 32, 24);
    ctx.fillStyle = C.marco;
    ctx.fillRect(31, 14, 2, 24);
    ctx.fillRect(16, 25, 32, 2);
    ctx.fillStyle = C.estrella;
    for (const [x, y] of [[20, 17], [27, 21], [37, 16], [44, 20], [22, 31], [40, 33], [45, 29]]) {
      ctx.fillRect(x, y, 1, 1);
    }

    // Lámpara de techo y su luz
    ctx.fillStyle = C.marco;
    ctx.fillRect(79, 0, 2, 8);
    ctx.fillStyle = C.lampara;
    ctx.fillRect(74, 8, 12, 4);
    ctx.fillStyle = C.luz;
    ctx.beginPath();
    ctx.moveTo(74, 12);
    ctx.lineTo(86, 12);
    ctx.lineTo(116, SUELO_Y);
    ctx.lineTo(44, SUELO_Y);
    ctx.fill();

    // Puerta
    ctx.fillStyle = C.marco;
    ctx.fillRect(130, 22, 26, SUELO_Y - 22);
    ctx.fillStyle = C.puerta;
    ctx.fillRect(132, 24, 22, SUELO_Y - 24);
    ctx.fillStyle = C.puertaPanel;
    ctx.fillRect(135, 27, 16, 12);
    ctx.fillRect(135, 43, 16, 15);
    ctx.fillStyle = C.pomo;
    ctx.fillRect(150, 42, 2, 2);

    // Zócalo y suelo de madera
    ctx.fillStyle = C.zocalo;
    ctx.fillRect(0, SUELO_Y - 2, ANCHO, 2);
    ctx.fillStyle = C.suelo;
    ctx.fillRect(0, SUELO_Y, ANCHO, ALTO - SUELO_Y);
    ctx.fillStyle = C.sueloLinea;
    for (let y = SUELO_Y + 7; y < ALTO; y += 8) ctx.fillRect(0, y, ANCHO, 1);

    // Alfombra
    ctx.fillStyle = C.alfombraBorde;
    ctx.fillRect(36, 70, 88, 12);
    ctx.fillStyle = C.alfombra;
    ctx.fillRect(38, 72, 84, 8);
  }
}
