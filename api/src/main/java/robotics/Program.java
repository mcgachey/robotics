package robotics;

import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * The student class contract (Phase 0 placeholder, apiVersion 0). Student code extends this and has
 * no main().
 *
 * <p>Override {@link #run()} if your program has no robot to work with, {@link #run(Robot)} if it
 * does, or both. The harness calls {@link #run()} first, then {@link #run(Robot)}.
 */
public abstract class Program {
    private final List<String> output = new ArrayList<String>();

    /** Runs without a robot. The default does nothing; override this if your program needs no robot. */
    public void run() throws Exception {}

    /** Runs with a robot. The default does nothing; override this if your program needs one. */
    public void run(Robot robot) throws Exception {}

    /** Writes a message so you (and the tests) can read it. */
    protected final void println(String message) {
        output.add(message);
        appendToLogFile(message);
    }

    /** The messages passed to {@link #println}, in order. */
    public final List<String> output() {
        return Collections.unmodifiableList(new ArrayList<String>(output));
    }

    /**
     * If the harness set -Drobotics.logFile=PATH, also append each message there (one per line) so the
     * server can show the student what their program printed. Failures here never affect the program.
     */
    private static void appendToLogFile(String message) {
        String path = System.getProperty("robotics.logFile");
        if (path == null || path.isEmpty()) return;
        try (Writer w = new OutputStreamWriter(new FileOutputStream(path, true), "UTF-8")) {
            w.write(String.valueOf(message));
            w.write("\n");
        } catch (IOException e) {
            // ignore: logging is best-effort
        }
    }
}
