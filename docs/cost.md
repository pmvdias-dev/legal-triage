# Cost

All amounts are US dollars. The model costs come from measured token counts. The infrastructure costs are estimates, and the status of each price is stated below.

## Cost per document (measured)

I took the token counts from the last four evaluation runs in `eval/results/` (13 cases each, runs `20261218-161124`, `-162340`, `-163315` and `-164250`). The average document used about 5,500 input tokens, 2,150 output tokens and 7.4 model calls.

| Item | Amount |
| --- | --- |
| Model | Claude Haiku 4.5 (`us.anthropic.claude-haiku-4-5-20251001-v1:0`) |
| Price | $1 per million input tokens, $5 per million output tokens |
| Input per document | 5,500 tokens, about $0.0055 |
| Output per document | 2,150 tokens, about $0.0108 |
| **Cost per document** | **about $0.016** (the four runs range from $0.0161 to $0.0164) |

The Haiku 4.5 price is the list price on Anthropic's [model page](https://platform.claude.com/docs/en/models/haiku-4-5/overview). I did not confirm the Amazon Bedrock rate for the `us.` inference profile in us-east-1. Anthropic's pricing notes say regional endpoints can carry a premium of about 10 percent, so the cost per document could be up to about $0.018. Check the Bedrock pricing page or your bill before quoting it.

The evaluation set contains easy cases (off-topic, blurry image) and hard ones. A real mix of contracts could cost more or less per document. Image documents also add vision input that I did not price separately.

Embeddings with Titan Text Embeddings V2 cost about $0.02 per million tokens (from an AWS blog post, not from the current pricing page). Eight short playbook files are embedded once at startup, and each document adds one short query embedding per search, so this is a fraction of a cent for the whole demo.

## Infrastructure per month if left running

These prices are from memory of the public us-east-1 price lists and I have not verified them against the AWS pricing pages today. Check them in the AWS Pricing Calculator before using them.

| Item | Basis | Per month |
| --- | --- | --- |
| EC2 `t3.small` | about $0.0208 per hour, 730 hours | about $15.20 |
| EBS gp3, 20 GB | about $0.08 per GB-month | about $1.60 |
| Public IPv4 address | about $0.005 per hour | about $3.65 |
| S3 (a few small objects) | about $0.023 per GB-month | under $0.01 |
| CloudWatch Logs | about $0.50 per GB ingested, 14-day retention | under $0.10 at demo volume |
| ECR, 252 MB image | about $0.10 per GB-month | about $0.03 |
| Data transfer out | the first 100 GB a month is free across AWS | $0 at demo volume |
| **Total, running all month** | | **about $20.60** |

If the instance runs only for the demo and grading period, say three days, the instance, disk and address cost about $1.50 in total. Stopping the instance removes the compute charge, but the disk and the public address keep charging until the stack is deleted.

## What happens at ten times the volume

Model cost scales with documents and everything else stays flat.

| Documents per month | Model cost (at $0.016) |
| --- | --- |
| 100 | about $1.60 |
| 1,000 | about $16 |
| 10,000 | about $160 |

At 10,000 documents a month the model is the main cost, and one `t3.small` would be the bottleneck first. One worker handles one request at a time per document run, each run takes about 35 to 40 seconds, and Bedrock already throttled during evaluation. The next steps would be a higher Bedrock quota, a queue for jobs, and a database outside the instance. The loop limits keep a single document from costing more than about twice the average.

## Controls in place

- **Loop limits.** At most two retrieval attempts, two answer attempts and six tool steps per document.
- **Output size.** `maxTokens` is set on every model call.
- **Input size.** Document text is cut at 30,000 characters.
- **Budget.** The AWS budget `legal-triage-monthly` is $10 and emails at 80 percent of actual spend and when the forecast goes over 100 percent. It reports after the fact and does not stop spending.
- **Alarm.** An alarm on ERROR log lines emails through SNS. The subscription must be confirmed first.
- **Logs.** The log group keeps 14 days.
- **Access.** Only one IP address can reach the app, so nobody else can run documents up on my bill.
