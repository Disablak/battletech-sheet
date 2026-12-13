// Print "relative/path.mtf<TAB>BV" for every .mtf under a folder, using MegaMek's own BV2 calculator.
// Run from the MegaMekLab folder (MegaMek reads its data/ from there); see README "Regenerate the 'Mech data".
import java.io.File;
import java.nio.file.*;
import megamek.common.equipment.EquipmentType;
import megamek.common.loaders.MekFileParser;

public class BvDump {
    public static void main(String[] a) throws Exception {
        EquipmentType.initializeTypes();
        Path root = Paths.get(a[0]);
        try (var files = Files.walk(root)) {
            for (Path p : (Iterable<Path>) files.filter(f -> f.toString().endsWith(".mtf")).sorted()::iterator) {
                try {
                    int bv = new MekFileParser(p.toFile()).getEntity().calculateBattleValue(true, true);
                    System.out.println(root.relativize(p) + "\t" + bv);
                } catch (Exception e) {
                    System.err.println(p + ": " + e);
                }
            }
        }
    }
}
