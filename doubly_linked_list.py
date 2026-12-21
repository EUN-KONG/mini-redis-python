class Node:
    """데이터와 앞뒤 이웃을 기억하는 리스트의 한 칸입니다."""

    def __init__(self, data):
        self.data = data
        self.prev = None
        self.next = None


class DoublyLinkedList:
    """맨 앞과 맨 뒤를 기억해 리스트 전체를 훑지 않고 연결을 바꿉니다."""

    def __init__(self):
        self.head = None
        self.tail = None

    def _link_front(self, node):
        """새 노드나 이동할 노드를 맨 앞에 연결합니다."""
        node.next = self.head
        if self.head is None:
            self.tail = node  # 첫 노드는 맨 앞이자 맨 뒤입니다.
        else:
            self.head.prev = node
        self.head = node

    def insert_front(self, data):
        """맨 앞에 추가하고 나중에 바로 이동하거나 삭제할 수 있도록 노드를 돌려줍니다."""
        node = Node(data)
        self._link_front(node)
        return node

    def insert_back(self, data):
        """맨 뒤에 새 노드를 추가합니다."""
        node = Node(data)
        node.prev = self.tail
        if self.tail is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        return node

    def remove_node(self, node):
        """이 리스트에 속한 노드를 빼고 양쪽 이웃을 서로 연결합니다."""
        if node.prev is None:
            self.head = node.next  # 맨 앞을 빼면 다음 노드가 맨 앞이 됩니다.
        else:
            node.prev.next = node.next

        if node.next is None:
            self.tail = node.prev  # 맨 뒤를 빼면 이전 노드가 맨 뒤가 됩니다.
        else:
            node.next.prev = node.prev

        node.prev = node.next = None
        return node.data

    def remove_front(self):
        """맨 앞의 데이터를 꺼냅니다. 비어 있으면 None을 돌려줍니다."""
        if self.head is not None:
            return self.remove_node(self.head)

    def remove_back(self):
        """맨 뒤의 데이터를 꺼냅니다. 비어 있으면 None을 돌려줍니다."""
        if self.tail is not None:
            return self.remove_node(self.tail)

    def move_to_front(self, node):
        """이 리스트에 있는 노드를 그대로 맨 앞으로 옮깁니다."""
        if node is not self.head:
            self.remove_node(node)
            self._link_front(node)
