import subprocess
from slack_bolt import App
from slack_bolt.adapter.flask import SlackRequestHandler
from flask import Flask, request

# ------------------------------
# 1. BOT CONFIG (replace with your real token)
# ------------------------------
SLACK_BOT_TOKEN = "xoxb-269037145264-9927178474341-NHLOwTebWhtRAXwR1DvnOdWH"
SLACK_SIGNING_SECRET = "c90b3ea28aa07dd2ba4ceb07e1ef631c"

app = App(
    token=SLACK_BOT_TOKEN,
    signing_secret=SLACK_SIGNING_SECRET
)

flask_app = Flask(__name__)
handler = SlackRequestHandler(app)


# ------------------------------
# 2. SLASH COMMAND HANDLER
# ------------------------------
@app.command("/build-report")
def handle_build_report(ack, body, say):
    # Acknowledge first
    ack("Report building started…")

    user_channel = body["channel_id"]

    # ------------------------------------------
    # 1. Read event_id from the slash command
    # ------------------------------------------
    text = body.get("text", "").strip()

    if not text or not text.isdigit():
        say("❌ Please provide an event ID.\nExample:\n`/build-report 220412`")
        return

    event_id = text
    say(f"📡 Using event_id = `{event_id}`")

    # ------------------------------------------
    # 2. Run cleaning steps
    # ------------------------------------------
    say("🧹 Cleaning old data…")
    try:
        subprocess.run(["make", "clean"], check=True)
        subprocess.run(["make", "clean", "data"], check=True)
    except subprocess.CalledProcessError as e:
        say(f"❌ Cleaning failed:\n```{e}```")
        return

    # ------------------------------------------
    # 3. Run the full pipeline with event_id
    # ------------------------------------------
    say("⚙️ Starting full report build…")
    try:
        subprocess.run(["make", f"event_id={event_id}"], check=True)
    except subprocess.CalledProcessError as e:
        say(f"❌ Build failed:\n```{e}```")
        return

    # ------------------------------------------
    # 4. Upload final PDF
    # ------------------------------------------
    say("📄 Build complete! Uploading your report…")

    try:
        app.client.files_upload_v2(
            channel=user_channel,
            initial_comment=f"✅ Standardized report for event `{event_id}` is ready!",
            file="final_report_for_now.pdf",
            filename=f"report_{event_id}.pdf",
            title=f"Standardized Report for Event {event_id}"
        )
    except Exception as e:
        say(f"⚠️ Report generated, but upload failed:\n```{e}```")


# ------------------------------
# 3. FLASK ENDPOINT FOR SLACK
# ------------------------------
@flask_app.route("/slack/events", methods=["POST"])
def slack_events():
    return handler.handle(request)


# ------------------------------
# 4. RUN THE SERVER
# ------------------------------
if __name__ == "__main__":
    flask_app.run(port=3000)
