# Core

Goal: a tiny local notes model used to demonstrate the TAM vNext loop.

Users: one person keeping short plain-text notes in memory.

Non-goals: accounts, sync, network, persistence, and a UI in this example.

Invariants:
- [core.local] Notes are held in memory only and never touch the network.
  check: test tests/test_notes.py
