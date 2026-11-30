"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import pwt_constants as C
from pwt_bekannt import bekannt_minimum
from pwt_evaluation import zufall_erwartung


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_treppe(v: int, k_aktuell: int):
    """Kleinste (bekannte) Testzahl über der Parameterzahl gegen die waagrechte LP-Schranke v²."""
    lo, hi = C.K_BEREICH[v]
    ks = list(range(2, hi + 1))
    werte = [bekannt_minimum(v, k) for k in ks]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ks, y=[v * v] * len(ks), mode="lines", line=dict(color=C.COLOR_LP, dash="dash", width=2), name=f"LP-Schranke v² = {v * v}",
                             hovertemplate="k = %{x}: LP %{y}<extra></extra>"))
    fig.add_trace(go.Scatter(x=ks, y=[b.oben for b in werte], mode="lines", line=dict(color=C.COLOR_BEKANNT, width=1, shape="hv"), showlegend=False,
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=ks, y=[b.unten for b in werte], mode="lines+markers", line=dict(color=C.COLOR_BEKANNT, width=3, shape="hv"),
                             fill="tonexty", fillcolor="rgba(176,74,90,0.18)", name="kleinste (bekannte) Testzahl, Spanne wo offen",
                             customdata=[[b.text(), b.beleg] for b in werte], hovertemplate="k = %{x}: %{customdata[0]} (%{customdata[1]})<extra></extra>"))
    if k_aktuell is not None:
        b = bekannt_minimum(v, k_aktuell)
        fig.add_trace(go.Scatter(x=[k_aktuell], y=[b.unten], mode="markers", marker=dict(size=14, color="rgba(0,0,0,0)", line=dict(color="#222222", width=2)),
                                 name="Ihre Einstellung", hoverinfo="skip"))
    fig.update_xaxes(title_text="Parameterzahl k", dtick=1 if hi <= 12 else 2)
    fig.update_yaxes(title_text="Tests", rangemode="tozero")
    return _base(fig)


def raster_matrix(feld, k: int, v: int) -> tuple[list, list]:
    """Zellen des Paar-Rasters: Zeile (p, a), Spalte (q, b); Wert = Zahl der Tests mit p = a und q = b; auf dem Diagonalblock p = q nichts."""
    zaehler = {}
    for test in feld:
        for p in range(k):
            for q in range(k):
                if p != q:
                    schluessel = (p * v + test[p], q * v + test[q])
                    zaehler[schluessel] = zaehler.get(schluessel, 0) + 1
    z, texte = [], []
    for zeile in range(k * v):
        p, a = divmod(zeile, v)
        reihe, text = [], []
        for spalte in range(k * v):
            q, b = divmod(spalte, v)
            if p == q:
                reihe.append(None)
                text.append("derselbe Parameter")
            else:
                n = zaehler.get((zeile, spalte), 0)
                reihe.append(n)
                text.append(f"P{p + 1} = {a} und P{q + 1} = {b}: {n}-mal")
        z.append(reihe)
        texte.append(text)
    return z, texte


def build_raster(feld, k: int, v: int, hoehe: int = 440):
    """Paar-Raster: Wie oft kommt jedes Wertepaar vor? Rot = fehlt, hell = genau einmal, dunkler = öfter."""
    z, texte = raster_matrix(feld, k, v)
    hoechstens = max(3, max(x for reihe in z for x in reihe if x is not None))
    skala = [[0.0, "#d62728"], [0.5 / hoechstens, "#d62728"], [0.5 / hoechstens, "#cfe6e2"], [1.5 / hoechstens, "#cfe6e2"], [1.5 / hoechstens, "#7fb8ae"],
             [2.5 / hoechstens, "#7fb8ae"], [2.5 / hoechstens, "#2F6B65"], [1.0, "#16322f"]]
    fig = go.Figure(go.Heatmap(z=z, text=texte, hovertemplate="%{text}<extra></extra>", zmin=0, zmax=hoechstens, colorscale=skala,
                               colorbar=dict(title=dict(text="wie oft", side="top"), thickness=12, tickvals=[0, 1, 2, hoechstens])))
    mitten = [p * v + (v - 1) / 2 for p in range(k)]
    namen = [f"P{p + 1}" for p in range(k)]
    fig.update_xaxes(tickmode="array", tickvals=mitten, ticktext=namen, side="top", showgrid=False, zeroline=False)
    fig.update_yaxes(tickmode="array", tickvals=mitten, ticktext=namen, autorange="reversed", showgrid=False, zeroline=False)
    linie = dict(color="rgba(90,90,90,0.6)", width=1)
    ende = k * v - 0.5
    trenner = []
    for p in range(1, k):                     # alle Trennlinien in einem Schritt setzen (einzeln wäre bei k = 20 deutlich langsamer)
        x = p * v - 0.5
        trenner.append(dict(type="line", x0=x, x1=x, y0=-0.5, y1=ende, line=linie))
        trenner.append(dict(type="line", y0=x, y1=x, x0=-0.5, x1=ende, line=linie))
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="rgba(0,0,0,0)", shapes=trenner)
    return lock_axes(fig)


def build_verlauf(verlaeufe: list, budget: int, v: int, k: int, neustart: tuple | None = None):
    """Testzahl über den Schritten der Suche, je Verlauf eine Treppe; dazu v², die kleinste (bekannte) Testzahl und optional der gierige Wert."""
    b = bekannt_minimum(v, k)
    fig = go.Figure()
    for name, verlauf, farbe, strich in verlaeufe:
        xs = [s for s, _ in verlauf] + [budget]
        ys = [n for _, n in verlauf] + [verlauf[-1][1]]
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(shape="hv", color=farbe, width=3, dash=strich), name=name,
                                 hovertemplate="nach %{x:,} Schritten: %{y} Tests<extra></extra>"))
    linien = [(v * v, f"LP-Schranke {v * v}", C.COLOR_LP, "dash")]
    if b.offen:
        linien.append((b.unten, f"bekannte Spanne {b.text()}", C.COLOR_BEKANNT, "dot"))
        linien.append((b.oben, "", C.COLOR_BEKANNT, "dot"))
    else:
        linien.append((b.unten, f"kleinste (bekannte) Testzahl {b.unten}", C.COLOR_BEKANNT, "dot"))
    if neustart is not None:
        linien.append((neustart[0], neustart[1], C.COLOR_IPOG, "dashdot"))
    for y, name, farbe, strich in linien:
        fig.add_trace(go.Scatter(x=[0, budget], y=[y, y], mode="lines", line=dict(color=farbe, width=2, dash=strich), name=name or None,
                                 showlegend=bool(name), hoverinfo="skip"))
    fig.update_xaxes(title_text="Schritte der Suche", range=[-0.02 * budget, 1.02 * budget])
    fig.update_yaxes(title_text="Tests")
    return _base(fig, 360)


def build_dreier(v: int, t: int, n_plan: int, anteil_plan: float, name_plan: str):
    """Erwarteter Anteil gleich vieler Zufallstests über der Testzahl, dazu der Punkt des Plans."""
    n_max = max(10, 2 * n_plan)
    ns = list(range(1, n_max + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ns, y=[100 * zufall_erwartung(v, t, n) for n in ns], mode="lines", line=dict(color=C.COLOR_ZUFALL, width=2),
                             name="Zufallstests, Erwartungswert (Formel)", hovertemplate="%{x} Zufallstests: %{y:.1f} %<extra></extra>"))
    fig.add_trace(go.Scatter(x=[n_plan], y=[100 * anteil_plan], mode="markers", marker=dict(size=13, color=C.COLOR_SUCHE), name=name_plan,
                             hovertemplate="%{x} Tests: %{y:.1f} %<extra></extra>"))
    fig.update_xaxes(title_text="Zahl der Tests")
    fig.update_yaxes(title_text=f"abgedeckte {'Dreier' if t == 3 else 'Vierer'} (%)", range=[0, 102])
    return _base(fig)
