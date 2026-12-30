import os
import random

from . import prompt_file

PATH_INPUT = ("STRING", {"default": prompt_file.DEFAULT_NAME, "multiline": False,
                         "tooltip": "Пълен път, или име на файл в папка output на ComfyUI"})


def _file_stamp(file_path):
    try:
        stat = os.stat(prompt_file.resolve_path(file_path))
        return f"{stat.st_mtime_ns}:{stat.st_size}"
    except OSError:
        return "missing"


class NitroPromptSaver:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "file_path": PATH_INPUT,
                "mode": ("BOOLEAN", {"default": True, "label_on": "ЗАПИС", "label_off": "ЧЕТЕНЕ"}),
                "skip_duplicate": ("BOOLEAN", {"default": True, "label_on": "да", "label_off": "не"}),
            },
            "optional": {
                # lazy: в режим ЧЕТЕНЕ генераторът на промпта изобщо не се изпълнява
                "prompt": ("STRING", {"multiline": True, "default": "", "lazy": True}),
                "loaded_prompt": ("STRING", {"forceInput": True, "lazy": True}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "run"
    CATEGORY = "NitroPromptSaver"
    OUTPUT_NODE = True

    def check_lazy_status(self, file_path, mode, skip_duplicate, **inputs):
        # несвързаните входове липсват в inputs; свързаните, но неизчислени, са None
        name = "prompt" if mode else "loaded_prompt"
        return [name] if name in inputs and inputs[name] is None else []

    @classmethod
    def IS_CHANGED(cls, file_path, mode, **kwargs):
        return "write" if mode else _file_stamp(file_path)

    def run(self, file_path, mode, skip_duplicate, prompt=None, loaded_prompt=None):
        if mode:
            prompt_file.append(file_path, prompt or "", skip_duplicate)
            result = prompt
        elif loaded_prompt is not None:
            result = loaded_prompt
        else:  # няма свързан Loader: взимаме последния записан
            result = prompt_file.load(file_path)[-1]
        return {"ui": {"text": [result]}, "result": (result,)}


class NitroPromptLoader:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "file_path": PATH_INPUT,
                "select": (["по номер", "последен", "случаен"],),
                "index": ("INT", {"default": 1, "min": 1, "max": 1000000,
                                  "control_after_generate": True}),
            }
        }

    RETURN_TYPES = ("STRING", "INT")
    RETURN_NAMES = ("prompt", "count")
    FUNCTION = "run"
    CATEGORY = "NitroPromptSaver"

    @classmethod
    def IS_CHANGED(cls, file_path, select, index):
        if select == "случаен":
            return float("nan")  # нов избор при всяко пускане
        return f"{_file_stamp(file_path)}:{select}:{index}"

    def run(self, file_path, select, index):
        prompts = prompt_file.load(file_path)
        if select == "последен":
            prompt = prompts[-1]
        elif select == "случаен":
            prompt = random.choice(prompts)
        else:  # след последния започва отначало
            prompt = prompts[(index - 1) % len(prompts)]
        return (prompt, len(prompts))


NODE_CLASS_MAPPINGS = {
    "NitroPromptSaver": NitroPromptSaver,
    "NitroPromptLoader": NitroPromptLoader,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "NitroPromptSaver": "Nitro Prompt Saver",
    "NitroPromptLoader": "Nitro Prompt Loader",
}
