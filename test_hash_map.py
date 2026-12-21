import unittest

from hash_map import HashMap


class HashMapTest(unittest.TestCase):
    def setUp(self):
        self.table = HashMap()

    def test_empty(self):
        # 빈 해시맵에서 조회하거나 삭제해도 오류가 없어야 합니다.
        self.assertIsNone(self.table.get("없는 키"))
        self.assertFalse(self.table.contains("없는 키"))
        self.assertFalse(self.table.remove("없는 키"))
        self.assertEqual(self.table.size(), 0)
        self.assertEqual(tuple(self.table.keys()), ())

    def test_overwrite(self):
        # 같은 키를 다시 저장해도 키 개수는 그대로입니다.
        self.table.put("이름", "은빈")
        self.table.put("이름", "민지")
        self.assertEqual(self.table.get("이름"), "민지")
        self.assertTrue(self.table.contains("이름"))
        self.assertEqual(self.table.size(), 1)

    def test_collision(self):
        # 버킷이 8개일 때 세 글자는 모두 같은 칸에 들어갑니다.
        for key in ("a", "i", "q"):
            self.assertEqual(self.table._hash(key), self.table._hash("a"))
            self.table.put(key, key.upper())
        self.assertTrue(self.table.remove("i"))
        self.assertFalse(self.table.contains("i"))
        self.assertEqual(self.table.get("a"), "A")
        self.assertEqual(self.table.get("q"), "Q")
        self.assertEqual(self.table.size(), 2)

    def test_resize(self):
        # 6/8일 때는 유지하고 7/8이 되면 두 배로 늘립니다.
        for i in range(6):
            self.table.put(str(i), i)
        self.table.put("0", 0)
        self.assertEqual(len(self.table._buckets), 8)
        self.table.put("6", 6)
        self.assertEqual(len(self.table._buckets), 16)

        # 여러 번 확장한 뒤에도 모든 키와 값이 남아 있어야 합니다.
        for i in range(7, 100):
            self.table.put(str(i), i)
        self.assertEqual(self.table.size(), 100)
        self.assertEqual(sorted(int(k) for k in self.table.keys()), list(range(100)))
        for i in range(100):
            self.assertEqual(self.table.get(str(i)), i)
