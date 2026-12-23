import os
import socket
import subprocess
import sys

import pytest

PROGRAM = """
import sys
from raio import Node, run, task

class Greeter(Node):
    @task
    async def greet(self):
        print("hello", file=sys.{stream})
        print("hello", "world", file=sys.{stream})

run(Greeter())
"""


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
@pytest.mark.parametrize("unbuffered", ["", "1"])
def test_a_node_prints_each_line_in_one_write(stream, unbuffered):
    # A datagram socket keeps each write apart, where a pipe joins them.
    receiver, sender = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    with receiver, sender:
        subprocess.run(
            [sys.executable, "-c", PROGRAM.format(stream=stream)],
            env={**os.environ, "PYTHONUNBUFFERED": unbuffered},
            check=True,
            timeout=60,
            **{stream: sender},
        )
        receiver.setblocking(False)
        writes = []
        while True:
            try:
                writes.append(receiver.recv(1024).decode())
            except BlockingIOError:
                break
    assert writes == ["hello\n", "hello world\n"]
