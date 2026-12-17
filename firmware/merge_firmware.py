Import("env")

import os
import subprocess


def _resolve_flash_freq(raw_freq: str) -> str:
    value = str(raw_freq or "").strip().lower()
    if value.startswith("80"):
        return "80m"
    if value.startswith("40"):
        return "40m"
    if value.startswith("26"):
        return "26m"
    if value.startswith("20"):
        return "20m"
    return "40m"


def merge_firmware(source, target, env):
    board = env.BoardConfig()
    python_exe = env.subst("$PYTHONEXE")
    uploader = env.subst("$UPLOADER")

    chip = board.get("build.mcu", "esp32")
    flash_mode = board.get("build.flash_mode", "dio")
    flash_freq = _resolve_flash_freq(env.subst("$BOARD_F_FLASH"))
    flash_size = board.get("upload.flash_size", "4MB")

    firmware_path = target[0].get_path()
    build_dir = env.subst("$BUILD_DIR")
    merged_bin = os.path.join(build_dir, "firmware.merged.bin")

    if uploader.lower().endswith(".py"):
        cmd = [python_exe, uploader]
    else:
        cmd = [uploader]

    cmd.extend([
        "--chip", chip,
        "merge_bin",
        "-o", merged_bin,
        "--flash_mode", flash_mode,
        "--flash_freq", flash_freq,
        "--flash_size", flash_size,
    ])

    for offset, img in env.get("FLASH_EXTRA_IMAGES", []):
        img_path = env.subst(str(img))
        if os.path.exists(img_path):
            cmd.extend([str(offset), img_path])

    app_offset = env.subst("$ESP32_APP_OFFSET") or "0x10000"
    cmd.extend([app_offset, firmware_path])

    print(f"Generating merged Wokwi binary: {merged_bin}")
    subprocess.run(cmd, check=True)


env.AddPostAction("$BUILD_DIR/${PROGNAME}.bin", merge_firmware)
