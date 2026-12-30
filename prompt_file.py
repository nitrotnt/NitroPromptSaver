"""Формат на файла: всеки промпт завършва с отделен ред ===NITRO_END===.

Така промптът може да е на колкото си иска реда (и с празни редове).
Файл без нито един такъв ред се чете по стария начин: един ред = един промпт.
"""
import os
import re
import shutil
import tempfile

END = "===NITRO_END==="
DEFAULT_NAME = "nitro_prompts.txt"
# ред от промпта, който изглежда като маркера, се записва с една "\" отпред
_ESCAPABLE = re.compile(r"^\\*" + re.escape(END) + r"$")


def resolve_path(file_path):
    path = (file_path or "").strip()
    # махаме само ограждащите кавички ("Copy as path" в Windows)
    if len(path) >= 2 and path[0] == path[-1] and path[0] in "\"'":
        path = path[1:-1].strip()
    path = os.path.expanduser(path or DEFAULT_NAME)
    if not os.path.isabs(path):
        try:
            import folder_paths
            base = folder_paths.get_output_directory()
        except ImportError:
            base = os.getcwd()
        path = os.path.join(base, path)
    if os.path.isdir(path) or path.endswith(("/", "\\")):
        path = os.path.join(path, DEFAULT_NAME)
    return os.path.normpath(path)


def _read_text(path):
    """Връща (текст, беше_ли_utf8)."""
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return f.read(), True
    except UnicodeDecodeError:
        pass
    with open(path, "rb") as f:
        raw = f.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):  # "Unicode" от Notepad
        text = raw.decode("utf-16")
    else:  # стари кирилски ANSI файлове
        text = raw.decode("cp1251", errors="replace")
        print(f"[NitroPromptSaver] {path} не е UTF-8, чета го като Windows-1251")
    return text.replace("\r\n", "\n").replace("\r", "\n"), False


def parse(text):
    # split("\n"), а не splitlines(): второто реже и по U+2028 и подобни
    lines = text.split("\n")
    if END not in lines:
        return [line for line in lines if line.strip()]

    prompts, block = [], []
    for line in lines:
        if line == END:
            prompts.append("\n".join(block))
            block = []
        else:
            block.append(line[1:] if _ESCAPABLE.match(line) else line)
    tail = "\n".join(block).strip("\n")  # дописано на ръка без маркер
    if tail.strip():
        prompts.append(tail)
    return [p for p in prompts if p.strip()]


def serialize(prompts):
    out = []
    for prompt in prompts:
        for line in prompt.split("\n"):
            out.append("\\" + line if _ESCAPABLE.match(line) else line)
        out.append(END)
    return "\n".join(out) + "\n"


def load(file_path):
    path = resolve_path(file_path)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"[NitroPromptSaver] Файлът не съществува: {path}")
    prompts = parse(_read_text(path)[0])
    if not prompts:
        raise ValueError(f"[NitroPromptSaver] Във файла няма промптове: {path}")
    return prompts


def append(file_path, prompt, skip_duplicate=True):
    path = resolve_path(file_path)
    prompt = str(prompt).replace("\r\n", "\n").replace("\r", "\n")
    if not prompt.strip():
        raise ValueError("[NitroPromptSaver] Промптът е празен, няма какво да запиша")

    parent = os.path.dirname(path)
    os.makedirs(parent, exist_ok=True)

    prompts = []
    if os.path.exists(path):
        text, was_utf8 = _read_text(path)
        prompts = parse(text)
        # преди да преобразуваме чужд файл, пазим копие
        converting = bool(text.strip()) and (not was_utf8 or END not in text.split("\n"))
        if converting and not os.path.exists(path + ".bak"):
            shutil.copy2(path, path + ".bak")

    if skip_duplicate and prompts and prompts[-1] == prompt:
        return path
    prompts.append(prompt)

    # запис през временен файл, за да не остане файлът наполовина
    fd, tmp = tempfile.mkstemp(dir=parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(serialize(prompts))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    print(f"[NitroPromptSaver] Записан промпт №{len(prompts)} в {path}")
    return path
