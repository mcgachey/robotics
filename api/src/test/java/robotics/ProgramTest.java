package robotics;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.junit.Test;

public class ProgramTest {
    @Test public void printlnCapturesOutputInOrder() {
        Program p = new Program() {};
        p.println("a");
        p.println("b");
        assertEquals(Arrays.asList("a", "b"), p.output());
    }

    @Test public void outputIsASnapshot() {
        Program p = new Program() {};
        p.println("a");
        List<String> snap = p.output();
        p.println("b");
        assertEquals(1, snap.size());
    }

    @Test public void defaultRunMethodsAreNoOps() throws Exception {
        Program p = new Program() {};
        ProgramRunner.run(p, new MockRobot());
        assertTrue(p.output().isEmpty());
    }

    @Test public void harnessCallsBareRunThenRunWithRobot() throws Exception {
        final List<String> order = new ArrayList<String>();
        Program p = new Program() {
            @Override public void run() { order.add("bare"); }
            @Override public void run(Robot robot) { order.add("robot"); }
        };
        ProgramRunner.run(p, new MockRobot());
        assertEquals(Arrays.asList("bare", "robot"), order);
    }
}
