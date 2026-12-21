import subprocess
import sys
import unittest

from main import parse_command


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
