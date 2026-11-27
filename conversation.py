from collections import deque

class Conversation:
    """Historique court, sans journaliser les messages sur disque."""
    def __init__(self, max_messages=10): self._items = deque(maxlen=max_messages)
    def add(self, role, content): self._items.append({"role": role, "content": content})
    def clear(self): self._items.clear()
    def items(self): return list(self._items)

