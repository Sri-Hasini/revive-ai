"""One-command local launcher: py start.py (Python + Node.js required)."""
from pathlib import Path
import subprocess,sys,shutil,signal,os
ROOT=Path(__file__).resolve().parent

def cmd(args,cwd=None):
    print('Running:', ' '.join(map(str,args)),flush=True)
    subprocess.check_call(args,cwd=cwd or ROOT)

def main():
    if sys.version_info < (3,10):raise SystemExit('Python 3.10+ required.')
    if not shutil.which('npm'):raise SystemExit('Node.js and npm required. Install Node 22+ (Vite 8).')
    if not (ROOT/'.env').exists():shutil.copyfile(ROOT/'.env.example',ROOT/'.env')
    try:
        import fastapi,uvicorn,PIL,reportlab,email_validator,dotenv,requests,google.genai
    except ImportError:
        print('Installing Python backend dependencies (internet required)…')
        cmd([sys.executable,'-m','pip','install','-r',str(ROOT/'backend'/'requirements.txt')])
    # On first run install matching frontend package lock dependencies.
    if not (ROOT/'frontend'/'node_modules'/'vite').exists() or not (ROOT/'frontend'/'node_modules'/'espeak-ng'/'dist'/'espeak-ng.wasm').exists():
        print('Installing React dependencies (internet required)…')
        cmd(['npm.cmd' if os.name == 'nt' else 'npm', 'ci'], cwd=ROOT/'frontend')
    cmd([sys.executable,'-m','backend.seed_demo'])
    backend=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000'],cwd=ROOT)
    npm='npm.cmd' if os.name=='nt' else 'npm'
    frontend=subprocess.Popen([npm,'run','dev'],cwd=ROOT/'frontend')
    print('\nFRONTEND http://localhost:5173 | API http://127.0.0.1:8000/docs')
    print('Sandbox login: user@example.com / DemoPass123!')
    print('Stop with Ctrl+C. Do not use demo credentials in production.\n',flush=True)
    import time
    try:
        while frontend.poll() is None and backend.poll() is None:
            time.sleep(1)
    except KeyboardInterrupt:
        print('Stopping development servers…')
    finally:
        frontend.terminate();backend.terminate()
        try:frontend.wait(timeout=4)
        except subprocess.TimeoutExpired:frontend.kill()
        try:backend.wait(timeout=4)
        except subprocess.TimeoutExpired:backend.kill()

if __name__=='__main__':main()
