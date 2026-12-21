import json
from time import monotonic_ns

from doubly_linked_list import DoublyLinkedList
from hash_map import HashMap
from min_heap import MinHeap

SECOND = 1_000_000_000  # 1초를 나노초로 표현한 값입니다.


def entry_size(key, value):
    """키와 값이 UTF-8로 차지하는 바이트 수만 더합니다."""
    return len(key.encode("utf-8")) + len(value.encode("utf-8"))


class MiniRedis:
    """해시맵으로 키에 해당하는 노드를 찾고, 연결 리스트로 사용 순서를 기록합니다."""

    def __init__(self):
        self.data = HashMap()
        self.lru = DoublyLinkedList()
        self.deadlines = HashMap()  # 키마다 현재 유효한 만료 시각을 기억합니다.
        self.expirations = MinHeap()  # 가장 먼저 만료될 항목이 맨 앞에 옵니다.
        self.used_memory = 0
        self.maxmemory = 0  # 0이면 메모리 제한이 없습니다.
        self.evicted_keys = 0  # 메모리 부족으로 자동 제거된 키 개수입니다.

    def set(self, key, value):
        """키와 값을 저장하고 가장 최근에 사용한 항목을 맨 앞에 둡니다."""
        self._remove_expired()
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
            self.deadlines.remove(key)  # 덮어쓰면 이전 만료 예약을 취소합니다.
            node.data = (key, value)
            self.lru.move_to_front(node)
        self.used_memory += size

        # 제한을 지킬 때까지 맨 뒤의 가장 오래 사용하지 않은 키부터 지웁니다.
        while self.maxmemory > 0 and self.used_memory > self.maxmemory:
            oldest_key = self.lru.tail.data[0]
            self._remove(oldest_key)
            self.evicted_keys += 1
        return "OK"

    def get(self, key):
        """키가 있을 때만 사용 순서를 갱신하고 값을 큰따옴표로 감싸 돌려줍니다."""
        self._remove_expired()
        node = self.data.get(key)
        if node is None:
            return "(nil)"

        self.lru.move_to_front(node)
        # 한글은 그대로 표시하고 값 안의 따옴표는 구분해서 표시합니다.
        return json.dumps(node.data[1], ensure_ascii=False)

    def delete(self, key):
        """키가 있으면 저장소와 사용 순서 목록에서 함께 삭제합니다."""
        self._remove_expired()
        return self._remove(key)

    def _remove(self, key):
        """직접 삭제, 자동 제거, 만료 모두 같은 방식으로 기록을 정리합니다."""
        node = self.data.get(key)
        if node is None:
            return "(integer) 0"

        self.deadlines.remove(key)

        self.used_memory -= entry_size(*node.data)
        self.data.remove(key)
        self.lru.remove_node(node)
        return "(integer) 1"

    def exists(self, key):
        """사용 순서를 바꾸지 않고 키가 있으면 1, 없으면 0을 반환합니다."""
        self._remove_expired()
        return "(integer) 1" if self.data.contains(key) else "(integer) 0"

    def dbsize(self):
        """해시맵이 기록한 키 개수를 바로 읽어 반환합니다."""
        self._remove_expired()
        return f"(integer) {self.data.size()}"

    def keys(self):
        """저장된 키에 1부터 번호를 붙여 한 줄에 하나씩 표시합니다."""
        self._remove_expired()
        lines = (
            f"{number}. {json.dumps(key, ensure_ascii=False)}"
            for number, key in enumerate(self.data.keys(), start=1)
        )
        return "\n".join(lines) or "(empty array)"

    def info_memory(self):
        """현재 사용량, 메모리 제한, 자동 제거된 키 개수를 표시합니다."""
        self._remove_expired()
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

    def _remove_expired(self):
        """명령을 처리하기 전에 만료 시각이 지난 키만 순서대로 정리합니다."""
        now = monotonic_ns()
        while self.expirations.size() and self.expirations.peek()[0] <= now:
            deadline, key = self.expirations.pop()
            # 취소하거나 변경한 예전 예약은 새 데이터를 지우지 않도록 건너뜁니다.
            if self.deadlines.get(key) == deadline:
                self._remove(key)
        return now  # TTL도 만료 검사와 같은 시각을 기준으로 계산합니다.

    def expire(self, key, seconds):
        """키가 있으면 만료를 예약하고, 0초 이하는 바로 삭제합니다."""
        self._remove_expired()
        try:
            # 부호 하나를 제외한 나머지는 숫자만 허용합니다.
            digits = seconds[1:] if seconds.startswith(("+", "-")) else seconds
            if not digits.isdecimal():
                raise ValueError
            seconds = int(seconds)
        except ValueError:
            return "(error) ERR value is not an integer or out of range"

        if not self.data.contains(key):
            return "(integer) 0"
        if seconds <= 0:
            return self._remove(key)

        deadline = monotonic_ns() + seconds * SECOND
        self.deadlines.put(key, deadline)
        self.expirations.push((deadline, key))
        return "(integer) 1"

    def ttl(self, key):
        """키가 없으면 -2, 만료 예약이 없으면 -1, 그 외에는 남은 초를 반환합니다."""
        now = self._remove_expired()
        if not self.data.contains(key):
            return "(integer) -2"

        deadline = self.deadlines.get(key)
        if deadline is None:
            return "(integer) -1"

        # 1초 미만의 부분을 버리므로 만료 직전에는 0초로 표시됩니다.
        remaining = (deadline - now) // SECOND
        return f"(integer) {remaining}"
