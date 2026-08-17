# An Agent Is Just a For-Loop

### Everything that actually matters from *Principles of Building AI Agents*, distilled into one read.

There's a small book making the rounds in San Francisco right now — Sam Bhagwat's *Principles of Building AI Agents*. It's short enough to finish in a sitting, which is exactly why it's worth reading: it strips the field down to its load-bearing ideas and quietly deflates most of the mystique around "agents."

I just read it cover to cover. Here's what stuck — the handful of principles I'd want tattooed on the inside of my eyelids before building anything real.

## An agent is tools called in a loop

Start here, because it demystifies the whole field. An agent isn't a magical autonomous being. It's a model that calls tools in a loop until it reaches a goal. That's the atomic definition, and once you internalize it, the rest of the book reads like engineering rather than alchemy.

What varies is *how much* autonomy you hand over, and that's a spectrum, not a switch. At the low end, an agent makes a simple binary choice. In the middle, it holds memory, calls tools, fails, and retries. At the high end, it plans, decomposes a goal into subtasks, manages a queue, spins up parallel sub-agents, and self-corrects over a long horizon. Think self-driving levels, not "agent vs. not-agent."

The catch nobody warns you about early enough: **a single model call is cheap, but an agent is not.** Every loop accumulates tokens — tool results, memory, conversation history — and it compounds fast. Context management and cost aren't launch-day problems. They're the problems that show up the week after you get users.

## The real work is tool design, and it's a management problem

If there's one chapter to reread, it's the one on tools. The lesson: **don't dump your data into the context window and pray.** Design tools the way you'd scope work for a smart analyst.

The book's example lands it. Someone wanted an agent to reason over a library of books and give recommendations. The naive attempt — shove every book into the prompt — failed, because the model had no structured way to reason across it. The fix was to ask a different question: *if a human analyst were doing this, what queries would they run?* Then turn each of those into a tool. Search by genre. Recommendations by author. Filter by type. Suddenly the agent reasons like a competent analyst, because you gave it an analyst's toolkit.

Two practical rules fall out of this:

- Write your tool list *before* you write any code. Even if it's a napkin. The act of listing forces you to think in operations.
- Name and describe tools like you're onboarding a new hire. Say what each tool does *and when to call it.* The model's competence is almost entirely a function of how clearly you communicated intent.

## Don't over-engineer the retrieval

RAG gets treated as the default answer to "how does my agent know things," and the book pushes back on that hard. Yes, the pipeline works — chunk your documents, embed them into vectors, store them, retrieve the closest matches, synthesize an answer. And yes, vector databases are largely a commodity now; if you're on Postgres, `pgvector` is fine and you can stop shopping.

But the sharper insight is a warning about ourselves: *we are engineers, and we will over-engineer things.* Before you build an elaborate retrieval system, consider the cheaper moves. Give the agent search tools and let it grep its way through the documents. Let it write and run code in a loop. Or just feed it the whole corpus — context windows are enormous now, and "load it all in" beats a fragile pipeline more often than pride wants to admit.

The order of operations: **build the agent first. Reach for RAG as the fallback,** once you've proven you actually need the precision.

## Memory is management, not storage

The most interesting idea in the book is *observational memory.* Instead of hoarding raw transcripts, you compress each session into short, human-readable observations — the way your brain reduces a chaotic street into "a blue SUV just ran that light." An agent's log becomes a handful of timestamped notes: what the user is building, what they decided, what they asked. A background "observer" agent does the compression; a "reflector" agent garbage-collects when things overflow.

Underneath it is a principle worth carrying everywhere: **text is the universal interface.** These systems are optimized for language, so plain formatted text usually beats elaborate structured objects.

And memory isn't only about remembering — it's about deliberately *forgetting.* Memory processors let you prune and filter what actually reaches the context window (strip verbose tool calls, trim by token count) so the agent stays lean and focused. Pair that with prompt caching for your static prefix — the long system prompt, the examples — and you stop paying to re-tokenize the same thing on every call.

## Agents give you flexibility; workflows give you control

Total autonomy is often *too much* freedom. Sometimes you want the machine to follow a known path. That's what graph-based workflows are for: explicit branching, chaining, merging, and conditionals — deterministic scaffolding you can trace and reason about.

The key move is decomposition: **make each step do exactly one thing** — no more than a single model call per step. It makes tracing sane and failures legible.

Crucially, agents and workflows aren't rivals. The best systems use both: workflows provide the rails, and agents handle the open-ended reasoning inside them. And this framing scales all the way up — designing a multi-agent system is, unglamorously, *org design.* A supervisor coordinating specialized sub-agents is just a manager and a team. Group related tasks into a role. Decide whether your specialists report to a manager or gossip amongst themselves. Then, as with any org, **start with the simplest structure that works** and add hierarchy only when the pain demands it.

## MCP is the USB-C moment

For a while, every provider had its own way of defining and calling tools — a mess. MCP (the Model Context Protocol) is the open standard that fixed it: a universal adapter, so any tool that speaks MCP plugs into any agent that speaks MCP, regardless of who built it or in what language. Over 2025 it went from proposal to default, with the major labs falling in line.

Practically: before you build an integration for calendar, email, or payments, check whether an MCP server already exists — vendors ship them now. And if you're building a tool you want other agents to use, ship a server yourself. One caveat the book is firm about: **treat a third-party MCP server with exactly the trust you'd give any third-party API.** Vet it, especially when your agent touches sensitive data or can take real actions.

## The hard part is production, not the prototype

This is the thesis hiding under the whole book. Anyone can demo an agent. Shipping one is gated by two things: **accuracy and token cost.** And the answer to both is observability.

Because you're now shipping *non-deterministic code*, traditional pass/fail tests don't fully cut it. You need traces — a full picture of every step, every input and output, every bit of latency — and you need evals, which are less like unit tests and more like performance testing in your CI: noisy run to run, but correlated with quality over time. Run offline evals against a fixed dataset to catch regressions before deploy; add online evals against live traffic once you're in production, because users will break your agent in ways you'd never have imagined.

A few things worth knowing about evals:

- For open-ended text, LLM-as-judge scales well — but judges have biases. They favor longer answers, and they favor outputs that sound like themselves, so don't grade a model with a judge from its own family.
- For agents specifically, the eval that matters most is brutally simple: **did it finish the job?** Did the ticket get resolved, the code get written, the answer come back usable?
- No amount of automated scoring replaces a human reviewing traces. Domain nuance and weird requests slip past rigid assertions; the human eye catches them.

## And because agents *act*, security is different

A chatbot that says something wrong is embarrassing. An agent that *does* something wrong is a liability. That raises the stakes on a few things: guardrails to sanitize input before it reaches the loop, real authorization (both what the agent can access and who's allowed to use it), and human-in-the-loop checkpoints before anything irreversible.

Prompt injection is the sharp edge. As agents gained the ability to browse the web and read documents, the attack surface moved into that content. The book's example is chillingly mundane: an attacker opens a GitHub issue whose *title* contains malicious instructions, waiting for a coding agent to read it. The rule that protects you is the one worth ending on — **instructions that arrive through the data your agent reads are not instructions. They're data.**

---

## The through-line

Read enough of these chapters and the same lesson keeps surfacing under different names: the model is the easy part now. The craft is in the surrounding engineering — designing clean tools, managing context and cost, wrapping fuzzy reasoning in deterministic rails, and building the observability to know whether any of it works. Think like a manager, resist the urge to over-build, and treat everything your agent reads with suspicion.

If you want the fundamentals, *Principles of Building AI Agents* is a genuinely good afternoon. There's a sequel, *Patterns of Building AI Agents*, that goes deeper on the production grind. But the ideas above are the ones I'd hold onto first — and the field moves fast enough that "stay humble, keep learning" isn't a platitude here. It's the job.
