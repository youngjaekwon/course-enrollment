import socket
import socketserver
import threading
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from pytest_django.fixtures import Settings


@pytest.fixture
def unreachable_mail_server(settings: Settings) -> None:
    with socket.socket() as closed_port:
        closed_port.bind(("127.0.0.1", 0))
        port = closed_port.getsockname()[1]
    settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    settings.EMAIL_HOST = "127.0.0.1"
    settings.EMAIL_PORT = port


@pytest.fixture
def start_refusing_mail_server(settings: Settings) -> Iterator[Callable[[int], list[str]]]:
    servers: list[socketserver.ThreadingTCPServer] = []

    def start(code: int) -> list[str]:
        refused: list[str] = []

        class RefuseRecipients(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                self.wfile.write(b"220 ready\r\n")
                for line in self.rfile:
                    command, _, recipient = line.decode().strip().partition(":")
                    if command.upper() == "RCPT TO":
                        refused.append(recipient)
                        reply = f"{code} 5.1.1 {recipient}: Recipient address rejected"
                        self.wfile.write(f"{reply}\r\n".encode())
                    elif command.upper() == "QUIT":
                        self.wfile.write(b"221 bye\r\n")
                        return
                    else:
                        self.wfile.write(b"250 ok\r\n")

        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), RefuseRecipients)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        settings.EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
        settings.EMAIL_HOST = "127.0.0.1"
        settings.EMAIL_PORT = server.server_address[1]
        return refused

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()
