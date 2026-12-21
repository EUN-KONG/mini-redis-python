import shlex

from mini_redis import MiniRedis


def parse_command(line):
    """따옴표 안의 공백은 유지하고 명령어만 대문자로 바꿉니다."""
    parts = shlex.split(line)
    if not parts:
        return "", []
    return parts[0].upper(), parts[1:]


def wrong_arguments(command):
    """인자 개수가 맞지 않을 때 공통으로 사용할 오류 문구입니다."""
    return f"(error) ERR wrong number of arguments for '{command}' command"


def main():
    """종료 명령이 들어올 때까지 한 줄씩 읽고 결과를 출력합니다."""
    # 입력을 반복해도 같은 저장소를 사용합니다.
    db = MiniRedis()
    while True:
        try:
            line = input("mini-redis> ")
        except EOFError:
            break  # 입력이 끝나면 프로그램도 종료합니다.

        if not line.strip():
            continue

        try:
            command, args = parse_command(line)
        except ValueError:
            # 따옴표를 닫지 않아도 다음 명령을 받을 수 있게 합니다.
            print("(error) ERR invalid command syntax")
            continue

        if command in ("EXIT", "QUIT"):
            if args:
                print(wrong_arguments(command))
            else:
                break
        elif command == "SET":
            if len(args) != 2:
                print(wrong_arguments(command))
            else:
                print(db.set(*args))
        elif command == "GET":
            if len(args) != 1:
                print(wrong_arguments(command))
            else:
                print(db.get(args[0]))
        elif command == "DEL":
            if len(args) != 1:
                print(wrong_arguments(command))
            else:
                print(db.delete(args[0]))
        elif command == "EXISTS":
            if len(args) != 1:
                print(wrong_arguments(command))
            else:
                print(db.exists(args[0]))
        elif command == "DBSIZE":
            if args:
                print(wrong_arguments(command))
            else:
                print(db.dbsize())
        elif command == "KEYS":
            if args:
                print(wrong_arguments(command))
            else:
                print(db.keys())
        elif command == "EXPIRE":
            if len(args) != 2:
                print(wrong_arguments(command))
            else:
                print(db.expire(*args))
        elif command == "TTL":
            if len(args) != 1:
                print(wrong_arguments(command))
            else:
                print(db.ttl(args[0]))
        elif command == "CONFIG":
            if len(args) != 3:
                print(wrong_arguments(command))
            elif args[0].upper() == "SET" and args[1].lower() == "maxmemory":
                print(db.set_maxmemory(args[2]))
            else:
                print("(error) ERR unknown CONFIG option")
        elif command == "INFO":
            if len(args) != 1:
                print(wrong_arguments(command))
            elif args[0].lower() == "memory":
                print(db.info_memory())
            else:
                print("(error) ERR unknown INFO section")
        else:
            print(f"(error) ERR unknown command '{command}'")


if __name__ == "__main__":
    main()
