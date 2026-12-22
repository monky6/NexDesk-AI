"""AI Helpdesk Troubleshooting Service powered by Groq API (Llama models).

How it works:
1. If `GROQ_API_KEY` is configured, we send the conversation history along with
   a focused IT helpdesk system prompt to Groq's OpenAI-compatible Chat Completions API.
2. We parse escalation hints from the conversation so the UI can show a one-click
   "Create Support Ticket" card when an issue needs human IT intervention.
3. If `GROQ_API_KEY` is missing (e.g., first-time local run or automated tests)
   or the Groq API is temporarily unreachable, we fall back to a structured offline
   troubleshooting knowledge base covering all 7 core IT support categories.
"""

from dataclasses import dataclass
import logging
import re

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are NexDesk AI, a friendly and practical enterprise IT Helpdesk assistant.
You help employees troubleshoot common IT issues across these categories:
- Internet & Wi-Fi
- Laptop Performance
- Software Installation
- Printer Configuration
- Account Access
- Email Problems
- VPN Connectivity

Guidelines:
1. Give concise, numbered, step-by-step troubleshooting instructions that a non-technical employee can follow easily.
2. Keep responses practical, clear, and polite (usually 100–220 words).
3. Never ask for or tell users to share passwords, MFA codes, or private keys.
4. If the issue likely requires IT admin privileges, hardware repair, password reset by IT, or the user says previous steps did not work, clearly recommend creating a NexDesk support ticket.
5. At the very end of your response, ONLY when a support ticket should be created or escalated, append this single hidden tag on its own line:
   [[ESCALATE: category=<Category> | priority=<Low|Medium|High|Critical> | title=<Short 5-9 word title>]]
   Use one of the exact categories above (or Other)."""

ESCALATE_TAG_RE = re.compile(
    r"\[\[ESCALATE:\s*category=([^|\]]+)\|\s*priority=([^|\]]+)\|\s*title=([^\]]+)\]\]",
    re.IGNORECASE,
)

VALID_CATEGORIES = {
    "Internet & Wi-Fi",
    "Laptop Performance",
    "Software Installation",
    "Printer Configuration",
    "Account Access",
    "Email Problems",
    "VPN Connectivity",
    "Other",
}

VALID_PRIORITIES = {"Low", "Medium", "High", "Critical"}


@dataclass
class AIReply:
    content: str
    ai_mode: str  # "groq" | "fallback"
    should_escalate: bool = False
    suggested_category: str | None = None
    suggested_priority: str | None = None
    suggested_title: str | None = None


def classify_issue(text: str) -> tuple[str, str, str]:
    """Infer a sensible category, priority, and short title from user text."""
    lower = text.lower()

    if any(k in lower for k in ["vpn", "tunnel", "globalprotect", "anyconnect", "remote access"]):
        category, title = "VPN Connectivity", "VPN connectivity issue"
    elif any(k in lower for k in ["wifi", "wi-fi", "internet", "network", "ethernet", "dns", "no connection", "offline"]):
        category, title = "Internet & Wi-Fi", "Internet or Wi-Fi connection issue"
    elif any(k in lower for k in ["slow", "freeze", "freezing", "lag", "crash", "blue screen", "bsod", "battery", "laptop", "ram", "cpu", "disk", "overheat"]):
        category, title = "Laptop Performance", "Laptop performance or stability issue"
    elif any(k in lower for k in ["install", "software", "license", "app", "admin right", "update failed", "excel", "teams", "zoom", "vscode", "chrome"]):
        category, title = "Software Installation", "Software installation or update request"
    elif any(k in lower for k in ["printer", "print", "scanner", "toner", "spooler", "paper jam"]):
        category, title = "Printer Configuration", "Printer configuration or printing issue"
    elif any(k in lower for k in ["password", "locked", "account", "login", "sign in", "mfa", "2fa", "access denied", "permission"]):
        category, title = "Account Access", "Account access or login issue"
    elif any(k in lower for k in ["email", "outlook", "gmail", "mail", "bounce", "inbox", "calendar", "sync"]):
        category, title = "Email Problems", "Email or Outlook sync issue"
    else:
        category, title = "Other", "General IT support request"

    if any(k in lower for k in ["urgent", "critical", "outage", "blue screen", "bsod", "cannot work", "blocked", "security", "hacked", "locked out"]):
        priority = "High"
    elif any(k in lower for k in ["everyone", "entire team", "production", "emergency"]):
        priority = "Critical"
    elif any(k in lower for k in ["printer", "minor", "how to", "question"]):
        priority = "Low"
    else:
        priority = "Medium"

    return category, priority, title


def _user_requests_escalation(text: str) -> bool:
    """Detect phrases indicating troubleshooting failed or human help is needed."""
    lower = text.lower()
    triggers = [
        "still not working",
        "didn't work",
        "did not work",
        "doesn't work",
        "tried that",
        "already tried",
        "need a ticket",
        "create a ticket",
        "raise a ticket",
        "escalate",
        "broken",
        "cracked",
        "hardware",
        "admin rights",
        "admin privilege",
        "locked out",
        "blue screen",
        "bsod",
        "not turning on",
    ]
    return any(trigger in lower for trigger in triggers)


def _normalize_category(value: str) -> str:
    cleaned = value.strip()
    for valid in VALID_CATEGORIES:
        if valid.lower() == cleaned.lower():
            return valid
    return "Other"


def _normalize_priority(value: str) -> str:
    cleaned = value.strip().capitalize()
    return cleaned if cleaned in VALID_PRIORITIES else "Medium"


def _parse_escalation_tag(raw_content: str, latest_user_message: str) -> AIReply:
    """Strip hidden escalation metadata tag from LLM reply and convert to AIReply fields."""
    match = ESCALATE_TAG_RE.search(raw_content)
    clean_text = ESCALATE_TAG_RE.sub("", raw_content).strip()

    if match:
        return AIReply(
            content=clean_text,
            ai_mode="groq",
            should_escalate=True,
            suggested_category=_normalize_category(match.group(1)),
            suggested_priority=_normalize_priority(match.group(2)),
            suggested_title=match.group(3).strip()[:180],
        )

    if _user_requests_escalation(latest_user_message):
        cat, prio, title = classify_issue(latest_user_message)
        return AIReply(
            content=clean_text,
            ai_mode="groq",
            should_escalate=True,
            suggested_category=cat,
            suggested_priority=prio,
            suggested_title=title,
        )

    return AIReply(content=clean_text, ai_mode="groq", should_escalate=False)


def _build_fallback_reply(latest_user_message: str, history_length: int) -> AIReply:
    """Provide structured, practical offline IT helpdesk guidance when Groq API is unavailable."""
    category, priority, title = classify_issue(latest_user_message)
    escalate = _user_requests_escalation(latest_user_message) or history_length >= 4

    guides: dict[str, str] = {
        "Internet & Wi-Fi": (
            "Here are quick steps to restore your **Internet / Wi-Fi** connection:\n\n"
            "1. Toggle **Airplane mode** ON for 10 seconds, then turn it OFF.\n"
            "2. Forget the corporate Wi-Fi network and reconnect using your current credentials.\n"
            "3. Check if other devices or colleagues on the same floor have internet access.\n"
            "4. Run Windows Network Troubleshooter, or restart your Wi-Fi router if working from home.\n"
            "5. If using Ethernet, unplug and firmly reconnect the cable.\n\n"
            "Let me know if you see a specific error message (like *No Internet, Secured*)."
        ),
        "Laptop Performance": (
            "Let's speed up your **laptop performance** with these checks:\n\n"
            "1. Save your work and perform a full **Restart** (not Sleep or Shut down).\n"
            "2. Open **Task Manager** (`Ctrl + Shift + Esc`) and check which app is using high CPU or Memory.\n"
            "3. Close unused browser tabs, heavy background apps, and unnecessary startup programs.\n"
            "4. Verify you have at least **10–15 GB of free disk space** on your primary drive.\n"
            "5. Check **Windows Update** for pending system or driver updates.\n\n"
            "Tell me if your laptop is freezing, overheating, or showing a specific error."
        ),
        "Software Installation": (
            "To help with **software installation**:\n\n"
            "1. Check the **Company Software Portal** (Company Portal / Software Center) first for pre-approved apps.\n"
            "2. Confirm your laptop has enough free disk space and a stable internet connection.\n"
            "3. If the installer requests **Administrator credentials**, employees should not bypass this — IT must approve and install it.\n"
            "4. Restart the machine if a previous installation failed halfway through.\n\n"
            "Share the exact software name and version if you need IT approval."
        ),
        "Printer Configuration": (
            "Let's troubleshoot your **printer issue**:\n\n"
            "1. Confirm the printer is powered ON, shows no paper-jam or low-toner alerts, and is on the same office network.\n"
            "2. Open **Settings → Bluetooth & devices → Printers & scanners** and verify the correct printer is selected.\n"
            "3. Clear stuck jobs in the **Print Queue**, then try printing a **Test Page**.\n"
            "4. Remove the printer and re-add it via the office printer directory or IP address.\n"
            "5. Restart the **Print Spooler** service if jobs stay stuck on *Printing*."
        ),
        "Account Access": (
            "For **account access or login issues** (please never share your password here):\n\n"
            "1. Double-check that **Caps Lock** is off and your username uses your full company email.\n"
            "2. Try signing in through an **Incognito / InPrivate** browser window to rule out cached credentials.\n"
            "3. If you use **MFA**, ensure your phone has internet access and its clock is set to **Automatic**.\n"
            "4. Use the official **Self-Service Password Reset (SSPR)** portal if you forgot your password.\n\n"
            "If your account is locked out, IT needs to unlock it for you via a support ticket."
        ),
        "Email Problems": (
            "Let's fix your **email / Outlook issue**:\n\n"
            "1. Check **Webmail** (Outlook on the web) to confirm whether the issue is your account or the desktop app.\n"
            "2. Verify your internet and VPN connections are active, and ensure **Work Offline** is turned OFF in Outlook.\n"
            "3. Restart Outlook completely (check Task Manager to end any stuck `OUTLOOK.EXE` process).\n"
            "4. Check your mailbox storage quota — a full inbox blocks incoming and outgoing emails.\n"
            "5. Sign out and sign back in if Outlook keeps prompting for authentication."
        ),
        "VPN Connectivity": (
            "Here is how to troubleshoot **VPN connectivity**:\n\n"
            "1. Confirm your normal internet works (open a public website while disconnected from VPN).\n"
            "2. Fully **Quit** the VPN client from the system tray, reopen it, and retry connecting.\n"
            "3. Approve any pending **MFA push notification** on your phone.\n"
            "4. Switch to a different VPN gateway region (if available) or try a mobile hotspot to test ISP blocking.\n"
            "5. Restart your laptop to refresh virtual network adapters.\n\n"
            "If you get an authentication or certificate error, share the exact error code."
        ),
        "Other": (
            "I'd be happy to help troubleshoot your **IT issue**! To narrow it down, could you share:\n\n"
            "1. Which device, application, or service is affected?\n"
            "2. Any exact **error message or code** you see on screen?\n"
            "3. When the issue started and whether a restart helped?\n\n"
            "You can also click **Create Support Ticket** below if you want our IT team to investigate directly."
        ),
    }

    text = guides.get(category, guides["Other"])
    if escalate:
        text += (
            "\n\n---\n"
            "Since this may need direct assistance from our IT team, I recommend creating a **NexDesk support ticket** "
            "using the button below so an engineer can follow up with you."
        )

    return AIReply(
        content=text,
        ai_mode="fallback",
        should_escalate=escalate,
        suggested_category=category,
        suggested_priority=priority,
        suggested_title=title,
    )


def generate_ai_reply(conversation_history: list[dict[str, str]]) -> AIReply:
    """Generate an IT helpdesk response using Groq API, with graceful offline fallback.

    Args:
        conversation_history: List of {"role": "user"|"assistant", "content": "..."} dicts
                              ordered oldest-to-newest (including the latest user message).
    """
    if not conversation_history:
        return AIReply(
            content="Please describe the IT issue you are experiencing and I will help you troubleshoot it.",
            ai_mode="fallback",
        )

    latest_user_message = conversation_history[-1]["content"]

    if not settings.GROQ_API_KEY.strip():
        return _build_fallback_reply(latest_user_message, len(conversation_history))

    # Send only the last 10 messages to stay well within token limits and reduce latency.
    trimmed_history = conversation_history[-10:]
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *trimmed_history],
        "temperature": 0.4,
        "max_tokens": 600,
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY.strip()}",
        "Content-Type": "application/json",
    }

    try:
        with httpx.Client(timeout=25.0) as client:
            response = client.post(settings.GROQ_API_URL, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            raw_reply = data["choices"][0]["message"]["content"]
            return _parse_escalation_tag(raw_reply, latest_user_message)
    except httpx.HTTPError as exc:
        logger.warning("Groq API request failed (%s). Falling back to offline helpdesk guide.", exc)
        return _build_fallback_reply(latest_user_message, len(conversation_history))
    except (KeyError, IndexError, ValueError) as exc:
        logger.warning("Unexpected Groq API response format (%s). Using fallback.", exc)
        return _build_fallback_reply(latest_user_message, len(conversation_history))
