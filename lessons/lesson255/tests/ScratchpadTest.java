import org.junit.Test;
import robotics.MockRobot;
import robotics.ProgramRunner;

public class ScratchpadTest {
    @Test
    public void noOp() throws Exception {
        // The scratchpad has no requirements: any code that compiles and runs passes.
        ProgramRunner.run(new Scratchpad(), new MockRobot());
    }
}
