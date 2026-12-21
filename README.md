# Mini Redis Python

파이썬으로 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현한 터미널용 키-값 저장소입니다.
문자열을 저장하고 조회하면서 메모리 제한과 만료 시간이 데이터에 어떤 영향을 주는지 확인할 수 있습니다.

## 실행 방법

Python 3.8 이상이 필요합니다. 외부 라이브러리는 설치할 필요가 없습니다.

저장소를 처음 내려받을 때만 아래 두 명령을 실행합니다.

```bash
git clone https://github.com/EUN-KONG/mini-redis-python.git
cd mini-redis-python
```

프로젝트 폴더에서 프로그램을 실행합니다.

```bash
python3 -B main.py
```

`mini-redis>`가 나타나면 명령어를 입력합니다. 공백이 있는 값은 큰따옴표로 감쌉니다.
`exit` 또는 `quit`으로 종료하면 메모리에 저장한 데이터가 모두 사라집니다.

## 사용 예시

아래 예시는 새로 실행한 상태에서 시작합니다. 메모리를 4바이트로 제한하면
각각 2바이트인 항목 두 개가 들어갑니다. 세 번째 항목을 넣기 직전에 `a`를 조회했으므로
가장 오래 사용하지 않은 `b`가 먼저 삭제됩니다.

```text
mini-redis> CONFIG SET maxmemory 4
OK
mini-redis> SET a 1
OK
mini-redis> SET b 2
OK
mini-redis> GET a
"1"
mini-redis> SET c 3
OK
mini-redis> GET b
(nil)
mini-redis> INFO memory
used_memory:4
maxmemory:4
evicted_keys:1
```

이어서 `c`에 3초의 만료 시간을 설정합니다.

```text
mini-redis> EXPIRE c 3
(integer) 1
```

3초 이상 기다린 뒤 조회하면 다음과 같이 표시됩니다.

```text
mini-redis> GET c
(nil)
mini-redis> TTL c
(integer) -2
```

## 명령어

| 명령어 | 동작 |
| --- | --- |
| `SET key value` | 값을 저장합니다. 기존 키를 덮어쓰면 만료 설정이 해제됩니다. |
| `GET key` | 값을 조회합니다. 키가 없으면 `(nil)`을 반환합니다. |
| `DEL key` | 삭제하면 1, 키가 없으면 0을 반환합니다. |
| `EXISTS key` | 키가 있으면 1, 없으면 0을 반환합니다. |
| `DBSIZE` | 현재 키 개수를 반환합니다. |
| `KEYS` | 전체 키를 출력합니다. 패턴 인자는 받지 않습니다. |
| `CONFIG SET maxmemory bytes` | 메모리 제한을 바이트 단위로 설정합니다. 기본값 0은 무제한입니다. |
| `INFO memory` | 사용량, 제한, 메모리 부족으로 자동 제거된 키의 누적 개수를 출력합니다. |
| `EXPIRE key seconds` | 만료 시간을 초 단위로 설정합니다. 0 이하는 즉시 삭제하며, 없는 키에는 0을 반환합니다. |
| `TTL key` | 남은 초를 내림해 반환합니다. 만료 설정이 없으면 -1, 키가 없으면 -2입니다. |

## 자료구조와 동작 원리

- **해시맵** — [hash_map.py](hash_map.py)에서 키를 저장할 칸을 계산합니다. 같은 칸에 배정된 키들은 연결 리스트로 묶고, 키 개수가 전체 칸 수의 75%를 초과하면 칸 수를 두 배로 늘립니다.
- **이중 연결 리스트** — [doubly_linked_list.py](doubly_linked_list.py)로 최근 사용 순서를 관리합니다. `SET`과 `GET`이 성공하면 해시맵으로 찾은 노드를 맨 앞으로 옮깁니다. 노드의 앞뒤 연결만 바꾸므로 이동은 O(1)입니다.
- **최소 힙** — [min_heap.py](min_heap.py)에 만료 시각과 키를 함께 저장합니다. 가장 빠른 만료 시각이 맨 앞에 있어 전체 키를 검사할 필요가 없습니다. 데이터 관련 명령을 처리하기 전에 만료된 키를 정리하고, 취소되거나 변경된 예약은 건너뜁니다.

[main.py](main.py)는 입력을 해석하고 결과를 출력합니다. [mini_redis.py](mini_redis.py)는 세 자료구조를 이용해 명령을 실행합니다.

### 메모리 계산과 자동 제거

사용량은 각 키와 값의 UTF-8 바이트 수를 모두 더한 값입니다. 예를 들어 `SET 이름 봄`은 키 6바이트와 값 3바이트를 합쳐 9바이트를 사용합니다.

`SET` 후 제한을 넘으면 사용량이 제한 이하가 될 때까지 리스트 맨 뒤에서 가장 오래 사용하지 않은 키부터 제거합니다(LRU). 한 항목만으로 제한을 넘으면 기존 데이터를 유지하고 메모리 부족 오류(OOM)를 반환합니다.

## 테스트

프로젝트 폴더에서 전체 단위 테스트와 터미널 입출력 테스트를 실행합니다.

```bash
python3 -B -m unittest
```

모든 테스트가 통과하면 마지막 줄에 `OK`가 표시됩니다.
