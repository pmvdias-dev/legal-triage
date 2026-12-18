# Known limitations

This is a decision-support prototype for contract triage. The list below says what it cannot do, with the evidence behind each point where I have some. Items marked "observed" come from runs of the evaluation set in `eval/`.

## Quality and evaluation

1. **The answer key is small.** The evaluation set has 13 cases, so one case moves a percentage by about 8 points. The numbers show direction, not accuracy that could be claimed for real contracts.
2. **Results vary between runs.** Even with temperature 0, the `nda_clean` case ended in different outcomes across runs after I changed only unrelated prompts (observed). Each prompt change in `eval/prompt_log.md` was measured with a single run, so small differences are not reliable. A stronger test would repeat each case several times.
3. **The model can still miss or misread clauses.** The extractor invents many speculative risk flags, for example "fictional governing law may not be enforceable" on a synthetic document. A reviewer has to read the flags; they are not a verified list of problems (observed).
4. **The model embellishes policy wording.** Drafts often add qualifiers that the playbook does not contain. The grounding check catches this and forces a second draft, and sometimes the report is escalated as ungrounded instead of delivered. Tightening the draft prompt reduced this but did not remove it (observed).
5. **The grounding judge shares biases with the generator.** Both the in-graph check and the evaluation judge are LLM calls on the same model family, so they can agree on a wrong answer. Only the quote check is deterministic. A different judge model or human sampling would be stronger.
6. **Rule-based routing is keyword based.** A high-risk term in a free-text flag triggers escalation. I fixed one false positive ("no breach consequences specified" escalated a clean NDA), but the same weakness remains for other wordings, and a phrasing the rules do not list will not be caught.
7. **Rough edges in the answer key itself.** Expected results were written before the first run, but several are judgement calls, such as the informal call notes that the model treats as out of scope.

## Scope of what it reads

8. **The playbook has 8 short files.** Retrieval quality at hundreds of documents, long documents or conflicting rules has not been tested. Whole files are embedded without chunking, which would not scale.
9. **Documents are truncated at 30,000 characters.** Longer contracts are cut and flagged for review, so clauses at the end can be missed.
10. **No OCR.** A scanned PDF without a text layer is rejected as having too little text.
11. **Images are analysed one page at a time.** There is no multi-page signature check, and handwritten signature detection was only tested on synthetic images I generated, not on real scans or photos.
12. **Language and jurisdiction.** The prompts and playbook assume English-language contracts and a single company policy.

## Architecture and operations

13. **Single instance only.** Jobs are stored in SQLite and progress events are kept in process memory, so the app must run as one container with one worker. Restarting loses in-flight progress, and a job that was running during a crash stays in `running` because nothing recovers it.
14. **The vector index is rebuilt at every start.** All playbook files are embedded again on startup, which costs time and Bedrock calls, and there is no incremental update.
15. **No authentication or user accounts.** Anyone who can reach the server can upload documents and record review decisions. Access is limited only by network rules (security group restricted to a known IP), and traffic is plain HTTP unless a proxy is added.
16. **Throttling.** Bedrock quotas on a shared training account caused request failures during evaluation. Retries with backoff reduce this but add latency (about 35 to 40 seconds per document in the evaluation) and could still fail under load.
17. **Cost per document is high for the value.** A typical document uses about 7 to 8 model calls and several thousand tokens. Loop limits cap the worst case, but there is no per-user or per-day spend limit beyond the AWS budget alert.

## Use and responsibility

18. **Output is decision support, not legal advice.** A recommendation of "approve" means nothing was flagged by the checks in this project, not that the contract is safe to sign.
19. **Prices and model IDs change.** The cost figures and the Bedrock model used here were valid when written and should be checked again before relying on them.
20. **Uploaded documents may contain sensitive data.** They are sent to Amazon Bedrock and stored in a private S3 bucket and a local database. Retention and deletion rules for that data are not implemented.
