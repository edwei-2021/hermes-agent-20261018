#!/usr/bin/env python3
"""Give a Hermes profile the source profile's model API key WITHOUT carrying channel credentials.

A blank `hermes profile create` already writes the same `model:` block as the source
config, `api_key: ${HERMES_*_API_KEY}` placeholder included, so the only thing missing
is that variable in the new home's .env. This copies just that variable.

Usage:
    profile_share_model_key.py <target_profile> [source_profile] [VAR ...]

  <target_profile>   profile to fix ('default' = the root ~/.hermes home)
  [source_profile]   who holds the key; defaults to the root ~/.hermes home
  [VAR ...]          explicit env var names; default = the names referenced by the
                     target's config.yaml `api_key: ${VAR}` placeholders

Prints key names, lengths and sha256 prefixes only — never a credential value.
Idempotent: existing target keys are left untouched. The result is a COPY, not a
link: re-run after any key rotation on the source.
"""
import hashlib
import pathlib
import re
import sys

HERMES = pathlib.Path.home() / ".hermes"
# Credentials that bind a bot token or allowlist to a home. Two homes holding one token
# is a duplicate_credential FATAL that kills every chat of both profiles.
BANNED = ("TELEGRAM_", "LINE_", "DISCORD_", "SLACK_", "WHATSAPP_",
          "SIGNAL_", "MATRIX_", "IMESSAGE_", "WECOM_", "DINGTALK_", "FEISHU_")


def home_of(name):
    return HERMES if name == "default" else HERMES / "profiles" / name


def parse_env(path):
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                out[k.strip()] = v
    return out


def model_key_vars(profile_home):
    """Env var names the profile's own model config asks for."""
    cfg = profile_home / "config.yaml"
    if not cfg.exists():
        sys.exit(f"FAIL no config.yaml under {cfg}")
    names = []
    for m in re.finditer(r"api_key:\s*\$\{([A-Za-z0-9_]+)\}", cfg.read_text()):
        if m.group(1) not in names:
            names.append(m.group(1))
    return names


def classify(arg):
    """'FOO_BAR' -> env var name; anything else -> profile name."""
    return "var" if re.fullmatch(r"[A-Z][A-Z0-9_]*", arg) else "profile"


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    target = home_of(argv[1])
    if not target.is_dir():
        sys.exit(f"FAIL target home missing: {target}")

    source, wanted = HERMES, []
    for arg in argv[2:]:
        if classify(arg) == "var":
            wanted.append(arg)
        else:
            source = home_of(arg)

    if not wanted:
        wanted = model_key_vars(target)
        if not wanted:
            sys.exit("FAIL target config has no ${VAR} api_key placeholder; "
                     "pass the var names explicitly")

    bad = [v for v in wanted if v.upper().startswith(BANNED)]
    assert not bad, f"refusing to copy channel credential(s): {bad}"

    src = parse_env(source / ".env")
    dst_path = target / ".env"
    dst = parse_env(dst_path)

    missing = [v for v in wanted if v not in src]
    if missing:
        sys.exit(f"FAIL not present in {source}/.env: {missing}")

    add = [v for v in wanted if v not in dst]
    if add:
        text = dst_path.read_text() if dst_path.exists() else ""
        with dst_path.open("a") as f:
            if text and not text.endswith("\n"):
                f.write("\n")
            for v in add:
                f.write(f"{v}={src[v]}\n")

    h = lambda v: hashlib.sha256(v.encode()).hexdigest()[:12]
    after = parse_env(dst_path)
    print(f"target : {dst_path}")
    print(f"source : {source}/.env")
    print(f"added  : {add or 'nothing (already present)'}")
    ok = True
    for v in wanted:
        same = after.get(v) == src.get(v)
        ok = ok and same
        print(f"  {v}: len={len(after.get(v, ''))} "
              f"sha={h(after.get(v, ''))} matches_source={'MATCH' if same else 'DIFF'}")
    leaked = [k for k in after if k.upper().startswith(BANNED)]
    print(f"channel creds in target (must be []): {leaked}")
    if leaked or not ok:
        sys.exit("FAIL")
    print("OK")


if __name__ == "__main__":
    main(sys.argv)
