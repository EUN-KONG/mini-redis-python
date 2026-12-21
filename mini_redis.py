from doubly_linked_list import DoublyLinkedList
from hash_map import HashMap


class MiniRedis:
    """해시맵으로 키에 해당하는 노드를 찾고, 연결 리스트로 사용 순서를 기록합니다."""

    def __init__(self):
        self.data = HashMap()
        self.lru = DoublyLinkedList()

    def set(self, key, value):
        """키와 값을 저장하고 가장 최근에 사용한 항목을 맨 앞에 둡니다."""
        node = self.data.get(key)
        if node is None:
            node = self.lru.insert_front((key, value))
            self.data.put(key, node)
        else:
            # 같은 키는 기존 노드를 재사용해 중복 저장을 막습니다.
            node.data = (key, value)
            self.lru.move_to_front(node)
        return "OK"
