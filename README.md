# CV Tailor

A small CLI tool that tailors your CV and drafts a cover letter for a specific
job posting, using the Claude API.

**What it does not do:** it does not log into LinkedIn, scrape it, or submit
anything on your behalf. Automating actions on LinkedIn (auto-applying,
auto-connecting, etc.) violates LinkedIn's Terms of Service and risks account
suspension. This tool only produces text files for you to review and paste in
yourself.

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-api-key
```

## Usage

1. Save your base CV as a text/Markdown file (e.g. `cv.md`).
2. Save the job description as a text file (e.g. `job.txt`) — copy/paste it
   from the LinkedIn posting or wherever you found it.
3. Run:

```bash
python cv_tailor.py --cv cv.md --job job.txt --out-dir output/
```

This writes `output/tailored_cv.md` and `output/cover_letter.md`. Review both,
make any edits you want, then apply on LinkedIn (or wherever) yourself.

## Notes

- The tool never invents experience, employers, or qualifications — it only
  reorders and re-emphasizes what's already in your base CV.
- Run it once per job posting; each run is independent.
