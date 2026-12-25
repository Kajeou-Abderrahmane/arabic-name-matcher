# Arabic Name Matcher

Finds Arabic names that may be the same but are spelled differently, starting with Moroccan names.

A customer called **Rachid Benali** could appear on another list as **Rashid Bin Ali** or **رشيد بن علي**. A basic search can miss that. This tool compares how the names sound, gives a score, and explains why.

> **Status: early version.** The 220 name pairs were drafted with AI help. A person then checked all of them: 37 without seeing the draft labels, and 183 with the labels visible.

## Example

```bash
python -m arabic_name_matcher "Rachid Benali" "Rashid Bin Ali"
```

```
Possible match, a person should check
Score: 1.00
- rachid / rashid: French "ch" and English "sh" are the same sound
- benali / bin ali: the prefix can be joined or separate
```

It needs Python 3.9 or newer and no other packages.

## Results

There are 220 made-up name pairs. I used 113 to build the rules and kept 107 back. These results are from the 107 held-back pairs:

| Method | Same names found | Different names wrongly flagged |
|---|---|---|
| Basic spelling comparison | 45 of 62 | 29 of 45 |
| **This tool** | **58 of 62** | **2 of 45** |

Basic spelling comparison is Python's `difflib`, using the threshold that worked best on the first 113 pairs. It cannot compare Arabic script with Latin letters. Without those pairs, it found 45 of 54 and this tool found 50 of 54.

**These numbers are probably optimistic.** The rules and the pairs were written together, so real data would be harder.

### What the human check changed

The reviewer agreed with 217 of the 220 draft labels and changed 3 from "same" to "different". All 3 changes came from the 37 pairs checked without seeing the draft labels. Seeing a label can influence the answer, so the other 183 are a weaker check.

| Pair | Why it is a hard case |
|---|---|
| Al Alaoui / Alaoui | Is a name without "Al" still the same name? |
| Karim El Amrani / Karim Amrani | The same question with "El" |
| Belkacem / Belgacem | Is "k" or "g" just a spelling choice here? |

The rules were not changed afterwards, so the tool still flags all three. Two of the 37 labels were not fully independent, because they were discussed during the review: Ishak / Ishaq and the Karim pair. The labels are not fully consistent on "El" and "Al": El Idrissi / Idrissi and El Khattabi / Khattabi are labelled "same".

### Known mistakes

| Pair | Problem |
|---|---|
| Hussein / Houcine | Missed: the French "c" is read as "k" |
| Kacem / Qasim | Missed: same reason |
| Lekbir / El Kebir | Missed: the shortened "L" is not recognised |
| Salah Eddine / Salaheddine | Missed: joined words are not always recognised |
| Nadia / Nada | Wrongly flagged: too similar in sound |
| Al Alaoui / Alaoui | Flagged, but the reviewer says different |
| محمد / Mahmoud | Wrongly flagged: found while building the rules |

I did not fix these after seeing the held-back results, because that would make the score unfair. Fixing them needs new test pairs.

## How it works

1. **Split the name** and handle prefixes such as Abdel, Ben and El.
2. **Turn it into sounds**, so `ch` and `sh`, or `ou` and `u`, agree.
3. **Count the differences.** A changed vowel costs little, a changed consonant costs more.
4. **Give a score** from 0 to 1. Pairs at 0.85 or above are flagged for a person to check.

The rules are in [`matcher.py`](arabic_name_matcher/matcher.py).

## Run the tests

```bash
python -m unittest discover -s tests -t .
python evaluate.py --split test --errors
```

## Limitations

- A matching name does not prove that two people are the same. Date of birth, nationality or ID is still needed.
- It was built around Moroccan spelling. Other countries are not tested.
- It has no sanctions list and is not ready for real compliance checks.
- The data has no real customers. It uses common names in made-up combinations.

## Files

```
arabic_name_matcher/   The checker
data/name_pairs.csv    The labelled name pairs
evaluate.py            Compares the checker with basic spelling
tests/                 Automated tests
```

## License

MIT. See [LICENSE](LICENSE).
