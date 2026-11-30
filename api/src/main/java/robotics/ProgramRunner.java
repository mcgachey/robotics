package robotics;

/**
 * The harness's entry point: loads a student class, instantiates it, and calls run() then
 * run(Robot). Test uses a MockRobot; a later phase swaps in the real runtime.
 *
 * Usage: java -cp ... robotics.ProgramRunner ClassName
 */
public final class ProgramRunner {
    private ProgramRunner() {}

    /** Instantiate the named class (which must extend Program). */
    public static Program load(String className, ClassLoader loader) throws Exception {
        Class<?> c = Class.forName(className, true, loader);
        if (!Program.class.isAssignableFrom(c)) {
            throw new IllegalArgumentException(className + " does not extend robotics.Program");
        }
        return (Program) c.getDeclaredConstructor().newInstance();
    }

    /** Runs a program the way the harness does: {@code run()} first, then {@code run(Robot)}. */
    public static void run(Program program, Robot robot) throws Exception {
        program.run();
        program.run(robot);
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            System.err.println("usage: ProgramRunner <ClassName>");
            System.exit(2);
        }
        Program p = load(args[0], Thread.currentThread().getContextClassLoader());
        run(p, new MockRobot());
        for (String message : p.output()) {
            System.out.println(message);
        }
    }
}
