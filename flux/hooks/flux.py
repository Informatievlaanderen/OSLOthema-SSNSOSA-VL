"""MkDocs-hook: zet de HTML van een pagina om naar Flux-componenten (@domg-wc 2.23.0), voor het thema in ../theme.

MkDocs en pymdownx doen het werk op de Markdown (snippets, de kit, admonitions, links, Pygments, de zoekindex); deze
hook zet enkel hun HTML om:

    h1                         -> weg: de titel komt uit vl-dashboard-header (page.meta.flux_titel, in het thema)
    h2-h6                      -> vl-title (met id, zodat vl-side-navigation-layout-next ze opneemt)
    tekst, lijsten, citaten    -> vl-typography (opeenvolgende blokken samen)
    table                      -> vl-table zebra (een lege kopregel van `| | |` weg)
    div.admonition (!!!)       -> vl-alert
    details (???)              -> vl-accordion-next
    div.highlight (Pygments)   -> blijft, met de klasse ssn-code (geen Flux-component)
    pre.mermaid                -> pre.mermaid in figure.ssn-diagram (geen Flux-component)
    div.grid.cards             -> vl-doormat in een vl-grid
    per h2                     -> een div.vl-stacked.vl-stacked-small (patroon "Pagina Opbouw")
"""

from bs4 import BeautifulSoup, NavigableString, Tag

# MkDocs-admonitions -> vl-alert. Flux kent enkel info, success, warning en error.
ALERT = {
    "regel": ("info", "info-circle"),
    "valkuil": ("warning", "warning"),
    "hulpmiddel": ("info", "info-circle"),
    "tip": ("success", "check"),
    "note": ("info", "info-circle"),
    "info": ("info", "info-circle"),
    "warning": ("warning", "warning"),
    "danger": ("error", "warning"),
}

# Inline code in vl-typography, in zijn shadow DOM: met de variabelen --ssn-code-* uit assets/flux.css. Dezelfde
# selector als die van Flux, zodat deze regel, die later komt, wint.
TYPOGRAPHY_CSS = (
    ".vl-typography code { font-family: var(--ssn-code-font); font-size: var(--ssn-code-size); "
    "padding: var(--ssn-code-padding); border-radius: var(--ssn-code-radius); background: var(--ssn-code-background); "
    "color: var(--ssn-code-color); word-break: break-word; -webkit-box-decoration-break: clone; "
    "box-decoration-break: clone; }"
)

# Elementen die een eigen blok zijn, niet in vl-typography.
BLOKKEN = {"vl-title", "vl-alert", "vl-accordion-next", "vl-table", "figure", "pre"}


def _is_blok(node):
    if not isinstance(node, Tag):
        return False
    if node.name in BLOKKEN:
        return True
    klassen = node.get("class", [])
    return node.name == "div" and ("ssn-code" in klassen or "vl-grid" in klassen or "vl-stacked" in klassen)


def _vorige_kop(node):
    kop = node.find_previous(["h2", "h3", "vl-title"])
    return kop.get_text(" ", strip=True) if kop else None


def _groepeer(soup, houder):
    """Zet opeenvolgende tekstblokken van `houder` samen in één vl-typography."""
    reeks = []

    def sluit():
        inhoud = [n for n in reeks if not (isinstance(n, NavigableString) and not n.strip())]
        if inhoud:
            typo = soup.new_tag("vl-typography", attrs={"custom-css": TYPOGRAPHY_CSS})
            reeks[0].insert_before(typo)
            for n in reeks:
                typo.append(n.extract())
        reeks.clear()

    for node in list(houder.children):
        if _is_blok(node):
            sluit()
        elif isinstance(node, NavigableString) and not node.strip() and not reeks:
            continue
        else:
            reeks.append(node)
    sluit()


def _secties(soup):
    """Deelt de inhoud op per h2, elk in een div.vl-stacked.vl-stacked-small."""
    groepen = [[]]
    for node in list(soup.children):
        if isinstance(node, Tag) and node.name == "vl-title" and node.get("type") == "h2":
            groepen.append([])
        groepen[-1].append(node.extract())
    for groep in groepen:
        if not any(isinstance(n, Tag) for n in groep):
            continue
        sectie = soup.new_tag("div", attrs={"class": "vl-stacked vl-stacked-small"})
        for n in groep:
            sectie.append(n)
        soup.append(sectie)


def on_page_content(html, page, config, files):
    soup = BeautifulSoup(html, "html.parser")

    # De ¶ van toc.permalink: vl-title heeft geen ankerlink (nog niet in Flux).
    for a in soup.select("a.headerlink"):
        a.decompose()
    # De h1 wordt de titel in vl-dashboard-header (page.meta, in het thema): die van de pagina, niet de kortere titel
    # uit nav (page.title), zoals Material de h1 boven de inhoud toont.
    h1 = soup.find("h1")
    if h1:
        page.meta["flux_titel"] = h1.get_text(" ", strip=True)
        h1.decompose()

    # Mermaid (pymdownx.superfences, fence_code_format): de tekst van het diagram in een figure.
    for pre in soup.select("pre.mermaid"):
        figuur = soup.new_tag("figure", attrs={"class": "ssn-diagram", "aria-label": f"Diagram: {_vorige_kop(pre) or page.title}"})
        diagram = soup.new_tag("pre", attrs={"class": "mermaid"})
        diagram.string = pre.get_text()
        figuur.append(diagram)
        pre.replace_with(figuur)

    # Codeblokken van Pygments (pymdownx.highlight): scrollen met het toetsenbord.
    for blok in soup.select("div.highlight"):
        blok["class"] = blok.get("class", []) + ["ssn-code"]
        pre = blok.find("pre")
        if pre:
            pre["tabindex"] = "0"

    # Tabellen; een tabel zonder koppen (| | |) is een lijst van kenmerken: zonder lege kopregel.
    for tabel in soup.find_all("table"):
        thead = tabel.find("thead")
        if thead and all(not th.get_text(strip=True) for th in thead.find_all("th")):
            thead.decompose()
        tabel.wrap(soup.new_tag("vl-table", attrs={"aria-label": _vorige_kop(tabel) or page.title, "zebra": ""}))

    # Admonitions (!!! soort "titel") -> vl-alert.
    for adm in soup.select("div.admonition"):
        soort = next((k for k in adm.get("class", []) if k != "admonition"), "note")
        titel_p = adm.find("p", class_="admonition-title")
        titel = titel_p.get_text(" ", strip=True) if titel_p else soort
        if titel_p:
            titel_p.decompose()
        type_, icoon = ALERT.get(soort, ALERT["note"])
        alert = soup.new_tag("vl-alert", attrs={"type": type_, "icon": icoon, "title-label": titel, "alert-role": "no-role"})
        for kind in list(adm.contents):
            alert.append(kind.extract())
        adm.replace_with(alert)
        _groepeer(soup, alert)

    # Uitklapblokken (??? soort "titel", pymdownx.details) -> vl-accordion-next.
    for det in soup.find_all("details"):
        samenvatting = det.find("summary")
        titel = samenvatting.get_text(" ", strip=True) if samenvatting else ""
        if samenvatting:
            samenvatting.decompose()
        # De toggle staat in een heading (standaard h3): één niveau onder de vorige kop van de pagina.
        kop = det.find_previous(["h2", "h3", "h4", "h5"])
        niveau = int(kop.name[1]) + 1 if kop else 2
        accordion = soup.new_tag("vl-accordion-next", attrs={"toggle-text": titel, "heading-level": str(niveau)})
        if det.has_attr("open"):
            accordion["open"] = ""
        inhoud = soup.new_tag("div", attrs={"slot": "content", "class": "vl-stacked vl-stacked-small"})
        for kind in list(det.contents):
            inhoud.append(kind.extract())
        accordion.append(inhoud)
        det.replace_with(accordion)
        _groepeer(soup, inhoud)

    # Grid cards van Material (de startpagina) -> vl-doormat in een vl-grid, zonder het icoon.
    for grid in soup.select("div.grid.cards"):
        raster = soup.new_tag("div", attrs={"class": "vl-grid"})
        for li in grid.select("ul > li"):
            sterk = li.find("strong")
            link = li.find("a")
            tekst = " ".join(
                p.get_text(" ", strip=True) for p in li.find_all("p") if not p.find("strong") and not p.find("a")
            )
            doormat = soup.new_tag(
                "vl-doormat",
                attrs={
                    "href": link["href"] if link else "#",
                    "full-height": "",
                    "class": "vl-column vl-column--6 vl-column--s-12 vl-column--align-self-stretch",
                },
            )
            titel = soup.new_tag("span", attrs={"slot": "title"})
            titel.string = sterk.get_text(" ", strip=True) if sterk else ""
            beschrijving = soup.new_tag("span", attrs={"slot": "text"})
            beschrijving.string = tekst
            doormat.extend([titel, beschrijving])
            raster.append(doormat)
        grid.replace_with(raster)

    # Koppen -> vl-title (na de labels van tabellen en diagrammen, die de koppen zoeken).
    for kop in soup.find_all(["h2", "h3", "h4", "h5", "h6"]):
        titel = soup.new_tag("vl-title", attrs={"type": kop.name, "id": kop.get("id", ""), "no-space-bottom": ""})
        for kind in list(kop.contents):
            titel.append(kind.extract())
        kop.replace_with(titel)

    _groepeer(soup, soup)
    _secties(soup)
    return str(soup)
