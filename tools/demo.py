#!/usr/bin/env python3
"""Records demo.gif: types into a real bash in a copy of a project and draws what the terminal shows.

    python3 tools/demo.py PROGRAM MODEL FLASK        FLASK is a folder with Flask's source

Needs pyte, Pillow and ffmpeg."""
import fcntl, os, pty, select, shutil, signal, struct, subprocess, sys, tempfile, termios, time
import pyte
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM, MODEL, FLASK = map(os.path.abspath, sys.argv[1:4])
COLS, ROWS, SIZE, CW, LH, PAD = 80, 17, 18, 11, 25, 22
FONTS = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono"
FONT, BOLD = ImageFont.truetype(FONTS + ".ttf", SIZE), ImageFont.truetype(FONTS + "-Bold.ttf", SIZE)
COLORS = {"red": "#ff5555", "green": "#7ed491", "brown": "#f0c674", "blue": "#7cc7e8", "cyan": "#7cc7e8", "magenta": "#d7a0e8"}
base = tempfile.mkdtemp(prefix="scent-demo-")
app = base + "/flask"
env = {"HOME": base, "PATH": os.path.dirname(PROGRAM) + ":" + os.environ["PATH"], "TERM": "xterm-256color", "LANG": "C.UTF-8", "SCENT_MODEL": MODEL}
screen = pyte.Screen(COLS, ROWS); stream = pyte.ByteStream(screen); frames = []

def draw():
    img = Image.new("RGB", (COLS * CW + 2 * PAD, ROWS * LH + 2 * PAD), "#171614"); d = ImageDraw.Draw(img)
    for y in range(ROWS):
        for x in range(COLS):
            c = screen.buffer[y][x]
            if c.data.strip(): d.text((PAD + x * CW, PAD + y * LH), c.data, font=BOLD if c.bold else FONT, fill="#ffffff" if c.bold and c.fg == "default" else COLORS.get(c.fg, "#cfccc5"))
    if not screen.cursor.hidden: d.rectangle([PAD + screen.cursor.x * CW, PAD + screen.cursor.y * LH + 1, PAD + (screen.cursor.x + 1) * CW - 2, PAD + screen.cursor.y * LH + 21], fill="#cfccc5")
    return img

def read(quiet=0.25, most=6):
    end = time.time() + most
    while time.time() < end and select.select([fd], [], [], quiet)[0]:
        try: stream.feed(os.read(fd, 65536))
        except OSError: break

def hold(seconds): frames.append((draw(), seconds))
def line(text, after):
    for ch in text: os.write(fd, ch.encode()); read(0.03); hold(0.04)
    hold(0.35); os.write(fd, b"\r"); read(); hold(after)

pid = 0
try:
    shutil.copytree(FLASK, app, ignore=shutil.ignore_patterns(".git"))
    open(base + "/rc", "w").write("PS1='\\[\\e[32m\\]$\\[\\e[0m\\] '\nTIMEFORMAT=$'\\e[33mtook %R s\\e[0m'\nbind 'set enable-bracketed-paste off'\n")
    open(base + "/.sudo_as_admin_successful", "w").close()
    pid, fd = pty.fork()
    if pid == 0: os.chdir(app); os.execvpe("bash", ["bash", "--rcfile", base + "/rc", "-i"], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0)); read(0.6); hold(0.8)
    line('scent "how is the session cookie signed" -n 1', 3.2)
    line("clear", 0.2)
    line('time scent "turn an exception into an error page" -n 3 -l 3', 3.4)
    line("clear", 0.2)
    line("echo 'def send_receipt(user, total): mail(user.email, total)' > src/shop.py", 0.8)
    line('time scent "email the customer a receipt" -n 1', 4.5)
    pics = base + "/pics"; os.mkdir(pics)
    with open(pics + "/list", "w") as f:
        for i, (img, s) in enumerate(frames): img.save(f"{pics}/{i}.png"); f.write(f"file '{i}.png'\nduration {s}\n")
        f.write(f"file '{len(frames) - 1}.png'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", pics + "/list", "-vf", "split[a][b];[a]palettegen=max_colors=48[p];[b][p]paletteuse=dither=none", "-fps_mode", "vfr", ROOT + "/demo.gif"], check=True)
    n = [i for i, (_, s) in enumerate(frames) if s >= 0.7]
    sheet = Image.new("RGB", (frames[0][0].width * 2, frames[0][0].height * ((len(n) + 1) // 2)))
    for k, i in enumerate(n): sheet.paste(frames[i][0], ((k % 2) * frames[0][0].width, (k // 2) * frames[0][0].height))
    os.makedirs(ROOT + "/build", exist_ok=True); sheet.save(ROOT + "/build/demo-sheet.png")
    print(f"demo.gif: {os.path.getsize(ROOT + '/demo.gif') // 1024} KB, {sum(s for _, s in frames):.0f} s")
finally:
    if pid: os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0)
    shutil.rmtree(base, ignore_errors=True)
