"""
Gera os icones do Overdraw (SVG 24x24, traco arredondado, detalhe em roxo).

Uso:  python assets/ui/gerar_icones.py
Saida: assets/ui/dark/*.svg   (traco claro, para a barra escura do app)
       assets/ui/light/*.svg  (traco escuro, para fundos claros)
       assets/ui/preview.html (pagina para conferir todos)

Convencao nos desenhos abaixo:
  class="a" -> traco na cor de destaque
  class="f" -> preenchimento na cor de destaque
  o resto   -> traco na cor principal
"""
import html
import os

ACCENT = "#6c6cf0"
MAIN = {"dark": "#f1f1f4", "light": "#1e1e1e"}
HERE = os.path.dirname(os.path.abspath(__file__))

# (slug, grupo, desenho)
ICONS = [
    # ---- ferramentas
    ("selecionar", "Ferramentas",
     '<path d="M5 3.5l13 6.5-5.5 1.8L10 18z"/><path class="a" d="M14.5 15.5l5 5"/>'),
    ("caneta", "Ferramentas",
     '<path d="M4 20l1-4L16 5a2.1 2.1 0 0 1 3 3L8 19z"/><path class="a" d="M14 7l3 3"/>'
     '<path class="a" d="M12 21c1.5 0 1.5-1 3-1s1.5 1 3 1 1.5-1 3-1"/>'),
    ("marca-texto", "Ferramentas",
     '<path d="M14.5 4l5.5 5.5-7 7-5.5-5.5z"/><path d="M7.5 11l-2 5 2.5 2.5 5-2"/>'
     '<path class="a" d="M3.5 21.5h9" stroke-width="3" opacity=".55"/>'),
    ("linha", "Ferramentas",
     '<path d="M8 16L16 8"/><circle class="a" cx="5.5" cy="18.5" r="2.5"/>'
     '<circle class="a" cx="18.5" cy="5.5" r="2.5"/>'),
    ("seta", "Ferramentas",
     '<path d="M5 19L18 6"/><path class="a" d="M9 6h9v9"/>'),
    ("retangulo", "Ferramentas",
     '<rect x="3.5" y="6" width="17" height="12" rx="2"/>'
     '<rect class="f" x="1.5" y="4" width="4" height="4" rx=".8"/>'
     '<rect class="f" x="18.5" y="16" width="4" height="4" rx=".8"/>'),
    ("elipse", "Ferramentas",
     '<ellipse cx="12" cy="12" rx="9" ry="6.5"/><circle class="f" cx="12" cy="12" r="1.7"/>'),
    ("triangulo", "Ferramentas",
     '<path d="M12 4.5l8.5 15h-17z"/><circle class="f" cx="12" cy="4.5" r="2"/>'),
    ("losango", "Ferramentas",
     '<path d="M12 3l9 9-9 9-9-9z"/><path class="a" d="M12 8l4 4-4 4-4-4z"/>'),
    ("texto", "Ferramentas",
     '<path d="M4.5 7V5h14v2M11.5 5v14M8.5 19h6"/><path class="a" d="M20 12v7"/>'),
    ("borracha", "Ferramentas",
     '<path d="M3.8 14.2l9.5-9.5a2 2 0 0 1 2.8 0l3.2 3.2a2 2 0 0 1 0 2.8L11 20H7.5z"/>'
     '<path class="a" d="M8.5 9.5l6 6"/><path d="M11 20h9.5"/>'),

    # ---- acoes
    ("desfazer", "Acoes",
     '<path d="M4 9h10a6 6 0 0 1 0 12h-3"/><path class="a" d="M8.5 4.5L4 9l4.5 4.5"/>'),
    ("refazer", "Acoes",
     '<path d="M20 9H10a6 6 0 0 0 0 12h3"/><path class="a" d="M15.5 4.5L20 9l-4.5 4.5"/>'),
    ("limpar", "Acoes",
     '<path d="M4 7h16M10 7V4h4v3M6 7l1 13h10l1-13"/><path class="a" d="M10 11v6M14 11v6"/>'),
    ("salvar", "Acoes",
     '<path d="M5 3h11l4 4v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/>'
     '<path d="M8 3v5h7V3"/><path class="a" d="M8 21v-7h8v7"/>'),
    ("exportar-png", "Acoes",
     '<path d="M13 20H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v8"/>'
     '<path d="M4 16l4.5-4.5L12 15"/><path class="a" d="M18 15v6M15.2 18.5L18 21.3l2.8-2.8"/>'),
    ("fechar", "Acoes",
     '<path d="M8.5 8.5l7 7M15.5 8.5l-7 7"/><circle class="a" cx="12" cy="12" r="9.5"/>'),
    ("sair", "Acoes",
     '<path d="M7 6.3a8 8 0 1 0 10 0"/><path class="a" d="M12 3v8"/>'),
    ("capturar", "Acoes",
     '<path d="M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3"/>'
     '<circle class="a" cx="12" cy="12" r="3.5"/>'),
    ("atalho-f8", "Acoes",
     '<rect x="2.5" y="5" width="19" height="14" rx="3"/><path d="M7 15.5V9h3.5M7 12.2h3"/>'
     '<circle class="a" cx="15.5" cy="10.7" r="1.6"/><circle class="a" cx="15.5" cy="14" r="1.9"/>'),
    ("monitor", "Acoes",
     '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>'
     '<path class="a" d="M7 11c1.5-3.5 3 3.5 4.5 0s2.5-2 4.5 0"/>'),

    # ---- cores e espessura
    ("paleta", "Cores",
     '<path d="M12 3a9 9 0 1 0 0 18c1.2 0 1.8-.9 1.5-1.9-.4-1.2.3-2.1 1.5-2.1h2a4 4 0 0 0 4-4C21 6.6 17 3 12 3z"/>'
     '<circle class="f" cx="7.5" cy="11.5" r="1.3"/><circle class="f" cx="10" cy="7.5" r="1.3"/>'
     '<circle class="f" cx="14.5" cy="7.5" r="1.3"/>'),
    ("conta-gotas", "Cores",
     '<path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L9.5 16.5 5 18l1.5-4.5z"/><path d="M13.5 6.5l4 4"/>'
     '<path class="a" d="M19 17c1 1.3 1.5 2 1.5 2.7a1.5 1.5 0 0 1-3 0c0-.7.5-1.4 1.5-2.7z"/>'),
    ("preencher", "Cores",
     '<path d="M5 11l6-6 8 8-6 6a2 2 0 0 1-2.8 0L5 13.8a2 2 0 0 1 0-2.8z"/>'
     '<path d="M11 5L8.5 2.5M4.5 12.5h13"/>'
     '<path class="a" d="M20.5 15.5c1 1.3 1.5 2 1.5 2.7a1.5 1.5 0 0 1-3 0c0-.7.5-1.4 1.5-2.7z"/>'),
    ("espessura", "Cores",
     '<path d="M4 5.5h16" stroke-width="1"/><path d="M4 11.5h16" stroke-width="2.6"/>'
     '<path class="a" d="M4 18.5h16" stroke-width="4.6"/>'),
    ("opacidade", "Cores",
     '<path d="M12 3.5c3.5 4.2 6 7 6 10a6 6 0 0 1-12 0c0-3 2.5-5.8 6-10z"/>'
     '<path class="f" opacity=".55" d="M12 3.5v16a6 6 0 0 1-6-6c0-3 2.5-5.8 6-10z"/>'),
    ("arco-iris", "Cores",
     '<path d="M3 18a9 9 0 0 1 18 0"/><path class="a" d="M7 18a5 5 0 0 1 10 0"/>'),
    ("mistura", "Cores",
     '<circle cx="9" cy="9" r="5"/><circle class="a" cx="15" cy="9" r="5"/>'
     '<circle cx="12" cy="15" r="5"/>'),

    # ---- fundo
    ("fundo-claro", "Fundo",
     '<circle cx="12" cy="12" r="4"/>'
     '<path class="a" d="M12 2.5v2.5M12 19v2.5M2.5 12H5M19 12h2.5M5.3 5.3l1.8 1.8M16.9 16.9l1.8 1.8M5.3 18.7l1.8-1.8M16.9 7.1l1.8-1.8"/>'),
    ("fundo-escuro", "Fundo",
     '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>'
     '<path class="a" d="M17 3.5v3M15.5 5h3"/>'),
    ("quadro-verde", "Fundo",
     '<rect x="3" y="4" width="18" height="13" rx="1.5"/><path d="M6 21h12"/>'
     '<path class="a" d="M7 9h6M7 12.5h3.5"/>'),
    ("tela-capturada", "Fundo",
     '<rect x="3" y="4" width="18" height="16" rx="2"/>'
     '<path class="a" d="M3 16l5-5 4 4 3-3 6 6"/><circle class="f" cx="16.5" cy="8.5" r="1.5"/>'),

    # ---- anotacoes criativas
    ("laser", "Anotacoes",
     '<path d="M3.5 20.5l8-8"/><circle class="f" cx="15" cy="9" r="2.6"/>'
     '<path class="a" d="M15 3v2M21 9h-2M19.2 4.8l-1.4 1.4M10.8 4.8l1.4 1.4M19.2 13.2l-1.4-1.4"/>'),
    ("holofote", "Anotacoes",
     '<path d="M9 3h6l1.5 5h-9z"/><path class="a" d="M6.5 11.5L3.5 21M17.5 11.5l3 9.5M12 12v9"/>'),
    ("nota", "Anotacoes",
     '<path d="M5 4h14a1 1 0 0 1 1 1v9l-6 6H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z"/>'
     '<path d="M8 9h8M8 13h4"/><path class="a" d="M20 14h-5a1 1 0 0 0-1 1v5"/>'),
    ("comentario", "Anotacoes",
     '<path d="M4 5a1 1 0 0 1 1-1h14a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H10l-4 4v-4H5a1 1 0 0 1-1-1z"/>'
     '<path class="a" d="M8.5 10h.01M12 10h.01M15.5 10h.01" stroke-width="2.6"/>'),
    ("passo-1", "Anotacoes",
     '<circle cx="12" cy="12" r="9"/><path class="a" d="M10 9.8L12.5 8v8.5"/>'),
    ("certo", "Anotacoes",
     '<circle cx="12" cy="12" r="9"/><path class="a" d="M7.8 12.5l3 3 5.5-6"/>'),
    ("aviso", "Anotacoes",
     '<path d="M12 3.5l9.5 16.5h-19z"/><path class="a" d="M12 10v4.5M12 17.5h.01" stroke-width="2"/>'),
    ("ajuda", "Anotacoes",
     '<circle cx="12" cy="12" r="9"/>'
     '<path class="a" d="M9.5 9.6a2.5 2.5 0 1 1 3.6 2.2c-.7.4-1.1.9-1.1 1.7M12 17h.01" stroke-width="2"/>'),
    ("ideia", "Anotacoes",
     '<path d="M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1v.5h5V16c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>'
     '<path d="M10 21h4"/><path class="a" d="M10 10l2 2 2-2M12 12v3"/>'),
    ("estrela", "Anotacoes",
     '<path d="M11 3.5l2.4 5 5.4.8-3.9 3.8.9 5.4-4.8-2.6-4.8 2.6.9-5.4-3.9-3.8 5.4-.8z"/>'
     '<path class="a" d="M20 2.5v4M18 4.5h4"/>'),
    ("coracao", "Anotacoes",
     '<path d="M12 20s-8-4.8-8-10.5A4.5 4.5 0 0 1 12 7a4.5 4.5 0 0 1 8 2.5C20 15.2 12 20 12 20z"/>'
     '<path class="a" d="M7.3 10a2 2 0 0 1 2-2"/>'),
    ("alfinete", "Anotacoes",
     '<path d="M12 21s-6.5-6-6.5-11a6.5 6.5 0 0 1 13 0c0 5-6.5 11-6.5 11z"/>'
     '<circle class="a" cx="12" cy="10" r="2.5"/>'),

    # ---- interface
    ("regua", "Interface",
     '<rect x="2" y="8" width="20" height="8" rx="1.5" transform="rotate(-35 12 12)"/>'
     '<g transform="rotate(-35 12 12)"><path class="a" d="M6.5 8v3M10 8v2M13.5 8v3M17 8v2"/></g>'),
    ("grade", "Interface",
     '<rect x="3.5" y="3.5" width="17" height="17" rx="2"/>'
     '<path class="a" d="M9.2 3.5v17M14.8 3.5v17M3.5 9.2h17M3.5 14.8h17"/>'),
    ("camadas", "Interface",
     '<path d="M12 3l9 5-9 5-9-5z"/><path class="a" d="M3 12.5l9 5 9-5M3 16.5l9 5 9-5"/>'),
    ("olho", "Interface",
     '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/>'
     '<circle class="a" cx="12" cy="12" r="3"/>'),
    ("barra-lateral", "Interface",
     '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>'
     '<path class="f" opacity=".4" d="M3 6a2 2 0 0 1 2-2h4v16H5a2 2 0 0 1-2-2z"/>'),
    ("mouse-scroll", "Interface",
     '<rect x="6.5" y="3" width="11" height="18" rx="5.5"/><path class="a" d="M12 7v4"/>'),
]

assert len(ICONS) == 50, len(ICONS)
assert len({s for s, _, _ in ICONS}) == 50


def render(body, main):
    body = body.replace('class="a"', f'stroke="{ACCENT}"')
    body = body.replace('class="f"', f'fill="{ACCENT}" stroke="none"')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
        f'fill="none" stroke="{main}" stroke-width="1.8" stroke-linecap="round" '
        f'stroke-linejoin="round">{body}</svg>\n'
    )


def main():
    for variant, color in MAIN.items():
        out = os.path.join(HERE, variant)
        os.makedirs(out, exist_ok=True)
        for slug, _, body in ICONS:
            with open(os.path.join(out, slug + ".svg"), "w", encoding="utf-8") as f:
                f.write(render(body, color))

    groups = {}
    for slug, g, body in ICONS:
        groups.setdefault(g, []).append((slug, body))

    parts = []
    for g, items in groups.items():
        parts.append(f"<h2>{html.escape(g)}</h2><div class='grid'>")
        for slug, body in items:
            svg = render(body, MAIN["dark"]).replace('width="24" height="24"', 'width="48" height="48"')
            parts.append(f"<div class='cell'>{svg}<span>{slug}</span></div>")
        parts.append("</div>")
    page = f"""<!doctype html><meta charset="utf-8"><title>Icones Overdraw</title>
<style>
body{{background:#232329;color:#f1f1f4;font:14px 'Segoe UI',sans-serif;margin:32px}}
h1{{font-size:22px}} h2{{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:#9a9aa8;margin:28px 0 10px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,110px);gap:10px}}
.cell{{background:#34343c;border-radius:10px;padding:14px 4px 10px;text-align:center}}
.cell svg{{display:block;margin:0 auto 8px}} .cell span{{font-size:11px;color:#c8c8d2}}
</style><h1>Icones Overdraw ({len(ICONS)})</h1>{''.join(parts)}"""
    with open(os.path.join(HERE, "preview.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"{len(ICONS)} icones gerados em {HERE}")


if __name__ == "__main__":
    main()
