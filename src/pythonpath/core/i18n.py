# -*- coding: utf-8 -*-
"""
core/i18n.py — lokalizacija.

Baza je engleski: u kodu se pišu engleski stringovi, omotani u t(). Prijevodi su
sloj preko toga (zasad hrvatski). Jezik se bira automatski iz jezika LO sučelja
(detect_locale), ili ručno (set_locale). Nepoznat prijevod → vrati se engleski.

Nazivi elemenata dolaze iz dataseta koji je dvojezičan:
  Element.latin  = engleski naziv (Hydrogen, Sodium, Iron…)  — baza
  Element.name   = hrvatski naziv (Vodik, Natrij, Željezo…)
element_name(el) vrati pravi po trenutnom jeziku.
"""

# Dva neovisna jezika:
#   UI_LOCALE   — sučelje (dijalozi): prevodi se, prati jezik LibreOfficea.
#   CARD_LOCALE — kemijska kartica/mreža (SVG koji ide u dokument) i nazivi
#                 elemenata: zasad zaključan na engleski. Formula i podaci iz
#                 PubChema su ionako internacionalni; lokalizaciju kartice
#                 (uklj. imena elemenata) otključavamo u koraku 2.
UI_LOCALE = "en"
CARD_LOCALE = "en"
# Jezici za sučelje. Za novi UI jezik: dodaj katalog u _CATALOGS i kod ovdje.
_UI_SUPPORTED = ("en", "hr")
# Jezici za karticu (labele + imena elemenata). Kartica po defaultu prati UI;
# za novi jezik treba katalog + tablica imena elemenata (el.name). Naziv
# MOLEKULE nije ovdje — on je izvorni (PubChem) i mijenja ga korisnik ručno.
_CARD_SUPPORTED = ("en", "hr")

# kompat: stari kod koji je čitao LOCALE dobiva UI jezik
LOCALE = UI_LOCALE


def set_locale(code):
    """
    Postavi jezik SUČELJA (dijalozi). Kartica po defaultu prati UI jezik; za
    razdvajanje (npr. englesko sučelje + hrvatski dokument) pozovi poslije
    set_card_locale().
    """
    global UI_LOCALE, LOCALE, CARD_LOCALE
    norm = (code or "en").split("-")[0].split("_")[0].lower()
    UI_LOCALE = norm if norm in _UI_SUPPORTED else "en"
    LOCALE = UI_LOCALE
    CARD_LOCALE = norm if norm in _CARD_SUPPORTED else "en"
    return UI_LOCALE


def set_card_locale(code):
    """Postavi jezik KARTICE (korak 2). Zasad prihvaća samo podržane."""
    global CARD_LOCALE
    code = (code or "en").split("-")[0].split("_")[0].lower()
    CARD_LOCALE = code if code in _CARD_SUPPORTED else "en"
    return CARD_LOCALE


def get_locale():
    return UI_LOCALE


def get_card_locale():
    return CARD_LOCALE


def detect_locale(ctx):
    """Pročitaj jezik LO sučelja iz konfiguracije; fallback engleski."""
    try:
        smgr = ctx.getServiceManager()
        cp = smgr.createInstanceWithContext(
            "com.sun.star.configuration.ConfigurationProvider", ctx)
        from com.sun.star.beans import PropertyValue
        arg = PropertyValue()
        arg.Name = "nodepath"
        arg.Value = "/org.openoffice.Setup/L10N"
        node = cp.createInstanceWithArguments(
            "com.sun.star.configuration.ConfigurationAccess", (arg,))
        loc = node.getByName("ooLocale") or "en-US"
        return set_locale(loc)
    except Exception:
        return set_locale("en")


# ---------------------------------------------------------------------------
#  Katalog: engleski ključ -> prijevodi. Nedostaje li ključ, vraća se engleski.
# ---------------------------------------------------------------------------
_HR = {
    # gumbi / općenito
    "OK": "U redu", "Cancel": "Odustani", "Search": "Traži",
    "Preview": "Pretpregled", "Insert": "Umetni",
    "Chemia — error": "Chemia — greška",
    "No document open.": "Nema otvorenog dokumenta.",
    # dijalog molekule
    "MolViz — molecule": "MolViz — molekula",
    "Molecule (name or SMILES):": "Molekula (naziv ili SMILES):",
    "Candidates:": "Kandidati:", "Name:": "Naziv:",
    "Style:": "Stil:", "Angle:": "Kut:", "Theme:": "Tema:",
    "Data panel": "Podatkovni panel", "Preview:": "Pretpregled:",
    "More": "Više",
    "Layout:": "Raspored:", "Compact": "Kompaktno", "Poster": "Poster",
    "Wireframe": "Žičani",
    "Native (from PubChem)": "Native (iz PubChema)", "Front": "Sprijeda",
    "Side": "Sa strane", "Top": "Odozgo", "Isometric": "Izometrija",
    "Light": "Svijetla", "Transparent": "Prozirna", "Dark": "Tamna",
    "Mass fractions": "Maseni udjeli", "Exact mass": "Egzaktna masa",
    "First find and select a molecule.": "Prvo pronađi i odaberi molekulu.",
    "Search error: %s": "Greška pri traženju: %s",
    "Nothing found.": "Ništa nađeno.", "Suggestions: ": "Prijedlozi: ",
    "Unknown element: %s": "Nepoznat element: %s",
    # prompti
    "Element": "Element",
    "Symbol or name (e.g. Fe, oxygen):": "Simbol ili naziv (npr. Fe, kisik):",
    "Period": "Perioda", "Period number (1-7):": "Broj periode (1–7):",
    "Group": "Grupa", "Group number (1-18):": "Broj grupe (1–18):",
    # PT dijalog
    "Periodic table / element": "Periodni sustav / element",
    "What to insert:": "Što umetnuti:",
    "Element card": "Kartica elementa", "Full table": "Cijeli sustav",
    "Symbol, name, or number:": "Simbol, naziv ili broj:",
    "Unknown element or number: %s": "Nepoznat element ili broj: %s",
    # kontrole naslova (cijeli sustav)
    "Title:": "Naslov:", "Align:": "Poravnanje:",
    "Left": "Lijevo", "Center": "Sredina", "Right": "Desno",
    "Font color…": "Boja fonta…",
    "Select a Chemia graphic first.": "Prvo označi Chemia prikaz.",
    "Transition metals": "Prijelazni metali",
    # naslovi / nazivi oblika
    "Periodic table of elements": "Periodni sustav elemenata",
    "Periodic table": "Periodni sustav",
    "Period %d": "Perioda %d", "Group %d": "Grupa %d",
    "Element card %s": "Kartica %s", "Molecule %s": "Molekula %s",
    # kartica elementa — sekcije
    "BASIC": "OSNOVNO", "ATOM STRUCTURE": "STRUKTURA ATOMA",
    "ELECTRON CONFIGURATION": "ELEKTRONSKA KONFIGURACIJA", "ISOTOPES": "IZOTOPI",
    # kartica elementa — polja
    "Atomic number": "Atomski broj", "Atomic mass": "Atomska masa",
    "Period / group": "Perioda / grupa", "State": "Agregatno stanje",
    "Electronegativity": "Elektronegativnost", "Protons": "Protoni",
    "Neutrons (most common)": "Neutroni (najčešći)", "Electrons": "Elektroni",
    "Atomic radius": "Atomski polumjer", "Oxidation states": "Oksidacijski br.",
    "Configuration": "Konfiguracija", "Shells": "Ljuske",
    "f-block": "f-blok",
    # molekula — panel
    "QUANTITIES": "VELIČINE", "COMPOSITION (mass fractions)": "SASTAV (maseni udjeli)",
    "Mr (rel. molecular mass)": "Mr (rel. mol. masa)",
    "M (molar mass)": "M (molarna masa)", "m (molecule mass)": "m (masa molekule)",
}

_CATALOGS = {"hr": _HR}


def t(s):
    """Prevedi string SUČELJA na UI jezik (fallback: engleski)."""
    if UI_LOCALE == "en":
        return s
    return _CATALOGS.get(UI_LOCALE, {}).get(s, s)


def tc(s):
    """Prevedi string KARTICE na jezik kartice (zasad uvijek engleski)."""
    if CARD_LOCALE == "en":
        return s
    return _CATALOGS.get(CARD_LOCALE, {}).get(s, s)


# ---------------------------------------------------------------------------
#  Nazivi vezani uz podatke
# ---------------------------------------------------------------------------
_CATEGORY_EN = {
    "alkali": "Alkali metal", "alkaline": "Alkaline earth metal",
    "transition": "Transition metal", "post": "Post-transition metal",
    "metalloid": "Metalloid", "nonmetal": "Nonmetal", "halogen": "Halogen",
    "noble": "Noble gas", "lanthanide": "Lanthanide", "actinide": "Actinide",
}
_CATEGORY_HR = {
    "alkali": "Alkalijski metal", "alkaline": "Zemnoalkalijski metal",
    "transition": "Prijelazni metal", "post": "Post-prijelazni metal",
    "metalloid": "Metaloid", "nonmetal": "Nemetal", "halogen": "Halogeni element",
    "noble": "Plemeniti plin", "lanthanide": "Lantanoid", "actinide": "Aktinoid",
}
# agregatno stanje: kod koristi 'kruto'/'kaplj'/'plin'
_STATE_EN = {"kruto": "solid", "kaplj": "liquid", "plin": "gas"}
_STATE_HR = {"kruto": "kruto", "kaplj": "tekuće", "plin": "plinovito"}


def element_name(el):
    """Naziv elementa po jeziku KARTICE (HR: el.name, EN: el.latin)."""
    return el.name if CARD_LOCALE == "hr" else el.latin


def element_name_other(el):
    """
    Naziv na drugom jeziku za podnaslov. Samo u hrvatskom (engleski kao koristan
    cross-ref). U engleskom se ne prikazuje (bez hrvatskog u EN kartici).
    """
    if CARD_LOCALE != "hr":
        return None
    other = el.latin
    return other if other != element_name(el) else None


def category_name(cat):
    table = _CATEGORY_HR if CARD_LOCALE == "hr" else _CATEGORY_EN
    return table.get(cat, cat)


def state_name(state):
    table = _STATE_HR if CARD_LOCALE == "hr" else _STATE_EN
    return table.get(state, state)


# nazivi grupa po svojstvima (3–12 kolektivno "prijelazni metali")
_GROUP_EN = {1: "Alkali metals", 2: "Alkaline earth metals", 13: "Boron group",
             14: "Carbon group", 15: "Pnictogens", 16: "Chalcogens",
             17: "Halogens", 18: "Noble gases"}
_GROUP_HR = {1: "Alkalijski metali", 2: "Zemnoalkalijski metali",
             13: "Borova skupina", 14: "Ugljikova skupina", 15: "Pniktogeni",
             16: "Halkogeni", 17: "Halogeni", 18: "Plemeniti plinovi"}


def group_name(g):
    """Naziv grupe po svojstvima; None ako ga nema. 3–12 → 'prijelazni metali'."""
    g = int(g)
    if 3 <= g <= 12:
        return tc("Transition metals")
    table = _GROUP_HR if CARD_LOCALE == "hr" else _GROUP_EN
    return table.get(g)


if __name__ == "__main__":
    # --- engleski: sve englesko ---
    assert set_locale("en") == "en"
    assert t("Search") == "Search"
    assert tc("QUANTITIES") == "QUANTITIES"
    assert category_name("noble") == "Noble gas"
    assert state_name("kaplj") == "liquid"

    # --- hrvatski: UI i kartica prate jezik, imena elemenata prevedena ---
    assert set_locale("hr-HR") == "hr"               # UI hrvatski
    assert get_card_locale() == "hr"                 # kartica prati UI
    assert t("Search") == "Traži"                    # dijalog: prevedeno
    assert t("Insert") == "Umetni"
    assert tc("QUANTITIES") == "VELIČINE"            # labela kartice: prevedeno
    assert tc("COMPOSITION (mass fractions)") == "SASTAV (maseni udjeli)"
    assert category_name("noble") == "Plemeniti plin"  # podaci elementa: HR
    assert state_name("kaplj") == "tekuće"
    assert t("Nonexistent key") == "Nonexistent key"  # fallback

    # --- razdvajanje: hrvatski UI, engleska kartica (budući scenarij) ---
    set_locale("hr")
    assert set_card_locale("en") == "en"
    assert t("Search") == "Traži" and tc("QUANTITIES") == "QUANTITIES"
    assert category_name("noble") == "Noble gas"

    # --- nepodržan jezik → engleski ---
    assert set_locale("de") == "en" and get_card_locale() == "en"

    set_locale("en")
    print("i18n.py OK — UI+kartica prate jezik (en/hr); naziv molekule izvorni.")
