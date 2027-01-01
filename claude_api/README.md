# ask.py

Takes a description of a video and returns its structure as a Python dict:
title, topic, format, hook.

It is a tool, not a program. Other programs import it and call
`claude_answer_to_a_dict(question)`. Running the file directly executes one
example call so you can check it still works.

## What you need

- Python 3.14 with the project's virtual environment active
- `pip install anthropic`
- An Anthropic API key in `.env` beside this file:

      ANTHROPIC_API_KEY=your_key_here

- Credit on the API account. A paid Claude subscription does not include API
  access; billing is prepaid credits at platform.claude.com.

`.env` is in `.gitignore` and must stay there.

## How to run it

    python ask.py

Diagnostics (tokens in, tokens out, cost) go to stderr. The data goes to
stdout, so you can redirect it and get a clean file:

    python ask.py > out.json

## What it costs

Measured over ten runs on 31 December 2026, Haiku 5.5, thinking disabled:

| | |
|---|---|
| Cost per call | about 0.0098 cents |
| Parsed on the first attempt | 10 of 10 |

Cost varies about 20% between identical calls. Quote from the high end, not
the average.

A failed parse costs a full extra call. At three attempts, the worst case is
three times the price for one result.

## Known limits

These are the boundary of what the tool does, not defects waiting to be fixed.
Observed 31 December 2026 and 1 January 2027.

**It invents rather than leaving a field empty.** Given a thin description with
no hook in it, it writes one. Tested with *"Recorrido por el taller. 2 minutos,
cámara en mano, sin narración."* — eleven words, no spoken line — and it
returned a hook, a soundtrack and a shot list, none of which were in the input.
Nothing in the output marks invented fields, so they are indistinguishable from
extracted ones. **Do not feed this a back catalogue and trust the result
unreviewed.**

**`title` and `hook` can come back identical.** When the source has only one
usable sentence, it is used for both and `title` carries no information.

**`format` has no boundary.** It can return the shooting setup alone, or the
setup plus duration plus the closing shot in one string. The fields are shown
by example and never defined, so the model infers what each one means and
infers differently for different inputs.

**The output shape is not guaranteed.** About one or two calls in ten come back
wrapped in markdown code fences and fail to parse. The retry covers it; no
wording of the prompt removes it. A response schema does — not implemented here.

**Not tested:** English input against the Spanish example, and input with almost
no information at all.