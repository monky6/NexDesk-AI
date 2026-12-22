export const TICKET_CATEGORIES = [
  "Internet & Wi-Fi",
  "Laptop Performance",
  "Software Installation",
  "Printer Configuration",
  "Account Access",
  "Email Problems",
  "VPN Connectivity",
  "Other",
];

export const TICKET_PRIORITIES = ["Low", "Medium", "High", "Critical"];

export const TICKET_STATUSES = ["Open", "In Progress", "Resolved", "Closed"];

export const QUICK_IT_PROMPTS = [
  {
    label: "Wi-Fi keeps dropping",
    prompt: "My laptop Wi-Fi keeps disconnecting every few minutes in the office.",
  },
  {
    label: "VPN stuck connecting",
    prompt: "My corporate VPN stays stuck on Connecting after I approve MFA.",
  },
  {
    label: "Laptop running slow",
    prompt: "My Windows laptop has become very slow and freezes during Teams calls.",
  },
  {
    label: "Printer offline",
    prompt: "The office network printer shows Offline and my documents stay stuck in queue.",
  },
  {
    label: "Outlook not syncing",
    prompt: "Outlook desktop app is not syncing new emails even though webmail works.",
  },
  {
    label: "Install software",
    prompt: "I need to install VS Code / Docker Desktop but it asks for admin credentials.",
  },
];

export function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  return date.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function formatDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  return date.toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
