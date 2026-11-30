import { useEffect, useState } from 'react';
import { Alert, Button, Group, Loader, Select, Stack, Text, Textarea } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { errorMessage, get, useLessonNotes, type Lesson, type Note } from '@robotics/common';

/** Unsaved edits by lesson id, kept here so that changing lesson or tab does not lose them. */
const drafts = new Map<string, { text: string; base: Note }>();
let lastLessonId: string | null = null;

window.addEventListener('beforeunload', (e) => {
  if (drafts.size > 0) e.preventDefault(); // the browser asks before closing or reloading
});

export function discardNoteDrafts() {
  drafts.clear();
}

export function NotesTab() {
  const [lessons, setLessons] = useState<Lesson[] | null>(null);
  const [lessonId, setLessonId] = useState<string | null>(lastLessonId);

  useEffect(() => {
    get<Lesson[]>('/api/instructor/lessons').then(
      (ls) => {
        setLessons(ls);
        setLessonId((id) => (ls.some((l) => l.id === id) ? id : (ls[0]?.id ?? null)));
      },
      (e) => notifications.show({ color: 'red', message: errorMessage(e) }),
    );
  }, []);
  useEffect(() => {
    lastLessonId = lessonId;
  }, [lessonId]);

  if (!lessons) return <Loader />;
  if (lessons.length === 0) return <Text c="dimmed">No lessons are defined in the source tree.</Text>;
  return (
    <Stack gap="sm">
      <Select
        label="Lesson"
        data={lessons.map((l) => ({ value: l.id, label: l.enabled ? l.title : `${l.title} (hidden from students)` }))}
        value={lessonId}
        onChange={setLessonId}
        allowDeselect={false}
        w={360}
      />
      {lessonId && <NoteEditor key={lessonId} lessonId={lessonId} />}
    </Stack>
  );
}

function NoteEditor({ lessonId }: { lessonId: string }) {
  const { note: server, error, save } = useLessonNotes(`/api/instructor/notes/${lessonId}`, true);
  // The version in the editor. It only moves on when this instructor saves or presses Update.
  const [base, setBase] = useState<Note | null>(() => drafts.get(lessonId)?.base ?? null);
  const [text, setText] = useState(() => drafts.get(lessonId)?.text ?? '');
  const [saving, setSaving] = useState(false);

  const show = (note: Note) => {
    drafts.delete(lessonId);
    setBase(note);
    setText(note.text);
  };
  if (!base && server) show(server);

  if (!base) return error ? <Alert color="red">{error}</Alert> : <Loader />;
  const dirty = text !== base.text;
  const changedElsewhere = server !== null && server.version !== base.version;

  const edit = (value: string) => {
    setText(value);
    if (value === base.text) drafts.delete(lessonId);
    else drafts.set(lessonId, { text: value, base });
  };

  const update = () => {
    if (!server) return;
    if (dirty && !window.confirm('Replace your unsaved changes with the newer notes?')) return;
    show(server);
  };

  const submit = async () => {
    setSaving(true);
    try {
      show(await save(text, base.version));
      notifications.show({ color: 'green', message: 'Notes saved.' });
    } catch (e) {
      notifications.show({ color: 'red', title: 'Could not save', message: errorMessage(e) });
    } finally {
      setSaving(false);
    }
  };

  return (
    <Stack gap="sm">
      {error && <Alert color="red">{error}</Alert>}
      {changedElsewhere && (
        <Alert color="yellow" data-testid="notes-changed">
          <Group justify="space-between" wrap="nowrap">
            <Text size="sm">
              These notes were changed somewhere else.
              {dirty && ' Updating replaces your unsaved changes, so copy anything you want to keep first.'}
            </Text>
            <Button size="compact-sm" onClick={update} data-testid="notes-update">Update</Button>
          </Group>
        </Alert>
      )}
      <Textarea
        aria-label="Instructor notes"
        placeholder="Plain text. Students see this on their Instructor Notes tab once you save."
        value={text}
        onChange={(e) => edit(e.currentTarget.value)}
        readOnly={saving}
        autosize
        minRows={18}
        maxRows={30}
        styles={{ input: { fontFamily: 'var(--mantine-font-family-monospace)' } }}
      />
      <Group justify="flex-end">
        <Text size="sm" c="dimmed">{dirty ? 'Unsaved changes' : 'No unsaved changes'}</Text>
        <Button onClick={submit} loading={saving} disabled={!dirty || changedElsewhere} data-testid="notes-save">Save</Button>
      </Group>
    </Stack>
  );
}
