// For every .mtf under a folder print "relative/path.mtf<TAB>BV<TAB>weapon crit slots JSON<TAB>slot names JSON",
// using MegaMek itself.
// Crit JSON: {"<weapon name>[ (R)], <location name>": [[["LA",4],["LA",5]], ...one list per weapon]}.
// Slot names JSON: {"LA": [null, ..., "ER Small Laser", ...]}: readable equipment names, null for system or empty slots.
// Run from the MegaMek folder (MegaMek reads its data/ from there); see README "Regenerate the 'Mech data".
import java.nio.file.*;
import java.util.*;
import megamek.common.CriticalSlot;
import megamek.common.equipment.EquipmentType;
import megamek.common.loaders.MekFileParser;

public class MekDump {
    static String q(String s) { return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""; }

    public static void main(String[] a) throws Exception {
        EquipmentType.initializeTypes();
        Path root = Paths.get(a[0]);
        try (var files = Files.walk(root)) {
            for (Path p : (Iterable<Path>) files.filter(f -> f.toString().endsWith(".mtf")).sorted()::iterator) {
                try {
                    var e = new MekFileParser(p.toFile()).getEntity();
                    Map<String, List<String>> crit = new LinkedHashMap<>();
                    for (var w : e.getWeaponList()) {
                        List<String> slots = new ArrayList<>();
                        for (int l = 0; l < e.locations(); l++)
                            for (int i = 0; i < e.getNumberOfCriticalSlots(l); i++) {
                                CriticalSlot c = e.getCritical(l, i);
                                if (c != null && (c.getMount() == w || c.getMount2() == w))
                                    slots.add("[" + q(e.getLocationAbbr(l)) + "," + i + "]");
                            }
                        String key = w.getName() + (w.isRearMounted() ? " (R)" : "") + ", " + e.getLocationName(w.getLocation());
                        crit.computeIfAbsent(key, k -> new ArrayList<>()).add("[" + String.join(",", slots) + "]");
                    }
                    StringJoiner j = new StringJoiner(",", "{", "}");
                    crit.forEach((k, v) -> j.add(q(k) + ":[" + String.join(",", v) + "]"));
                    StringJoiner names = new StringJoiner(",", "{", "}");
                    for (int l = 0; l < e.locations(); l++) {
                        StringJoiner loc = new StringJoiner(",", "[", "]");
                        for (int i = 0; i < e.getNumberOfCriticalSlots(l); i++) {
                            CriticalSlot c = e.getCritical(l, i);
                            var m = c == null ? null : c.getMount();
                            loc.add(m == null ? "null" : q(m.getName() + (m.isRearMounted() ? " (R)" : "")
                                + (c.getMount2() != null ? " / " + c.getMount2().getName() : "")));
                        }
                        names.add(q(e.getLocationAbbr(l)) + ":" + loc);
                    }
                    System.out.println(root.relativize(p) + "\t" + e.calculateBattleValue(true, true) + "\t" + j + "\t" + names);
                } catch (Exception ex) {
                    System.err.println(p + ": " + ex);
                }
            }
        }
    }
}
