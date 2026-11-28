# -*- coding: utf-8 -*-
"""
molviz/card.py — "molekula + podatkovni panel" (pandan pse/card.py).

Slaže render molekule i podatkovni panel u jedan SVG, istim jezikom kao kartica
elementa (isti mono font, iste veličine, ista tablica). Legenda su mini-kugle u
CPK boji s istim gradijentom kao atomi, pa panel vizualno pripada molekuli.

  molecule_card(mol, name, formula=None, props=None, theme='light',
                details=('Mr','M','m','exact','fractions'), mol_px=280)

details bira veličine; 'exact' se prikaže samo ako props ima exact_mass.
Bez panela se koristi render.render_molecule izravno (samo slika).
"""

import re
from molviz.render import render_molecule, molecule_extent
from molviz import mass
from core import elements as E
from core.svgkit import SvgDoc
from core.i18n import tc

# veličine teksta (malo manje od prototipa)
_NAME = 16
_FORMULA = 13
_H = 10        # naslov sekcije
_ROW = 10      # redak tablice
_ROWH = 18


def hill(counts):
    """Hillov zapis formule iz {simbol: broj}."""
    out = []
    if 'C' in counts:
        out.append('C')
        if 'H' in counts:
            out.append('H')
    for k in sorted(s for s in counts if s not in out):
        out.append(k)
    return ''.join('%s%s' % (k, counts[k] if counts[k] != 1 else '') for k in out)


def _counts(mol):
    c = {}
    for a in mol['atoms']:
        c[a['sym']] = c.get(a['sym'], 0) + 1
    return c


def _quantity_rows(res, props, details):
    """[(label, value)] veličina prema izboru detalja."""
    rows = []
    if 'Mr' in details:
        rows.append((tc('Mr (rel. molecular mass)'), '%.3f' % res['Mr']))
    if 'M' in details:
        rows.append((tc('M (molar mass)'), '%.2f g/mol' % res['M']))
    if 'm' in details:
        rows.append((tc('m (molecule mass)'), '%.3e kg' % res['m_kg']))
    if 'exact' in details and props.get('exact_mass'):
        rows.append((tc('Exact mass'), '%.4f' % props['exact_mass']))
    return rows


def _draw_fractions(doc, ix, y, res, panel_w):
    """Nacrtaj SASTAV: mini CPK kugle + w% + CPK traku. Vrati novi y."""
    th = doc.th
    doc.text(ix, y, tc('COMPOSITION (mass fractions)'), size=_H, weight='700',
             fill=th['accent'])
    y += 18
    for sym, w in res['fractions']:
        col = E.cpk_color(sym)
        gid = doc.radial_gradient('leg_%s' % sym, col)
        doc.circle(ix + 6, y - 3, 6, fill='url(#%s)' % gid,
                   stroke=th['line'] if sym == 'H' else 'none', sw=0.8)
        doc.text(ix + 18, y, sym, size=_ROW, weight='600', fill=th['text'])
        doc.text(ix + panel_w - 8, y, '%.2f %%' % w, size=_ROW,
                 fill=th['muted'], anchor='end')
        y += 17
    bx, bw, bh = ix, panel_w - 8, 11
    cx = bx
    for sym, w in res['fractions']:
        seg = bw * w / 100.0
        doc.rect(cx, y, seg, bh, fill=E.cpk_color(sym),
                 stroke=th['line'] if sym == 'H' else 'none', sw=0.6)
        cx += seg
    doc.rect(bx, y, bw, bh, fill='none', stroke=th['line'], sw=0.8, rx=3)
    return y + bh


def molecule_card(mol, name, formula=None, props=None, theme='light',
                  details=('Mr', 'M', 'm', 'exact', 'fractions'),
                  style='ball', rot_x=0.0, rot_y=0.0, mol_px=280, layout='compact'):
    counts = _counts(mol)
    res = mass.from_symbols([a['sym'] for a in mol['atoms']])
    formula = formula or (props or {}).get('formula') or hill(counts)
    props = props or {}

    if layout == 'poster':
        return _poster_card(mol, name, formula, res, props, theme, details,
                            style, rot_x, rot_y)

    # tablica veličina (izgradi prije platna da znamo visinu)
    rows = []
    if 'Mr' in details:
        rows.append((tc('Mr (rel. molecular mass)'), '%.3f' % res['Mr']))
    if 'M' in details:
        rows.append((tc('M (molar mass)'), '%.2f g/mol' % res['M']))
    if 'm' in details:
        rows.append((tc('m (molecule mass)'), '%.3e kg' % res['m_kg']))
    if 'exact' in details and props.get('exact_mass'):
        rows.append((tc('Exact mass'), '%.4f' % props['exact_mass']))
    n_frac = len(res['fractions']) if 'fractions' in details else 0

    # dinamička visina panela — raste s brojem veličina i elemenata, pa se
    # maseni udjeli ne režu ni za velike molekule
    panel_end = 68
    if rows:
        panel_end += (len(rows) + 1) * _ROWH + 10
    if n_frac:
        panel_end += 18 + n_frac * 17 + 11
    panel_end += 12  # donji rub

    panel_w = 280
    W = mol_px + 18 + panel_w
    H = max(mol_px, panel_end)   # molekula se centrira u višem platnu
    doc = SvgDoc(W, H, theme)
    th = doc.th

    # molekula kao ugniježđeni SVG (ima vlastitu sivu podlogu), centrirana po visini
    msvg = render_molecule(mol, style, theme, size=mol_px, rot_x=rot_x, rot_y=rot_y)
    inner = re.sub(r'^<svg[^>]*>', '', msvg)[:-6]
    doc.raw('<svg x="0" y="%g" width="%d" height="%d" viewBox="%g %g %d %d">%s</svg>'
            % ((H - mol_px) / 2, mol_px, mol_px, -mol_px / 2, -mol_px / 2,
               mol_px, mol_px, inner))

    ix = mol_px + 16
    doc.text(ix, 34, name, size=_NAME, weight='700', fill=th['text'])
    doc.formula(ix, 54, formula, size=_FORMULA, fill=th['accent'], weight='700')

    y = 68
    if rows:
        _w, h = doc.table(ix, y, rows, col1=140, col2=124, row_h=_ROWH,
                          size=_ROW, header=tc('QUANTITIES'))
        y += h + 10

    # sastav: mini-kugle u CPK boji (isti gradijent kao atomi) + w%, pa CPK traka
    if 'fractions' in details:
        doc.text(ix, y, tc('COMPOSITION (mass fractions)'), size=_H, weight='700',
                 fill=th['accent'])
        y += 18
        for sym, w in res['fractions']:
            col = E.cpk_color(sym)
            gid = doc.radial_gradient('leg_%s' % sym, col)
            doc.circle(ix + 6, y - 3, 6, fill='url(#%s)' % gid,
                       stroke=th['line'] if sym == 'H' else 'none', sw=0.8)
            doc.text(ix + 18, y, sym, size=_ROW, weight='600', fill=th['text'])
            doc.text(ix + panel_w - 8, y, '%.2f %%' % w, size=_ROW,
                     fill=th['muted'], anchor='end')
            y += 17
        bx, bw, bh = ix, panel_w - 8, 11
        cx = bx
        for sym, w in res['fractions']:
            seg = bw * w / 100.0
            doc.rect(cx, y, seg, bh, fill=E.cpk_color(sym),
                     stroke=th['line'] if sym == 'H' else 'none', sw=0.6)
            cx += seg
        doc.rect(bx, y, bw, bh, fill='none', stroke=th['line'], sw=0.8, rx=3)

    return doc.tostring()


def _poster_card(mol, name, formula, res, props, theme, details,
                 style, rot_x, rot_y):
    """
    Poster layout (univerzalan izbor): naziv+formula na vrhu (puna širina),
    velika molekula u sredini, dolje Quantities lijevo / Composition desno.
    """
    W, PAD, GUT = 600, 22, 28
    col_w = (W - 2 * PAD - GUT) / 2
    Wp = W - 2 * PAD                      # sivi okvir po cijeloj širini

    # visina okvira iz stvarnog 2D oblika molekule (plosnata → niža)
    bw, bh = molecule_extent(mol, style, rot_x, rot_y)
    Hp = Wp * (bh / bw)
    Hp = int(max(190, min(Hp, Wp * 1.05)))   # clamp: ni prenisko ni previsoko

    rows = _quantity_rows(res, props, details)
    has_frac = 'fractions' in details
    n_frac = len(res['fractions']) if has_frac else 0

    y_mol = 80
    y_block = y_mol + Hp + 20
    left_h = (len(rows) + 1) * _ROWH if rows else 0
    right_h = (18 + n_frac * 17 + 11) if n_frac else 0
    H = int(y_block + max(left_h, right_h) + PAD)

    doc = SvgDoc(W, H, theme)
    th = doc.th

    # zaglavlje — centrirano, puna širina
    doc.text(W / 2, 40, name, size=24, weight='700', fill=th['text'], anchor='middle')
    doc.formula(W / 2, 66, formula, size=18, fill=th['accent'], weight='700',
                anchor='middle')

    # molekula — puni okvir Wp×Hp, s paddingom unutra (pad_frac u render_molecule)
    msvg = render_molecule(mol, style, theme, rot_x=rot_x, rot_y=rot_y,
                           width=Wp, height=Hp, pad_frac=0.07)
    inner = re.sub(r'^<svg[^>]*>', '', msvg)[:-6]
    doc.raw('<svg x="%g" y="%g" width="%d" height="%d" viewBox="%g %g %d %d">%s</svg>'
            % (PAD, y_mol, Wp, Hp, -Wp / 2, -Hp / 2, Wp, Hp, inner))

    # dolje: Quantities lijevo, Composition desno (pola:pola)
    if rows:
        doc.table(PAD, y_block, rows, col1=int(col_w * 0.62),
                  col2=int(col_w * 0.38), row_h=_ROWH, size=_ROW,
                  header=tc('QUANTITIES'))
    if has_frac:
        _draw_fractions(doc, PAD + col_w + GUT, y_block + 11, res, col_w)

    return doc.tostring()


if __name__ == "__main__":
    import os
    from molviz.render import TEST
    outdir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '_preview'))
    os.makedirs(outdir, exist_ok=True)
    svg = molecule_card(TEST['voda'], 'Voda', formula='H2O', theme='light',
                        props={'exact_mass': 18.0106})
    with open(os.path.join(outdir, 'card_voda.svg'), 'w', encoding='utf-8') as f:
        f.write(svg)
    assert svg.startswith('<svg')
    # bez panela redaka
    svg2 = molecule_card(TEST['metan'], 'Metan', formula='CH4', theme='light',
                         details=('Mr', 'M'))
    assert 'COMPOSITION' not in svg2
    print("card.py OK — molecule_card u", outdir)
