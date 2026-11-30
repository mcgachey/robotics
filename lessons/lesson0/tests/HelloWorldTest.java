import static org.junit.Assert.assertTrue;

import org.junit.Test;
import robotics.MockRobot;
import robotics.ProgramRunner;

public class HelloWorldTest {
    @Test
    public void printsHello() throws Exception {
        HelloWorld program = new HelloWorld();
        ProgramRunner.run(program, new MockRobot());
        assertTrue("Expected the program to print \"Hello, world!\", but it printed: " + program.output(),
                program.output().contains("Hello, world!"));
    }
}
