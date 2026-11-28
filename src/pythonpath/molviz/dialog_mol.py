# -*- coding: utf-8 -*-
"""
molviz/dialog_mol.py — bogati dijalog MolViz sloja.

Kontrole: unos (naziv/SMILES) + Traži, candidate lista (izomeri/prijedlozi),
stil (ball/wire/space), kut (presetovi), tema, checkbox panela + izbor veličina,
Pretpregled (prikaz prije umetanja), Umetni / Odustani.

Radi samo u LibreOfficeu (UNO). run(ctx) otvori dijalog i, na Umetni, umetne
sliku na kursor/stranicu i spremi recept za re-edit.
"""

import os
import tempfile

import uno
import unohelper
from com.sun.star.awt import XActionListener

from molviz import pubchem, render, card
from core import insert, source, ui
from core.i18n import t, tc

# (engleski prikaz, interni ključ); prikaz se lokalizira kroz t()
STYLES = [("Ball & stick", "ball"), ("Wireframe", "wire"), ("Space-filling", "space")]
THEMES = [("Light", "light"), ("Transparent", "transparent"), ("Dark", "dark")]
ANGLES = [
    ("Native (from PubChem)", 0.0, 0.0),
    ("Front", 0.0, 0.0),
    ("Side", 0.0, 1.5708),
    ("Top", 1.5708, 0.0),
    ("Isometric", 0.6, 0.78),
]
DETAILS = [("Mr", "Mr"), ("M", "M"), ("m", "m"), ("exact", "Exact mass"),
           ("fractions", "Mass fractions")]
LAYOUTS = [("Compact", "compact"), ("Poster", "poster")]


class _Click(unohelper.Base, XActionListener):
    def __init__(self, fn):
        self.fn = fn

    def actionPerformed(self, ev):
        self.fn()

    def disposing(self, ev):
        pass


def _ctl(dm, kind, name, x, y, w, h, **props):
    m = dm.createInstance("com.sun.star.awt.UnoControl%sModel" % kind)
    m.PositionX, m.PositionY, m.Width, m.Height = x, y, w, h
    for k, v in props.items():
        setattr(m, k, v)
    dm.insertByName(name, m)
    return m


def _svg_to_url(svg):
    fd, path = tempfile.mkstemp(suffix=".svg")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(svg)
    return path, unohelper.systemPathToFileUrl(path)


def run(ctx, init=None, shape=None):
    smgr = ctx.getServiceManager()
    desktop = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
    doc = desktop.getCurrentComponent()
    if doc is None:
        ui.message(ctx, t("No document open."), "Chemia", "WARNINGBOX")
        return

    dm = smgr.createInstanceWithContext("com.sun.star.awt.UnoControlDialogModel", ctx)
    dm.Width, dm.Height, dm.Title = 430, 250, t("MolViz — molecule")

    # --- unos + traži ---
    _ctl(dm, "FixedText", "l_q", 6, 6, 180, 10, Label=t("Molecule (name or SMILES):"))
    _ctl(dm, "Edit", "q", 6, 17, 148, 14)
    # DefaultButton na "Traži" → Enter u polju pokreće pretragu (ne zatvara dijalog)
    _ctl(dm, "Button", "find", 156, 17, 42, 14, Label=t("Search"), DefaultButton=True)
    # "Traži više" — razriješi sljedeće prijedloge; isključen dok nema ostatka
    _ctl(dm, "Button", "more", 202, 17, 44, 14, Label=t("More"), Enabled=False)
    _ctl(dm, "FixedText", "l_c", 6, 35, 150, 9, Label=t("Candidates:"))
    _ctl(dm, "ListBox", "cand", 6, 45, 240, 44, Dropdown=False, MultiSelection=False)

    # --- stil / kut / tema (dropdown) ---
    _ctl(dm, "FixedText", "l_s", 6, 94, 60, 9, Label=t("Style:"))
    _ctl(dm, "ListBox", "style", 6, 104, 110, 14, Dropdown=True,
         StringItemList=tuple(t(s[0]) for s in STYLES))
    _ctl(dm, "FixedText", "l_a", 128, 94, 60, 9, Label=t("Angle:"))
    _ctl(dm, "ListBox", "angle", 128, 104, 118, 14, Dropdown=True,
         StringItemList=tuple(t(a[0]) for a in ANGLES))
    _ctl(dm, "FixedText", "l_t", 6, 122, 60, 9, Label=t("Theme:"))
    _ctl(dm, "ListBox", "theme", 6, 132, 110, 14, Dropdown=True,
         StringItemList=tuple(t(x[0]) for x in THEMES))
    _ctl(dm, "FixedText", "l_ly", 128, 122, 60, 9, Label=t("Layout:"))
    _ctl(dm, "ListBox", "layout", 128, 132, 118, 14, Dropdown=True,
         StringItemList=tuple(t(l[0]) for l in LAYOUTS))

    # --- panel + veličine ---
    _ctl(dm, "CheckBox", "panel", 6, 151, 118, 12, Label=t("Data panel"),
         State=1)
    for i, (key, lbl) in enumerate(DETAILS):
        _ctl(dm, "CheckBox", "d_%s" % key, 6 + (i % 3) * 82, 165 + (i // 3) * 13,
             80, 12, Label=t(lbl), State=1)

    # --- naziv (editabilan): default = stručni PubChem naziv; korisnik ga može
    #     promijeniti na svoj jezik ili dopuniti ---
    _ctl(dm, "FixedText", "l_name", 6, 212, 60, 9, Label=t("Name:"))
    _ctl(dm, "Edit", "name", 6, 222, 240, 14)

    # --- pretpregled (desni stupac) + gumbi ---
    _ctl(dm, "Button", "prev", 6, 193, 80, 16, Label=t("Preview"))
    _ctl(dm, "FixedText", "l_p", 256, 8, 120, 9, Label=t("Preview:"))
    _ctl(dm, "ImageControl", "img", 256, 20, 168, 182, Border=1)
    _ctl(dm, "Button", "ok", 306, 228, 56, 16, Label=t("Insert"), PushButtonType=1)
    _ctl(dm, "Button", "cancel", 368, 228, 56, 16, Label=t("Cancel"), PushButtonType=2)

    dlg = smgr.createInstanceWithContext("com.sun.star.awt.UnoControlDialog", ctx)
    dlg.setModel(dm)
    tk = smgr.createInstanceWithContext("com.sun.star.awt.Toolkit", ctx)
    dlg.setVisible(False)
    dlg.createPeer(tk, None)

    # defaulti
    dlg.getControl("style").getModel().SelectedItems = (0,)
    dlg.getControl("angle").getModel().SelectedItems = (0,)
    dlg.getControl("theme").getModel().SelectedItems = (0,)
    dlg.getControl("layout").getModel().SelectedItems = (0,)

    state = {"cids": [], "svg": None, "name": None, "tmp": []}

    # prefill (Uredi/Replot) — imamo CID, pa preskačemo pretragu
    if init:
        if init.get("name"):
            dlg.getControl("q").getModel().Text = str(init["name"])
            # zadrži spremljeni (možda prilagođen) naziv u editabilnom polju
            dlg.getControl("name").getModel().Text = str(init["name"])
        if init.get("cid"):
            state["cids"] = [init["cid"]]
            state["named_cid"] = init["cid"]  # ne prepisuj spremljeni naziv
        si = next((i for i, s in enumerate(STYLES) if s[1] == init.get("style")), 0)
        dlg.getControl("style").getModel().SelectedItems = (si,)
        ti = next((i for i, x in enumerate(THEMES) if x[1] == init.get("theme")), 0)
        dlg.getControl("theme").getModel().SelectedItems = (ti,)
        rx, ry = init.get("rot_x", 0.0), init.get("rot_y", 0.0)
        ai = next((i for i, a in enumerate(ANGLES)
                   if abs(a[1] - rx) < 1e-3 and abs(a[2] - ry) < 1e-3), 0)
        dlg.getControl("angle").getModel().SelectedItems = (ai,)
        dlg.getControl("panel").getModel().State = 1 if init.get("panel", True) else 0
        li = next((i for i, l in enumerate(LAYOUTS) if l[1] == init.get("layout")), 0)
        dlg.getControl("layout").getModel().SelectedItems = (li,)
        det = init.get("details")
        if det is not None:
            for key, _ in DETAILS:
                dlg.getControl("d_%s" % key).getModel().State = 1 if key in det else 0

    def _selected_cid():
        pos = dlg.getControl("cand").getSelectedItemPos()
        if state["cids"]:
            return state["cids"][pos if pos >= 0 else 0]
        return None

    def _opts():
        si = lambda n: (list(dlg.getControl(n).getModel().SelectedItems) or [0])[0]
        style = STYLES[si("style")][1]
        aname, rx, ry = ANGLES[si("angle")]
        theme = THEMES[si("theme")][1]
        panel = dlg.getControl("panel").getModel().State == 1
        details = tuple(k for k, _ in DETAILS
                        if dlg.getControl("d_%s" % k).getModel().State == 1)
        layout = LAYOUTS[si("layout")][1]
        return style, rx, ry, theme, panel, details, layout

    def _append_candidates(new_cids):
        """Batch dohvati labele za nove CID-ove i dodaj na dno liste."""
        pm = pubchem.fetch_properties_many(new_cids)
        tm = pubchem.fetch_titles_many(new_cids)
        state["titles"].update(tm)
        lb = dlg.getControl("cand")
        items = list(lb.getModel().StringItemList)
        for cid in new_cids:
            p = pm.get(cid, {})
            nm = tm.get(cid) or p.get("iupac") or ""
            items.append("CID %s  %s  %s" % (cid, p.get("formula") or "", nm[:28]))
        lb.getModel().StringItemList = tuple(items)
        return lb

    def on_find():
        q = (dlg.getControl("q").getModel().Text or "").strip()
        if not q:
            return
        try:
            res = pubchem.resolve(q)
        except Exception as e:
            ui.message(ctx, t("Search error: %s") % e, "MolViz", "ERRORBOX")
            return
        cids = res["cids"]
        state["cids"] = list(cids)
        state["titles"] = {}
        # preostala (nerazriješena) autocomplete imena → za "Traži više"
        state["queue"] = list(res.get("suggestions") or [])[res.get("used", 0):]
        dlg.getControl("cand").getModel().StringItemList = ()
        if not cids:
            sug = res.get("suggestions") or []
            msg = t("Nothing found.") + ((" " + t("Suggestions: ") +
                                          ", ".join(sug[:5])) if sug else "")
            ui.message(ctx, msg, "MolViz", "WARNINGBOX")
            dlg.getControl("more").getModel().Enabled = bool(state["queue"])
            return
        lb = _append_candidates(cids[:14])
        lb.selectItemPos(0, True)
        dlg.getControl("more").getModel().Enabled = bool(state["queue"])

    def on_more():
        queue = state.get("queue") or []
        if not queue:
            return
        new_cids, consumed = pubchem.resolve_names(queue, state["cids"], limit=6)
        state["queue"] = queue[consumed:]
        if new_cids:
            state["cids"] = state["cids"] + new_cids
            _append_candidates(new_cids)
        dlg.getControl("more").getModel().Enabled = bool(state["queue"])

    def _render_current():
        cid = _selected_cid()
        if cid is None:
            ui.message(ctx, t("First find and select a molecule."), "MolViz", "INFOBOX")
            return None
        style, rx, ry, theme, panel, details, layout = _opts()
        mol = pubchem.parse_record(pubchem.fetch_record(cid))
        props = pubchem.fetch_properties(cid)
        # stručni naziv ODABRANE molekule (ne search unos korisnika):
        # Title odabranog kandidata → IUPAC → što je upisano. Tako "insulin" +
        # odabran "insulin glargine" daje "insulin glargine", a voda daje "Water"
        # (ne "oxidane").
        q = (dlg.getControl("q").getModel().Text or "").strip()
        pub_name = (state.get("titles", {}).get(cid) or props.get("title")
                    or props.get("iupac") or q)
        # Polje naziva: pri NOVOJ molekuli ubaci stručni PubChem naziv; ako je
        # korisnik u polju već nešto upisao za istu molekulu, poštuj to.
        nm_model = dlg.getControl("name").getModel()
        if state.get("named_cid") != cid:
            nm_model.Text = pub_name
            state["named_cid"] = cid
        name = (nm_model.Text or "").strip() or pub_name
        if panel:
            svg = card.molecule_card(mol, name, props=props, theme=theme,
                                     details=details, style=style, rot_x=rx, rot_y=ry,
                                     layout=layout)
        else:
            svg = render.render_molecule(mol, style, theme, rot_x=rx, rot_y=ry)
        state["svg"], state["name"], state["cid"] = svg, name, cid
        return svg

    def on_preview():
        svg = _render_current()
        if not svg:
            return
        path, url = _svg_to_url(svg)
        state["tmp"].append(path)
        img = dlg.getControl("img").getModel()
        img.ScaleImage = True
        try:
            img.ScaleMode = 1  # izotropno — čuva omjer u pretpregledu
        except Exception:
            pass
        img.ImageURL = url

    dlg.getControl("find").addActionListener(_Click(on_find))
    dlg.getControl("more").addActionListener(_Click(on_more))
    dlg.getControl("prev").addActionListener(_Click(on_preview))

    try:
        rc = dlg.execute()
        if rc == 1:  # Umetni / Ažuriraj
            # ako je naziv u polju promijenjen nakon pretpregleda, osvježi prikaz
            cur_name = (dlg.getControl("name").getModel().Text or "").strip()
            if state["svg"] is not None and cur_name and cur_name != state.get("name"):
                state["svg"] = None
            svg = state["svg"] or _render_current()
            if svg:
                style, rx, ry, theme, panel, details, layout = _opts()
                src = source.make_source(
                    "molecule", cid=state.get("cid"), name=state["name"],
                    style=style, rot_x=rx, rot_y=ry, theme=theme,
                    panel=panel, details=list(details), layout=layout)
                if shape is not None:          # Uredi: ažuriraj isti objekt
                    insert.replace_image(shape, svg)
                    source.attach(shape, src)
                else:
                    # s panelom → puna širina (17 cm); sama molekula → uže
                    width = 90 if not panel else insert.FULL_W_MM
                    sh = insert.insert_image(doc, svg, tc("Molecule %s") % state["name"],
                                             width_mm=width)
                    source.attach(sh, src)
    finally:
        dlg.dispose()
        for p in state["tmp"]:
            try:
                os.remove(p)
            except OSError:
                pass
