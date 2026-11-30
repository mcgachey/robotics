import { useCallback, useEffect, useState } from 'react';
import Editor from '@monaco-editor/react';
import { Alert, Badge, Button, Card, Group, Select, SimpleGrid, Stack, Text, Title, useComputedColorScheme } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import {
  Terminal,
  api,
  errorMessage,
  get,
  post,
  useJobStream,
  type Hardware,
  type HardwareBuild,
  type HardwareDroid,
  type HardwareStudent,
} from '@robotics/common';

/** What the instructor has picked for one droid. */
interface Pick {
  studentId: string | null;
  lessonId: string | null;
  revision: number | null;
}

const NOTHING: Pick = { studentId: null, lessonId: null, revision: null };
const PANE_HEIGHT = 360;

/** The student's built revisions of one lesson, highest first. */
function revisionsOf(student: HardwareStudent | undefined, lessonId: string | null): HardwareBuild[] {
  return (student?.builds ?? []).filter((b) => b.lessonId === lessonId).sort((a, b) => b.revision - a.revision);
}

/** One entry per lesson the student has built, most recently built first. */
function lessonOptions(student: HardwareStudent | undefined) {
  const titles = new Map((student?.builds ?? []).map((b) => [b.lessonId, b.lessonTitle]));
  return [...titles].map(([value, label]) => ({ value, label }));
}

/** The picked revision's source, read-only. */
function CodePane({ studentId, lessonId, revision }: { studentId: string; lessonId: string; revision: number }) {
  const scheme = useComputedColorScheme('light');
  const url = `/api/instructor/students/${studentId}/projects/${lessonId}/revisions/${revision}`;
  const [loaded, setLoaded] = useState<{ url: string; source?: string; error?: string } | null>(null);
  useEffect(() => {
    let current = true;
    get<{ source: string }>(url).then(
      (r) => current && setLoaded({ url, source: r.source }),
      (e) => current && setLoaded({ url, error: errorMessage(e) }),
    );
    return () => {
      current = false;
    };
  }, [url]);
  const shown = loaded?.url === url ? loaded : null; // never show another revision's code while loading

  return (
    <Stack gap={4} data-testid="code-pane">
      <Text size="xs" c="dimmed">Code, revision {revision} (read-only)</Text>
      {shown?.error ? (
        <Alert color="red">{shown.error}</Alert>
      ) : (
        <div style={{ height: PANE_HEIGHT, border: '1px solid var(--mantine-color-default-border)' }}>
          {shown ? (
            <Editor
              height="100%"
              language="java"
              theme={scheme === 'dark' ? 'vs-dark' : 'light'}
              value={shown.source}
              options={{ readOnly: true, domReadOnly: true, minimap: { enabled: false }, fontSize: 13, scrollBeyondLastLine: false, automaticLayout: true, tabSize: 4 }}
            />
          ) : (
            <Text size="sm" c="dimmed" p="xs">Loading…</Text>
          )}
        </div>
      )}
    </Stack>
  );
}

interface CardProps {
  droid: HardwareDroid;
  students: HardwareStudent[];
  reload: () => Promise<void>;
}

function DroidCard({ droid: d, students, reload }: CardProps) {
  const [chosen, setChosen] = useState<Pick | null>(null);
  const [busy, setBusy] = useState(false);
  const { attach, reset, job, jobId: streamId, running: streaming, live } = useJobStream();
  const running = !!d.run;
  const assigned = d.assignment;

  // What is shown: the instructor's choice, else (and always while running) what is assigned to the droid.
  const assignedPick: Pick = assigned
    ? { studentId: assigned.studentId, lessonId: assigned.lessonId, revision: assigned.revision }
    : NOTHING;
  const p = running ? assignedPick : (chosen ?? assignedPick);
  const student = students.find((s) => s.id === p.studentId);
  const revisions = revisionsOf(student, p.lessonId);
  const complete = !!p.studentId && !!p.lessonId && p.revision !== null;

  // The output shown: the droid run of the picked code if it is the one assigned, else the build of that code.
  const isAssigned =
    !!assigned && assigned.studentId === p.studentId && assigned.lessonId === p.lessonId && assigned.revision === p.revision;
  const jobId = !complete
    ? null
    : isAssigned
      ? (d.run?.jobId ?? assigned.jobId)
      : (revisions.find((b) => b.revision === p.revision)?.buildId ?? null);
  useEffect(() => {
    if (jobId) attach(jobId);
    else reset();
  }, [jobId, attach, reset]);
  // Refresh as soon as a run ends so the Stop button and run state settle.
  useEffect(() => {
    if (streamId && !streaming) void reload();
  }, [streamId, streaming, reload]);

  const chooseLesson = (studentId: string | null, lessonId: string | null) => {
    const s = students.find((x) => x.id === studentId);
    setChosen({ studentId, lessonId, revision: revisionsOf(s, lessonId)[0]?.revision ?? null });
  };
  // Default to the lesson built most recently (builds are newest first), at its latest revision.
  const chooseStudent = (studentId: string | null) =>
    chooseLesson(studentId, students.find((s) => s.id === studentId)?.builds[0]?.lessonId ?? null);

  const act = async (what: string, fn: () => Promise<void>) => {
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      notifications.show({ color: 'red', title: `Cannot ${what}`, message: errorMessage(e) });
    } finally {
      await reload();
      setBusy(false);
    }
  };

  const deploy = () =>
    act('deploy', async () => {
      await post(`/api/instructor/hardware/${d.id}/deploy`, p);
    });
  const stop = () => act('stop', async () => void (await post(`/api/instructor/hardware/${d.id}/stop`)));
  const clear = () =>
    act('clear', async () => {
      await api('DELETE', `/api/instructor/hardware/${d.id}/assignment`);
      setChosen(null);
    });

  return (
    <Card withBorder padding="sm" data-testid="droid-card">
      <Group justify="space-between" mb="xs">
        <Group gap="xs">
          <Text fw={600}>{d.name}</Text>
          <Badge color={d.online ? 'green' : 'gray'} variant="light">{d.online ? 'online' : 'offline'}</Badge>
          {running && <Badge color="blue" data-testid="running-badge">running</Badge>}
          {d.firmware && <Text size="xs" c="dimmed">firmware {d.firmware}</Text>}
        </Group>
        <Text size="xs" c="dimmed">{d.id}</Text>
      </Group>
      <Text size="sm" mb="xs" data-testid="assignment">
        {assigned
          ? <>Assigned: <b>{assigned.studentName}</b>, {assigned.lessonTitle}, revision {assigned.revision}</>
          : <Text span c="dimmed">No student's code assigned.</Text>}
      </Text>

      <Group align="flex-end" gap="xs">
        <Select
          label="Student"
          placeholder={students.length ? 'Choose a student' : 'No built code yet'}
          data={students.map((s) => ({ value: s.id, label: s.name }))}
          value={p.studentId}
          onChange={chooseStudent}
          disabled={running}
          searchable
          w={200}
          data-testid="student-select"
        />
        <Select
          label="Lesson"
          placeholder="Choose a lesson"
          data={lessonOptions(student)}
          value={p.lessonId}
          onChange={(v) => chooseLesson(p.studentId, v)}
          disabled={running || !student}
          allowDeselect={false}
          w={220}
          data-testid="lesson-select"
        />
        <Select
          label="Revision"
          placeholder="Choose a revision"
          data={revisions.map((b) => ({ value: String(b.revision), label: `Revision ${b.revision}` }))}
          value={p.revision === null ? null : String(p.revision)}
          onChange={(v) => setChosen({ ...p, revision: v === null ? null : Number(v) })}
          disabled={running || !p.lessonId}
          allowDeselect={false}
          w={160}
          data-testid="revision-select"
        />
        <Button onClick={deploy} disabled={!d.online || running || !complete} loading={busy} data-testid="deploy">
          Deploy
        </Button>
        <Button color="red" variant="outline" onClick={stop} disabled={busy} data-testid="stop">
          Stop
        </Button>
        <Button variant="subtle" color="gray" onClick={clear} disabled={running || !assigned}>Clear</Button>
      </Group>
      {complete && (
        <SimpleGrid cols={{ base: 1, md: 2 }} spacing="xs" mt="sm">
          <CodePane studentId={p.studentId!} lessonId={p.lessonId!} revision={p.revision!} />
          <Stack gap={4} data-testid="output-pane">
            <Text size="xs" c="dimmed">{isAssigned ? 'Deploy output' : 'Build output'}</Text>
            {jobId ? (
              <Terminal job={job} running={streaming} live={live} height={PANE_HEIGHT - 50} />
            ) : (
              <Text size="sm" c="dimmed">No build of this revision is available.</Text>
            )}
          </Stack>
        </SimpleGrid>
      )}
    </Card>
  );
}

export function RunTab() {
  const [hw, setHw] = useState<Hardware | null>(null);

  const load = useCallback(async () => {
    try {
      setHw(await get<Hardware>('/api/instructor/hardware'));
    } catch (e) {
      notifications.show({ color: 'red', message: errorMessage(e) });
    }
  }, []);
  useEffect(() => {
    void load();
    const t = setInterval(load, 3000);
    return () => clearInterval(t);
  }, [load]);

  if (!hw) return <Text c="dimmed">Loading…</Text>;
  return (
    <Stack>
      <Group justify="space-between">
        <Title order={5}>Droids</Title>
        <Button size="xs" variant="default" onClick={load}>Refresh</Button>
      </Group>
      {!hw.controller.ok && (
        <Alert color="red" title="Board controller unavailable" data-testid="controller-error">
          {hw.controller.error}
        </Alert>
      )}
      {hw.controller.ok && hw.droids.length === 0 && (
        <Text c="dimmed">No droid boards found. Plug one in over USB, then use <b>Scan for boards</b> in the controller (port 5050).</Text>
      )}
      {hw.droids.map((d) => (
        <DroidCard key={d.id} droid={d} students={hw.students} reload={load} />
      ))}
    </Stack>
  );
}
