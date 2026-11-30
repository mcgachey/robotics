import { Alert, Loader, Text } from '@mantine/core';
import { useLessonNotes } from '@robotics/common';

/** The instructor's notes for a lesson, read-only; follows the instructor's saves while the tab is open. */
export function NotesView({ lessonId, active }: { lessonId: string; active: boolean }) {
  const { note, error } = useLessonNotes(`/api/me/notes/${lessonId}`, active);

  return (
    <div style={{ height: '100%', overflow: 'auto', padding: 'var(--mantine-spacing-md)' }}>
      {error && <Alert color="red" mb="sm">{error}</Alert>}
      {!note && !error && <Loader />}
      {note && !note.text.trim() && <Text c="dimmed">There are no instructor notes for this lesson yet.</Text>}
      {note && note.text.trim() && (
        <Text component="pre" ff="monospace" m={0} data-testid="notes-text" style={{ whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
          {note.text}
        </Text>
      )}
    </div>
  );
}
