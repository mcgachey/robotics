import static org.junit.Assert.assertTrue;

import java.util.List;
import org.junit.Test;
import robotics.MockRobot;
import robotics.ProgramRunner;

public class DrawTest {
    @Test
    public void drawsAPicture() throws Exception {
        Draw program = new Draw();
        ProgramRunner.run(program, new MockRobot());
        List<String> lines = program.output();
        assertTrue("Expected at least 3 lines of ASCII art (one println(...) call per line), but got: "
                + lines, lines.size() >= 3);
        long nonBlank = lines.stream().filter(s -> s != null && !s.trim().isEmpty()).count();
        assertTrue("Expected your picture to have some actual content, not just blank lines",
                nonBlank >= 3);
    }
}
