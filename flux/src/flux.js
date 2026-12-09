// De bundel van het Flux-thema voor MkDocs: registreert de Flux-componenten die het thema (theme/*.html) en de hook
// (hooks/flux.py) gebruiken, tekent de Mermaid-diagrammen, en koppelt het zoekveld aan de zoekindex van MkDocs.
// vite build zet ze in theme/assets/flux/, dat MkDocs meekopieert.
import { registerWebComponents } from '@domg-wc/common';
import { VlButtonComponent, VlLinkComponent, VlTitleComponent } from '@domg-wc/components/atom';
import { VlAlert, VlDoormatComponent, VlTableComponent, VlTypography } from '@domg-wc/components/block';
import { VlAccordionComponent, VlSideNavigationComponent, VlSideNavigationLayoutComponent } from '@domg-wc/components/block/next';
import { VlInputFieldComponent } from '@domg-wc/components/form';
import { VlDashboard, VlDashboardHeader, VlNavLink, VlNavSub } from '@domg-wc/structures';

registerWebComponents([
    VlDashboard,
    VlDashboardHeader,
    VlNavLink,
    VlNavSub,
    VlInputFieldComponent,
    VlButtonComponent,
    VlSideNavigationLayoutComponent,
    VlSideNavigationComponent,
    VlTitleComponent,
    VlTypography,
    VlLinkComponent,
    VlAlert,
    VlAccordionComponent,
    VlDoormatComponent,
    VlTableComponent,
]);

// De huidige link in beeld in de navigatie: vl-dashboard scrolt er niet naartoe, en elke pagina laadt opnieuw.
toonHuidigeLink();

async function toonHuidigeLink() {
    const actief = document.querySelector('vl-nav-link[active], vl-nav-sub[active]');
    if (!actief) {
        return;
    }
    await actief.updateComplete;
    // Op het overzicht van een hoofdstuk is het label van de vl-nav-sub de huidige link
    const link = actief.matches('vl-nav-sub') ? (actief.shadowRoot.querySelector('#label') ?? actief) : actief;

    // Het scrollkader zit in de shadow DOM van vl-dashboard: langs de slots omhoog
    let kader = link;
    while (kader && !(kader instanceof Element && /auto|scroll/.test(getComputedStyle(kader).overflowY))) {
        kader = kader.assignedSlot ?? kader.parentNode ?? kader.host;
    }
    if (!(kader instanceof Element)) {
        return;
    }

    // Opnieuw bij elke wijziging van de maten (de componenten worden getekend, het mobiele menu gaat open), tot de
    // gebruiker zelf in de navigatie scrolt of klikt
    let bediend = false;
    ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach((type) =>
        kader.addEventListener(type, () => (bediend = true), { passive: true }),
    );
    const waarnemer = new ResizeObserver(() => {
        if (kader.clientHeight === 0) {
            bediend = false; // het mobiele menu is dicht: bij het openen opnieuw tonen
            return;
        }
        if (bediend) {
            return;
        }
        const l = link.getBoundingClientRect();
        const k = kader.getBoundingClientRect();
        if (kader.scrollHeight <= kader.clientHeight) {
            // Niets te scrollen in het kader: in het mobiele menu scrolt de pagina
            if (l.top < 0 || l.bottom > window.innerHeight) {
                link.scrollIntoView({ block: 'center', behavior: 'instant' });
            }
        } else if (l.top < k.top || l.bottom > k.bottom) {
            kader.scrollTop += l.top - k.top - (k.height - l.height) / 2;
        }
    });
    [kader, link].forEach((element) => waarnemer.observe(element));
}

// --- zoeken ------------------------------------------------------------------------------------------------------
// Het zoekveld in de header stuurt naar search.html?q=…; die pagina zoekt in search/search_index.json, de index van
// de search-plugin van MkDocs. Een eenvoudige zoektocht: elk woord moet in de titel of de tekst staan.

const zoekformulier = document.querySelector('form[role="search"]');
zoekformulier?.addEventListener('submit', (event) => {
    event.preventDefault();
    const term = zoekformulier.querySelector('vl-input-field')?.value?.trim() ?? '';
    const doel = new URL(zoekformulier.dataset.zoekpagina, document.baseURI);
    if (term) doel.searchParams.set('q', term);
    window.location.assign(doel);
});

const resultaten = document.getElementById('zoekresultaten');
if (resultaten) {
    const term = new URLSearchParams(window.location.search).get('q')?.trim() ?? '';
    const veld = zoekformulier?.querySelector('vl-input-field');
    if (veld) veld.value = term;
    toonResultaten(resultaten, term);
}

async function toonResultaten(houder, term) {
    const escape = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
    if (!term) {
        houder.innerHTML = '<vl-typography><p>Geef een zoekterm in.</p></vl-typography>';
        return;
    }
    const basis = new URL(houder.dataset.basis, document.baseURI);
    const index = await (await fetch(new URL('search/search_index.json', basis))).json();
    const woorden = term.toLowerCase().split(/\s+/).filter(Boolean);
    const treffers = index.docs
        .map((doc) => {
            const titel = doc.title.toLowerCase();
            const tekst = doc.text.toLowerCase();
            if (!woorden.every((w) => titel.includes(w) || tekst.includes(w))) return null;
            const score = woorden.reduce((s, w) => s + (titel.includes(w) ? 10 : 0) + (tekst.split(w).length - 1), 0);
            return { doc, score };
        })
        .filter(Boolean)
        .sort((a, b) => b.score - a.score)
        .slice(0, 50);
    const uittreksel = (tekst) => {
        const plain = tekst.replace(/<[^>]+>/g, ' ');
        const i = plain.toLowerCase().indexOf(woorden[0]);
        const stuk = plain.slice(Math.max(0, i - 80), i + 160).trim();
        return escape(i > 80 ? `… ${stuk} …` : `${stuk} …`);
    };
    const lijst = treffers
        .map(
            ({ doc }) =>
                `<li><a href="${escape(new URL(doc.location, basis).href)}">${escape(doc.title)}</a><br />${uittreksel(doc.text)}</li>`,
        )
        .join('');
    houder.innerHTML = `<vl-typography><p>${treffers.length === 50 ? 'De eerste 50' : treffers.length} resultaten voor
        <strong>${escape(term)}</strong>.</p>${lijst ? `<ul>${lijst}</ul>` : ''}</vl-typography>`;
}

// --- diagrammen --------------------------------------------------------------------------------------------------
// Mermaid enkel laden op een pagina met een diagram: het is het grootste deel van de bundel. Als laatste en zonder
// top-level await, zodat het zoeken al werkt terwijl Mermaid laadt, en ook als een diagram faalt.
if (document.querySelector('pre.mermaid')) {
    tekenDiagrammen().catch((fout) => console.error('Mermaid: een diagram kon niet getekend worden.', fout));
}

async function tekenDiagrammen() {
    const { default: mermaid } = await import('mermaid');
    mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        theme: 'base',
        fontFamily: '"Flanders Art Sans", sans-serif',
    });
    // suppressErrors: een kapot diagram toont de fout van Mermaid, en de andere diagrammen worden toch getekend
    await mermaid.run({ querySelector: 'pre.mermaid', suppressErrors: true });
}
