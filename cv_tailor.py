#!/usr/bin/env python3
"""Tailor a CV and draft a cover letter for a specific job posting using Claude.

This tool does not touch LinkedIn or any other platform - it only produces
text you review and submit yourself. Automating submission on LinkedIn
violates its Terms of Service and risks your account being restricted.
"""

import argparse
from pathlib import Path

import anthropic

MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """You are a career assistant that tailors CVs and writes cover letters.

Given a base CV and a job description, produce:
1. A tailored version of the CV that emphasizes the experience, skills, and \
achievements most relevant to this specific role.
2. A concise, specific cover letter (3-4 paragraphs) that connects the \
candidate's background to the role's stated requirements.

Never invent experience, skills, dates, employers, or qualifications that \
aren't in the original CV - reorder, re-emphasize, and rephrase, don't \
fabricate. Output both documents in Markdown, separated by these exact \
level-1 headings: "# Tailored CV" and "# Cover Letter"."""


def tailor(cv_text: str, job_text: str) -> str:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=8000,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"## Base CV\n\n{cv_text}\n\n## Job Description\n\n{job_text}",
            }
        ],
    )
    return "".join(block.text for block in response.content if block.type == "text")


def split_output(output: str) -> tuple[str, str]:
    marker = "# Cover Letter"
    idx = output.find(marker)
    if idx == -1:
        return output.strip(), ""
    return output[:idx].strip(), output[idx:].strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cv", required=True, type=Path, help="Path to your base CV (Markdown or plain text)")
    parser.add_argument("--job", required=True, type=Path, help="Path to the job description (plain text)")
    parser.add_argument(
        "--out-dir",
        default=Path("."),
        type=Path,
        help="Directory to write tailored_cv.md and cover_letter.md (default: current directory)",
    )
    args = parser.parse_args()

    cv_text = args.cv.read_text()
    job_text = args.job.read_text()

    output = tailor(cv_text, job_text)
    cv_section, letter_section = split_output(output)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    cv_path = args.out_dir / "tailored_cv.md"
    letter_path = args.out_dir / "cover_letter.md"
    cv_path.write_text(cv_section + "\n")
    letter_path.write_text(letter_section + "\n")

    print(f"Wrote {cv_path}")
    print(f"Wrote {letter_path}")
    print("Review both before submitting - nothing here is sent anywhere automatically.")


if __name__ == "__main__":
    main()
