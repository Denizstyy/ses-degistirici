import com.denizstyy.sesdegistirici.Ayar;
import com.denizstyy.sesdegistirici.Isleyici;
import java.io.*;
import java.nio.*;
import java.nio.file.*;

/** Test aracı: float64 dosyayı işler. Argümanlar: girdi çıktı alan=değer... */
public class Kopru {
    public static void main(String[] a) throws Exception {
        DoubleBuffer g = ByteBuffer.wrap(Files.readAllBytes(Paths.get(a[0]))).order(ByteOrder.LITTLE_ENDIAN).asDoubleBuffer();
        double[] x = new double[g.remaining()];
        g.get(x);
        if (a[1].equals("olc")) {
            short[] s = new short[x.length];
            for (int i = 0; i < x.length; i++) s[i] = (short) (x[i] * 32767);
            System.out.println(Isleyici.perdeOlc(s, s.length, 48000));
            return;
        }
        Ayar ayar = new Ayar();
        for (int i = 2; i < a.length; i++) {
            String[] p = a[i].split("=");
            java.lang.reflect.Field f = Ayar.class.getField(p[0]);
            if (f.getType() == int.class) f.setInt(ayar, Integer.parseInt(p[1]));
            else if (f.getType() == boolean.class) f.setBoolean(ayar, p[1].equals("1"));
            else f.setDouble(ayar, Double.parseDouble(p[1]));
        }
        Isleyici is = new Isleyici(48000);
        ByteBuffer c = ByteBuffer.allocate(x.length * 8).order(ByteOrder.LITTLE_ENDIAN);
        double[] b = new double[Isleyici.H];
        for (int i = 0; i + b.length <= x.length; i += b.length) {
            System.arraycopy(x, i, b, 0, b.length);
            is.isle(b, ayar);
            for (double v : b) c.putDouble(v);
        }
        Files.write(Paths.get(a[1]), c.array());
    }
}
