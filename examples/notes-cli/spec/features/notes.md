# Feature: notes

- [notes.add] A non-empty note is appended to the list.
  check: test tests/test_notes.py
- [notes.blank] Blank notes are ignored and leave the list unchanged.
  check: test tests/test_notes.py
- [notes.count] The model reports how many notes are saved.
  check: test tests/test_notes.py
