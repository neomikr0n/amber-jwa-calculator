#!/usr/bin/env python3
"""
Builds index.html from data/jwa.json + modelo.py.

The result is a SINGLE self-contained HTML file: no CDN, no network, no
dependencies. It opens with a double click and works offline.

    python3 build.py

WHERE THE GAME VERSION COMES FROM

Not from this file and not from a constant. It is read from the dataset
(`meta.version_juego`, through `rutas.version()`) and written into two places:
the `meta.version` of the embedded data and the `__VERSION__` placeholders of
the template. So bumping the game version is passing `--version` to
`scrape_paleo.py`; there is nothing to edit here.

WHY THERE IS EXACTLY ONE OUTPUT, AND WHY ITS NAME CARRIES NO VERSION

Until 1-oct-2026 this wrote two copies, one of them named
`amber-jwa-<version>.html`. The name looked harmless —a versioned file is the
obvious thing to hand someone— and it cost n30 his saved creatures twice.

A `file://` document gets its storage keyed to the FULL PATH. Renaming the
artifact therefore does not rename a file: it creates a new, empty store and
leaves the old one unreachable. Opening `amber-jwa-3.23.html` for the first
time showed an empty calculator while 25 creatures sat in the store of
`amber-jwa-3.22.html`, and the obvious reading of that screen is «my data is
gone». It was not gone; it was one path away, and no amount of looking at the
file would say so.

So the name is not decoration: in a one-file app whose state lives in the
browser, THE PATH IS PART OF THE DATA'S IDENTITY. A stable name is a
correctness requirement, and `index.html` is the stable name because the site
already serves it.
"""

import json
import os

from modelo import (ADN_31_35, ADN_POR_FUSION, ADN_POR_FUSION_MEDIA, COINR,
                    BOOST_FRACCION, BOOST_VELOCIDAD, COIN_31_35,
                    COIN_OMEGA_31_35, CREACION, DARDO_BASE, DARDO_POR_SESION, L,
                    LOC_COMBATE, LOC_DARDEO,
                    LOC_ETIQUETAS, MEJORA_NIVEL_MIN, MEJORA_PASOS,
                    MIN_LV, MONEDAS_FUSION, MULT_NIVEL, NIVEL_JUGADOR_MAX,
                    NIVEL_MAX,
                    NIVEL_MIN_INGREDIENTE, NOMBRE, OMEGA_31_35, OMEGA_COINR,
                    OMEGA_L, PUNTOS_OMEGA_NIVEL, TIER, TOPE_BOOST_STAT, TOPES_ADN,
                    dardo)
from rutas import DATOS, HTML, version

RAIZ = os.path.dirname(os.path.abspath(__file__))
FAVICON = os.path.join(RAIZ, "img", "favicon.svg")
LOGO = os.path.join(RAIZ, "img", "logo.svg")

# Order of the six stats in slot 8. It is the same one the game uses and the
# same one in which paleo.gg shows them in its «Basic Stats» block.
STATS_ORDEN = ("vida", "dano", "velocidad", "armadura", "critico", "dano_critico")


def cargar_datos():
    with open(DATOS, encoding="utf-8") as f:
        d = json.load(f)
    cri = d["criaturas"]
    # only the fields the browser needs are kept
    compacto = {}
    for u, x in cri.items():
        s = x.get("stats") or {}
        # The enhancements are stored as [dna_cost, req, [type, value]] and only
        # Unique and Apex have them (153 of 532). The raw codes of the resources
        # and the `type` of the effect are kept: the label is resolved in the
        # browser, just as with the zones.
        mj = [[m["cost"], m["req"], [m["rwd"]["type"], m["rwd"]["value"]]]
              for m in (x.get("mejoras") or [])]
        # The Omega training table, flattened to three lists in the SAME order as
        # the stats of slot 8. `ent` names the same key the scraper writes, which
        # is already in Spanish, so there is nothing to rename here.
        ent = x.get("entrenamiento")
        if ent:
            ent = [[ent[g][k] for k in STATS_ORDEN] for g in ("cap", "delta", "pcap")]
        compacto[u] = [
            x["nombre"],            # 0
            x["rareza"],            # 1
            x["tipo"],              # 2
            x["version"],           # 3
            1 if x["publicada"] else 0,  # 4
            x["ingredientes"],      # 5
            x["hijos"],             # 6
            # 7: where it is obtained, in game codes. The raw codes are kept and
            # the label is resolved in the browser against M.locEtiquetas: the
            # code is the identity and the text, presentation.
            [f["loc"] for f in x.get("fuentes_adn") or []],
            # 8: the six BASE stats, which are the LEVEL 26 ones. An empty list
            # would be a data error, not a case to contemplate.
            [s[k] for k in STATS_ORDEN],
            # 9: the enhancement track, or None if the creature does not have it.
            mj or None,
            # 10: the CLASS (fierce, resilient, cunning, wild_card, and the three
            # combinations). It is the raw code, which is also the name of the icon
            # in img/clase/: the code is the identity and the label is resolved in
            # the browser, as with the zones and the resources.
            x["clase"],
            # 11: the OMEGA training table, or None. Only the 35 Omega creatures
            # have it: `cap` where each stat tops out with training, `delta` what
            # one point adds and `pcap` how many points it takes. The three lists
            # come in the order of STATS_ORDEN, the same one used by slot 8, so the
            # browser never has to map a name to a position.
            ent or None,
        ]
    return d["meta"], compacto


def svg_en_linea(ruta):
    """An SVG of `img/`, as a data URI, to embed it in the HTML.

    Both the tab icon and the header mark go INLINE and not as
    `<img src="img/...">` on purpose: that way they do not depend on the `img/`
    folder being next to the HTML when the file is copied on its own. The SVG
    files are still the only source; here they are just copied.
    """
    with open(ruta, encoding="utf-8") as f:
        svg = f.read().strip()
    # The characters that would break an HTML attribute or a URL are encoded;
    # the rest is left readable so that the generated HTML can be reviewed by
    # eye. The double quotes become single ones, which is what lets the data URI
    # live inside a double-quoted attribute.
    seguro = (svg.replace("%", "%25").replace("#", "%23")
                 .replace("<", "%3C").replace(">", "%3E")
                 .replace('"', "'").replace("\n", " "))
    return "data:image/svg+xml," + seguro


def main():
    meta, criaturas = cargar_datos()
    # The version comes from the dataset, so the number the page shows and the
    # data it was built from cannot drift apart.
    v = version()

    datos = {
        "meta": {
            "version": v,
            "fuente": meta["fuente"],
            "fuenteActualizada": meta["fuente_actualizada"],
            "descargado": meta["descargado"],
            "total": len(criaturas),
        },
        "criaturas": criaturas,
        "modelo": {
            "L": L,
            "creacion": CREACION,
            "minLv": MIN_LV,
            "coinR": COINR,
            "adn3135": ADN_31_35,
            "coin3135": COIN_31_35,
            "coinOmega3135": COIN_OMEGA_31_35,
            "monedasFusion": MONEDAS_FUSION,
            "adnPorFusion": {str(k): v for k, v in ADN_POR_FUSION.items()},
            "tier": TIER,
            "omegaL": OMEGA_L,
            "omega3135": OMEGA_31_35,
            "omegaCoinR": OMEGA_COINR,
            "topes": TOPES_ADN,
            "media": ADN_POR_FUSION_MEDIA,
            "nivelMax": NIVEL_MAX,
            "minIngrediente": NIVEL_MIN_INGREDIENTE,
            "locDardeo": list(LOC_DARDEO),
            "locCombate": list(LOC_COMBATE),
            "locEtiquetas": LOC_ETIQUETAS,
            # How much DNA one darting session gives, rarity by rarity and level
            # by level. Position 0 is player level 1 and a null is a level whose
            # value is NOT published: the browser shows nothing there instead of
            # a number. Section 7b of modelo.py says where each value comes from.
            "dardoNivel": {r: [dardo(r, n) for n in range(1, NIVEL_JUGADOR_MAX + 1)]
                           for r in DARDO_BASE},
            "dardoPorSesion": DARDO_POR_SESION,
            "nivelJugadorMax": NIVEL_JUGADOR_MAX,
            "multNivel": MULT_NIVEL,
            "boostVelocidad": BOOST_VELOCIDAD,
            "boostFraccion": BOOST_FRACCION,
            "topeBoostStat": TOPE_BOOST_STAT,
            "mejoraNivelMin": MEJORA_NIVEL_MIN,
            "mejoraPasos": MEJORA_PASOS,
            "puntosOmegaNivel": PUNTOS_OMEGA_NIVEL,
            "statsOrden": list(STATS_ORDEN),
        },
    }

    with open(os.path.join(RAIZ, "plantilla.html"), encoding="utf-8") as f:
        html = f.read()

    carga = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("__DATOS__", carga)
    html = html.replace("__NOMBRE__", NOMBRE)
    html = html.replace("__VERSION__", v)
    html = html.replace("__FAVICON__", svg_en_linea(FAVICON))
    html = html.replace("__LOGO__", svg_en_linea(LOGO))
    # No inlined images in the delivered file: every path is the relative one.
    # `build_demo.py` fills this same map to pack the whole thing into one file.
    html = html.replace("__IMAGENES__", "{}")

    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)

    kb = os.path.getsize(HTML) / 1024
    print(f"wrote {HTML}  ({kb:.0f} KB)")
    print(f"creatures: {len(criaturas)}")


if __name__ == "__main__":
    main()
