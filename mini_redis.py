import json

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

    def get(self, key):
        """키가 있을 때만 사용 순서를 갱신하고 값을 큰따옴표로 감싸 돌려줍니다."""
        node = self.data.get(key)
        if node is None:
            return "(nil)"

        self.lru.move_to_front(node)
        # 한글은 그대로 표시하고 값 안의 따옴표는 구분해서 표시합니다.
        return json.dumps(node.data[1], ensure_ascii=False)

    def delete(self, key):
        """키가 있으면 저장소와 사용 순서 목록에서 함께 삭제합니다."""
        node = self.data.get(key)
        if node is None:
            return "(integer) 0"

        self.data.remove(key)
        self.lru.remove_node(node)
        return "(integer) 1"

    def exists(self, key):
        """사용 순서를 바꾸지 않고 키가 있으면 1, 없으면 0을 반환합니다."""
        return "(integer) 1" if self.data.contains(key) else "(integer) 0"

    def dbsize(self):
        """해시맵이 기록한 키 개수를 바로 읽어 반환합니다."""
        return f"(integer) {self.data.size()}"

    def keys(self):
        """저장된 키에 1부터 번호를 붙여 한 줄에 하나씩 표시합니다."""
        lines = (
            f"{number}. {json.dumps(key, ensure_ascii=False)}"
            for number, key in enumerate(self.data.keys(), start=1)
        )
        return "\n".join(lines) or "(empty array)"
