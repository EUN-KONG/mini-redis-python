import unittest

from doubly_linked_list import DoublyLinkedList


class ListTest(unittest.TestCase):
    def setUp(self):
        # 각 테스트는 빈 리스트에서 시작합니다.
        self.items = DoublyLinkedList()

    def check_order(self, *nodes):
        # 앞에서 뒤로, 뒤에서 앞으로 모두 올바르게 연결됐는지 확인합니다.
        current = self.items.head
        for node in nodes:
            self.assertIs(current, node)
            current = current.next
        self.assertIsNone(current)

        current = self.items.tail
        for node in reversed(nodes):
            self.assertIs(current, node)
            current = current.prev
        self.assertIsNone(current)

    def test_empty(self):
        self.assertIsNone(self.items.remove_front())
        self.assertIsNone(self.items.remove_back())
        self.check_order()

    def test_both_ends(self):
        # 양쪽에 추가한 뒤 마지막 하나까지 꺼냅니다.
        b = self.items.insert_front("B")
        a = self.items.insert_front("A")
        c = self.items.insert_back("C")
        self.check_order(a, b, c)
        self.assertEqual(self.items.remove_front(), "A")
        self.check_order(b, c)
        self.assertEqual(self.items.remove_back(), "C")
        self.check_order(b)
        self.assertEqual(self.items.remove_back(), "B")
        self.check_order()

    def test_remove_middle(self):
        a = self.items.insert_back("A")
        b = self.items.insert_back("B")
        c = self.items.insert_back("C")
        self.assertEqual(self.items.remove_node(b), "B")
        self.check_order(a, c)
        self.assertIsNone(b.prev)
        self.assertIsNone(b.next)

    def test_move_to_front(self):
        # 중간, 맨 앞, 맨 뒤 노드를 차례로 옮깁니다.
        a = self.items.insert_back("A")
        b = self.items.insert_back("B")
        c = self.items.insert_back("C")
        self.items.move_to_front(b)
        self.check_order(b, a, c)
        self.items.move_to_front(b)
        self.check_order(b, a, c)
        self.items.move_to_front(c)
        self.check_order(c, b, a)
