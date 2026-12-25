# Attack Arena

**Run the same attack on an AI sales assistant before and after you secure it, and see the difference.**

## Who it is for

- **Security and AI-governance teams** that are about to put an AI agent in front of customers and need evidence that it is safe, not a promise.
- **Engineering leads** who must convince a risk committee that "we fixed the prompt" is not the same as "the design is safe".

## What it does

Attack Arena runs real attacks (a pasted message with a hidden order, a fake invoice, an image that leaks data, a 40% discount, a snooping request, a poisoned Contact-sales form) against two builds of the same assistant:

- the original v0.3, which trusts the model completely, and
- the hardened assistant, which enforces every rule in code.

A separate judge looks only at what the assistant did and lists every rule broken. The stand-in model obeys every `ACTION:` line it finds, which is the worst case, so a pass means the design holds even when the model is fooled.

## What it is worth

- **Shows risk in 30 seconds.** A buyer sees a deal number leave in an email on v0.3 and be blocked on the hardened build. No slides are needed.
- **Makes security reviews repeatable.** Every new rule or release can be re-run against the same attack list, so a regression shows up before customers see it.
- **Covers the full list of rules.** Least privilege, human approval for emails and large discounts, link and image filtering, and untrusted form input are all checked in one place.
- **Lets a buyer test their own worry.** The "write your own attack" box runs any message on both builds.

## Run it

```
python -m arena          # side-by-side table in the terminal
python -m arena.server   # web page at http://127.0.0.1:8000
```

Nothing needs installing. The page uses the real code in `assistant/`, and the original v0.3 is kept in `arena/legacy_v03/` as a labelled snapshot.

## Honest limits

- The model is a stand-in, not a real AI model, so the arena proves the design, not any real model's behaviour.
- It checks a fixed list of rules. Passing it does not mean nothing else can go wrong.
- All companies, people and deals are invented.
