// Avatares en pixel art (12 × 12). Cada letra es un color de su paleta.

const OUTLINE = "#2b2640";

export const AVATARES = {
  gato: {
    nombre: "Gato",
    paleta: { k: OUTLINE, o: "#f4a259", p: "#f28c8c", w: "#fff4e0" },
    pixeles: [
      "..k......k..",
      ".kok....kok.",
      ".kopk..kpok.",
      ".koookkoook.",
      "kooooooooook",
      "kookooookook",
      "kookooookook",
      "kooooppooook",
      "koowwwwwwook",
      "koowwkkwwook",
      ".kooooooook.",
      "..kkkkkkkk..",
    ],
  },
  zorro: {
    nombre: "Zorro",
    paleta: { k: OUTLINE, o: "#e8763a", w: "#fff4e0" },
    pixeles: [
      "k..........k",
      "kk........kk",
      "kok......kok",
      "kook....kook",
      "koookkkkoook",
      "kooooooooook",
      "kookooookook",
      "kwwoooooowwk",
      ".kwwwoowwwk.",
      "..kwwkkwwk..",
      "...kwwwwk...",
      "....kkkk....",
    ],
  },
  rana: {
    nombre: "Rana",
    paleta: { k: OUTLINE, g: "#7bc950", d: "#4e9a3c", w: "#ffffff" },
    pixeles: [
      ".kkk....kkk.",
      "kwwwk..kwwwk",
      "kwkwk..kwkwk",
      "kwwwkkkkwwwk",
      "kggggggggggk",
      "kggggggggggk",
      "kggggggggggk",
      "kggkkkkkkggk",
      "kggggggggggk",
      ".kggddddggk.",
      "..kggggggk..",
      "...kkkkkk...",
    ],
  },
  robot: {
    nombre: "Robot",
    paleta: { k: OUTLINE, s: "#a9b4c2", b: "#4fc3f7", r: "#ff6b6b", d: "#6b7785" },
    pixeles: [
      ".....rr.....",
      ".....kk.....",
      "..kkkkkkkk..",
      ".kssssssssk.",
      ".ksbbssbbsk.",
      ".ksbbssbbsk.",
      ".kssssssssk.",
      ".ksskkkkssk.",
      ".kssssssssk.",
      "..kkkkkkkk..",
      "..kddddddk..",
      "..kkkkkkkk..",
    ],
  },
};

export const TAMANO = 12;

/** Dibuja un avatar con su esquina superior izquierda en (x, y). */
export function dibujarAvatar(ctx, id, x, y, escala = 1) {
  const avatar = AVATARES[id] ?? AVATARES.gato;
  avatar.pixeles.forEach((fila, j) => {
    [...fila].forEach((letra, i) => {
      const color = avatar.paleta[letra];
      if (!color) return;
      ctx.fillStyle = color;
      ctx.fillRect(x + i * escala, y + j * escala, escala, escala);
    });
  });
}
