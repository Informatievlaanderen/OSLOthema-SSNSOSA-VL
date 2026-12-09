# Flux-thema: het referentiewerk in de Vlaamse huisstijl

Een thema voor MkDocs met de Flux web-componenten (`@domg-wc/*` 2.23.0) van het Departement Omgeving, in de plaats van Material for MkDocs. De Markdown in `docs/` en de configuratie
in `mkdocs.yml` blijven zoals ze zijn: `mkdocs-flux.yml` neemt alles over (`INHERIT`) en vervangt enkel het thema.

```
docs/*.md --MkDocs + pymdownx + kit.py--> HTML --flux/hooks/flux.py--> Flux-HTML --flux/theme/*.html--> site/
```

- **`hooks/flux.py`** zet de HTML van MkDocs per pagina om naar Flux-componenten: koppen naar `vl-title`, tekst naar
  `vl-typography`, tabellen naar `vl-table`, admonitions naar `vl-alert`, uitklapblokken (`???`) naar
  `vl-accordion-next`, de grid cards van de startpagina naar `vl-doormat`, Mermaid in een `figure`. Bovenaan het
  bestand staat de volledige vertaling.
- **`theme/`**: `base.html` bouwt de layout `vl-dashboard` (de navigatie uit `nav`, de header met het zoekveld),
  `main.html` een pagina met "Op deze pagina", `search.html` de zoekresultaten, `404.html`. `assets/flux.css` bevat
  enkel wat Flux niet heeft (codeblokken, diagrammen) en de kleuren van Pygments.
- **`src/flux.js`** registreert de componenten, laadt Mermaid enkel op een pagina met een diagram, en zoekt in de
  index van de search-plugin. `pnpm run build` (Vite) zet de bundel in `theme/assets/flux/` (niet in git).

## Lokaal bekijken

Node 22 en pnpm 11 (vastgelegd in `package.json`), en de Python-omgeving van het referentiewerk:

```bash
pip install -r docs/requirements.txt
cd flux
pnpm install
pnpm run build
cd ..
mkdocs serve -f mkdocs-flux.yml
```

`mkdocs serve` zonder `-f` toont de site nog met Material.

## Publiceren

`.github/workflows/docs.yml` bouwt de bundel en publiceert met `mkdocs gh-deploy --strict -f mkdocs-flux.yml`. Terug
naar Material: de stappen voor pnpm, Node en het thema weg, en `-f mkdocs-flux.yml` uit de laatste stap.

## Wat een nieuwe pagina kan breken

Gewone Markdown (tekst, lijsten, tabellen, code, Mermaid, links, de snippets van de kit) en een nieuwe pagina of een
nieuw hoofdstuk in `nav` werken zonder aanpassing. Opletten bij:

| Wijziging in de bron | Gevolg | Oplossing |
|---|---|---|
| een nieuw soort admonition (`!!! soort`) | wordt een `vl-alert` van het type info | het soort toevoegen aan `ALERT` in `hooks/flux.py` |
| een nieuwe Markdown-extensie of Material-functie (content tabs, annotaties, iconen in tekst, …) | verschijnt als ruwe HTML, zonder Flux-opmaak | een vertaling in `hooks/flux.py`, of de functie niet gebruiken |
| `nav` dieper dan twee niveaus | het derde niveau staat niet in de navigatie | `theme/base.html` uitbreiden |
| `theme.features` of `palette` in `mkdocs.yml` | geen effect: die zijn voor Material | — |
| MkDocs 2.0 | thema's en hooks wijzigen mogelijk | `mkdocs` blijft gepind op 1.6.1 in `docs/requirements.txt` |

De build faalt niet in die gevallen; kijk een nieuwe constructie dus na met `mkdocs serve -f mkdocs-flux.yml`.
