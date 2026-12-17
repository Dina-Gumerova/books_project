"""Установка зависимостей и запуск из Visual Studio или Проводника."""
import os
import subprocess
import sys
import webbrowser
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIServer, make_server

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


class Server(ThreadingMixIn, WSGIServer):
    daemon_threads = True


def launch():
    if not python.exists():
        subprocess.check_call([sys.executable, "-m", "venv", ".venv"])
    if Path(sys.prefix).resolve() != python.parent.parent.resolve():
        return subprocess.call([str(python), str(ROOT / "start.py"), *sys.argv[1:]])

    req = Path("requirements.txt")
    marker = ROOT / ".venv" / "installed.txt"
    if not marker.exists() or marker.read_bytes() != req.read_bytes():
        subprocess.check_call([str(python), "-m", "pip", "install", "-r", str(req)])
        marker.write_bytes(req.read_bytes())

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from config.wsgi import application
    from django.core.management import call_command

    call_command("migrate", interactive=False, verbosity=0)
    if "--prepare" in sys.argv:
        return
    with make_server("127.0.0.1", 0, application, Server) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url, flush=True)
        webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    try:
        sys.exit(launch())
    except KeyboardInterrupt:
        pass
