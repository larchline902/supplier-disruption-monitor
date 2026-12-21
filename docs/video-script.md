# Video script: the 5-minute pitch

For the submission of Fri 11 Dec 2026: a 5-minute video in which all three of us present, uploaded to the Polybox link on Moodle, plus the code. The kickoff slides say it plainly: "Good business case > good tech solution", and "problem and business value first, tech solution last". So the video follows the assessment criteria in their order, and the technology gets about 80 of the 300 seconds.

- **The file we record in:** `docs/slides/video-deck.pptx`. Nine slides, our lines in the speaker notes, and the demo clip on slide 7, which starts by itself.
- The same slides in the browser, with each piece coming in on a key press: `docs/slides/video-deck.html` (right arrow: next, left arrow: back, F: full screen). Good for rehearsing. A PDF is next to it.
- All of it is built by `docs/slides/build_video_deck.js`, which also writes this file. To change a word or a slide, change it there and rebuild; never edit the PowerPoint file by hand before recording, or the change is lost at the next build.
- The business case behind slides 4 and 5: `eval/business_case.md`. Questions we should be able to answer: `docs/qa.md`.
- The demo clip on slide 7: `docs/video/demo-cut.mp4` (45 seconds, silent, no captions; shot by `docs/video/record_pitch_demo.js`).
- The 16-slide deck `docs/slides/supplier-disruption-monitor.pptx` stays as the long version for questions, and for 16 Dec if we are picked to present.

## Who says what

| Time | Slide | Assessment criterion | Speaker | Words | About |
|---|---|---|---|---|---|
| 0:00 to 0:08 | 1. Title |  | Fyodor | 21 | 8 s |
| 0:08 to 0:48 | 2. Problem, with evidence | 1. The industry problem, with evidence | Fyodor | 105 | 40 s |
| 0:48 to 1:17 | 3. KPIs | 2. Relevant KPIs | Elina | 76 | 29 s |
| 1:17 to 1:57 | 4. Business case: what a day is worth | 3. Business case mapped to the KPIs | Elina | 107 | 41 s |
| 1:57 to 2:30 | 5. Business case: three years | 3. Business case mapped to the KPIs | Elina | 85 | 32 s |
| 2:30 to 3:05 | 6. Solution | 4. The agentic proof of concept | Tomas | 94 | 36 s |
| 3:05 to 3:50 | 7. Demo (the clip plays on this slide) | 4. The agentic proof of concept, demo | Tomas | 107 | 45 s |
| 3:50 to 4:33 | 8. Results on the KPIs | 5. How the solution does on the KPIs | Fyodor | 114 | 43 s |
| 4:33 to 5:00 | 9. The ask |  | Tomas | 70 | 27 s |

779 words in all: Fyodor 240, Elina 268, Tomas 271. The demo slide lasts as long as its clip, 45 seconds; the other slides share the remaining 255 seconds, which is about 158 words a minute. That is brisk, so time yourself. If the total runs over 5:00, the easiest sentences to drop are the Nokia and Ericsson lines on slide 2, the cost sentence on slide 4 and the Samsung example in the demo.

## The words

Say it your own way. The numbers have to stay as they are; the wording does not.

### Fyodor, slide 1: Title (about 8 seconds)

Hi, we're Fyodor, Elina and Tomas. We built an agent that warns a manufacturer when something goes wrong at a supplier.

### Fyodor, slide 2: Problem, with evidence (about 40 seconds)

Supply shocks aren't rare. McKinsey's experts expect a month-long one about every four years. And speed decides who gets the parts. After a chip-plant fire in 2000, Nokia moved within days and kept producing. Ericsson took weeks and lost 400 million dollars of sales. Our example is Talgrat, a made-up e-bike motor maker. Its motor control chip comes from one supplier, Renesas, with 75 days of stock. Six people read supplier news by hand, once a week. In 2021 the Renesas factory burned and was down for about 120 days. For Talgrat that's 45 days without chips and 19.6 million francs of sales at risk.

### Elina, slide 3: KPIs (about 29 seconds)

"It makes us more efficient" isn't a KPI, so we picked four numbers. First, how fast the team hears about a sudden event like a fire. Today that's about three and a half days. We want one. Second, how much warning it gets before a slow event like an export ban. Today none. We want thirty days. Third, false alarms: at most two in a hundred look-alike stories. Fourth, cost: under a US cent per story.

### Elina, slide 4: Business case: what a day is worth (about 41 seconds)

When the Renesas chip runs out, three products stop shipping: 150 thousand francs of gross margin a day. In our replay the monitor was three and a half days ahead of the weekly review. Chips are scarce in a shortage, so we count half: 260 thousand francs for one fire. Or Talgrat banks the days. Hear earlier, and the same cover needs less buffer stock. One day of stock across all parts costs 36 thousand a year to hold. The monitor costs about 215 thousand over three years. Either way it breaks even at a day and a half. We measured two and a half or more.

### Elina, slide 5: Business case: three years (about 32 seconds)

Now three years. If Talgrat changes nothing else and no fire comes, it's 153 thousand francs down. That's the most it can lose. If it releases two days of buffer stock, it saves 71 thousand a year and ends 60 thousand ahead, with no fire at all. If it keeps the stock and one fire like Renesas comes, it ends 110 thousand ahead. That happened once in the five years we replayed. The days can only be used once, so the pilot measures them first.

### Tomas, slide 6: Solution (about 36 seconds)

It's a fixed series of steps, and the model only decides where it has to. It reads a story and judges whether it concerns us. Plain code matches the names to our suppliers, factories and routes. An agent with four read-only tools works out which parts are hit and the sales at stake. It finds the contract clauses that apply and drafts a brief that quotes them. Then a person signs off. The system can't order anything or contact anyone. We used as little AI as the job needs, and wrote the tests first.

### Tomas, slide 7: Demo (the clip plays on this slide) (about 45 seconds)

This is the Renesas fire, replayed from the real news. Each filled dot is a warning. Here's the brief the team gets. Renesas is our only source for this chip, and the stop should last about 120 days. We have stock for 75, so we're 45 days short, with 19.6 million francs of sales at risk. It suggests what to do: first, ask Renesas to confirm our share, quoting the contract clause behind it. A person approves, and nothing gets sent. Here's what it kept quiet, like Samsung Electronics, which only sounds like our supplier Samsung SDI. It also ignored ten stories we planted with hidden instructions.

### Fyodor, slide 8: Results on the KPIs (about 43 seconds)

We replayed five real disruptions, three of them never used for tuning. It caught the Renesas fire and the Suez blockage the same day, and the Texas storm after two days. It flagged China's export controls 61 days before plants in Europe stopped, but it was a day late on the Red Sea. It raised no false alarm on 65 look-alike stories, or on 27 fresh ones it had never seen, and reading a story costs under half a cent. On the Renesas fire it won three and a half days. It needs one and a half. Two caveats: Talgrat isn't real, and our labels were checked by a second model, not by people.

### Tomas, slide 9: The ask (about 27 seconds)

We're asking the head of supply chain for 23 thousand francs to run it for three months next to the weekly review, on live news. It has already started: this month it read seven real stories around China's rare-earth deadline, with no false alarm. If it hits the four targets, Talgrat carries on. If not, it stops. We'd rather say up front when to pull the plug. Thanks for watching.

## How to record

We record in PowerPoint, in one file that goes from one of us to the next: Fyodor first (slides 1, 2 and 8), then Elina (3, 4, 5), then Tomas (6, 7, 9), who exports the video.

1. **Get the file.** `git pull`, then copy `docs/slides/video-deck.pptx` out of the repository and record in the copy. The first of us starts from the fresh file; the others start from the copy they are handed.
2. **Open the recording view.** Go to your first slide and choose Record (Windows: Record tab, "From Current Slide"; Mac: Slide Show tab, "Record Slide Show"). Turn the camera and the microphone on. Your lines show as notes at the top, so you can read them while you look at the camera.
3. **Record one slide at a time.** Start, say the lines of that slide, stop. Wait a second in silence before you move to the next slide: PowerPoint cuts the sound while it changes slides.
4. **A slide went wrong?** Go to that slide, clear its recording (Record tab or the recording view, "Clear", "Clear Recording on Current Slide") and record it again. The other slides stay as they are.
5. **Slide 7 (Tomas).** The demo clip starts by itself when the slide opens; if it does not, click it. Talk over it and stop when it ends, after 45 seconds.
6. **Do not touch the others' slides.** Record only your own, save, and hand the file on (it grows by some tens of megabytes with each of us, so use our shared folder, not e-mail).
7. **Check before you hand on.** Play your slides from the start (Slide Show, "From Beginning" with "Use Timings" on). You should see yourself in the corner and hear yourself on each of your slides.
8. **Export (Tomas, at the end).** File, Export, "Create a Video" (Mac: File, Export, format MP4), Full HD 1080p, "Use Recorded Timings and Narrations". Watch the result once: all nine slides, three speakers, the demo playing, 5:00 or less.
9. **Upload.** The video and the code go to the Polybox link on Moodle by Fri 11 Dec, end of day.

Keep the bottom right corner in mind: the slides leave it empty for the camera picture. If your PowerPoint puts the camera somewhere else and it covers text, drag it to the bottom right before you record.

## To agree in the group

- The costs are built from days and rates, and those rates, the 5 hours a week of manual news reading and the half of the days that turn into parts are our own assumptions (`eval/business_case.md`). To change one, edit `eval/business_case.py`, run it, and rebuild the deck.
- The honest reading of the case: the days of earlier warning can be used once. Banked as two days less buffer stock they pay with no fire at all; kept as extra cover they pay when a fire like Renesas comes, which happened once in the five replayed years. Say it that way if asked, and that the pilot measures the days before any stock is released.
- We set the KPI targets after the evaluation. That is why slide 8 calls them targets for a pilot and shows the two events where we fell short.
- The split between speakers follows the roles in `docs/decisions.md`, section 7. Swap parts if you prefer; the notes in the file follow at the next build.
- Whether 5:00 is a hard limit, and how the code is to be handed in: ask at the check-in.
