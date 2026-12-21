from doubly_linked_list import DoublyLinkedList


class HashMap:
    """문자열 키로 값을 찾습니다. 같은 칸에 배정된 키들은 연결 리스트로 묶습니다."""

    def __init__(self):
        # 각 칸(버킷)은 서로 다른 연결 리스트를 가집니다.
        self._buckets = [DoublyLinkedList() for _ in range(8)]
        self._count = 0

    def _hash(self, key):
        """글자 순서를 반영해 숫자를 만들고 버킷 범위 안으로 줄입니다."""
        index = 0
        for char in key:
            index = (index * 31 + ord(char)) % len(self._buckets)
        return index

    def _find(self, key):
        """해당 버킷 안에서 키가 일치하는 노드를 찾습니다."""
        bucket = self._buckets[self._hash(key)]
        node = bucket.head
        while node is not None and node.data[0] != key:
            node = node.next
        return bucket, node

    def put(self, key, value):
        """기존 키는 값만 바꾸고 새 키는 버킷 맨 앞에 넣습니다."""
        bucket, node = self._find(key)
        if node is not None:
            node.data = (key, value)
            return

        bucket.insert_front((key, value))
        self._count += 1
        if self._count > len(self._buckets) * 0.75:
            self._resize()

    def _resize(self):
        """버킷 수가 두 배가 되면 키마다 저장 위치를 다시 계산합니다."""
        old_buckets = self._buckets
        self._buckets = [DoublyLinkedList() for _ in range(len(old_buckets) * 2)]
        for bucket in old_buckets:
            node = bucket.head
            while node is not None:
                key, value = node.data
                self._buckets[self._hash(key)].insert_front((key, value))
                node = node.next

    def get(self, key):
        """키가 없으면 None을 돌려줍니다."""
        _, node = self._find(key)
        return node.data[1] if node is not None else None

    def remove(self, key):
        """키를 삭제했으면 True, 없으면 False를 돌려줍니다."""
        bucket, node = self._find(key)
        if node is None:
            return False
        bucket.remove_node(node)
        self._count -= 1
        return True

    def contains(self, key):
        """저장된 값과 관계없이 키가 있는지 확인합니다."""
        _, node = self._find(key)
        return node is not None

    def keys(self):
        """모든 버킷을 돌며 키를 하나씩 돌려줍니다."""
        for bucket in self._buckets:
            node = bucket.head
            while node is not None:
                yield node.data[0]
                node = node.next

    def size(self):
        """현재 저장된 키 개수를 돌려줍니다."""
        return self._count
