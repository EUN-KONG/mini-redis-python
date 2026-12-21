class MinHeap:
    """(만료 시각, 키)를 저장하고 가장 빨리 만료되는 항목을 맨 앞에 둡니다."""

    def __init__(self):
        self._items = []

    def size(self):
        """저장된 항목 수를 돌려줍니다."""
        return len(self._items)

    def peek(self):
        """맨 앞의 항목을 삭제하지 않고 확인합니다."""
        return self._items[0] if self._items else None

    def push(self, item):
        """새 항목을 맨 뒤에 넣고 알맞은 위치까지 올립니다."""
        self._items.append(item)
        self._heapify_up(self.size() - 1)

    def pop(self):
        """가장 작은 항목을 꺼냅니다. 비어 있으면 None을 돌려줍니다."""
        if not self._items:
            return None

        first = self._items[0]
        last = self._items.pop()
        if self._items:
            # 마지막 항목으로 빈자리를 채운 뒤 순서를 맞춥니다.
            self._items[0] = last
            self._heapify_down(0)
        return first

    def _heapify_up(self, index):
        """현재 항목이 부모보다 작으면 서로 자리를 바꿉니다."""
        items = self._items
        while index > 0:
            parent = (index - 1) // 2
            if items[parent] <= items[index]:
                break
            items[parent], items[index] = items[index], items[parent]
            index = parent

    def _heapify_down(self, index):
        """두 자식 중 더 작은 항목과 비교하며 아래로 내려갑니다."""
        items = self._items
        while True:
            left = index * 2 + 1
            right = left + 1
            if left >= len(items):
                break  # 왼쪽 자식이 없으면 더 내려갈 곳이 없습니다.

            smaller = left
            if right < len(items) and items[right] < items[left]:
                smaller = right
            if items[index] <= items[smaller]:
                break
            items[index], items[smaller] = items[smaller], items[index]
            index = smaller
