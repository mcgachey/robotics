import static org.junit.Assert.assertTrue;

import org.junit.Test;
import robotics.MockRobot;
import robotics.ProgramRunner;

public class BeepTest {
    @Test
    public void beeps() throws Exception {
        Beep program = new Beep();
        MockRobot robot = new MockRobot();
        ProgramRunner.run(program, robot);
        assertTrue("Expected the robot to beep, but beep() was never called", robot.beepCount() > 0);
    }
}
