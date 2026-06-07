#!/usr/bin/env python3
"""
Music Theory Tool for Guitar Players
Termux / terminal chord & scale analyzer

Usage:
  python3 chord_scale_tool.py          # interactive mode
  python3 chord_scale_tool.py Am       # one-shot lookup
  python3 chord_scale_tool.py Gmaj7
  python3 chord_scale_tool.py --help   # chord type reference
"""

import sys
import os

# ── Terminal width helper ──────────────────────────────────────────────────────
def tw():
    try:
        return min(os.get_terminal_size().columns, 60)
    except Exception:
        return 52

def hr(ch='─', n=None):
    return ch * (n or tw())

# ── Note tables ───────────────────────────────────────────────────────────────
SHARP_NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
FLAT_NOTES  = ['C','Db','D','Eb','E','F','Gb','G','Ab','A','Bb','B']

# Roots that naturally use flats
FLAT_ROOTS  = {1, 3, 5, 8, 10}   # Db Eb F Ab Bb

ENHARMONIC = {
    'Db':'C#','Eb':'D#','Fb':'E','Gb':'F#',
    'Ab':'G#','Bb':'A#','Cb':'B','E#':'F','B#':'C',
}

INTERVAL_NAMES = {
    0:'R  (Root)',   1:'b2 (minor 2nd)', 2:'2  (major 2nd)',
    3:'b3 (minor 3rd)', 4:'3  (major 3rd)', 5:'4  (perfect 4th)',
    6:'b5 (tritone)',   7:'5  (perfect 5th)', 8:'b6 (minor 6th)',
    9:'6  (major 6th)', 10:'b7 (minor 7th)', 11:'7  (major 7th)',
}

DEGREE_NAMES = ['Root','3rd','5th','7th','9th','11th','13th']

# ── Chord formulas (semitones from root) ─────────────────────────────────────
CHORDS = {
    # triads
    'maj':     [0,4,7],
    'min':     [0,3,7],
    'dim':     [0,3,6],
    'aug':     [0,4,8],
    'sus2':    [0,2,7],
    'sus4':    [0,5,7],
    # 7ths
    'maj7':    [0,4,7,11],
    'min7':    [0,3,7,10],
    '7':       [0,4,7,10],
    'dim7':    [0,3,6,9],
    'm7b5':    [0,3,6,10],   # half-diminished / ø7
    'minmaj7': [0,3,7,11],
    'augmaj7': [0,4,8,11],
    'aug7':    [0,4,8,10],
    # 6ths
    '6':       [0,4,7,9],
    'min6':    [0,3,7,9],
    # 9ths / add
    'add9':    [0,4,7,14],
    'madd9':   [0,3,7,14],
    '9':       [0,4,7,10,14],
    'maj9':    [0,4,7,11,14],
    'min9':    [0,3,7,10,14],
    # 11ths / 13ths
    '11':      [0,4,7,10,14,17],
    '13':      [0,4,7,10,14,17,21],
    # power
    '5':       [0,7],
}

ALIASES = {
    '':       'maj',
    'm':      'min',
    '-':      'min',
    'M':      'maj',
    'Maj':    'maj',
    'Major':  'maj',
    'Min':    'min',
    'minor':  'min',
    'major':  'maj',
    '+':      'aug',
    'o':      'dim',
    'o7':     'dim7',
    'ø':      'm7b5',
    'ø7':     'm7b5',
    '-7':     'min7',
    'dom7':   '7',
    'dom':    '7',
    '2':      'sus2',
    '4':      'sus4',
}

# ── Scale formulas ────────────────────────────────────────────────────────────
SCALES = {
    'Major (Ionian)':           [0,2,4,5,7,9,11],
    'Natural Minor (Aeolian)':  [0,2,3,5,7,8,10],
    'Harmonic Minor':           [0,2,3,5,7,8,11],
    'Melodic Minor':            [0,2,3,5,7,9,11],
    'Dorian':                   [0,2,3,5,7,9,10],
    'Phrygian':                 [0,1,3,5,7,8,10],
    'Lydian':                   [0,2,4,6,7,9,11],
    'Mixolydian':               [0,2,4,5,7,9,10],
    'Locrian':                  [0,1,3,5,6,8,10],
    'Major Pentatonic':         [0,2,4,7,9],
    'Minor Pentatonic':         [0,3,5,7,10],
    'Blues':                    [0,3,5,6,7,10],
    'Whole Tone':               [0,2,4,6,8,10],
    'Diminished (W-H)':         [0,2,3,5,6,8,9,11],
}

# Diatonic quality sequences
MAJOR_SCALE_ST = [0,2,4,5,7,9,11]
MINOR_SCALE_ST = [0,2,3,5,7,8,10]
MAJOR_DIA = ['maj','min','min','maj','maj','min','dim']
MINOR_DIA = ['min','dim','maj','min','min','maj','maj']
ROMANS     = ['I','II','III','IV','V','VI','VII']
ROMANS_LO  = ['i','ii','iii','iv','v','vi','vii']

# ── Utilities ─────────────────────────────────────────────────────────────────
def to_idx(name):
    """Note name → 0-11 index, or None."""
    if not name:
        return None
    n = name[0].upper() + name[1:] if len(name) > 1 else name.upper()
    n = ENHARMONIC.get(n, n)
    return SHARP_NOTES.index(n) if n in SHARP_NOTES else None

def note(idx, use_flats=False):
    idx %= 12
    return FLAT_NOTES[idx] if use_flats else SHARP_NOTES[idx]

def chord_note_name(root_idx, chord_type):
    """Pretty chord name string."""
    pf = root_idx in FLAT_ROOTS
    r  = note(root_idx, pf)
    if chord_type == 'maj':  return r
    if chord_type == 'min':  return r + 'm'
    return r + chord_type

# ── Parser ─────────────────────────────────────────────────────────────────────
def parse(s):
    """Return (root_idx, chord_type) or None."""
    s = s.strip()
    # root: letter + optional accidental
    if len(s) >= 2 and s[1] in '#b':
        root_str, suffix = s[:2], s[2:]
    else:
        root_str, suffix = s[0], s[1:]

    root_idx = to_idx(root_str)
    if root_idx is None:
        return None

    # Resolve suffix
    if suffix in ALIASES:
        chord_type = ALIASES[suffix]
    elif suffix in CHORDS:
        chord_type = suffix
    else:
        # case-insensitive scan of aliases
        sl = suffix.lower()
        chord_type = next(
            (ALIASES[k] for k in ALIASES if k.lower() == sl), None
        ) or next(
            (k for k in CHORDS if k.lower() == sl), None
        )
        if chord_type is None:
            return None

    return root_idx, chord_type

# ── Key helpers ───────────────────────────────────────────────────────────────
def diatonic_chords(key_root, is_minor):
    scale = MINOR_SCALE_ST if is_minor else MAJOR_SCALE_ST
    quals = MINOR_DIA       if is_minor else MAJOR_DIA
    return [((key_root + st) % 12, q, ROMANS[i]) for i, (st, q) in enumerate(zip(scale, quals))]

# (base_quality, allowed_scale_degrees_set_or_None)
# None = any degree; set = only those degree indices (0-based)
EXTENDED_TO_BASE = {
    'maj7':    ('maj', {0, 3}),      # Imaj7, IVmaj7 in major
    'maj9':    ('maj', {0, 3}),
    '6':       ('maj', {0, 3}),
    'add9':    ('maj', None),
    'min7':    ('min', {1, 2, 5}),   # iim7, iiim7, vim7 in major
    'min9':    ('min', {1, 2, 5}),
    'min6':    ('min', None),
    'madd9':   ('min', None),
    'minmaj7': ('min', None),
    '7':       ('maj', {4}),          # V7 only in major
    '9':       ('maj', {4}),
    '11':      ('maj', {4}),
    '13':      ('maj', {4}),
    'dim7':    ('dim', None),
    'm7b5':    ('dim', None),
    'augmaj7': ('aug', None),
    'aug7':    ('aug', None),
}

def find_keys(root_idx, chord_type):
    """Return list of (key_root, is_minor, roman) where this chord is diatonic."""
    entry = EXTENDED_TO_BASE.get(chord_type)
    if entry:
        base, allowed_degrees = entry
    else:
        base, allowed_degrees = chord_type, None

    results = []
    seen = set()
    for key_root in range(12):
        for is_minor, scale_st, quals in [
            (False, MAJOR_SCALE_ST, MAJOR_DIA),
            (True,  MINOR_SCALE_ST, MINOR_DIA),
        ]:
            for i, (st, q) in enumerate(zip(scale_st, quals)):
                if (key_root + st) % 12 == root_idx and q == base:
                    if allowed_degrees is None or i in allowed_degrees:
                        sig = (key_root, is_minor)
                        if sig not in seen:
                            seen.add(sig)
                            results.append((key_root, is_minor, ROMANS[i]))
    return results

def relative_key(root_idx, is_minor):
    """Relative major/minor of a key root."""
    if is_minor:
        return (root_idx + 3) % 12, False
    return (root_idx + 9) % 12, True

def scale_coverage(chord_notes, scale_notes_set):
    if not chord_notes:
        return 0
    return sum(1 for n in chord_notes if n in scale_notes_set) / len(chord_notes)

# ── Display ────────────────────────────────────────────────────────────────────
def stars(cov):
    if cov == 1.0: return '[***]'
    if cov >= 0.75: return '[** ]'
    return '[*  ]'

def display(chord_str):
    parsed = parse(chord_str)
    if not parsed:
        print(f"  Cannot parse '{chord_str}'")
        print(f"  Try: Am  C  F#m  Bb7  Gmaj7  Dsus4  E5")
        return

    root_idx, chord_type = parsed
    intervals = CHORDS[chord_type]
    chord_notes = [(root_idx + i) % 12 for i in intervals]

    pf = root_idx in FLAT_ROOTS
    root_name = note(root_idx, pf)

    # Detect minor-flavored chords for key context
    is_minor_chord = chord_type in {
        'min','min7','dim','dim7','m7b5','minmaj7','min9','min6','madd9'
    }

    # Friendly display name
    if chord_type == 'maj':     display_name = f"{root_name} Major"
    elif chord_type == 'min':   display_name = f"{root_name} Minor"
    elif chord_type == 'dim':   display_name = f"{root_name} Diminished"
    elif chord_type == 'aug':   display_name = f"{root_name} Augmented"
    elif chord_type == 'sus4':  display_name = f"{root_name} Sus4"
    elif chord_type == 'sus2':  display_name = f"{root_name} Sus2"
    elif chord_type == '5':     display_name = f"{root_name}5 Power Chord"
    else:                       display_name = f"{root_name}{chord_type}"

    w = tw()
    print()
    print('═' * w)
    print(f"  {display_name}")
    print('═' * w)

    # ── Notes & Intervals ────────────────────────────────────────────────────
    print()
    print("  NOTES & INTERVALS")
    print('─' * w)
    for i, (cn, sem) in enumerate(zip(chord_notes, intervals)):
        degree  = DEGREE_NAMES[i] if i < len(DEGREE_NAMES) else f'{i+1}th'
        n_name  = note(cn, pf)
        iv_name = INTERVAL_NAMES.get(sem % 12, f'{sem} semitones')
        print(f"  {degree:<6}  {n_name:<4}  {iv_name}")

    # ── Relative Key ─────────────────────────────────────────────────────────
    print()
    print("  RELATIVE KEY")
    print('─' * w)
    rel_root, rel_is_minor = relative_key(root_idx, is_minor_chord)
    rel_name  = note(rel_root, rel_root in FLAT_ROOTS)
    rel_label = "Minor" if rel_is_minor else "Major"
    src_label = "Minor" if is_minor_chord else "Major"
    print(f"  {root_name} {src_label}  →  Relative {rel_label}: {rel_name} {rel_label}")
    # parallel
    par_label = "Major" if is_minor_chord else "Minor"
    print(f"  {root_name} {src_label}  →  Parallel  {par_label}: {root_name} {par_label}")

    # ── Scales ───────────────────────────────────────────────────────────────
    print()
    print("  SCALES TO PLAY OVER THIS CHORD  ([***] = all tones fit)")
    print('─' * w)

    if is_minor_chord:
        scale_candidates = [
            (root_idx, 'Minor Pentatonic'),
            (root_idx, 'Blues'),
            (root_idx, 'Natural Minor (Aeolian)'),
            (root_idx, 'Dorian'),
            (root_idx, 'Harmonic Minor'),
            (root_idx, 'Phrygian'),
            (rel_root,  'Major Pentatonic'),
            (rel_root,  'Major (Ionian)'),
        ]
    else:
        scale_candidates = [
            (root_idx, 'Major Pentatonic'),
            (root_idx, 'Major (Ionian)'),
            (root_idx, 'Mixolydian'),
            (root_idx, 'Lydian'),
            (rel_root,  'Minor Pentatonic'),
            (rel_root,  'Blues'),
            (rel_root,  'Natural Minor (Aeolian)'),
        ]

    for sr, sname in scale_candidates:
        sf   = SCALES[sname]
        snotes = {(sr + i) % 12 for i in sf}
        cov  = scale_coverage(chord_notes, snotes)
        sn   = note(sr, sr in FLAT_ROOTS)
        note_list = ' '.join(note((sr + i) % 12, sr in FLAT_ROOTS) for i in sf)
        print(f"  {stars(cov)} {sn} {sname}")
        print(f"         {note_list}")

    # ── Diatonic Family ──────────────────────────────────────────────────────
    keys = find_keys(root_idx, chord_type)

    print()
    print("  DIATONIC CHORD FAMILY  (chords from same key)")
    print('─' * w)

    if keys:
        key_root, key_is_minor, numeral = keys[0]
        kr   = note(key_root, key_root in FLAT_ROOTS)
        klbl = "Minor" if key_is_minor else "Major"
        print(f"  Key of {kr} {klbl}  —  this chord is {numeral}")
        print()
        dia = diatonic_chords(key_root, key_is_minor)
        for d_root, d_type, d_roman in dia:
            cname = chord_note_name(d_root, d_type)
            here  = '  ← you are here' if d_root == root_idx and d_type == chord_type else ''
            print(f"    {d_roman:<5} {cname}{here}")

        if len(keys) > 1:
            print()
            print("  Also diatonic in:")
            for k2r, k2m, k2n in keys[1:4]:
                k2  = note(k2r, k2r in FLAT_ROOTS)
                k2l = "Minor" if k2m else "Major"
                print(f"    {k2} {k2l}  ({k2n})")
    else:
        # Non-diatonic – show parallel chords
        print(f"  Non-diatonic chord. Nearby chords that blend:")
        for off in [5, 7, 3, 9, 10]:
            rel = (root_idx + off) % 12
            rn  = chord_note_name(rel, 'min' if is_minor_chord else 'maj')
            print(f"    {rn}")

    # ── Common Progressions ──────────────────────────────────────────────────
    print()
    print("  COMMON PROGRESSIONS")
    print('─' * w)

    if keys:
        key_root, key_is_minor, _ = keys[0]
        dia = diatonic_chords(key_root, key_is_minor)
        dia_names = [chord_note_name(r, t) for r, t, _ in dia]

        if key_is_minor:
            progs = [
                ("i – iv – v",           [0,3,4]),
                ("i – VII – VI – VII",   [0,6,5,6]),
                ("i – VI – III – VII",   [0,5,2,6]),
                ("i – iv – VII – III",   [0,3,6,2]),
                ("i – v – VI – VII",     [0,4,5,6]),
            ]
        else:
            progs = [
                ("I – IV – V – I",       [0,3,4,0]),
                ("I – V – vi – IV",      [0,4,5,3]),
                ("I – IV – vi – V",      [0,3,5,4]),
                ("ii – V – I",           [1,4,0]),
                ("I – vi – IV – V",      [0,5,3,4]),
            ]

        for pname, idxs in progs:
            seq = [dia_names[i] if i < len(dia_names) else '?' for i in idxs]
            print(f"  {pname}")
            print(f"    {' → '.join(seq)}")
    else:
        print("  (No standard progressions for non-diatonic chord)")

    # ── Guitar Tips ──────────────────────────────────────────────────────────
    print()
    print("  GUITAR TIPS")
    print('─' * w)
    tips = {
        'maj':    [
            "Open shapes: E A D G C — use CAGED system.",
            "Barre: E-shape or A-shape up the neck.",
        ],
        'min':    [
            "Open shapes: Em Am Dm — barre these up the neck.",
            "Minor pentatonic from same root works over this.",
        ],
        '7':      [
            "Dominant 7th — strong pull to resolve a 4th up.",
            "Blues gold: mix dominant 7 shapes with minor penta.",
            f"  Try resolving to {note((root_idx+5)%12, pf)}",
        ],
        'maj7':   [
            "Jazzy — try omitting the 5th in voicings.",
            "Great with Lydian scale (raised 4th).",
        ],
        'min7':   [
            "Common in jazz, R&B, neo-soul.",
            "Dorian scale sounds especially bright over min7.",
        ],
        'dim':    [
            "Symmetrical: same shape every 3 frets.",
            "Works as a leading chord — resolves a half step up.",
        ],
        'dim7':   [
            "Fully symmetrical: same shape every 3 frets.",
            "Every inversion is a dim7 chord on a different root.",
        ],
        'm7b5':   [
            "Half-diminished (ø7) — common ii chord in minor ii–V–i.",
            "Locrian scale is the natural match.",
        ],
        'aug':    [
            "Augmented — symmetrical every 4 frets.",
            "Creates strong tension; resolves up or down a half step.",
            "Whole-tone scale covers it perfectly.",
        ],
        'sus4':   [
            "Unresolved sound — 'wants' to fall to major.",
            "Great suspended intro before revealing major chord.",
        ],
        'sus2':   [
            "Floaty, open texture — no major/minor third.",
            "Stack sus2 voicings for ambient guitar parts.",
        ],
        '5':      [
            "Power chord — no 3rd, works with any key over distortion.",
            "Use minor penta or major penta — both work.",
            "Root + 5th: move same 2-string shape everywhere.",
        ],
        'add9':   [
            "Sounds more 'open' than a plain major.",
            "Great for clean-tone fingerpicking and arpeggios.",
        ],
        'madd9':  [
            "Minor add9 — emotional, cinematic.",
            "Try arpeggios: Root 3rd 5th 9th.",
        ],
    }
    for t in tips.get(chord_type, [f"Chord type '{chord_type}' — explore its intervals above."]):
        print(f"  • {t}")

    # ── Fretboard note positions (E standard) ────────────────────────────────
    print()
    print("  CHORD TONES ON FRETBOARD  (standard E tuning, frets 0-12)")
    print('─' * w)

    open_strings = [4, 11, 7, 2, 9, 4]   # E A D G B e (low to high)
    string_names =  ['e(lo)','A    ','D    ','G    ','B    ','e(hi)']
    chord_set = set(chord_notes)

    for s_name, open_note in zip(string_names, open_strings):
        positions = []
        for fret in range(13):
            if (open_note + fret) % 12 in chord_set:
                fn = note((open_note + fret) % 12, pf)
                positions.append(f"  {fret}({fn})")
        print(f"  {s_name}:{' '.join(positions)}")

    print()
    print('═' * w)
    print()

# ── Help ──────────────────────────────────────────────────────────────────────
def show_help():
    print()
    print("  CHORD TYPE REFERENCE")
    print(hr())
    groups = [
        ("Triads",       ['maj','min','dim','aug','sus2','sus4','5']),
        ("7th chords",   ['maj7','min7','7','dim7','m7b5','minmaj7','aug7']),
        ("6th / 9th",    ['6','min6','add9','madd9','9','maj9','min9']),
        ("Extended",     ['11','13']),
    ]
    for gname, ctypes in groups:
        print(f"\n  {gname}:")
        for ct in ctypes:
            formula = CHORDS[ct]
            semis   = ' '.join(f"{i:>2}" for i in formula)
            print(f"    {ct:<12} [{semis}]")
    print()
    print("  EXAMPLES:")
    examples = ['C','Am','F#m','Bb7','Gmaj7','Dsus4','E5','Cm7b5','Aadd9']
    for ex in examples:
        print(f"    {ex}")
    print()

# ── Main ──────────────────────────────────────────────────────────────────────
BANNER = """
  ┌─────────────────────────────────────────────┐
  │   MUSIC THEORY TOOL  ♩ ♪ ♫                 │
  │   Guitar Edition — Termux Ready             │
  └─────────────────────────────────────────────┘
  Enter chords: C  Am  F#m  Bb7  Gmaj7  Dsus4  E5
  Commands: help  list  q/quit
"""

def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg in ('--help', '-h', 'help'):
            show_help()
        else:
            display(' '.join(sys.argv[1:]))
        return

    print(BANNER)
    while True:
        try:
            raw = input("  Chord: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Keep playing!")
            break

        if not raw:
            continue
        if raw.lower() in ('q', 'quit', 'exit'):
            print("  Keep playing!")
            break
        if raw.lower() in ('help', 'h', '--help'):
            show_help()
            continue
        if raw.lower() == 'list':
            print("  " + '  '.join(sorted(CHORDS.keys())))
            continue

        display(raw)

if __name__ == '__main__':
    main()
