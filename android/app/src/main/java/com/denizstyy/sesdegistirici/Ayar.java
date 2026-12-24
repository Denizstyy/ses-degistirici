package com.denizstyy.sesdegistirici;

/** Bir ses profilinin ayarları. Alanlar ses_degistirici.py'deki SINIR ile aynıdır. */
public final class Ayar {
    public static final int NORMAL = 0, ROBOT = 1, FISILTI = 2;
    public double perde, tini, nefes, parlak, metal, bozulma, yanki, mekan, kazanc, kapi;
    public int kip = NORMAL;
    public boolean telsiz;
}
