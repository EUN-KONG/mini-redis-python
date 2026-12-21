import subprocess
import sys
import unittest
from unittest.mock import patch

from main import parse_command
from mini_redis import MiniRedis


def run_cli(commands):
    """터미널에 입력하듯 명령을 보내고 출력 결과를 받습니다."""
    return subprocess.run(
        [sys.executable, "-B", "main.py"],
        input=commands, text=True, capture_output=True, check=True, timeout=5
    ).stdout


class CliTest(unittest.TestCase):
    def test_parse(self):
        # 명령어와 달리 키와 값의 대소문자는 유지합니다.
        self.assertEqual(parse_command('set Name "Alice Kim"'), ("SET", ["Name", "Alice Kim"]))
        self.assertEqual(parse_command("SET Name Alice"), ("SET", ["Name", "Alice"]))

    def test_exit(self):
        # 종료한 뒤의 입력은 실행되지 않아야 합니다.
        for command in ("exit", "QuIt"):
            self.assertEqual(run_cli(command + "\nHELLO\n"), "mini-redis> ")

    def test_errors(self):
        # 오류가 나도 다음 줄을 계속 읽는지 확인합니다.
        output = run_cli('HELLO\nEXIT extra\n"oops\nquit\n')
        self.assertEqual(output, (
            "mini-redis> (error) ERR unknown command 'HELLO'\n"
            "mini-redis> (error) ERR wrong number of arguments for 'EXIT' command\n"
            "mini-redis> (error) ERR invalid command syntax\n"
            "mini-redis> "
        ))

    def test_blank_and_eof(self):
        self.assertEqual(run_cli("  \n"), "mini-redis> mini-redis> ")

    def test_set_command(self):
        # 인자가 부족하거나 많아도 다음 명령을 계속 처리합니다.
        output = run_cli('SET name\nSET name a b\nset name "Alice Kim"\nquit\n')
        error = "mini-redis> (error) ERR wrong number of arguments for 'SET' command\n"
        self.assertEqual(output, error * 2 + "mini-redis> OK\nmini-redis> ")


class SetTest(unittest.TestCase):
    def test_store(self):
        db = MiniRedis()
        self.assertEqual(db.set("이름", "김 은빈"), "OK")
        self.assertEqual(db.data.get("이름").data, ("이름", "김 은빈"))
        self.assertEqual(db.data.size(), 1)

    def test_overwrite(self):
        # 먼저 저장한 키를 덮어쓰면 같은 노드가 맨 앞으로 이동합니다.
        db = MiniRedis()
        db.set("a", "1")
        first = db.data.get("a")
        db.set("b", "2")
        self.assertIs(db.lru.tail, first)
        self.assertEqual(db.set("a", "3"), "OK")
        self.assertEqual(db.data.size(), 2)
        self.assertEqual(db.data.get("a").data, ("a", "3"))
        self.assertIs(db.lru.head, first)
        self.assertIs(first.next, db.lru.tail)
        self.assertIs(db.lru.tail, db.data.get("b"))


class GetTest(unittest.TestCase):
    def test_get_command(self):
        # 공백이 있는 한글 값과 없는 키의 출력 형식을 확인합니다.
        output = run_cli('SET name "김 은빈"\nget name\nGET missing\nquit\n')
        self.assertEqual(output, 'mini-redis> OK\nmini-redis> "김 은빈"\n'
                                 'mini-redis> (nil)\nmini-redis> ')

    def test_get_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'GET' command\n"
        self.assertEqual(run_cli("GET\nGET a b\nquit\n"), error * 2 + "mini-redis> ")

    def test_get_lru(self):
        # 조회 실패 시 순서를 유지하고 성공 시에만 맨 앞으로 옮깁니다.
        db = MiniRedis()
        db.set("a", "")
        db.set("b", "2")
        self.assertEqual(db.get("missing"), "(nil)")
        self.assertIs(db.lru.head, db.data.get("b"))
        self.assertEqual(db.get("a"), '""')
        self.assertIs(db.lru.head, db.data.get("a"))
        self.assertIs(db.lru.tail, db.data.get("b"))


class DeleteTest(unittest.TestCase):
    def test_delete_command(self):
        # 삭제한 키는 조회할 수 없고 다시 삭제하면 0이 나옵니다.
        output = run_cli("SET a 1\ndel a\nGET a\nDEL a\nquit\n")
        self.assertEqual(output, (
            "mini-redis> OK\nmini-redis> (integer) 1\n"
            "mini-redis> (nil)\nmini-redis> (integer) 0\nmini-redis> "
        ))

    def test_delete_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'DEL' command\n"
        self.assertEqual(run_cli("DEL\nDEL a b\nquit\n"), error * 2 + "mini-redis> ")

    def test_delete_lru(self):
        # 중간 키를 지워도 나머지 키의 사용 순서가 유지되어야 합니다.
        db = MiniRedis()
        for key in ("a", "b", "c"):
            db.set(key, "1")
        db.delete("b")
        self.assertFalse(db.data.contains("b"))
        self.assertEqual(db.data.size(), 2)
        self.assertIs(db.lru.head, db.data.get("c"))
        self.assertIs(db.lru.tail, db.data.get("a"))
        self.assertIs(db.lru.head.next, db.lru.tail)
        self.assertIs(db.lru.tail.prev, db.lru.head)
        db.delete("a")
        db.delete("c")
        self.assertIsNone(db.lru.head)
        self.assertIsNone(db.lru.tail)


class ExistsTest(unittest.TestCase):
    def test_exists_command(self):
        # 빈 문자열도 저장된 값이므로 삭제하기 전에는 1이 나옵니다.
        output = run_cli('SET name ""\nexists name\nDEL name\nEXISTS name\nquit\n')
        self.assertEqual(output, (
            "mini-redis> OK\nmini-redis> (integer) 1\n"
            "mini-redis> (integer) 1\nmini-redis> (integer) 0\nmini-redis> "
        ))

    def test_exists_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'EXISTS' command\n"
        self.assertEqual(run_cli("EXISTS\nEXISTS a b\nquit\n"), error * 2 + "mini-redis> ")

    def test_exists_preserves_lru(self):
        # 존재 여부만 확인하면 최근 사용 순서는 그대로입니다.
        db = MiniRedis()
        db.set("a", "1")
        db.set("b", "2")
        self.assertEqual(db.exists("a"), "(integer) 1")
        self.assertEqual(db.exists("missing"), "(integer) 0")
        self.assertIs(db.lru.head, db.data.get("b"))
        self.assertIs(db.lru.tail, db.data.get("a"))


class DbsizeTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(run_cli("dbsize\nquit\n"), "mini-redis> (integer) 0\nmini-redis> ")

    def test_key_count(self):
        # 같은 키를 덮어쓰면 개수가 그대로이고, 삭제하면 하나 줄어듭니다.
        db = MiniRedis()
        db.set("a", "1")
        db.set("b", "2")
        self.assertEqual(db.dbsize(), "(integer) 2")
        db.set("a", "3")
        self.assertEqual(db.dbsize(), "(integer) 2")
        db.delete("a")
        self.assertEqual(db.dbsize(), "(integer) 1")

    def test_dbsize_arguments(self):
        # DBSIZE는 키를 따로 입력받지 않습니다.
        error = "mini-redis> (error) ERR wrong number of arguments for 'DBSIZE' command\n"
        self.assertEqual(run_cli("DBSIZE a\nquit\n"), error + "mini-redis> ")


class KeysTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(run_cli("keys\nquit\n"), "mini-redis> (empty array)\nmini-redis> ")

    def test_key_list(self):
        # 덮어쓴 키는 한 번만 나오고 삭제한 키는 빠져야 합니다.
        db = MiniRedis()
        db.set("이름", "Alice")
        db.set("a", "1")
        db.set("i", "2")
        db.set("a", "3")
        db.delete("i")
        lines = db.keys().splitlines()
        # 키 순서와 관계없이 번호와 키 이름을 확인합니다.
        self.assertEqual([line[:3] for line in lines], ["1. ", "2. "])
        self.assertEqual(sorted(line[3:] for line in lines), ['"a"', '"이름"'])

    def test_keys_arguments(self):
        # 과제에서 패턴 검색은 제외하므로 인자를 받지 않습니다.
        error = "mini-redis> (error) ERR wrong number of arguments for 'KEYS' command\n"
        self.assertEqual(run_cli("KEYS *\nquit\n"), error + "mini-redis> ")


class MemoryTest(unittest.TestCase):
    def test_info_memory(self):
        # 한글 한 글자는 UTF-8에서 3바이트입니다. 이름은 6, 봄은 3입니다.
        output = run_cli("SET 이름 봄\nSET a 1\ninfo MEMORY\nquit\n")
        self.assertEqual(output, (
            "mini-redis> OK\nmini-redis> OK\nmini-redis> used_memory:11\n"
            "maxmemory:0\nevicted_keys:0\nmini-redis> "
        ))

    def test_overwrite_and_delete(self):
        db = MiniRedis()
        self.assertEqual(db.used_memory, 0)
        db.set("a", "1")
        db.set("a", "한글")
        self.assertEqual(db.used_memory, 7)
        db.set("a", "")
        self.assertEqual(db.used_memory, 1)
        db.delete("a")
        db.delete("a")
        self.assertEqual(db.used_memory, 0)
        # 직접 삭제한 키는 자동 제거 횟수에 포함되지 않습니다.
        self.assertEqual(db.evicted_keys, 0)

    def test_info_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'INFO' command\n"
        output = run_cli("INFO\nINFO memory extra\nINFO other\nquit\n")
        self.assertEqual(output, error * 2 + "mini-redis> (error) ERR unknown INFO section\nmini-redis> ")


class MaxmemoryTest(unittest.TestCase):
    def test_set_and_reset(self):
        # 제한을 설정하고 0으로 되돌린 뒤 각각 조회합니다.
        output = run_cli("config set MAXMEMORY 30\nINFO memory\n"
                         "CONFIG SET maxmemory 0\nINFO memory\nquit\n")
        self.assertEqual(output, (
            "mini-redis> OK\nmini-redis> used_memory:0\nmaxmemory:30\nevicted_keys:0\n"
            "mini-redis> OK\nmini-redis> used_memory:0\nmaxmemory:0\nevicted_keys:0\n"
            "mini-redis> "
        ))

    def test_invalid_limit(self):
        db = MiniRedis()
        db.set_maxmemory("30")
        for value in ("-1", "abc", "1.5", "", "1_0"):
            self.assertEqual(db.set_maxmemory(value),
                             "(error) ERR value is not an integer or out of range")
            self.assertEqual(db.maxmemory, 30)

    def test_config_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'CONFIG' command\n"
        output = run_cli("CONFIG SET maxmemory\nCONFIG SET maxmemory 5 extra\nquit\n")
        self.assertEqual(output, error * 2 + "mini-redis> ")


class EvictionTest(unittest.TestCase):
    def test_recent_read(self):
        # 제한과 같을 때는 유지하고, 초과하면 최근에 읽은 a 대신 b를 지웁니다.
        db = MiniRedis()
        db.set_maxmemory("4")
        db.set("a", "1")
        db.set("b", "2")
        self.assertEqual(db.evicted_keys, 0)
        db.get("a")
        db.set("c", "3")
        self.assertEqual(db.get("b"), "(nil)")
        self.assertEqual(db.get("a"), '"1"')
        self.assertEqual(db.get("c"), '"3"')
        self.assertEqual(db.evicted_keys, 1)
        self.assertEqual(db.used_memory, 4)

    def test_multiple_evictions(self):
        # a를 6바이트로 덮어쓰면 나머지 두 키를 모두 지워야 합니다.
        db = MiniRedis()
        db.set_maxmemory("6")
        for key in ("a", "b", "c"):
            db.set(key, "1")
        self.assertEqual(db.set("a", "12345"), "OK")
        self.assertEqual(db.get("a"), '"12345"')
        self.assertEqual(db.data.size(), 1)
        self.assertEqual(db.used_memory, 6)
        self.assertEqual(db.evicted_keys, 2)
        db.set("d", "4")
        self.assertEqual(db.evicted_keys, 3)

    def test_oversized_entry(self):
        # 한글까지 합쳐 7바이트인 항목은 저장을 거부하고 기존 순서를 지킵니다.
        db = MiniRedis()
        db.set_maxmemory("4")
        db.set("a", "1")
        db.set("b", "2")
        for key in ("a", "c"):
            self.assertEqual(db.set(key, "한글"),
                             "(error) OOM command not allowed when used_memory > 'maxmemory'")
        self.assertIs(db.lru.tail, db.data.get("a"))
        self.assertEqual(db.get("a"), '"1"')
        self.assertEqual(db.get("c"), "(nil)")
        self.assertEqual(db.used_memory, 4)
        self.assertEqual(db.evicted_keys, 0)

    def test_unlimited(self):
        db = MiniRedis()
        db.set_maxmemory("2")
        db.set("a", "1")
        db.set_maxmemory("0")
        self.assertEqual(db.set("b", "한글"), "OK")
        self.assertEqual(db.used_memory, 9)
        self.assertEqual(db.evicted_keys, 0)


class ExpireTest(unittest.TestCase):
    def setUp(self):
        # 실제로 기다리지 않고 원하는 시각에 만료되는지 검사합니다.
        clock = patch("mini_redis.monotonic_ns", return_value=0)
        self.now = clock.start()
        self.addCleanup(clock.stop)
        self.db = MiniRedis()
        self.db.set("a", "1")

    def test_expire_command(self):
        output = run_cli("EXPIRE a 1\nSET a 1\nexpire a 0\nGET a\nquit\n")
        self.assertEqual(output, (
            "mini-redis> (integer) 0\nmini-redis> OK\n"
            "mini-redis> (integer) 1\nmini-redis> (nil)\nmini-redis> "
        ))
        self.assertEqual(self.db.expire("a", "-1"), "(integer) 1")
        self.assertEqual(self.db.dbsize(), "(integer) 0")

    def test_errors(self):
        output = run_cli("EXPIRE a\nEXPIRE a abc\nquit\n")
        self.assertEqual(output, (
            "mini-redis> (error) ERR wrong number of arguments for 'EXPIRE' command\n"
            "mini-redis> (error) ERR value is not an integer or out of range\nmini-redis> "
        ))

    def test_deadline(self):
        self.assertEqual(self.db.expire("a", "1"), "(integer) 1")
        self.now.return_value = 999_999_999
        self.assertEqual(self.db.get("a"), '"1"')
        self.now.return_value = 1_000_000_000
        self.assertEqual(self.db.get("a"), "(nil)")
        self.assertIsNone(self.db.lru.head)
        self.assertEqual(self.db.deadlines.size(), 0)
        self.assertEqual(self.db.used_memory, 0)
        self.assertEqual(self.db.evicted_keys, 0)

    def test_reschedule(self):
        self.db.expire("a", "1")
        self.db.expire("a", "2")
        self.now.return_value = 1_000_000_000
        self.assertEqual(self.db.exists("a"), "(integer) 1")
        self.now.return_value = 2_000_000_000
        self.assertEqual(self.db.keys(), "(empty array)")

    def test_reuse_keys(self):
        # 덮어쓰기와 삭제 후 재저장 모두 이전 예약의 영향을 받지 않습니다.
        self.db.set("b", "2")
        self.db.expire("a", "1")
        self.db.expire("b", "1")
        self.db.delete("b")
        self.db.set("a", "3")
        self.db.set("b", "4")
        self.now.return_value = 1_000_000_000
        self.assertEqual(self.db.dbsize(), "(integer) 2")

    def test_expire_before_eviction(self):
        # 최근 키가 이미 만료됐다면 오래된 키를 자동 제거할 필요가 없습니다.
        self.db.set_maxmemory("4")
        self.db.set("b", "2")
        self.db.expire("b", "1")
        self.now.return_value = 1_000_000_000
        self.db.set("c", "3")
        self.assertEqual(self.db.evicted_keys, 0)
        self.assertEqual(self.db.get("a"), '"1"')
        self.assertEqual(self.db.get("b"), "(nil)")


class TtlTest(unittest.TestCase):
    def test_ttl_command(self):
        output = run_cli("ttl a\nSET a 1\nTTL a\nquit\n")
        self.assertEqual(output, (
            "mini-redis> (integer) -2\nmini-redis> OK\n"
            "mini-redis> (integer) -1\nmini-redis> "
        ))

    def test_ttl_arguments(self):
        error = "mini-redis> (error) ERR wrong number of arguments for 'TTL' command\n"
        self.assertEqual(run_cli("TTL\nTTL a b\nquit\n"), error * 2 + "mini-redis> ")

    @patch("mini_redis.monotonic_ns", return_value=0)
    def test_countdown(self, clock):
        # 1초 미만이 남은 상태와 실제 만료된 상태를 구분합니다.
        db = MiniRedis()
        db.set("a", "1")
        db.expire("a", "3")
        db.set("b", "2")
        self.assertEqual(db.ttl("a"), "(integer) 3")
        clock.return_value = 100_000_000
        self.assertEqual(db.ttl("a"), "(integer) 2")
        clock.return_value = 2_999_999_999
        self.assertEqual(db.ttl("a"), "(integer) 0")
        self.assertIs(db.lru.head, db.data.get("b"))
        clock.return_value = 3_000_000_000
        self.assertEqual(db.ttl("a"), "(integer) -2")
        self.assertEqual(db.used_memory, 2)

    def test_ttl_reset(self):
        # 덮어쓰기, 삭제, 메모리 부족으로 제거된 키의 만료 기록을 확인합니다.
        db = MiniRedis()
        db.set("a", "1")
        db.expire("a", "60")
        db.set("a", "2")
        self.assertEqual(db.ttl("a"), "(integer) -1")
        db.expire("a", "60")
        db.delete("a")
        self.assertEqual(db.ttl("a"), "(integer) -2")
        db.set_maxmemory("2")
        db.set("a", "1")
        db.expire("a", "60")
        db.set("b", "2")
        self.assertEqual(db.ttl("a"), "(integer) -2")
        self.assertEqual(db.deadlines.size(), 0)
