"""PDF- und CSV-Ausgabe eines Testplans (nur auf Klick erzeugt). fpdf2 mit Kernschrift: Umlaute gehen, Gedankenstrich und Eurozeichen nicht."""

from fpdf import FPDF


def plan_csv(plan, k: int) -> str:
    kopf = "Test;" + ";".join(f"P{i + 1}" for i in range(k))
    zeilen = [f"{n + 1};" + ";".join(str(x) for x in test) for n, test in enumerate(plan)]
    return "\n".join([kopf] + zeilen) + "\n"


def plan_pdf(plan, k: int, v: int, verfahren: str, hinweis: str) -> bytes:
    quer = k > 10
    pdf = FPDF(orientation="L" if quer else "P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 8, f"Testplan: {k} Parameter mit je {v} Werten, {len(plan)} Tests", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, f"Verfahren: {verfahren}", new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 5, hinweis, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    breite = pdf.epw
    spalte = min(14.0, (breite - 14) / k)
    schrift = 9 if spalte >= 9 else 7

    def kopfzeile():
        pdf.set_font("Helvetica", "B", schrift)
        pdf.cell(14, 5, "Test", border=1, align="C")
        for i in range(k):
            pdf.cell(spalte, 5, f"P{i + 1}", border=1, align="C")
        pdf.ln()
        pdf.set_font("Helvetica", "", schrift)

    kopfzeile()
    for n, test in enumerate(plan):
        if pdf.will_page_break(5):
            pdf.add_page()
            kopfzeile()
        pdf.cell(14, 5, str(n + 1), border=1, align="C")
        for x in test:
            pdf.cell(spalte, 5, str(x), border=1, align="C")
        pdf.ln()
    return bytes(pdf.output())
