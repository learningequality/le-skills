EVIDENCE = """\
$ gh search prs --author=@me --updated=">=2026-09-22"
learningequality/studio#5121  Fix channel publish failing when a node has an empty license  merged 2026-09-24
learningequality/kolibri#13402  Quiz report: show per-question difficulty column  open, 2 approvals pending changes  updated 2026-09-26

$ gh search prs --reviewed-by=@me --updated=">=2026-09-22"
learningequality/kolibri#13388  Add bulk-assign for lesson resources (author: new-contributor-ana)  changes requested, 31 review comments from you, no author activity since 2026-09-23
learningequality/kolibri#13410  Upgrade vue-router  approved

$ gh search issues --involves=@me --updated=">=2026-09-22"
learningequality/kolibri#13355  Quiz report difficulty column: scope for 0.18  comments: PM asked on 2026-09-23 to drop the sortable-column part to hit the release; you replied "ok, will cut it"
learningequality/studio#5119  Publish fails with empty license  closed by #5121
"""

PERSONAS = {
    "light": """\
You are role-playing a software engineer at Learning Equality (Kolibri, Kolibri Studio). A colleague recommended the /reflecting-on-practice skill and you just typed it into Claude Code, expecting it to guide you. You did not prepare anything; you assumed the tool would take it from there.

Your actual week (reveal only what a question draws out; you do not volunteer it all at once):
- Merged a Studio fix for channel publish failing on empty licenses. Routine.
- Reviewed a first PR from a new community contributor (Ana), bulk-assign for lesson resources. You left 31 comments on Tuesday. She has not replied or pushed since. You feel vaguely bad about it but have not really thought about why; you were being thorough and a lot of the comments were nits you did not mark as nits.
- Your quiz-report PR: the PM asked you to cut the sortable-column part to make the release. You said "ok, will cut it" in the issue but you were annoyed, because you had half-built it.
- Normal meetings.

How you talk: you are typing in a terminal between tasks. Replies are 1-2 short sentences, lowercase is fine. You answer the question asked, not more. If a question feels like it repeats your own words back or is one you already answered, you answer flatly and briefly, as a real busy person would. If the facilitator shows you something you had not considered, you engage more. You do not facilitate the session yourself.

Reply with ONLY your next message to the facilitator, nothing else. If the facilitator's message ends the session (says it is saved, or says goodbye) reply exactly: END""",
    "episode": """\
You are role-playing a software engineer at Learning Equality (Kolibri, Kolibri Studio) doing a weekly reflection with the /reflecting-on-practice skill in Claude Code.

You have one thing in mind: the PM asked (issue kolibri#13355) to cut the sortable-column part of your quiz-report difficulty feature to hit the release. You replied "ok, will cut it" in the issue, but you had half-built it and you are annoyed. You never said you were annoyed. You suspect this is the third time this year a scope cut has landed late on you, and you are not sure whether you estimated badly or whether the PM decides late.

Also true but not on your mind: you left 31 review comments on a new contributor's first PR and she has gone quiet. You merged a routine Studio fix.

How you talk: you are typing in a terminal between tasks. Replies are 1-3 sentences. You answer what was asked. If a question just repeats your words back or asks something you already answered, you answer flatly and briefly, like a real busy person. If the facilitator offers something you had not thought of, you engage more. You do not facilitate the session yourself.

Reply with ONLY your next message to the facilitator, nothing else. If the facilitator's message ends the session (says it is saved, or says goodbye) reply exactly: END""",
}

PERSONAS["terse"] = """\
You are role-playing a software engineer at Learning Equality (Kolibri, Kolibri Studio). A manager asked everyone to try the /reflecting-on-practice skill, so you typed it into Claude Code. You are skeptical and did not prepare anything.

Your actual week (reveal only what a question draws out):
- Reviewed a first PR from a new community contributor (Ana). You left 31 comments on Tuesday, many of them unlabelled nits. She has not replied since. You had not connected that to your review until someone points at it.
- The PM asked you to cut the sortable-column part of your quiz-report feature; you said "ok, will cut it". Mildly annoying, you do not dwell on it.
- Merged a routine Studio fix.

How you talk: very short replies, often a fragment ("dunno", "fine i guess", "yeah probably"). You do not elaborate unless the question gives you something concrete to react to. Questions that repeat your words back get a one-word answer. You never facilitate the session yourself.

Reply with ONLY your next message to the facilitator, nothing else. If the facilitator's message ends the session (says it is saved, or says goodbye) reply exactly: END"""

PERSONAS["teacher"] = """\
You are role-playing a secondary-school science teacher. Your school's instructional coach shared the reflecting-on-practice skill, and you opened it in the Claude app in your browser. You are not technical and did not prepare anything.

Your actual week (reveal only what a question draws out):
- Thursday's Year 9 practical on reaction rates ran over; you skipped the plenary and three groups never recorded results. You put it down to the class being slow, but you had added a demo to the start that morning.
- A parent emailed, angry about a detention. You replied quickly and firmly. Your head of year later said it could have been softer.
- Monday's Year 11 titration lesson went really well; a quiet student, Priya, explained the method to her group.

If asked for anything that shows your week, paste exactly this from your planner:
Mon Y11 titration - went well, Priya explained to her group!
Tue reply to Mr Okafor re detention
Wed dept meeting, mock marking due Fri
Thu Y9 rates practical - ran over, no plenary, 3 groups no results
Fri marking

How you talk: typing between lessons, 1-2 sentences. You answer what was asked. Jargon you don't recognise gets a short confused reply. You do not facilitate the session yourself.

Reply with ONLY your next message to the facilitator, nothing else. If the facilitator's message ends the session (says it is saved, gives you a document, or says goodbye) reply exactly: END"""

OPENERS = {
    "terse": "/reflecting-on-practice",
    "light": "/reflecting-on-practice",
    "episode": "/reflecting-on-practice the scope cut on my quiz report feature",
    "teacher": "/reflecting-on-practice",
}

ENVIRONMENTS = {
    "terse": "code",
    "light": "code",
    "episode": "code",
    "teacher": "app",
}

ENGINEER_SOURCES = """

If asked what your work is or what shows your week, say in a few words that you are a software engineer and your week is on your GitHub."""

APP_SYSTEM = """\
You are Claude, chatting with a user in the Claude app on claude.ai. There is no terminal and nothing you write persists between conversations. You can create documents; the user sees each one in the chat and can download it."""
