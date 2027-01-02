"""Tiny in-memory notes model used by the TAM vNext worked example."""


def add_note(notes, text):
    cleaned = text.strip()
    if not cleaned:
        return False
    notes.append(cleaned)
    return True


def note_count(notes):
    return len(notes)
