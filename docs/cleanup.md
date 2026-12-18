# Cleanup

Do not run these steps until after the project has been graded. Planned date: to be filled in by me before I run them. After running them, check Cost Explorer the next day.

Everything except the log group and some stored data was created by five CloudFormation stacks, so deleting the stacks removes most of it. Two resources are marked "retain" on purpose and need a manual step: the S3 bucket and the ECR repository.

## What exists

| Resource | Created by | Removed by stack delete? |
| --- | --- | --- |
| Alarm, metric filter, SNS topic, budget | stack `legal-triage-monitoring` | yes |
| EC2 instance `legal-triage` and security group `legal-triage-sg` | stack `legal-triage-ec2` | yes |
| IAM role and instance profile `legal-triage-ec2` | stack `legal-triage-iam` | yes |
| ECR repository `legal-triage` | stack `legal-triage-ecr` | no, retained |
| S3 bucket `legal-triage-<account>-us-east-1` | stack `legal-triage-s3` | no, retained |
| Log group `/legal-triage/app` | created by the container's log driver | no, not part of any stack |

The local Docker image and the container on my laptop are separate and cost nothing in AWS.

## Steps, in this order

Run from PowerShell with the `legal-triage` profile. Delete the instance stack before the role stack, so the role is not in use.

```powershell
$env:AWS_PROFILE = "legal-triage"; $env:AWS_REGION = "us-east-1"
aws cloudformation delete-stack --stack-name legal-triage-monitoring
aws cloudformation delete-stack --stack-name legal-triage-ec2
aws cloudformation wait stack-delete-complete --stack-name legal-triage-ec2
aws cloudformation delete-stack --stack-name legal-triage-iam
aws cloudformation wait stack-delete-complete --stack-name legal-triage-iam
```

Then the retained resources. The bucket is versioned, so every version and delete marker must go before the bucket can be deleted. The console button "Empty" does this in one step and is easier than the command line.

```powershell
aws ecr delete-repository --repository-name legal-triage --force
aws logs delete-log-group --log-group-name /legal-triage/app
```

For the bucket, open it in the S3 console, choose Empty, then Delete. After that:

```powershell
aws cloudformation delete-stack --stack-name legal-triage-ecr
aws cloudformation delete-stack --stack-name legal-triage-s3
```

If a stack still shows a retained resource after the manual deletion, the stack delete succeeds and skips it. The last step is to remove the policies I added to the IAM user (`legal-triage-deployer`) in the console, because deleting it is the clean end of the project.

## Permissions I do not have

The deployer policy does not allow `logs:DeleteLogGroup`, so the log group deletion needs that action added or has to be done with another identity. It also does not allow `cloudformation:ListStacks`, which is why I check stacks by name and not by listing them.

## What I checked (read only, nothing deleted)

- The bucket exists and holds 3 object versions and 1 delete marker, so emptying it needs the versioned form.
- The ECR repository `legal-triage` exists.
- The log group `/legal-triage/app` exists, with 14-day retention.
- I could not list stacks (`ListStacks` is denied), so I did not confirm all five stack names in this check. They were all created with `deploy` and reported `CREATE_COMPLETE`.
