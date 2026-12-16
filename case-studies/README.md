# Three worked assessment reviews

These fictional teaching examples demonstrate report review, prioritization and closure. No real organization was assessed. The records simulate decisions from supplied artifacts. Do not present them as paid testing or newly discovered vulnerabilities.

## 01 · Student portal permissions

[Client PDF](01-portal.pdf) · [Word](01-portal.docx) · [HTML](01-portal.html) · [Anonymous summary](01-portal-portfolio.json)

**Question**  Can a coordinator change answers on a student’s behalf? The supplied role matrix contains both a permitted read and a denied read with HTTP 200. The status code alone cannot establish which business action succeeded. The decisive fields are the actor, object owner, expected decision and recorded effect. See the [fictional matrix](../tests/fixtures/access-matrix.csv).

**Judgment**  The recorded coordinator edit conflicts with the policy. Classify it as an integrity issue. Avoid claiming data disclosure. Keep the two conforming reads as inventory and the pending decision under review. The worked dashboard extends the exercise with six other fictional observations.

**Handoff**  Registrar applications owns the correction. Verify that coordinators can still make decisions while student answers remain unchanged. Require dated evidence for both outcomes.

## 02 · Branch controls

[Client PDF](02-branch.pdf) · [Word](02-branch.docx) · [HTML](02-branch.html) · [Anonymous summary](02-branch-portfolio.json)

**Question**  Does an inventory entry establish risk? A branch gateway appears in the device register. Separately, a supplied configuration record identifies an expired transport exception. A log configuration shows seven days of retention against an illustrative thirty-day policy.

**Judgment**  Keep the device register entry separate. Prioritize the confirmed transport discrepancy because business records are involved. The secondary archive reduces immediate impact of the retention gap. The report does not assume an incident occurred.

**Handoff**  Infrastructure owns the transport profile. Operations owns retention. Require a dated configuration comparison and a retention review before closure.

## 03 · Retest verification

[Retest PDF](03-retest.pdf) · [Word](03-retest.docx) · [HTML](03-retest.html) · [Anonymous summary](03-retest-portfolio.json)

**Question**  Does a change to one log destination fix all copies? The initial evidence includes case text in two outputs. The first correction removed the text only from the primary log.

**Decision**  Reopen the item because the secondary output still contains the same data. The second review shows only event identifiers in both outputs. Resolve against the original acceptance criteria. Record both outcomes so the failed first retest remains visible.

## Explore safely

The file training.vf4 is a disposable example with a publicly known passphrase. Use only for training. Never add real assessments to this file.

From a source checkout with dependencies installed, stop the normal server and run the following in an isolated test directory within the checkout.

```sh
python -m vaptforge --db practice/forge.vf4 serve --open
```

Choose **Set up vault → Restore from an encrypted backup**. Pick training.vf4, enter your name and type `Training-only-4!` in both password fields. Later launches in this practice directory use **Unlock vault**. Never overwrite a working vault. The desktop equivalent requires a separate empty Windows profile.

Regenerate the practice files with `python tools/cases.py`. Encrypted bytes and generated dates change each run. The Windows release contains no training records.
