#!/usr/bin/env python3

import argparse
import json
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "git@github.com:Flowseal/zapret-discord-youtube.git"
CONF_DIR = "/opt/etc/nfqws2"

LISTS = {
    "list-general.txt": "list-general.list",
    "list-google.txt": "list-google.list",
    "list-exclude.txt": "list-exclude.list",
    "ipset-exclude.txt": "ipset-exclude.list",
    "ipset-all.txt": "ipset-all.list",
}
PERSONAL = {
    "list-general-user.txt": "user.list",
    "list-exclude-user.txt": "exclude.list",
    "ipset-exclude-user.txt": "ipset_exclude.list",
}
LUA_SCRIPTS = {"quic-upgrade.lua", "wssize-compensate.lua"}
BASE_LUA = {"blobs.lua", "zapret-lib.lua", "zapret-antidpi.lua"}
PROFILE_ARGS = {
    "--template", "--import", "--name", "--filter-l7", "--filter-tcp", "--filter-udp",
    "--hostlist-domains", "--hostlist-exclude-domains", "--payload", "--lua-desync",
    "--in-range", "--out-range",
}
GLOBAL_ARGS = {"--blob", "--ipcache-hostname", "--ipcache-lifetime"}
BLOB_PARAMS = {"blob", "seqovl_pattern", "pattern"}
BUILTIN_BLOBS = {"fake_default_tls", "fake_default_http", "fake_default_quic"}
LABELS = {
    "Domain-TLS": ("Сайты", "Sites"),
    "Youtube": ("YouTube", "YouTube"),
    "Googlevideo": ("Видео YouTube", "YouTube video"),
    "Domain-Quic": ("QUIC", "QUIC"),
    "Discord-Voice": ("Голос Discord", "Discord voice"),
}


def strategy_name(path):
    match = re.fullmatch(r"general(?: \(([A-Za-z0-9 ]+)\))?", path.stem)
    if not match:
        raise ValueError(f"неизвестное имя стратегии: {path.name}")
    return (match[1] or "general").lower().replace(" ", "-")


def sort_key(path):
    name = strategy_name(path)
    match = re.fullmatch(r"(.+?)(\d+)?", name)
    return name != "general", match[1], int(match[2] or 0)


def read_command(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    text = re.sub(r"\^[ \t]*\n", " ", "\n".join(line for line in lines if line.strip()))
    matches = re.findall(r'^start .*?"%BIN%winws2\.exe"[ \t]+(.+)$', text, re.M)
    if len(matches) != 1:
        raise ValueError("ожидалась одна команда запуска winws2.exe")
    return shlex.split(matches[0])


def split_profiles(args):
    profiles = [[]]
    for arg in args:
        if arg == "--new":
            profiles.append([])
        else:
            profiles[-1].append(arg)
    if not all(profiles):
        raise ValueError("пустой профиль")
    return profiles


def list_args(option, value):
    if not value.startswith("%LISTS%"):
        raise ValueError(f"неизвестный путь списка: {value}")
    name = value.removeprefix("%LISTS%")
    if name not in LISTS and name not in PERSONAL:
        raise ValueError(f"неизвестный список: {name}")
    args = [f"{option}={CONF_DIR}/lists/{(LISTS | PERSONAL)[name]}"]
    if option == "--ipset" and name == "ipset-all.txt":
        args.extend([f"--ipset={CONF_DIR}/lists/ipset.list", "--ipset-ip=0.0.0.0"])
    return args


def adapt_arg(option, value):
    if option == "--name":
        return [f"--name={value.replace(' ', '-')}"]
    if option in {"--hostlist", "--hostlist-exclude", "--ipset", "--ipset-exclude"}:
        return list_args(option, value)
    if option in PROFILE_ARGS or option in GLOBAL_ARGS:
        return [f"{option}={value}"]
    raise ValueError(f"неизвестная опция: {option}")


def describe(profiles):
    ru, en = [], []
    for profile in profiles:
        name = next((arg.removeprefix("--name=") for arg in profile if arg.startswith("--name=")), None)
        if name not in LABELS:
            continue
        actions = []
        for arg in profile:
            if not arg.startswith("--lua-desync="):
                continue
            action, *options = arg.removeprefix("--lua-desync=").split(":")
            if action == "condition":
                continue
            repeats = next((item.removeprefix("repeats=") for item in options if item.startswith("repeats=")), "")
            actions.append(f"{action} ×{repeats}" if repeats else action)
        if actions:
            summary = ", ".join(dict.fromkeys(actions))
            ru.append(f"{LABELS[name][0]} - {summary}")
            en.append(f"{LABELS[name][1]} - {summary}")
    return {"ru": ru, "en": en}


def adapt_strategy(path, blob_files):
    globals_ = []
    profile_args = []
    scripts = set()
    ports = {}
    empty_tcp = False
    timestamp_guard = False
    for arg in read_command(path):
        option, _, value = arg.partition("=")
        if option in {"--wf-tcp-out", "--wf-udp-out"}:
            protocol = option.removeprefix("--wf-").removesuffix("-out").upper()
            fixed_ports = value.removesuffix(f",%GameFilter{protocol}%")
            if protocol in ports or not re.fullmatch(r"\d+(?:-\d+)?(?:,\d+(?:-\d+)?)*", fixed_ports):
                raise ValueError(f"неизвестный список портов: {arg}")
            ports[protocol] = fixed_ports.replace("-", ":")
            continue
        if arg == "--wf-tcp-empty=1":
            empty_tcp = True
            continue
        if option == "--lua-init":
            if value.startswith("@%LUA%"):
                script = value.removeprefix("@%LUA%")
                if script in BASE_LUA:
                    continue
                if script not in LUA_SCRIPTS:
                    raise ValueError(f"неизвестный Lua-файл: {script}")
                scripts.add(script)
                value = f"@{CONF_DIR}/lua/flowseal/{script}"
            elif value != "zero256=string.rep(string.char(0),256)":
                raise ValueError(f"неизвестная инициализация Lua: {value}")
            globals_.append(f"{option}={value}")
            continue
        if option in GLOBAL_ARGS:
            globals_.extend(adapt_arg(option, value))
        else:
            profile_args.append(arg)

    declared_blobs = BUILTIN_BLOBS | {
        option.removeprefix("--blob=").split(":", 1)[0]
        for option in globals_ if option.startswith("--blob=")
    }
    if any(option.startswith("--lua-init=zero256=") for option in globals_):
        declared_blobs.add("zero256")
    profiles = []
    blobs = set()
    for profile in split_profiles(profile_args):
        if any(arg in {"--filter-tcp=%GameFilterTCP%", "--filter-udp=%GameFilterUDP%"} for arg in profile):
            continue
        adapted = []
        local_blobs = set(declared_blobs)
        for arg in profile:
            option, _, value = arg.partition("=")
            if option == "--lua-desync":
                action, *options = value.split(":")
                fields = dict(field.split("=", 1) for field in options if "=" in field)
                if action == "tls_client_hello_clone":
                    local_blobs.add(fields.get("blob", ""))
                for key in BLOB_PARAMS & fields.keys():
                    blob = fields[key]
                    if blob in blob_files:
                        blobs.add(blob)
                    elif blob not in local_blobs and not re.fullmatch(r"0x[0-9a-fA-F]+", blob):
                        raise ValueError(f"неизвестный фейк: {blob}")
                if "tcp_ts" in fields:
                    adapted.append("--lua-desync=condition:iff=cond_tcp_has_ts:instances=1")
                    timestamp_guard = True
            adapted.extend(adapt_arg(option, value))
        profiles.append(adapted)

    if not profiles:
        raise ValueError("в стратегии нет профилей для роутера")
    blobs_to_load = [f"--blob={blob}:@{CONF_DIR}/blobs/{blob_files[blob]}" for blob in sorted(blobs)]
    options = [*blobs_to_load, *globals_, *profiles[0]]
    for profile in profiles[1:]:
        options.extend(["--new", *profile])
    for option in options:
        if not re.fullmatch(r"[-\w=.,:/@<>+()]+", option, re.ASCII):
            raise ValueError(f"опция несовместима с конфигом роутера: {option}")

    if ports.keys() != {"TCP", "UDP"}:
        raise ValueError("отсутствуют порты для перехвата")
    config = f'TCP_PORTS={ports["TCP"]}\nUDP_PORTS={ports["UDP"]}\n'
    config += 'NFQWS_ARGS_CUSTOM="' + "\n".join(options) + '"\n'
    entry = {
        "id": strategy_name(path),
        "title": path.stem,
        "ts": timestamp_guard,
        "approximate": empty_tcp,
        "description": describe(profiles),
    }
    return config, entry, blobs, scripts


def write_files(folder, files, pattern):
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
    for old in folder.glob(pattern):
        if old.name not in files:
            old.unlink()


def generate(source, tag, out, assets):
    blob_files = dict(re.findall(
        r'^\s*(\w+)\s*=\s*"([A-Za-z0-9_]+\.bin)",',
        (source / "lua/blobs.lua").read_text(encoding="utf-8"), re.M,
    ))
    if not blob_files:
        raise ValueError("в blobs.lua не найдены файлы")
    strategies = {}
    index = {"flowseal": tag, "default": "alt11", "strategies": []}
    used_blobs = set()
    used_scripts = set()
    for path in sorted(source.glob("general*.bat"), key=sort_key):
        try:
            config, entry, blobs, scripts = adapt_strategy(path, blob_files)
        except ValueError as error:
            raise ValueError(f"{path.name}: {error}") from error
        filename = f"{entry['id']}.conf"
        if filename in strategies:
            raise ValueError(f"повторяющееся имя стратегии: {filename}")
        strategies[filename] = config.encode("utf-8")
        index["strategies"].append(entry)
        used_blobs.update(blob_files[name] for name in blobs)
        used_scripts.update(scripts)
    if f"{index['default']}.conf" not in strategies:
        raise ValueError("нет стратегии по умолчанию")
    lists = {
        target: ((source / "lists" / name).read_text(encoding="utf-8-sig").rstrip() + "\n").encode("utf-8")
        for name, target in LISTS.items()
    }
    blobs = {name: (source / "bin" / name).read_bytes() for name in sorted(used_blobs)}
    scripts = {
        name: (source / "lua" / name).read_text(encoding="utf-8")
        .replace("    -- todo: custom scale factor\n\n", "").encode("utf-8")
        for name in sorted(used_scripts)
    }
    license_text = (source / "LICENSE.txt").read_text(encoding="utf-8")
    if assets is not None:
        assets.mkdir(parents=True, exist_ok=True)
        (assets / "LICENSE.txt").write_text(license_text, encoding="utf-8", newline="\n")
        write_files(assets / "lists", lists, "*.list")
        write_files(assets / "blobs", blobs, "*.bin")
        write_files(assets / "lua", scripts, "*.lua")
    strategies["index.json"] = (json.dumps(index, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    write_files(out, strategies, "*.conf")
    print(f"{tag}: сохранено стратегий {len(index['strategies'])}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True, help="тег Flowseal, например 2.0.0-rc2")
    parser.add_argument("--source", type=Path, help="локальная копия указанного тега")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    out = args.out or ROOT / "strategies"
    assets = args.assets or (ROOT / "flowseal" if args.out is None else None)
    try:
        if args.source is not None:
            generate(args.source, args.tag, out, assets)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                source = Path(tmp) / "flowseal"
                subprocess.run(
                    ["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
                     "--branch", args.tag, REPO, str(source)],
                    check=True,
                )
                generate(source, args.tag, out, assets)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
