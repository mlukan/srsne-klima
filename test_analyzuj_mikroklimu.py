import re
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from analyzuj_mikroklimu import Meranie, Trening, nacitaj_treningy, svg_graf, zostav_report


class TreningyTest(unittest.TestCase):
    def test_nacitanie_prazdnych_dni_a_treningu_cez_polnoc(self):
        with tempfile.TemporaryDirectory() as priecinok:
            cesta = Path(priecinok) / "treningy.csv"
            cesta.write_text(
                "\ufeffDate,Start,End,\n11/28/26,,,\n"
                "11/29/26,23:30,1:00,\n,,,\n",
                encoding="utf-8",
            )
            self.assertEqual(
                nacitaj_treningy(cesta),
                [Trening(datetime(2026, 11, 29, 23, 30), datetime(2026, 11, 30, 1))],
            )

    def test_neuplny_riadok_je_chyba(self):
        with tempfile.TemporaryDirectory() as priecinok:
            cesta = Path(priecinok) / "treningy.csv"
            cesta.write_text("Date,Start,End,\n11/28/26,6:30,,\n")
            with self.assertRaisesRegex(ValueError, "riadok 2"):
                nacitaj_treningy(cesta)

    def test_graf_pouziva_skutocny_cas_a_oreze_treningy(self):
        merania = [
            Meranie(datetime(2026, 11, 28, hodina), 20, 50, i)
            for i, hodina in enumerate([0, 1, 4])
        ]
        treningy = [
            Trening(datetime(2026, 11, 27, 23), datetime(2026, 11, 28, 1)),
            Trening(datetime(2026, 11, 28, 2), datetime(2026, 11, 28, 5)),
            Trening(datetime(2026, 11, 28, 5), datetime(2026, 11, 28, 6)),
        ]
        graf = svg_graf(merania, [20, 20, 20], "Teplota", "°C", "red", [], treningy)
        obdlzniky = re.findall(r'<rect x="([^"]+)" y="38" width="([^"]+)"', graf)
        self.assertEqual(obdlzniky, [("72.0", "246.5"), ("565.0", "493.0")])
        self.assertIn("318.5,", graf)

    def test_tabulka_skryva_nizku_vlhkost_ale_kriteria_ostavaju(self):
        merania = [
            Meranie(datetime(2026, 11, 28, 0), 21, 20, 1),
            Meranie(datetime(2026, 11, 28, 0, 15), 21, 50, 2),
        ]
        report = zostav_report(merania, [], "merania.csv", date(2026, 11, 28), [])
        self.assertNotIn("Minimálna relatívna vlhkosť", report)
        self.assertNotIn("príliš nízkou vlhkosťou", report)
        self.assertIn("Podiel času s nevyhovujúcou vlhkosťou</th><td>50,00 %", report)
        self.assertIn("30–70 % vrátane hraníc", report)


if __name__ == "__main__":
    unittest.main()
