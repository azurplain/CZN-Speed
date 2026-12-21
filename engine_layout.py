"""Dynamic ELF64 AArch64 layout resolver for libssr.so."""
import json
import struct
from pathlib import Path

REQUIRED_SYMBOLS = {
    '_ZN7cocos2d8Director11getInstanceEv',
    '_ZN7cocos2d8Director18setTimeScaleFactorEf',
    '_ZN7cocos2d8Director17getSchedulerByTagEi',
    '_ZN7cocos2d8Director8popSceneEv',
    '_ZN7cocos2d9Scheduler12getTimeScaleEv',
    '_ZNK7cocos2d9Scheduler6getTagEv',
    '_ZN7cocos2d4Node11getChildrenEv',
    '_ZNK7cocos2d4Node7getNameEv',
}


def resolve_libssr_layout(so_path) -> dict:
    """Parse libssr.so .dynsym and ARM64 instructions to extract runtime offsets."""
    data = Path(so_path).read_bytes()
    if len(data) < 64 or data[:4] != b'\x7fELF' or data[4] != 2 or struct.unpack('<H', data[18:20])[0] != 183:
        raise RuntimeError('libssr.so 不是预期的 ELF64 AArch64 格式')

    e_phoff = struct.unpack('<Q', data[32:40])[0]
    e_phentsize, e_phnum = struct.unpack('<HH', data[54:58])
    loads = []
    for i in range(e_phnum):
        off = e_phoff + i * e_phentsize
        p_type, _, p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack('<IIQQQQQQ', data[off:off + 56])
        if p_type == 1:
            loads.append((p_vaddr, p_offset, p_filesz))

    def v2f(va: int) -> int:
        for pv, po, psz in loads:
            if pv <= va < pv + psz:
                return po + (va - pv)
        raise RuntimeError(f'虚拟地址越界: 0x{va:x}')

    e_shoff = struct.unpack('<Q', data[40:48])[0]
    e_shentsize, e_shnum, e_shstrndx = struct.unpack('<HHH', data[58:64])
    shstr_off = struct.unpack('<Q', data[e_shoff + e_shstrndx * e_shentsize + 24:e_shoff + e_shstrndx * e_shentsize + 32])[0]
    sections = {}
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        s = struct.unpack('<IIQQQQIIQQ', data[off:off + 64])
        name_end = data.index(b'\x00', shstr_off + s[0])
        sections[data[shstr_off + s[0]:name_end].decode('utf-8', 'ignore')] = s

    if '.dynsym' not in sections or '.dynstr' not in sections:
        raise RuntimeError('libssr.so 缺少 .dynsym/.dynstr 动态符号表')

    _, _, _, _, soff, ssize, _, _, _, sentsize = sections['.dynsym']
    _, _, _, _, stroff, strsize, _, _, _, _ = sections['.dynstr']
    strtab = data[stroff:stroff + strsize]

    syms = {}
    for pos in range(0, ssize, sentsize):
        st_name, _, _, _, st_value, st_size = struct.unpack('<IBBHQQ', data[soff + pos:soff + pos + 24])
        if st_name == 0 or st_value == 0:
            continue
        end = strtab.index(b'\x00', st_name)
        name = strtab[st_name:end].decode('utf-8', 'ignore')
        if name in REQUIRED_SYMBOLS:
            syms[name] = (st_value, st_size)

    missing = sorted(REQUIRED_SYMBOLS - set(syms))
    if missing:
        raise RuntimeError('缺少关键引擎符号: ' + ', '.join(missing))

    # 1. Director singleton offset from Director::getInstance (first ADRP + LDR [Xn, #uimm])
    va, sz = syms['_ZN7cocos2d8Director11getInstanceEv']
    fo = v2f(va)
    adrps = {}
    director_off = None
    for i in range(0, min(sz, 128), 4):
        insn = struct.unpack('<I', data[fo + i:fo + i + 4])[0]
        if (insn & 0x9f000000) == 0x90000000:
            rd = insn & 0x1f
            imm = (((insn >> 5) & 0x7ffff) << 2) | ((insn >> 29) & 3)
            if imm & (1 << 20):
                imm -= (1 << 21)
            adrps[rd] = ((va + i) & ~0xfff) + (imm << 12)
        elif (insn & 0xffc00000) == 0xf9400000:
            rn = (insn >> 5) & 0x1f
            imm = ((insn >> 10) & 0xfff) * 8
            if rn in adrps:
                director_off = adrps[rn] + imm
                break
    if not director_off:
        raise RuntimeError('无法从 Director::getInstance 定位单例偏移')

    # 2. sig_off, sig, scale_off from Director::setTimeScaleFactor(float): str s0, [x0, #imm]; ret
    sig_off, _ = syms['_ZN7cocos2d8Director18setTimeScaleFactorEf']
    sig_bytes = data[v2f(sig_off):v2f(sig_off) + 8]
    i0, i1 = struct.unpack('<II', sig_bytes)
    if (i0 & 0xffc003ff) != 0xbd000000 or i1 != 0xd65f03c0:
        raise RuntimeError(f'Director::setTimeScaleFactor 指令特征已变化: {sig_bytes.hex()}')
    scale_off = ((i0 >> 10) & 0xfff) * 4

    # 3. sched_off from Director::getSchedulerByTag(int): first LDP Xt1, Xt2, [x0, #simm7*8]
    va, sz = syms['_ZN7cocos2d8Director17getSchedulerByTagEi']
    fo = v2f(va)
    sched_off = None
    for i in range(0, min(sz, 32), 4):
        insn = struct.unpack('<I', data[fo + i:fo + i + 4])[0]
        if (insn & 0xffc003e0) == 0xa9400000:
            simm7 = (insn >> 15) & 0x7f
            if simm7 & 0x40:
                simm7 -= 0x80
            sched_off = simm7 * 8
            break
    if not sched_off or sched_off <= 0 or sched_off > 0x1000:
        raise RuntimeError('无法定位 Director::schedulers 偏移')

    # 4. scene_off from Director::popScene(): first LDR Xt, [x0, #uimm*8]
    va, sz = syms['_ZN7cocos2d8Director8popSceneEv']
    fo = v2f(va)
    scene_off = None
    for i in range(0, min(sz, 64), 4):
        insn = struct.unpack('<I', data[fo + i:fo + i + 4])[0]
        if (insn & 0xffc003e0) == 0xf9400000:
            scene_off = ((insn >> 10) & 0xfff) * 8
            break
    if not scene_off or scene_off <= 0 or scene_off > 0x1000:
        raise RuntimeError('无法定位 Director::_runningScene 偏移')

    # 5. Scheduler::getTimeScale(): ldr s0, [x0, #imm*4]; ret
    va, _ = syms['_ZN7cocos2d9Scheduler12getTimeScaleEv']
    i0, i1 = struct.unpack('<II', data[v2f(va):v2f(va) + 8])
    if (i0 & 0xffc003ff) != 0xbd400000 or i1 != 0xd65f03c0:
        raise RuntimeError('Scheduler::getTimeScale 指令特征已变化')
    ts_off = ((i0 >> 10) & 0xfff) * 4

    # 6. Scheduler::getTag(): ldr w0, [x0, #imm*4]; ret
    va, _ = syms['_ZNK7cocos2d9Scheduler6getTagEv']
    i0, i1 = struct.unpack('<II', data[v2f(va):v2f(va) + 8])
    if (i0 & 0xffc003ff) != 0xb9400000 or i1 != 0xd65f03c0:
        raise RuntimeError('Scheduler::getTag 指令特征已变化')
    tag_off = ((i0 >> 10) & 0xfff) * 4

    # 7. Node::getChildren(): add x0, x0, #imm; ret
    va, _ = syms['_ZN7cocos2d4Node11getChildrenEv']
    i0, i1 = struct.unpack('<II', data[v2f(va):v2f(va) + 8])
    if (i0 & 0xffc003ff) != 0x91000000 or i1 != 0xd65f03c0:
        raise RuntimeError('Node::getChildren 指令特征已变化')
    children_off = (i0 >> 10) & 0xfff

    # 8. Node::getName(): add x0, x0, #imm; ret
    va, _ = syms['_ZNK7cocos2d4Node7getNameEv']
    i0, i1 = struct.unpack('<II', data[v2f(va):v2f(va) + 8])
    if (i0 & 0xffc003ff) != 0x91000000 or i1 != 0xd65f03c0:
        raise RuntimeError('Node::getName 指令特征已变化')
    name_off = (i0 >> 10) & 0xfff

    if max(children_off + 16, name_off + 24) > 0x400:
        raise RuntimeError(f'Node 偏移超出安全范围: children=0x{children_off:x}, name=0x{name_off:x}')

    return {
        'director_off': director_off,
        'sig_off': sig_off,
        'sig': sig_bytes.hex(),
        'sched_off': sched_off,
        'scene_off': scene_off,
        'scale_off': scale_off,
        'ts_off': ts_off,
        'tag_off': tag_off,
        'children_off': children_off,
        'name_off': name_off,
    }


def format_auto_spec(package: str, layout: dict) -> str:
    return (
        f"auto:{package}:{layout['sig_off']:x}:{layout['sig']}:"
        f"{layout['director_off']:x}:{layout['sched_off']:x}:{layout['scene_off']:x}:"
        f"{layout['scale_off']:x}:{layout['ts_off']:x}:{layout['tag_off']:x}:"
        f"{layout['children_off']:x}:{layout['name_off']:x}"
    )


def load_layout_cache(cache_path: Path) -> dict:
    if not cache_path.exists():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_layout_cache(cache_path: Path, cache: dict) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(cache_path)
