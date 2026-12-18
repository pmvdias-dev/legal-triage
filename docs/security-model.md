# Security model

## Decision

The deployed system uses option A: the server is reachable only from one IP address, over plain HTTP, with no login. I chose it because the app is a short-lived demo with no real user data, and the other options cost more than the demo is worth. Option B (basic authentication in front of the container) adds a second container and still sends traffic in clear text. Option C (load balancer, certificate and Cognito) needs a domain name and several more AWS services, and would have taken longer than the rest of the AWS work combined.

This choice is only acceptable while the instance is restricted to a trusted address and used with fictional or non-sensitive documents. It should not be used as it stands for real client contracts.

## What is protected

- **Network access.** The security group `legal-triage-sg` allows inbound port 80 from a single address (my own, as a /32). SSH is not open and there is no key pair. Port 8000 is not open, and I confirmed that a request to it from my machine times out.
- **Credentials.** The container reaches AWS through the instance role `legal-triage-ec2`. No access keys are stored in the image, the compose files or the instance. The instance requires IMDSv2, and the hop limit is 2 only so that the container can read the role credentials.
- **Permissions.** The role can call only the chat and embedding models, read and write one S3 bucket, write to log groups under `/legal-triage/`, and pull one ECR repository.
- **Stored data.** The S3 bucket blocks all public access, uses default encryption, has versioning on, and has a bucket policy that denies requests not made over HTTPS. Uploads expire after 30 days. The instance disk is encrypted. The ECR repository scans images when pushed.
- **Inputs.** Uploads are checked for extension, size and file signature, and filenames are cleaned before use. Extracted text is limited in length. The model has a fixed set of tools and the number of steps and retries is capped, so one document cannot start unlimited model calls.
- **Model output.** The recommendation comes from fixed rules in code and not from the model. A document that tries to give the model orders (the `adversarial` case in `eval/docs`) ended in `review` in the evaluation runs. That is one test case, not proof that injection is solved.
- **Cost.** An AWS budget of 10 USD a month emails at 80 percent of actual spend and when the forecast goes over 100 percent. An alarm on error log lines sends an email through SNS.

## What is not protected

- **No login.** Anyone who can send traffic from the allowed address can upload documents, read every job result and record review decisions. If the allowed address is shared (a home router, an office, a VPN), everyone behind it has access.
- **Clear text.** Traffic uses HTTP, so documents and results can be read by anyone on the network path between the browser and the server.
- **A moving address.** If my IP changes, I am locked out until the stack is updated. Opening the rule to the whole internet would be the wrong fix, because the app has no login and each document costs model calls.
- **No web firewall, rate limiting or per-user limits.** The only spend controls are the loop limits in the code and the budget alert. A budget alert tells me about spend after the fact and does not stop it.
- **Data sent to Bedrock.** The document text and images go to Amazon Bedrock. I have not set up retention or deletion rules for stored uploads beyond the 30-day expiry, and I have not reviewed the data-handling terms for real client material.
- **Logs.** The application logs job events and metadata. I have not checked that no document text can appear in a log line.
- **Single instance.** There is no redundancy, patching process or backup of the database file on the instance.
- **Not tested.** I did not test the HTTPS-only bucket policy with a plain HTTP request, the alarm email (the subscription must be confirmed first), or access from a second IP address.

## What a production version would change

Put the app behind a load balancer with a certificate, add real authentication (Cognito or the company identity provider) with per-user access to jobs, add rate limits and a web firewall, move job storage out of the instance, restrict outbound traffic, and review retention and data-handling rules with whoever owns the contracts.
