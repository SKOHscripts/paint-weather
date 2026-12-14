"""Tests de gen_solarpunk.py.

Lancer : pytest --cov=gen_solarpunk --cov-report=term-missing
"""
import sys
import xml.etree.ElementTree as ET

import pytest

import gen_solarpunk as gen

VARIANTES = [(m, n) for m in gen.METEOS for n in (False, True)]


class TestTeinter:
    def test_soleil_de_jour_ne_change_rien(self):
        assert gen.teinter('fill="#8cc488"', "soleil", False) == 'fill="#8cc488"'

    def test_nuit_assombrit(self):
        assert gen.teinter('"#ffffff"', "soleil", True) == '"#546199"'

    def test_fenetres_allumees_la_nuit(self):
        assert gen.teinter('"#8fc9d4"', "pluie", True) == '"#ffd678"'

    def test_neige_blanchit_le_vert_mais_pas_le_bois(self):
        vert = gen.teinter('"#3f8a45"', "neige", False)
        assert min(int(vert[i:i + 2], 16) for i in (2, 4, 6)) > 170
        assert gen.teinter('"#7a5233"', "neige", False) == '"#735033"'

    def test_couleur_courte(self):
        assert gen.teinter('"#333"', "soleil", False) == '"#333333"'

    def test_rgb_et_url_intacts(self):
        svg = 'fill="rgb(1,2,3)" stroke="url(#panel)"'
        assert gen.teinter(svg, "orage", True) == svg

    @pytest.mark.parametrize("meteo, nuit, visibles", [
        ("soleil", False, True), ("soleil", True, False), ("pluie", False, False), ("neige", False, False)])
    def test_abeilles_seulement_par_beau_temps(self, meteo, nuit, visibles):
        assert (gen.teinter(f'"{gen.ABEILLES}"', meteo, nuit) != '"none"') == visibles


class TestGenerer:
    @pytest.mark.parametrize("meteo, nuit", VARIANTES)
    def test_svg_valide_et_decor_identique(self, meteo, nuit):
        racine = ET.fromstring(gen.generer(meteo, nuit, 2560, 1440))
        assert (racine.get("width"), racine.get("height")) == ("2560", "1440")
        # même nombre de tirages : aucun effet météo n'a décalé le hasard du décor
        etat = gen.R.getstate()
        gen.generer("soleil", False)
        assert gen.R.getstate() == etat

    def test_douze_variantes_distinctes(self):
        assert len({gen.generer(m, n) for m, n in VARIANTES}) == 12

    def test_deterministe(self):
        assert gen.generer("orage", True) == gen.generer("orage", True)


class TestMain:
    def test_cree_les_douze_images_et_le_defaut(self, monkeypatch, tmp_path):
        monkeypatch.setattr(sys, "argv", ["gen_solarpunk.py", str(tmp_path / "a" / "b")])
        gen.main()
        noms = {f.name for f in (tmp_path / "a" / "b").iterdir()}
        assert noms == {f"{m}-{s}.svg" for m in gen.METEOS for s in ("jour", "nuit")} | {"defaut.svg"}
        assert (tmp_path / "a/b/defaut.svg").read_text() == (tmp_path / "a/b/soleil-jour.svg").read_text()
