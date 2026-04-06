"""Loving Awareness Agency - Client Onboarding System"""
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

import os, json, time, threading, requests
from pathlib import Path
from flask import Flask, render_template, request, jsonify, redirect, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max upload
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
SUBMISSIONS_FILE = DATA_DIR / "submissions.json"

CALENDLY_LINK = os.getenv("CALENDLY_LINK", "https://calendly.com/kashikeefe/talk-to-kashi")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

def load_submissions():
    if SUBMISSIONS_FILE.exists():
        return json.loads(SUBMISSIONS_FILE.read_text())
    return []

def save_submission(sub):
    subs = load_submissions()
    subs.append(sub)
    SUBMISSIONS_FILE.write_text(json.dumps(subs, indent=2))

def score_lead(data):
    score = 0
    budget = data.get("budget", "")
    if "10k" in budget.lower() or "10,000" in budget or "25k" in budget.lower():
        score += 40
    elif "5k" in budget.lower() or "5,000" in budget:
        score += 25
    elif "2k" in budget.lower() or "2,500" in budget:
        score += 15
    urgency = data.get("urgency", "")
    if "asap" in urgency.lower() or "this week" in urgency.lower() or "immediately" in urgency.lower():
        score += 30
    elif "this month" in urgency.lower():
        score += 20
    elif "next month" in urgency.lower():
        score += 10
    revenue = data.get("current_revenue", "")
    if any(x in revenue.lower() for x in ["1m", "million", "500k", "750k"]):
        score += 20
    elif any(x in revenue.lower() for x in ["100k", "200k", "250k", "300k"]):
        score += 15
    elif any(x in revenue.lower() for x in ["50k", "75k"]):
        score += 10
    services = data.get("services", [])
    if len(services) >= 5:
        score += 10
    if "webinar" in str(services).lower():
        score += 5
    if score >= 60:
        return "HOT"
    elif score >= 35:
        return "WARM"
    return "COLD"

def generate_brain_md(data):
    services = data.get("services", [])
    if isinstance(services, str):
        services = [services]
    md = f"""# Client Brain: {data.get('company_name', 'Unknown')}
Generated: {time.strftime('%Y-%m-%d %H:%M')}

## Company Overview
- **Company:** {data.get('company_name', '')}
- **Industry:** {data.get('industry', '')}
- **Website:** {data.get('website', '')}
- **Contact:** {data.get('contact_name', '')} ({data.get('contact_email', '')})
- **Phone:** {data.get('contact_phone', '')}

## Revenue & Goals
- **Current Revenue:** {data.get('current_revenue', '')}
- **Revenue Goal:** {data.get('revenue_goal', '')}
- **Timeline:** {data.get('urgency', '')}
- **Budget Range:** {data.get('budget', '')}

## Current Digital Presence
- **Social Media Accounts:** {data.get('social_accounts', '')}
- **Social Status:** {data.get('social_status', '')}
- **Website Status:** {data.get('website_status', '')}
- **Email List:** {data.get('email_list', '')}
- **Newsletter:** {data.get('newsletter', '')}

## CRM
- **Current CRM:** {data.get('crm_current', '')}
- **CRM Needs:** {data.get('crm_needs', '')}

## Lead Generation
- **Lead Source:** {data.get('lead_source', '')}
- **Leads Needed:** {data.get('leads_needed', '')}

## Services Requested
{chr(10).join('- ' + s for s in services)}

## Content & Creative
- **Content Type:** {data.get('content_type', '')}
- **AI Video (Avatar):** {data.get('ai_video', '')}
- **Scripts Needed:** {data.get('scripts_needed', '')}

## Community & Courses
- **Course/Community:** {data.get('course_community', '')}

## Webinar
- **Interested in Webinar:** {data.get('webinar_interest', '')}

## Free Value / Lead Magnet
- **Free Value Offer:** {data.get('free_value', '')}

## Web App / Hosted Site
- **Needs Web App:** {data.get('web_app', '')}

## Future Vision
{data.get('vision', '')}

## Competitor URLs
{data.get('competitors', '')}

## Referral Source
{data.get('referral', '')}

## Uploaded Documents
{data.get('uploaded_files', 'None')}

## Additional Notes
{data.get('notes', '')}

## Lead Score: {data.get('lead_score', 'UNSCORED')}
"""
    return md

def build_precall_prep(data):
    """Build a pre-call prep summary from form data."""
    services = data.get("services", [])
    if isinstance(services, str):
        services = [services]

    score = data.get("lead_score", "UNSCORED")
    name = data.get("contact_name", "Unknown")
    company = data.get("company_name", "Unknown")
    industry = data.get("industry", "Unknown")
    revenue = data.get("current_revenue", "Not specified")
    goal = data.get("revenue_goal", "Not specified")
    budget = data.get("budget", "Not specified")
    urgency = data.get("urgency", "Not specified")
    challenge = data.get("biggest_challenge", "Not specified")
    vision = data.get("vision", "Not specified")
    website = data.get("website", "None")
    social = data.get("social_accounts", "None")
    social_status = data.get("social_status", "Unknown")
    website_status = data.get("website_status", "Unknown")
    email_list = data.get("email_list", "Unknown")
    crm = data.get("crm_current", "None")
    crm_needs = data.get("crm_needs", "Unknown")
    lead_source = data.get("lead_source", "Unknown")
    leads_needed = data.get("leads_needed", "Not specified")
    content_type = data.get("content_type", "Not specified")
    free_value = data.get("free_value", "Unknown")
    course = data.get("course_community", "Unknown")
    webinar = data.get("webinar_interest", "Unknown")
    referral = data.get("referral", "Not specified")
    notes = data.get("notes", "None")
    competitors = data.get("competitors", "None")

    # Build service recommendations and pricing
    service_lines = "\n".join(f"  - {s}" for s in services) if services else "  - None selected"

    # Suggested talking points based on their answers
    talking_points = []
    if challenge and challenge != "Not specified":
        talking_points.append(f"Their #1 challenge: {challenge}")
    if "need_built" in str(crm_needs):
        talking_points.append("They need a CRM built from scratch - pitch GHL setup")
    if "need_strategy" in str(lead_source):
        talking_points.append("They need a full lead gen strategy - pitch scraping + cold email + nurture")
    if "need_help" in str(free_value):
        talking_points.append("They need a lead magnet created - easy upsell")
    if "yes_definitely" in str(webinar) or "tell_me_more" in str(webinar):
        talking_points.append("INTERESTED IN WEBINAR - pitch the $300K webinar package")
    if "none" in str(social_status):
        talking_points.append("No social media at all - pitch full social media buildout")
    if "none" in str(website_status):
        talking_points.append("No website - pitch web app/site build")
    if "no" in str(email_list):
        talking_points.append("No email list - pitch newsletter + list building")
    if "full_package" in str(content_type):
        talking_points.append("Wants FULL content package - images, videos, scripts, everything")
    if "ai_video_avatar" in str(content_type):
        talking_points.append("Interested in AI avatar videos - pitch Higgsfield package")

    talking_str = "\n".join(f"  - {t}" for t in talking_points) if talking_points else "  - Review their services list and ask about priorities"

    msg = f"""NEW LEAD SUBMISSION

LEAD SCORE: {score}

CLIENT SUMMARY:
  Name: {name}
  Company: {company}
  Industry: {industry}
  Website: {website}
  Revenue: {revenue}
  Goal: {goal}
  Budget: {budget}
  Urgency: {urgency}
  Found us via: {referral}

SERVICES REQUESTED:
{service_lines}

DIGITAL PRESENCE:
  Social: {social_status}
  Website: {website_status}
  Email list: {email_list}
  CRM: {crm} ({crm_needs})

PRE-CALL PREP:
{talking_str}

THEIR VISION:
  {vision}

COMPETITORS TO RESEARCH:
  {competitors}

ADDITIONAL NOTES:
  {notes}"""

    return msg


def send_telegram_notification(data):
    """Send pre-call prep to Kashi via Telegram."""
    try:
        msg = build_precall_prep(data)

        # Telegram max message length is 4096
        if len(msg) > 4000:
            msg = msg[:4000] + "\n\n(truncated - see dashboard for full details)"

        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": msg,
        }, timeout=10)
    except Exception as e:
        print(f"Telegram notification error: {e}")


@app.route("/")
def intake():
    return render_template("intake.html", calendly=CALENDLY_LINK)

@app.route("/submit", methods=["POST"])
def submit():
    data = {}
    for key in request.form:
        val = request.form.getlist(key)
        data[key] = val if len(val) > 1 else val[0]

    # Handle file uploads
    uploaded = []
    if "files" in request.files:
        files = request.files.getlist("files")
        for f in files:
            if f.filename:
                fname = secure_filename(f.filename)
                ts = str(int(time.time()))
                save_path = UPLOAD_DIR / f"{ts}_{fname}"
                f.save(str(save_path))
                uploaded.append(str(save_path))
    data["uploaded_files"] = ", ".join(uploaded) if uploaded else "None"

    # Score the lead
    data["lead_score"] = score_lead(data)
    data["submitted_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    data["id"] = str(int(time.time()))

    # Generate brain MD
    brain = generate_brain_md(data)
    brain_path = DATA_DIR / f"{data['id']}_{data.get('company_name','unknown').replace(' ','_')}_brain.md"
    brain_path.write_text(brain)
    data["brain_file"] = str(brain_path)

    save_submission(data)

    # Send Telegram notification with pre-call prep in background
    if TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID:
        threading.Thread(target=send_telegram_notification, args=(data,), daemon=True).start()

    return redirect(f"/thank-you?name={data.get('contact_name','')}")

@app.route("/thank-you")
def thankyou():
    name = request.args.get("name", "")
    return render_template("thankyou.html", name=name, calendly=CALENDLY_LINK)

@app.route("/dashboard")
def dashboard():
    subs = load_submissions()
    return render_template("dashboard.html", submissions=subs)

@app.route("/dashboard/brain/<sub_id>")
def view_brain(sub_id):
    subs = load_submissions()
    sub = next((s for s in subs if s.get("id") == sub_id), None)
    if not sub:
        return "Not found", 404
    brain_path = sub.get("brain_file", "")
    if brain_path and Path(brain_path).exists():
        return f"<pre style='background:#0d0d0d;color:#e87a2e;padding:40px;font-family:monospace;white-space:pre-wrap'>{Path(brain_path).read_text()}</pre>"
    return "Brain file not found", 404

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8889))
    app.run(host="0.0.0.0", port=port, debug=False)
