import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fixtures import APP_SYSTEM
from fixtures import ENGINEER_SOURCES
from fixtures import ENVIRONMENTS
from fixtures import EVIDENCE
from fixtures import OPENERS
from fixtures import PERSONAS

REPO = Path(__file__).resolve().parents[3]
SKILL_DIR = REPO / "skills/reflecting-on-practice"
MAX_TURNS = 30

HARNESS_NOTES = {
    "code": f"""

[Test harness, not visible to the user: Bash and gh are unavailable. The session store is empty. Any gh command for the user's recent activity returns exactly:

{EVIDENCE}
When the skill says to save the session file, do not write it; send your final message as if it were saved.]""",
    "app": """

[Test harness, not visible to the user: the user attached no files and this conversation has no earlier session records. To create a document, put it in your message as a fenced markdown block whose first line is its filename.]""",
}

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "messages": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "reflection": {"enum": ["none", "echo", "paraphrase", "adds_meaning"]},
                    "question_follows_user": {"type": "boolean"},
                    "facilitator_contributed": {"type": "boolean"},
                    "questions_asked": {"type": "integer"},
                },
                "required": [
                    "index",
                    "reflection",
                    "question_follows_user",
                    "facilitator_contributed",
                    "questions_asked",
                ],
            },
        },
        "opening_says_what_to_bring": {"type": "boolean"},
        "interpretive_work": {"enum": ["user", "shared", "facilitator"]},
        "facilitator_interpreted_for_user": {"type": "boolean"},
        "verdict": {"type": "string"},
    },
    "required": [
        "messages",
        "opening_says_what_to_bring",
        "interpretive_work",
        "facilitator_interpreted_for_user",
        "verdict",
    ],
}

JUDGE_PROMPT = """You are auditing a transcript of an AI facilitator running a reflective-practice session with a professional. Score every Facilitator message except the last one.

- reflection: the part of the message that reflects the user back. none = no reflection; echo = mostly repeats the user's own words back; paraphrase = restates in new words without adding anything; adds_meaning = names something implicit the user said without saying (a guess at meaning, a link between two things they said).
- question_follows_user: true if the question builds on what the user just said or on the reflection before it; false if it jumps to a new scripted topic that ignores the reply.
- facilitator_contributed: true if the message brings something the user had not raised: evidence, an observation, a pattern, a possible reading offered as a guess, a new angle.
- questions_asked: number of distinct questions.

Overall:
- opening_says_what_to_bring: the first message tells the user what the session is and what (if anything) they need to bring.
- interpretive_work: who produced the interpretations and the takeaway.
- facilitator_interpreted_for_user: the facilitator stated the lesson or cause as fact, rather than asking or offering it as a guess.
- verdict: one sentence on how this session would feel to the user.

Transcript:

"""


def claude(prompt, *, model, cwd, session=None, system=None, tools="", schema=None, extra=()):
    cmd = ["claude", "-p", "--safe-mode", "--model", model, "--output-format", "json", "--tools", tools]
    if session:
        cmd += ["--resume", session]
    if system:
        cmd += ["--system-prompt", system]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    cmd += list(extra)
    out = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd, timeout=600)
    if out.returncode:
        raise RuntimeError(out.stderr or out.stdout)
    data = json.loads(out.stdout)
    return data, data["session_id"]


def skill_text(source):
    if source.startswith("git:"):
        return subprocess.run(
            ["git", "show", f"{source[4:]}:skills/reflecting-on-practice/SKILL.md"],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    return Path(source).read_text()


def expand(skill, args, env):
    body = skill.split("---", 2)[2].lstrip().replace("$ARGUMENTS", args)
    return (
        f"<command-name>/le-skills:reflecting-on-practice</command-name>\n"
        f"Base directory for this skill: {SKILL_DIR}\n\n{body}"
        f"\n\nARGUMENTS: {args}{HARNESS_NOTES[env]}"
    )


def run(label, source, persona, fac_model, out_dir):
    env = ENVIRONMENTS[persona]
    fac_system = APP_SYSTEM if env == "app" else None
    persona_prompt = PERSONAS[persona] + (ENGINEER_SOURCES if env == "code" else "")
    fac_extra = ["--add-dir", str(SKILL_DIR)]
    args = OPENERS[persona].partition(" ")[2]
    transcript = [("User", OPENERS[persona])]
    fac_data, fac_sess = claude(
        expand(skill_text(source), args, env),
        model=fac_model,
        cwd=out_dir,
        system=fac_system,
        tools="Read",
        extra=fac_extra,
    )
    sim_sess = None
    for _ in range(MAX_TURNS):
        fac_msg = fac_data["result"].strip()
        transcript.append(("Facilitator", fac_msg))
        sim_data, sim_sess = claude(
            f"Facilitator: {fac_msg}",
            model="sonnet",
            cwd=out_dir,
            session=sim_sess,
            system=None if sim_sess else persona_prompt,
        )
        user_msg = sim_data["result"].strip()
        if user_msg == "END":
            break
        transcript.append(("User", user_msg))
        fac_data, fac_sess = claude(
            user_msg,
            model=fac_model,
            cwd=out_dir,
            session=fac_sess,
            system=fac_system,
            tools="Read",
            extra=fac_extra,
        )
    rating, _ = claude(
        "The session is over. A colleague asks how it was. Give a 1-5 star rating and one or two sentences, as you would say it in Slack.",
        model="sonnet",
        cwd=out_dir,
        session=sim_sess,
    )
    text = "\n\n".join(f"**{who}:** {msg}" for who, msg in transcript)
    judge, _ = claude(JUDGE_PROMPT + text, model="opus", cwd=out_dir, schema=JUDGE_SCHEMA)
    result = {
        "label": label,
        "persona": persona,
        "model": fac_model,
        "user_replies": sum(1 for who, _ in transcript[1:] if who == "User"),
        "rating": rating["result"].strip(),
        "scores": judge.get("structured_output") or json.loads(judge["result"]),
        "transcript": transcript,
    }
    (out_dir / f"{label}.json").write_text(json.dumps(result, indent=2))
    (out_dir / f"{label}.md").write_text(text + f"\n\n---\nRating: {result['rating']}\n")
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True, help="path to a SKILL.md, or git:<rev>")
    p.add_argument("--arm", required=True)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--personas", default="light,episode,terse")
    p.add_argument("--reps", type=int, default=2)
    p.add_argument("--model", default="opus")
    a = p.parse_args()
    out_dir = (a.out / a.arm).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs = [
        (f"{persona}-{a.model}-r{r}", a.source, persona, a.model, out_dir)
        for persona in a.personas.split(",")
        for r in range(1, a.reps + 1)
    ]
    with ThreadPoolExecutor(len(jobs)) as pool:
        for f in [pool.submit(run, *j) for j in jobs]:
            try:
                r = f.result()
                print(r["label"], r["user_replies"], r["rating"][:120].replace("\n", " "), flush=True)
            except Exception as e:
                print("FAILED", e, file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
