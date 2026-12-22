"""Idempotent database seed script for demo accounts and sample IT tickets.

Run manually with:
    python -m app.seed

Safe to run multiple times — it checks whether records already exist before inserting.
"""

from app.database import Base, SessionLocal, engine
from app.models import ChatMessage, ChatSession, Ticket, TicketComment, User
from app.security import hash_password


def seed_database() -> None:
    """Create initial admin, demo employee, sample tickets, and one sample chat session."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == "admin@nexdesk.ai").first()
        if not admin:
            admin = User(
                full_name="Priya Sharma",
                email="admin@nexdesk.ai",
                department="IT Operations",
                password_hash=hash_password("Admin@123"),
                role="admin",
            )
            db.add(admin)
            db.flush()

        employee = db.query(User).filter(User.email == "employee@nexdesk.ai").first()
        if not employee:
            employee = User(
                full_name="Rahul Verma",
                email="employee@nexdesk.ai",
                department="Software Engineering",
                password_hash=hash_password("Employee@123"),
                role="employee",
            )
            db.add(employee)
            db.flush()

        second_employee = db.query(User).filter(User.email == "ananya@nexdesk.ai").first()
        if not second_employee:
            second_employee = User(
                full_name="Ananya Patel",
                email="ananya@nexdesk.ai",
                department="Finance",
                password_hash=hash_password("Employee@123"),
                role="employee",
            )
            db.add(second_employee)
            db.flush()

        if db.query(Ticket).count() == 0:
            sample_tickets = [
                Ticket(
                    ticket_number="NXD-1001",
                    title="Unable to connect to corporate VPN from home",
                    description="GlobalProtect stays stuck at 'Connecting...' after approving the MFA push notification. Tested on both home Wi-Fi and mobile hotspot.",
                    category="VPN Connectivity",
                    priority="High",
                    status="In Progress",
                    user_id=employee.id,
                    assigned_to_id=admin.id,
                ),
                Ticket(
                    ticket_number="NXD-1002",
                    title="Outlook desktop app stopped syncing new emails",
                    description="Emails arrive in webmail normally, but the desktop Outlook client has been stuck on 'Disconnected' since yesterday afternoon.",
                    category="Email Problems",
                    priority="Medium",
                    status="Open",
                    user_id=second_employee.id,
                ),
                Ticket(
                    ticket_number="NXD-1003",
                    title="Request installation of Docker Desktop on Windows laptop",
                    description="Need Docker Desktop for local microservice testing as part of the Q4 onboarding sprint. Installer prompts for admin credentials.",
                    category="Software Installation",
                    priority="Low",
                    status="Open",
                    user_id=employee.id,
                ),
                Ticket(
                    ticket_number="NXD-1004",
                    title="3rd floor HP LaserJet printer showing offline",
                    description="All finance team print jobs are stuck in queue. Printer screen shows 'Ready' but Windows displays it as Offline.",
                    category="Printer Configuration",
                    priority="Medium",
                    status="Resolved",
                    resolution_note="Re-assigned static IP reservation on DHCP server and updated spooler driver on Floor 3 print server.",
                    user_id=second_employee.id,
                    assigned_to_id=admin.id,
                ),
                Ticket(
                    ticket_number="NXD-1005",
                    title="Laptop freezes intermittently during video calls",
                    description="CPU spikes to 100% during Teams screen sharing and laptop shuts down unexpectedly once a day.",
                    category="Laptop Performance",
                    priority="Critical",
                    status="Open",
                    user_id=employee.id,
                ),
                Ticket(
                    ticket_number="NXD-1006",
                    title="Wi-Fi drops every 15 minutes in Conference Room B",
                    description="Signal shows full bars but drops packets repeatedly during client demos.",
                    category="Internet & Wi-Fi",
                    priority="High",
                    status="Closed",
                    resolution_note="Replaced faulty ceiling access point firmware and rebalanced channel interference.",
                    user_id=second_employee.id,
                    assigned_to_id=admin.id,
                ),
            ]
            db.add_all(sample_tickets)
            db.flush()

            db.add_all(
                [
                    TicketComment(
                        ticket_id=sample_tickets[0].id,
                        user_id=admin.id,
                        content="Hi Rahul, I am checking your VPN certificate status on the gateway. Will update shortly.",
                        is_internal=False,
                    ),
                    TicketComment(
                        ticket_id=sample_tickets[0].id,
                        user_id=employee.id,
                        content="Thanks Priya! Error code in the client logs is 0x8009030E.",
                        is_internal=False,
                    ),
                    TicketComment(
                        ticket_id=sample_tickets[3].id,
                        user_id=admin.id,
                        content="Issue resolved after resetting the printer's static IP lease. Please confirm if printing works.",
                        is_internal=False,
                    ),
                ]
            )

        if db.query(ChatSession).count() == 0:
            session = ChatSession(
                user_id=employee.id,
                title="Corporate VPN troubleshooting",
            )
            db.add(session)
            db.flush()
            db.add_all(
                [
                    ChatMessage(
                        session_id=session.id,
                        role="user",
                        content="My corporate VPN stays stuck on Connecting after MFA.",
                    ),
                    ChatMessage(
                        session_id=session.id,
                        role="assistant",
                        content=(
                            "Try these quick VPN checks:\n\n"
                            "1. Confirm normal internet works with VPN disconnected.\n"
                            "2. Fully quit the VPN app from the system tray and reopen it.\n"
                            "3. Restart your laptop to refresh virtual network adapters.\n"
                            "4. Test on a mobile hotspot to rule out home router filtering."
                        ),
                        ai_mode="fallback",
                        should_escalate=True,
                        suggested_category="VPN Connectivity",
                        suggested_priority="High",
                        suggested_title="VPN stuck on Connecting after MFA",
                    ),
                ]
            )

        db.commit()
        print("Seed completed successfully.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
