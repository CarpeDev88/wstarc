# Local chapter fork template

Fork WSTARC for your county/state. Keep the snow clean: same code, local primary sources.

1. Fork/copy this repo. Rename chapter in `chapter.json` (copy from `chapter.example.json`).
2. Replace Oregon phones/law with your jurisdiction's primary sources. Never guess a deadline or phone.
3. Keep: CODE.md, agent safety/privacy, evals, correction history, AI disclosure, not-legal-advice.
4. Run `python3 scripts/build_site.py && python3 scripts/validate.py && python3 -m unittest discover -s tests`.
5. Ask trusted doors permission before posting. Silence = no. One follow-up, then stop.
6. Publish corrections openly. Mistakes recorded are mistakes easier to see and correct.

Chapter stewards are answerable for their fork. No brand, no paywall, no promises, no cold spam, no private data in public logs.
