"""Listen for HL7 over MLLP (<VT> message <FS><CR>) and answer each message with its ACK."""
import socketserver

from django.core.management.base import BaseCommand, CommandError

from addons.laboratory_analyzers import parsers
from addons.laboratory_analyzers.models import Analyzer
from addons.laboratory_analyzers.services import ingest


class Command(BaseCommand):
    help = "Receive the HL7 messages of one analyser over MLLP (TCP)."

    def add_arguments(self, parser):
        parser.add_argument("--analyzer", type=int, required=True)
        parser.add_argument("--host", default="0.0.0.0")
        parser.add_argument("--port", type=int, default=2575)

    def handle(self, *args, **o):
        a = Analyzer.objects.filter(pk=o["analyzer"], protocol="hl7").first()
        if a is None:
            raise CommandError("Automate HL7 introuvable.")

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                buf = b""
                while chunk := self.request.recv(65536):
                    buf += chunk
                    while b"\x1c\r" in buf:
                        frame, buf = buf.split(b"\x1c\r", 1)
                        text = frame.lstrip(b"\x0b").decode("utf-8", "replace")
                        try:
                            m, header = ingest(Analyzer.objects.get(pk=a.pk), text, channel="mllp")
                            reply = parsers.ack(header, m.status != "error", "; ".join(m.problems))
                        except Exception as e:  # noqa: BLE001 - the analyser must always get an answer
                            reply = parsers.ack({}, False, str(e))
                        self.request.sendall(b"\x0b" + reply.encode() + b"\x1c\r")

        self.stdout.write(f"MLLP : {a.name} sur {o['host']}:{o['port']}")
        with socketserver.ThreadingTCPServer((o["host"], o["port"]), Handler) as srv:
            srv.serve_forever()
