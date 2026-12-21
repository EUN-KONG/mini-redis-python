import json

from doubly_linked_list import DoublyLinkedList
from hash_map import HashMap


def entry_size(key, value):
    """키와 값이 UTF-8로 차지하는 바이트 수만 더합니다."""
    return len(key.encode("utf-8")) + len(value.encode("utf-8"))


class MiniRedis:
    """해시맵으로 키에 해당하는 노드를 찾고, 연결 리스트로 사용 순서를 기록합니다."""

    def __init__(self):
        self.data = HashMap()
        self.lru = DoublyLinkedList()
        self.used_memory = 0
        self.maxmemory = 0  # 0이면 메모리 제한이 없습니다.
        self.evicted_keys = 0  # 메모리 부족으로 자동 제거된 키 개수입니다.

    def set(self, key, value):
        """키와 값을 저장하고 가장 최근에 사용한 항목을 맨 앞에 둡니다."""
        # 한 항목만으로도 제한을 넘으면 기존 데이터를 건드리지 않습니다.
        size = entry_size(key, value)
        if self.maxmemory > 0 and size > self.maxmemory:
            return "(error) OOM command not allowed when used_memory > 'maxmemory'"

        node = self.data.get(key)
        if node is None:
            node = self.lru.insert_front((key, value))
            self.data.put(key, node)
        else:
            # 같은 키는 기존 노드를 재사용해 중복 저장을 막습니다.
            # 덮어쓸 때는 이전 크기를 빼야 같은 키를 두 번 세지 않습니다.
            self.used_memory -= entry_size(*node.data)
            node.data = (key, value)
            self.lru.move_to_front(node)
        self.used_memory += size

        # 제한을 지킬 때까지 맨 뒤의 가장 오래 사용하지 않은 키부터 지웁니다.
        while self.maxmemory > 0 and self.used_memory > self.maxmemory:
            oldest_key = self.lru.tail.data[0]
            self.delete(oldest_key)
            self.evicted_keys += 1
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

        self.used_memory -= entry_size(*node.data)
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

    def info_memory(self):
        """현재 사용량, 메모리 제한, 자동 제거된 키 개수를 표시합니다."""
        return (
            f"used_memory:{self.used_memory}\n"
            f"maxmemory:{self.maxmemory}\n"
            f"evicted_keys:{self.evicted_keys}"
        )

    def set_maxmemory(self, value):
        """메모리 제한을 바이트 단위로 설정합니다. 0은 무제한입니다."""
        # 숫자가 아닌 입력이나 음수는 거부하고 기존 설정을 유지합니다.
        if not value.isdecimal():
            return "(error) ERR value is not an integer or out of range"
        try:
            self.maxmemory = int(value)
        except ValueError:
            # 파이썬이 변환할 수 없을 만큼 긴 숫자도 오류로 처리합니다.
            return "(error) ERR value is not an integer or out of range"
        return "OK"
