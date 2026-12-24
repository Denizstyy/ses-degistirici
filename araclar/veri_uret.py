#!/usr/bin/env python3
"""Efekt ve karakter listesini Python'dan Android uygulamasına aktarır.

ses_degistirici.py'de liste değişince çalıştır; test.py unutulursa uyarır.
"""
import json
import pathlib
import sys

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import ses_degistirici as s

HEDEF = KOK / "android/app/src/main/assets/veri.js"


def uret():
    veri = {
        "varsayilan": s.VARSAYILAN, "kalici": s.KALICI,
        "efektler": [[k, ad, a] for k, (ad, a) in s.EFEKTLER.items()],
        "anime": [[k, *v] for k, v in s.ANIME.items()],
    }
    return "// araclar/veri_uret.py üretir, elle değiştirme.\nconst VERI = " + \
        json.dumps(veri, ensure_ascii=False, indent=0) + ";\n"


if __name__ == "__main__":
    HEDEF.write_text(uret(), encoding="utf-8")
    print("Yazıldı:", HEDEF)
