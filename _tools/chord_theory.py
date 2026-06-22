#!/usr/bin/env python3
"""
Guitar Music Theory Tool - Chord reference for triads, scales, and progressions
Usage: python chord_theory.py [chord]  OR  run interactively
"""

import sys
import re

NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

ENHARMONICS = {
    'Db': 'C#', 'Eb': 'D#', 'Fb': 'E', 'Gb': 'F#',
    'Ab': 'G#', 'Bb': 'A#', 'Cb': 'B',
    'E#': 'F', 'B#': 'C',
}

FLAT_NAMES = {
    'C#': 'Db', 'D#': 'Eb', 'F#': 'Gb', 'G#': 'Ab', 'A#': 'Bb'
}

INTERVAL_NAMES = {
    0: 'R',   1: 'm2',  2: 'M2',  3: 'm3',  4: 'M3',
    5: 'P4',  6: 'TT',  7: 'P5',  8: 'm6',  9: 'M6',
    10: 'm7', 11: 'M7', 12: 'Oct'
}

# Chord formulas: semitone offsets from root
CHORD_TYPES = {
    '':    {'name': 'Major',          'intervals': [0, 4, 7]},
    'm':   {'name': 'Minor',          'intervals': [0, 3, 7]},
    'dim': {'name': 'Diminished',     'intervals': [0, 3, 6]},
    'aug': {'name': 'Augmented',      'intervals': [0, 4, 8]},
    '5':   {'name': 'Power Chord',    'intervals': [0, 7]},
    'sus2':{'name': 'Suspended 2nd',  'intervals': [0, 2, 7]},
    'sus4':{'name': 'Suspended 4th',  'intervals': [0, 5, 7]},
    '7':   {'name': 'Dominant 7th',   'intervals': [0, 4, 7, 10]},
    'maj7':{'name': 'Major 7th',      'intervals': [0, 4, 7, 11]},
    'm7':  {'name': 'Minor 7th',      'intervals': [0, 3, 7, 10]},
    'dim7':{'name': 'Diminished 7th', 'intervals': [0, 3, 6, 9]},
    'm7b5':{'name': 'Half-Diminished','intervals': [0, 3, 6, 10]},
    'mmaj7':{'name':'Minor Major 7th','intervals': [0, 3, 7, 11]},
    'add9':{'name': 'Add 9',          'intervals': [0, 4, 7, 14]},
    'madd9':{'name':'Minor Add 9',    'intervals': [0, 3, 7, 14]},
    '6':   {'name': 'Major 6th',      'intervals': [0, 4, 7, 9]},
    'm6':  {'name': 'Minor 6th',      'intervals': [0, 3, 7, 9]},
    '9':   {'name': 'Dominant 9th',   'intervals': [0, 4, 7, 10, 14]},
    'maj9':{'name': 'Major 9th',      'intervals': [0, 4, 7, 11, 14]},
    'm9':  {'name': 'Minor 9th',      'intervals': [0, 3, 7, 10, 14]},
}

# Scale formulas: semitone steps
SCALES = {
    'Major (Ionian)':       [0, 2, 4, 5, 7, 9, 11],
    'Natural Minor (Aeolian)':[0, 2, 3, 5, 7, 8, 10],
    'Harmonic Minor':       [0, 2, 3, 5, 7, 8, 11],
    'Melodic Minor':        [0, 2, 3, 5, 7, 9, 11],
    'Major Pentatonic':     [0, 2, 4, 7, 9],
    'Minor Pentatonic':     [0, 3, 5, 7, 10],
    'Blues':                [0, 3, 5, 6, 7, 10],
    'Dorian':               [0, 2, 3, 5, 7, 9, 10],
    'Phrygian':             [0, 1, 3, 5, 7, 8, 10],
    'Lydian':               [0, 2, 4, 6, 7, 9, 11],
    'Mixolydian':           [0, 2, 4, 5, 7, 9, 10],
    'Locrian':              [0, 1, 3, 5, 6, 8, 10],
}

# Which scales contain a given chord type (by intervals)
CHORD_SCALE_FIT = {
    '':    ['Major (Ionian)', 'Lydian', 'Mixolydian', 'Major Pentatonic'],
    'm':   ['Natural Minor (Aeolian)', 'Dorian', 'Phrygian', 'Minor Pentatonic', 'Blues'],
    'dim': ['Locrian', 'Harmonic Minor'],
    'aug': ['Harmonic Minor', 'Melodic Minor'],
    '7':   ['Mixolydian', 'Blues'],
    'maj7':['Major (Ionian)', 'Lydian'],
    'm7':  ['Dorian', 'Natural Minor (Aeolian)', 'Phrygian'],
    'dim7':['Harmonic Minor'],
    'm7b5':['Locrian'],
}

def normalize_note(note):
    """Resolve enharmonics to sharp notation."""
    if note in ENHARMONICS:
        return ENHARMONICS[note]
    return note

def note_index(note):
    note = normalize_note(note)
    return NOTES.index(note)

def note_at(root_idx, semitones):
    return NOTES[(root_idx + semitones) % 12]

def parse_chord(chord_str):
    """Parse a chord string into (root, chord_type_key, original_root)."""
    chord_str = chord_str.strip()
    m = re.match(r'^([A-G][#b]?)(.*)', chord_str)
    if not m:
        return None, None, None
    original_root = m.group(1)
    quality = m.group(2).strip()

    quality_map = {
        'M': '', 'maj': '', 'Maj': '', 'MAJ': '',
        'min': 'm', 'MIN': 'm', 'Mi': 'm',
        'o': 'dim', '°': 'dim',
        '+': 'aug',
        'M7': 'maj7', 'Maj7': 'maj7',
        'dom7': '7',
    }
    if quality in quality_map:
        quality = quality_map[quality]

    root = normalize_note(original_root)
    return root, quality, original_root

def get_chord_notes(root, quality):
    """Return list of (note, interval_name) tuples."""
    if quality not in CHORD_TYPES:
        return None
    root_idx = note_index(root)
    formula = CHORD_TYPES[quality]['intervals']
    result = []
    for semitones in formula:
        n = note_at(root_idx, semitones % 12)
        interval = INTERVAL_NAMES.get(semitones, f'+{semitones}')
        result.append((n, interval))
    return result

def get_scale_notes(root, scale_name):
    root_idx = note_index(root)
    return [note_at(root_idx, s) for s in SCALES[scale_name]]

def chord_fits_scale(chord_notes_set, scale_notes_set):
    return chord_notes_set.issubset(scale_notes_set)

def find_compatible_scales(root, quality):
    """Find all scales where ALL chord tones are in the scale."""
    if quality not in CHORD_TYPES:
        return []
    chord_note_list = [n for n, _ in get_chord_notes(root, quality)]
    chord_set = set(chord_note_list)
    compatible = []
    for scale_name, steps in SCALES.items():
        root_idx = note_index(root)
        scale_set = set(note_at(root_idx, s) for s in steps)
        if chord_set.issubset(scale_set):
            scale_notes = [note_at(root_idx, s) for s in steps]
            compatible.append((scale_name, scale_notes))
    return compatible

def get_relative(root, quality):
    """Return relative major or minor."""
    root_idx = note_index(root)
    if quality == '' or quality == 'maj7' or quality == '6' or quality == 'add9':
        # Relative minor is 9 semitones up (or 3 down)
        rel_root = NOTES[(root_idx + 9) % 12]
        return rel_root, 'm', 'Relative Minor'
    elif quality in ('m', 'm7', 'm6', 'madd9', 'm9'):
        # Relative major is 3 semitones up
        rel_root = NOTES[(root_idx + 3) % 12]
        return rel_root, '', 'Relative Major'
    return None, None, None

def diatonic_chords(root, scale_name):
    """Build triads on each scale degree."""
    steps = SCALES.get(scale_name)
    if not steps:
        return []
    root_idx = note_index(root)
    scale = [note_at(root_idx, s) for s in steps]
    chords = []
    for i, note in enumerate(scale):
        # Get 3rd and 5th above this note within scale
        third = scale[(i + 2) % len(scale)]
        fifth = scale[(i + 4) % len(scale)]
        n_idx = note_index(note)
        t_idx = note_index(third)
        f_idx = note_index(fifth)
        third_interval = (t_idx - n_idx) % 12
        fifth_interval = (f_idx - n_idx) % 12
        if third_interval == 4 and fifth_interval == 7:
            q = ''
        elif third_interval == 3 and fifth_interval == 7:
            q = 'm'
        elif third_interval == 3 and fifth_interval == 6:
            q = 'dim'
        elif third_interval == 4 and fifth_interval == 8:
            q = 'aug'
        else:
            q = '?'
        degree = ['I','II','III','IV','V','VI','VII'][i % 7]
        if q == 'm':
            degree = degree.lower()
        elif q == 'dim':
            degree = degree.lower() + '°'
        chords.append((degree, note, q))
    return chords

def format_note(note, use_flat=False):
    if use_flat and note in FLAT_NAMES:
        return FLAT_NAMES[note]
    return note

def prefer_flats(root, original_root=None):
    """Some keys conventionally use flats."""
    flat_keys = {'F', 'Bb', 'Eb', 'Ab', 'Db', 'Gb'}
    # If user typed a flat note explicitly, respect that
    if original_root and 'b' in original_root and original_root[0].isupper():
        return True
    return root in flat_keys or (original_root in flat_keys if original_root else False)

def chord_display(note, quality):
    """Display chord name nicely."""
    type_info = CHORD_TYPES.get(quality)
    if type_info:
        return f"{note}{quality}"
    return f"{note}{quality}"

def print_separator(char='─', width=60):
    print(char * width)

def print_header(title, width=60):
    print_separator('═', width)
    print(f"  {title}")
    print_separator('═', width)

def analyze_chord(chord_str):
    root, quality, original_root = parse_chord(chord_str)
    if root is None:
        print(f"  Could not parse: '{chord_str}'")
        return

    if quality not in CHORD_TYPES:
        print(f"  Unknown chord type: '{quality}' for root {root}")
        print("  Known types: " + ', '.join(
            f"{t or 'Major'}" for t in sorted(CHORD_TYPES.keys())
        ))
        return

    use_flat = prefer_flats(root, original_root)
    display_root = format_note(root, use_flat)
    chord_name = f"{display_root}{quality}"
    type_name = CHORD_TYPES[quality]['name']

    print_header(f"{chord_name}  —  {type_name} Chord")

    # ── Chord Tones ──────────────────────────────────────────
    notes_with_intervals = get_chord_notes(root, quality)
    print("\n  CHORD TONES")
    print_separator('─')
    col_w = 8
    note_line   = "  "
    interv_line = "  "
    for note, interval in notes_with_intervals:
        disp = format_note(note, use_flat)
        note_line   += f"{disp:<{col_w}}"
        interv_line += f"{interval:<{col_w}}"
    print(note_line)
    print(interv_line)

    # ── Relative Major / Minor ────────────────────────────────
    rel_root, rel_q, rel_label = get_relative(root, quality)
    if rel_root:
        rel_name = CHORD_TYPES.get(rel_q, {}).get('name', '')
        print(f"\n  {rel_label}: {rel_root}{rel_q}  ({rel_name})")

    # ── Compatible Scales ─────────────────────────────────────
    print("\n  COMPATIBLE SCALES")
    print_separator('─')
    compatible = find_compatible_scales(root, quality)
    if compatible:
        for scale_name, scale_notes in compatible:
            disp_notes = [format_note(n, use_flat) for n in scale_notes]
            print(f"  {scale_name:<28}  {', '.join(disp_notes)}")
    else:
        print("  None found (augmented chords don't fit neatly in diatonic scales)")

    # ── Diatonic Chords (best-fit scale) ─────────────────────
    best_scale = None
    if quality in ('', 'maj7', '6', 'add9', '7'):
        best_scale = 'Major (Ionian)'
    elif quality in ('m', 'm7', 'm6'):
        best_scale = 'Natural Minor (Aeolian)'
    elif quality == 'dim':
        best_scale = 'Natural Minor (Aeolian)'
    elif compatible:
        best_scale = compatible[0][0]

    if best_scale:
        print(f"\n  CHORDS IN SAME KEY  ({display_root} {best_scale})")
        print_separator('─')
        diatonic = diatonic_chords(root, best_scale)
        for degree, note, q in diatonic:
            disp = format_note(note, use_flat)
            q_name = CHORD_TYPES.get(q, {}).get('name', q)
            mark = " ◄ you are here" if (note == root and q == quality) else ""
            print(f"  {degree:<5}  {disp}{q:<6}  {q_name}{mark}")

    # ── Chord Pairs that Sound Great ─────────────────────────
    print(f"\n  SOUNDS GREAT WITH")
    print_separator('─')
    good_pairs = get_good_pairs(root, quality, use_flat)
    for label, chords_list in good_pairs:
        chord_strs = ', '.join(c for c in chords_list)
        print(f"  {label:<22}  {chord_strs}")

    # ── Guitar-Friendly Notes ─────────────────────────────────
    print(f"\n  GUITAR TIPS")
    print_separator('─')
    print_guitar_tips(root, quality, use_flat)

    print_separator('═')
    print()

def get_good_pairs(root, quality, use_flat):
    """Return categorized chord suggestions."""
    root_idx = note_index(root)

    def n(semitones, q=''):
        note = NOTES[(root_idx + semitones) % 12]
        note = format_note(note, use_flat)
        return f"{note}{q}"

    results = []

    if quality == '':  # Major chord
        results.append(("Classic I-IV-V",       [n(0), n(5), n(7)]))
        results.append(("I-V-vi-IV (pop)",       [n(0), n(7), n(9,'m'), n(5)]))
        results.append(("I-vi-IV-V",             [n(0), n(9,'m'), n(5), n(7)]))
        results.append(("Relative Minor",        [n(9,'m')]))
        results.append(("Subdominant",           [n(5), n(5,'maj7')]))
        results.append(("Dominant",              [n(7), n(7,'7')]))

    elif quality == 'm':  # Minor chord
        results.append(("i-iv-v (minor)",        [n(0,'m'), n(5,'m'), n(7,'m')]))
        results.append(("i-VI-III-VII",          [n(0,'m'), n(8), n(3), n(10)]))
        results.append(("i-v-VI-III",            [n(0,'m'), n(7,'m'), n(8), n(3)]))
        results.append(("Relative Major",        [n(3)]))
        results.append(("Borrowed V (dominant)", [n(7)]))  # Major V in minor
        results.append(("Subdominant minor",     [n(5,'m')]))

    elif quality == 'dim':
        results.append(("Resolves to",           [n(1), n(1,'m')]))
        results.append(("Works over",            [n(10,'7'), n(5,'7')]))
        results.append(("Passing chords",        [n(0,'dim'), n(3,'dim'), n(6,'dim'), n(9,'dim')]))

    elif quality == 'aug':
        results.append(("Resolves to",           [n(5), n(5,'m')]))
        results.append(("Chromatic approach",    [n(7), n(0)]))

    elif quality == '7':  # Dominant 7th
        results.append(("Resolves to",           [n(5), n(5,'m')]))
        results.append(("12-bar blues",          [n(0,'7'), n(5,'7'), n(7,'7')]))
        results.append(("ii-V-I",                [n(10,'m7'), n(0,'7'), n(5)]))

    elif quality == 'maj7':
        results.append(("ii-maj7 pair",          [n(2,'m7'), n(0,'maj7')]))
        results.append(("Lush progression",      [n(0,'maj7'), n(5,'maj7'), n(2,'m7'), n(7,'7')]))
        results.append(("Relative minor",        [n(9,'m7')]))

    elif quality == 'm7':
        results.append(("ii-V-I",                [n(0,'m7'), n(7,'7'), n(10)]))
        results.append(("Modal progression",     [n(0,'m7'), n(10), n(8)]))
        results.append(("Relative Major",        [n(3,'maj7')]))

    else:
        # Generic suggestions based on circle of fifths neighbors
        results.append(("Circle of 5ths up",    [n(5)]))
        results.append(("Circle of 5ths down",  [n(7)]))
        results.append(("Parallel minor/major", [n(0,'m') if quality == '' else n(0)]))

    return results

def print_guitar_tips(root, quality, use_flat):
    root_idx = note_index(root)

    tips = []

    if quality in ('', 'maj7', '6', 'add9'):
        tips.append(f"Open position if in key of C, G, D, A, E")
        tips.append(f"Barre at fret {capo_fret(root)} for standard barre shape" if root != 'C' else "Natural open C position")

    if quality in ('m', 'm7', 'm6'):
        tips.append(f"Minor pentatonic in {root} is the go-to lead scale")
        tips.append(f"Blues scale adds the b5 ({NOTES[(root_idx+6)%12]}) for tension")

    if quality in ('7', '9'):
        tips.append("Dominant 7ths drive motion - great for blues and funk")
        tips.append("Try omitting the 5th (middle note) for a cleaner voicing")

    if quality == 'dim':
        tips.append("Diminished shapes repeat every 3 frets (symmetric)")
        tips.append("Use as a passing chord between adjacent chords")

    if quality == 'aug':
        tips.append("Augmented shapes repeat every 4 frets (symmetric)")
        tips.append("Creates tension - resolve to the chord a half-step below root")

    if quality == 'sus4':
        tips.append("Sus4 → Major resolution is a classic move (C sus4 → C)")
    if quality == 'sus2':
        tips.append("Sus2 has an open, airy sound - great for intros")

    # Common open tuning note
    open_notes = {'E', 'A', 'D', 'G', 'B'}
    chord_notes = set(n for n, _ in get_chord_notes(root, quality))
    in_open = chord_notes.intersection(open_notes)
    if in_open:
        tips.append(f"Open strings you can use: {', '.join(sorted(in_open))}")

    if not tips:
        tips.append("Try inversions for smoother voice leading between chords")

    for tip in tips:
        print(f"  • {tip}")

def capo_fret(root):
    # How many frets up from E to reach this root (for barre chords)
    e_idx = note_index('E')
    r_idx = note_index(root)
    return (r_idx - e_idx) % 12

def list_chord_types():
    print("\n  SUPPORTED CHORD TYPES")
    print_separator('─')
    print(f"  {'Symbol':<10} {'Name':<25} {'Formula'}")
    print_separator('─')
    for sym, info in sorted(CHORD_TYPES.items(), key=lambda x: len(x[1]['intervals'])):
        formula = '-'.join(INTERVAL_NAMES.get(i, str(i)) for i in info['intervals'])
        display_sym = sym if sym else '(none)'
        print(f"  {display_sym:<10} {info['name']:<25} {formula}")
    print()

def print_usage():
    print("""
  MUSIC THEORY CHORD TOOL
  ─────────────────────────────────────────────────────
  Usage:  python chord_theory.py [chord]
          python chord_theory.py          (interactive)

  Examples:
    Am        A minor triad
    C         C major triad
    G7        G dominant 7th
    F#m7      F# minor 7th
    Bdim      B diminished
    Ebaug     Eb augmented
    Dsus4     D suspended 4th
    Cmaj7     C major 7th

  Special commands (interactive mode):
    ?         Show all chord types
    q / quit  Exit

  Notes: Use # for sharps, b for flats (e.g., Bb, F#)
  ─────────────────────────────────────────────────────
""")

def main():
    if len(sys.argv) > 1:
        chord_str = ' '.join(sys.argv[1:])
        if chord_str in ('?', '--help', '-h', 'help'):
            print_usage()
            list_chord_types()
        else:
            analyze_chord(chord_str)
        return

    print_usage()
    while True:
        try:
            chord_str = input("  Enter chord (or ? for types, q to quit): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Bye!")
            break

        if not chord_str:
            continue
        if chord_str in ('q', 'quit', 'exit'):
            print("  Bye!")
            break
        if chord_str == '?':
            list_chord_types()
            continue
        analyze_chord(chord_str)

if __name__ == '__main__':
    main()
