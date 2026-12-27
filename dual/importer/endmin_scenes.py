"""Endministrator Jason outfit coverage, brow/lash hide variant, and hoodie fix (1.0.2.1).

Keeps shared NPC clothing and base brow/lash definitions untouched.
"""
from pathlib import Path
import json
import re
import tempfile

RULES = json.loads(Path(__file__).with_name("jason_rules.json").read_text("utf8"))
OUTFIT = re.compile(
    r'(?ms)^        <Item type="_0x(F795E8BA|A9D57751)">\n'
    r'          <_0x65121749>0x([A-F0-9]{8})</_0x65121749>.*?^        </Item>$'
)
MEMBER = re.compile(
    r'(<Item type="_0x67E54CB2">\s+<_0x65121749>0x)([A-F0-9]{8})'
    r'(</_0x65121749>\s+<_0x3EADDCD7>)([^<]+)(</_0x3EADDCD7>)'
)
MAPS = ("41ACF8EB", "EAD733FC", "D689B17F", "9D1000D8")
LEGACY = ("C60ACF0D", "475C8811", "F84CD3B3")

# Native 0xB7D41D28 empty variant for Jason's brows (F63C8256) and lashes (1C25D5E8)
BROW_LASH_TARGETS = ("F63C8256", "1C25D5E8")
EMPTY_B7D_PARENT = "D76E68C3"
VARIANT_XML = """            <Item type="_0x37E52277">
              <_0x3EADDCD7>0xB7D41D28</_0x3EADDCD7>
              <_0x46D26D93>0</_0x46D26D93>
              <_0xE7CB9E1B type="_0x147FDAB5">
                <_0x41ACF8EB hex="1">0000000000000000</_0x41ACF8EB>
                <_0xEAD733FC hex="1">0000000000000000</_0xEAD733FC>
                <_0xD689B17F hex="1">0000000000000000</_0xD689B17F>
                <_0x9D1000D8 hex="1">0000000000000000</_0x9D1000D8>
                <_0xB70A22C1 n="0" />
              </_0xE7CB9E1B>
              <_0x1D52BC91>0x00000000</_0x1D52BC91>
              <_0x83698D93 n="0" />
              <_0x35FF19D7 n="0" />
              <_0x3B7601DE n="0" />
              <_0x7E43B9A9 n="0" />
              <_0x12F85293 n="0" />
            </Item>"""

# Opening black sleeveless hoodie clipping fix (only Jason-owned outfit templates)
HOODIE_OUTFITS = {
    "425BABCF": "0xA03CDD16",
    "32CD0CB2": "0x9ED83011",
    "95D7D2C6": "0x9ED83011",
}
HOODIE_ITEM = "5D17C2FA"
EMPTY_ITEM = "4636B7CD"


def require(ok, reason):
    if not ok:
        raise ValueError("Endmin scene guard: " + reason)


def fields(block):
    return [re.findall("<_0x" + x + ' hex="1">([0-9a-f]{16})<', block)[0] for x in MAPS]


def patch_outfits(text, carrier):
    seen = set()

    def one(m):
        ty, k = m.groups()
        s = m[0]
        if k in RULES:
            require(ty == "A9D57751" and k not in seen, "outfit " + k)
            old, new = RULES[k]
            ids = [x[2] for x in MEMBER.finditer(s)]
            require(ids.count(old) == 1 and new not in ids, "member " + k)
            seen.add(k)
            return MEMBER.sub(lambda x: x[1] + new + x[3] + "Base" + x[5] if x[2] == old else x[0], s)
        if k in LEGACY:
            head = k == "C60ACF0D"
            require(ty == "F795E8BA" and k not in seen, "legacy " + k)
            require(fields(s)[0] == ("35ccd49eb832514f" if head else "7b7b9bc7a50415cb"), "variant " + k)
            for tag, val in zip(MAPS, ["0" * 16] * 4 if head else carrier):
                s, n = re.subn("(<_0x" + tag + ' hex="1">)[0-9a-f]{16}<', lambda x: x[1] + val + "<", s)
                require(n == 1, "map " + k)
            seen.add(k)
        return s

    result = OUTFIT.sub(one, text)
    require(seen == set(RULES) | set(LEGACY), f"missing entries ({len(seen)})")
    return result


def patch_hoodie(text):
    seen = set()

    def update(m):
        ty, k = m.groups()
        s = m[0]
        if k not in HOODIE_OUTFITS:
            return s
        require(ty == "A9D57751" and k not in seen and EMPTY_ITEM not in s, "hoodie outfit " + k)
        variants = [x[4] for x in MEMBER.finditer(s) if x[2] == HOODIE_ITEM]
        require(variants == [HOODIE_OUTFITS[k]], "hoodie member " + k)
        seen.add(k)
        return MEMBER.sub(lambda x: x[1] + EMPTY_ITEM + x[3] + "Base" + x[5] if x[2] == HOODIE_ITEM else x[0], s)

    result = OUTFIT.sub(update, text)
    require(seen == set(HOODIE_OUTFITS), f"missing hoodie outfits ({len(seen)})")
    return result


def patch_brows_zmt(text):
    """ZMT is PSIN (fixed array sizes): inherit 0xD76E68C3 so Base stays untouched for NPCs
    while 0xB7D41D28 resolves to an all-zero empty piece for Jason's carrier."""
    for item_id in BROW_LASH_TARGETS:
        old = (
            '        <Item type="_0xF795E8BA">\n'
            f"          <_0x65121749>0x{item_id}</_0x65121749>\n"
            "          <_0x080EEC39>0x00000000</_0x080EEC39>"
        )
        new = (
            '        <Item type="_0xF795E8BA">\n'
            f"          <_0x65121749>0x{item_id}</_0x65121749>\n"
            f"          <_0x080EEC39>0x{EMPTY_B7D_PARENT}</_0x080EEC39>"
        )
        require(text.count(old) == 1, f"ZMT brow/lash entry {item_id}")
        text = text.replace(old, new, 1)
    return text


def patch_brows_zkit(text):
    """player_story000_01.zkit is PSO: append explicit 0xB7D41D28 empty variant, leaving Base intact."""
    for item_id in BROW_LASH_TARGETS:
        pat = re.compile(
            rf'(?ms)(^        <Item type="_0xF795E8BA">\n'
            rf"          <_0x65121749>0x{item_id}</_0x65121749>\n"
            rf"          <_0x080EEC39>0x00000000</_0x080EEC39>\n"
            rf'          <_0xEBACF18C n=")1(">\n'
            rf"(?:.*?)"
            rf"            </Item>\n)"
            rf"(          </_0xEBACF18C>)"
        )
        matches = list(pat.finditer(text))
        require(len(matches) == 1, f"ZKIT brow/lash entry {item_id}")
        m = matches[0]
        text = text[: m.start()] + f"{m.group(1)}2{m.group(2)}{VARIANT_XML}\n{m.group(3)}" + text[m.end() :]
    return text


def keep_eye_rig(text):
    # Retain the eye bones even with a hidden head. The original eye
    # geometry is already blanked by build.py for the three detail levels.
    children = [m for m in OUTFIT.finditer(text) if m[2] == 'CB3B9D2C']
    require(len(children)==1 and children[0][1]=='F795E8BA', 'Jason eye child missing')
    child = children[0]
    link = '<_0x080EEC39>0xE2A58B99</_0x080EEC39>'
    require(child[0].count(link)==1 and child[0].count('<_0x080EEC39>')==1, 'Unexpected Jason eye parent')
    body = child[0].replace(link, link.replace('E2A58B99','00000000'))
    return text[:child.start()]+body+text[child.end():]


def process(world, actor, shared=None):
    require(len(RULES) == 89, "profile length")
    owned = set(RULES) | set(LEGACY) | set(HOODIE_OUTFITS) | {EMPTY_ITEM}
    if shared is not None:
        require(not shared.intersection(owned), "shared entry collision")
    found = {m[2]: m[0] for m in OUTFIT.finditer(world) if m[2] in ("AAF748C6", EMPTY_ITEM)}
    require("AAF748C6" in found and EMPTY_ITEM in found, "missing carrier or empty item")
    carrier = fields(found["AAF748C6"])
    require(carrier[0] == "c275eb5c3c7db5a6", "missing Jason carrier piece")

    world = patch_brows_zmt(patch_hoodie(patch_outfits(world, carrier)))
    actor = patch_brows_zkit(patch_hoodie(patch_outfits(actor, carrier)))
    return keep_eye_rig(world), keep_eye_rig(actor)


def integrate(v, mod, world, shared, outfits):
    entry = outfits + "/player_story000_01.zkit"
    with tempfile.TemporaryDirectory() as temp:
        v.run("convert", "-o", temp, entry)
        actor = next(Path(temp).rglob("player_story000_01.zkit.xml")).read_text("utf8")
    world, actor = process(world, actor, shared)
    dest = Path(mod) / (entry + ".xml")
    require(not dest.with_suffix("").exists(), "conflicting raw actor file")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(actor, encoding="utf8", newline="\n")
    print("Endmin: 89 outfit rules + 3 legacy slots (230 coverage), brow/lash 0xB7D41D28 fix, 3 hoodie fixes")
    return world
