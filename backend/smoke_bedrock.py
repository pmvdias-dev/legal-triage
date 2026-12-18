import os, boto3, json
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
region = os.getenv("AWS_REGION", "us-east-1")
model = os.environ["BEDROCK_MODEL_ID"]          # copy the ID that worked in Lesson 10's test_bedrock.py
br = boto3.client("bedrock-runtime", region_name=region)

r = br.converse(modelId=model,
                messages=[{"role": "user", "content": [{"text": "Reply with the single word: ready"}]}],
                inferenceConfig={"maxTokens": 20, "temperature": 0})
print("LLM:", r["output"]["message"]["content"][0]["text"], r["usage"])

e = br.invoke_model(modelId="amazon.titan-embed-text-v2:0",
                    body=json.dumps({"inputText": "hello", "dimensions": 1024, "normalize": True}),
                    contentType="application/json", accept="application/json")
print("EMBED dim:", len(json.loads(e["body"].read())["embedding"]))
