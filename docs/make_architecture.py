"""Draws docs/architecture.png. Run: backend\\.venv\\Scripts\\python.exe docs\\make_architecture.py"""
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 2400, 1460
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
F = lambda s, b=False: ImageFont.truetype(r"C:\Windows\Fonts\segoeui%s.ttf" % ("b" if b else ""), s)
INK, GREY, BLUE, ORANGE, GREEN, RED = "#1f2937", "#6b7280", "#2563eb", "#d97706", "#15803d", "#b91c1c"


def box(x0, y0, x1, y1, lines, fill="#f3f4f6", edge=INK, title=None, size=22, tcolor=INK):
    d.rounded_rectangle((x0, y0, x1, y1), 14, fill=fill, outline=edge, width=3)
    y = y0 + 14
    if title:
        d.text((x0 + 16, y), title, font=F(size, True), fill=tcolor)
        y += size + 14
    else:
        y = y0 + ((y1 - y0) - len(lines) * (size + 6)) / 2 - 2
    for ln in lines:
        w = d.textlength(ln, font=F(size))
        d.text((x0 + 16 if title else (x0 + x1 - w) / 2, y), ln, font=F(size), fill=INK)
        y += size + 6


def dash_line(p, q, color=GREY, width=3, dash=14, gap=9):
    (x0, y0), (x1, y1) = p, q
    L = math.hypot(x1 - x0, y1 - y0)
    n = int(L // (dash + gap)) + 1
    for i in range(n):
        a = i * (dash + gap) / L
        b = min((i * (dash + gap) + dash) / L, 1)
        d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=color, width=width)


def dash_rect(x0, y0, x1, y1, color):
    for p, q in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        dash_line(p, q, color, 3)


def arrow(pts, color=INK, width=4, label=None, lpos=None, dashed=False):
    for a, b in zip(pts, pts[1:]):
        (dash_line(a, b, color, width) if dashed else d.line((*a, *b), fill=color, width=width))
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    t = math.atan2(y1 - y0, x1 - x0)
    s = 16
    d.polygon([(x1, y1), (x1 - s * math.cos(t - .4), y1 - s * math.sin(t - .4)),
               (x1 - s * math.cos(t + .4), y1 - s * math.sin(t + .4))], fill=color)
    if label:
        x, y = lpos
        lines = label.split("\n")
        w = max(d.textlength(t, font=F(19)) for t in lines)
        d.rectangle((x - 4, y - 2, x + w + 4, y + 24 * len(lines)), fill="white")
        for i, t in enumerate(lines):
            d.text((x, y + 24 * i), t, font=F(19), fill=color)


d.text((60, 28), "Legal Contract Triage: system architecture", font=F(40, True), fill=INK)
d.text((60, 82), "Deployed with CloudFormation (infra/). Only one IP address can reach the instance.", font=F(22), fill=GREY)

# ---- browser
box(60, 330, 430, 560, ["React UI (own frontend)", "upload a document and an", "optional photo, watch the run,", "review the result and queue"], "#eff6ff", BLUE, title="Browser", tcolor=BLUE)

# ---- AWS region
d.rounded_rectangle((520, 130, 2340, 910), 20, outline=ORANGE, width=4)
d.text((540, 138), "AWS account, us-east-1", font=F(24, True), fill=ORANGE)

# security group + instance
dash_rect(560, 190, 1260, 880, RED)
d.text((580, 196), "Security group: TCP 80 from one /32 only, no SSH, 8000 closed", font=F(20, True), fill=RED)
box(590, 240, 1230, 850, [], "#fffbeb", ORANGE, title="EC2 t3.small (Amazon Linux 2023)", size=22, tcolor=ORANGE)
d.text((606, 282), "instance role legal-triage-ec2, IMDSv2, hop limit 2", font=F(19), fill=GREY)
box(620, 320, 1200, 720, [], "#ffffff", INK, title="Docker container (image pulled from ECR)", size=21)
box(650, 380, 1170, 450, ["FastAPI: /api/jobs, SSE stream, review", "serves the built React app"], "#f3f4f6")
box(650, 470, 1170, 550, ["LangGraph agent: extract, tools,", "RAG, grounding check, rules decide"], "#f3f4f6")
box(650, 570, 900, 690, ["FAISS index", "(memory, rebuilt", "at startup)"], "#f3f4f6")
box(920, 570, 1170, 690, ["SQLite jobs", "and review queue", "(/data volume)"], "#f3f4f6")
box(760, 745, 1060, 820, ["EBS gp3 20 GB, encrypted"], "#f3f4f6")
arrow([(1045, 690), (1045, 745)], GREY, 3)

# ---- right column
box(1520, 170, 2310, 330, [], "#f0fdf4", GREEN, title="Amazon Bedrock", tcolor=GREEN)
d.text((1536, 224), "Claude Haiku 4.5 (Converse API: text, image, tools)", font=F(21), fill=INK)
d.text((1536, 256), "Titan Text Embeddings v2 (1024 dims)", font=F(21), fill=INK)
d.text((1536, 288), "through the inference profile us.anthropic...", font=F(19), fill=GREY)
box(1520, 355, 2310, 470, [], "#f0fdf4", GREEN, title="S3 (private bucket)", tcolor=GREEN)
d.text((1536, 409), "uploads/  kb/  results/", font=F(21), fill=INK)
d.text((1536, 439), "versioned, encrypted, HTTPS only, public access blocked", font=F(19), fill=GREY)
box(1520, 495, 2310, 640, [], "#f0fdf4", GREEN, title="CloudWatch", tcolor=GREEN)
d.text((1536, 549), "Logs /legal-triage/app, kept 14 days", font=F(21), fill=INK)
d.text((1536, 581), "Alarm: 3+ ERROR lines in 5 minutes  ->  SNS  ->  email", font=F(21), fill=INK)
box(1520, 665, 2310, 760, [], "#f0fdf4", GREEN, title="ECR", tcolor=GREEN)
d.text((1536, 715), "private repository legal-triage, scan on push", font=F(21), fill=INK)
box(1520, 785, 2310, 880, [], "#f0fdf4", GREEN, title="AWS Budget", tcolor=GREEN)
d.text((1536, 835), "10 USD a month, email at 80% actual and 100% forecast", font=F(21), fill=INK)

# ---- arrows
arrow([(430, 410), (620, 410)], BLUE, 4, "HTTP :80\nupload, poll", (452, 362))
arrow([(620, 500), (430, 500)], BLUE, 4, "SSE\nlive steps", (462, 506))
arrow([(1200, 420), (1520, 250)], GREEN, 4, "Converse and\nInvokeModel", (1290, 268))
arrow([(1200, 495), (1520, 420)], GREEN, 4, "Get / PutObject", (1275, 438))
arrow([(1200, 600), (1520, 570)], GREEN, 4, "awslogs driver", (1285, 586))
arrow([(1520, 725), (1200, 665)], GREEN, 4, "docker pull at boot", (1272, 706))

# ---- agent flow inset
d.rounded_rectangle((60, 960, 2340, 1420), 20, outline=GREY, width=3)
d.text((80, 970), "Agent flow inside the container (LangGraph) and its two loops", font=F(26, True), fill=INK)
names = ["extract", "agent_tools", "write_query", "retrieve", "grade_docs", "draft", "check_grounded", "finalize"]
sub = ["structured JSON", "tools, max 6 steps", "search query", "FAISS top 5", "keep useful docs", "cited findings", "quotes + judge", "rules.route"]
bw, gap, x0, by = 230, 50, 105, 1055
cx = []
for i, n in enumerate(names):
    x = x0 + i * (bw + gap)
    box(x, by, x + bw, by + 85, [n, sub[i]], "#eff6ff", BLUE, size=20)
    cx.append(x + bw // 2)
    if i:
        arrow([(x - gap, by + 42), (x, by + 42)], INK, 3)
# loop 1: grade_docs -> write_query
arrow([(cx[4], by), (cx[4], 1020), (cx[2], 1020), (cx[2], by)], RED, 3, None, None, dashed=True)
d.text((cx[2] + 110, 990), "no useful docs: rewrite query (max 2 tries)", font=F(19), fill=RED)
# loop 2: check_grounded -> draft
arrow([(cx[6], by), (cx[6], 1020), (cx[5], 1020), (cx[5], by)], RED, 3, None, None, dashed=True)
d.text((cx[5] + 30, 990), "not grounded: redraft (max 2)", font=F(19), fill=RED)
# escalate + fail
box(560, 1250, 2300, 1330, ["escalate: a successful run that goes to the human review queue (not a crash)"], "#fef2f2", RED, size=21)
box(105, 1250, 345, 1330, ["fail: bad input or", "invalid output"], "#fef2f2", RED, size=19)
arrow([(cx[0] - 40, by + 85), (cx[0] - 40, 1250)], RED, 3, None, None, dashed=True)
arrow([(cx[0] + 40, by + 85), (cx[0] + 40, 1195), (740, 1195), (740, 1250)], RED, 3, None, None, dashed=True)
d.text((375, 1160), "not a legal document", font=F(19), fill=RED)
arrow([(cx[4], by + 85), (cx[4], 1250)], RED, 3, None, None, dashed=True)
d.text((cx[4] + 10, 1165), "no sources after 2 tries", font=F(19), fill=RED)
arrow([(cx[6], by + 85), (cx[6], 1250)], RED, 3, None, None, dashed=True)
d.text((cx[6] + 10, 1165), "still ungrounded", font=F(19), fill=RED)
d.text((cx[7] - 100, 1150), "approve, review or escalate", font=F(19), fill=GREEN)
d.text((80, 1345), "Loop limits are integer counters checked in Python, so the model cannot extend them. The final recommendation comes from rules, not from the model.",
       font=F(20), fill=GREY)
d.text((80, 1378), "Image path: an optional photo goes to the vision call and its findings feed the same rules. Escalation, not failure, is the safe result.", font=F(20), fill=GREY)

out = Path(__file__).with_name("architecture.png")
img.save(out)
print("saved", out, img.size)
