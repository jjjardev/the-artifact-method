import unittest

from notes import add_note, note_count


class NotesTests(unittest.TestCase):
    def test_add_note(self):
        notes = []
        self.assertTrue(add_note(notes, "buy milk"))
        self.assertEqual(notes, ["buy milk"])

    def test_blank_note_ignored(self):
        notes = []
        self.assertFalse(add_note(notes, "   "))
        self.assertEqual(notes, [])

    def test_note_count(self):
        notes = []
        add_note(notes, "one")
        add_note(notes, "two")
        self.assertEqual(note_count(notes), 2)
