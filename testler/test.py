#!/usr/bin/env python3
"""Ses işleme testleri: python3 testler/test.py (Java karşılaştırması için javac gerekir)."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK), str(KOK / "araclar")]
import ses_degistirici as s
import veri_uret

HIZ, H = s.HIZ, s.H


def unlu(f0, sn=2):
    """f0 perdesinde, hafif titreşimli yapay bir 'a' sesi."""
    t = np.arange(HIZ * sn // H * H) / HIZ
    faz = 2 * np.pi * f0 * t + 0.3 * np.sin(2 * np.pi * 5 * t)
    y = sum(sum(1 / (1 + ((h * f0 - F) / 90) ** 2) for F in (700, 1200, 2600)) * np.sin(h * faz)
            for h in range(1, int(9000 / f0)))
    return 0.3 * y / np.abs(y).max()


def isle(x, ayar):
    p = s.Isleyici()
    return np.concatenate([p.isle(x[i:i + H], ayar) for i in range(0, len(x), H)])


class Python(unittest.TestCase):
    def test_normal_ses_bozulmaz(self):
        x = unlu(130)
        y = isle(x, {**s.VARSAYILAN, "kapi": 0})
        g = s.N - H
        np.testing.assert_allclose(y[g + s.N:], x[s.N:-g], atol=1e-9)

    def test_yuz_karakter_hedef_perdeyi_tutar(self):
        self.assertEqual(len(s.ANIME), 100)
        self.assertIn("nazuna-nanakusa", s.ANIME)
        x = unlu(130)
        for ad, (_, _, hedef, _) in s.ANIME.items():
            with self.subTest(ad):
                y = isle(x, s.efekt_ayari(ad, {**s.VARSAYILAN, "taban": 130, "kapi": 0}))
                self.assertLess(abs(s.perde_olc(y, HIZ) / hedef - 1), 0.04)

    def test_sessizlikte_perde_yok(self):
        self.assertIsNone(s.perde_olc(np.zeros(HIZ), HIZ))

    def test_android_listesi_guncel(self):
        self.assertEqual(veri_uret.HEDEF.read_text(encoding="utf-8"), veri_uret.uret(),
                         "araclar/veri_uret.py çalıştırılmalı")


@unittest.skipUnless(shutil.which("javac"), "javac yok")
class Java(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.TemporaryDirectory()
        cls.d = pathlib.Path(cls.t.name)
        p = KOK / "android/app/src/main/java/com/denizstyy/sesdegistirici"
        subprocess.run(["javac", "-encoding", "UTF-8", "-d", cls.d, p / "Isleyici.java", p / "Ayar.java",
                        KOK / "testler/Kopru.java"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.t.cleanup()

    def kos(self, x, *arg):
        (self.d / "g").write_bytes(x.astype("<f8").tobytes())
        return subprocess.run(["java", "-cp", self.d, "Kopru", self.d / "g", *arg],
                              check=True, capture_output=True, text=True).stdout

    def java(self, x, ayar):
        kip = s.KIPLER.index(ayar["kip"])
        self.kos(x, self.d / "c", f"kip={kip}", f"telsiz={int(ayar['telsiz'])}",
                 *(f"{k}={ayar[k]!r}" for k in s.SINIR if k != "taban"))
        return np.frombuffer((self.d / "c").read_bytes(), "<f8")

    def test_python_ile_ayni_ses(self):
        x = unlu(130)
        x[HIZ:HIZ + HIZ // 2] *= 0.0001                      # gürültü kapısı da çalışsın
        for ad in [k for k in s.EFEKTLER if k not in ("fisilti", "hayalet")]:   # bu ikisi rastgele
            with self.subTest(ad):
                a = s.efekt_ayari(ad)
                p, j = isle(x, a), self.java(x, a)
                self.assertLess(np.sqrt(np.mean((p - j) ** 2)), 0.01 * np.sqrt(np.mean(p ** 2)))

    def test_karakter_ve_olcum(self):
        for ad in ("nazuna-nanakusa", "anya-forger", "ryuk"):
            y = self.java(unlu(130), s.efekt_ayari(ad, {**s.VARSAYILAN, "taban": 130}))
            self.assertLess(abs(float(self.kos(y, "olc")) / s.ANIME[ad][2] - 1), 0.04)
        self.assertEqual(float(self.kos(np.zeros(HIZ), "olc")), 0)


if __name__ == "__main__":
    unittest.main()
