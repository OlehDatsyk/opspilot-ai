"""Seeds a brand-new database with a small set of realistic demo data
so the dashboard is meaningful on first run. This is NOT fake AI output -
it is just starter business data the user can edit or delete freely.
"""
from datetime import datetime, timedelta, timezone


def seed_demo_data(db):
    from models.team import TeamMember
    from models.project import Project
    from models.task import Task
    from models.meeting import Meeting
    from models.goal import Goal
    from models.risk import Risk
    from models.idea import Idea
    from models.notification import Notification

    now = datetime.now(timezone.utc)

    alice = TeamMember(name="Alice Chen", role="Founder / CEO", email="alice@startup.io",
                        skills="Strategy, Fundraising, Product", workload=70, status="Active")
    ben = TeamMember(name="Ben Okafor", role="Lead Engineer", email="ben@startup.io",
                      skills="Python, FastAPI, Infrastructure", workload=85, status="Active")
    cara = TeamMember(name="Cara Lindqvist", role="Head of Growth", email="cara@startup.io",
                       skills="Marketing, Analytics, SEO", workload=45, status="Active")
    db.add_all([alice, ben, cara])
    db.flush()

    proj1 = Project(name="MVP Launch", description="Ship the first public version of the product.",
                     start_date=(now - timedelta(days=30)).strftime("%Y-%m-%d"),
                     deadline=(now + timedelta(days=14)).strftime("%Y-%m-%d"),
                     status="Active", goals="Launch to first 100 users")
    proj2 = Project(name="Seed Fundraising", description="Raise a seed round from angel investors and funds.",
                     start_date=(now - timedelta(days=10)).strftime("%Y-%m-%d"),
                     deadline=(now + timedelta(days=45)).strftime("%Y-%m-%d"),
                     status="Planning", goals="Close $500k seed round")
    proj1.team_members = [alice, ben]
    proj2.team_members = [alice]
    db.add_all([proj1, proj2])
    db.flush()

    t1 = Task(title="Prepare investor presentation", description="Build the pitch deck for angel investors.",
              status="In Progress", priority="High", due_date=(now + timedelta(days=3)).strftime("%Y-%m-%d"),
              tags="fundraising, deck", project_id=proj2.id, assignee_id=alice.id)
    t2 = Task(title="Fix production login bug", description="Users report intermittent 500 errors on login.",
              status="Todo", priority="Critical", due_date=(now + timedelta(days=1)).strftime("%Y-%m-%d"),
              tags="bug, backend", project_id=proj1.id, assignee_id=ben.id)
    t3 = Task(title="Launch landing page A/B test", description="Test two headline variants for conversion.",
              status="Todo", priority="Medium", due_date=(now + timedelta(days=5)).strftime("%Y-%m-%d"),
              tags="growth, marketing", project_id=proj1.id, assignee_id=cara.id)
    t4 = Task(title="Onboard new backend contractor", description="Set up access and onboarding docs.",
              status="Completed", priority="Low", due_date=(now - timedelta(days=2)).strftime("%Y-%m-%d"),
              tags="ops", project_id=proj1.id, assignee_id=ben.id,
              completed_at=now - timedelta(days=2))
    db.add_all([t1, t2, t3, t4])

    meeting1 = Meeting(title="Weekly Founders Sync",
                        date=(now - timedelta(days=1)).strftime("%Y-%m-%d"), time="10:00",
                        participants="Alice Chen, Ben Okafor, Cara Lindqvist",
                        agenda="Review MVP progress, fundraising timeline, growth experiments.",
                        notes="MVP is 80% done. Ben flagged a login bug as blocking. Cara proposed running a landing page test next week. Alice will finalize the investor deck by Friday.")
    db.add(meeting1)

    goal1 = Goal(name="Monthly Recurring Revenue", description="Grow MRR to sustainable levels.",
                 target=10000, current_value=3200, unit="USD", deadline=(now + timedelta(days=90)).strftime("%Y-%m-%d"),
                 owner="Alice Chen")
    goal2 = Goal(name="Active Users", description="Grow weekly active users.",
                 target=1000, current_value=210, unit="users", deadline=(now + timedelta(days=60)).strftime("%Y-%m-%d"),
                 owner="Cara Lindqvist")
    db.add_all([goal1, goal2])

    risk1 = Risk(title="Key engineer dependency", description="Ben is the only engineer familiar with the payments module.",
                 probability=3, impact=4, status="Open", owner="Alice Chen",
                 mitigation_plan="Document the payments module and cross-train a second engineer.")
    risk2 = Risk(title="Runway shorter than 6 months", description="Current burn rate could exhaust cash before the seed round closes.",
                 probability=3, impact=5, status="Open", owner="Alice Chen",
                 mitigation_plan="Reduce non-essential spend and accelerate fundraising conversations.")
    db.add_all([risk1, risk2])

    idea1 = Idea(title="Usage-based pricing tier", description="Offer a pay-as-you-go plan for smaller teams.",
                 target_customer="Small startups", expected_value="Higher conversion from free trial",
                 estimated_difficulty="Medium")
    db.add(idea1)

    notif1 = Notification(message="Welcome to OpsPilot AI. Configure your AI provider keys in Settings to unlock AI features.",
                           type="info")
    notif2 = Notification(message="Task 'Fix production login bug' is due tomorrow.", type="warning",
                           related_entity="task")
    db.add_all([notif1, notif2])

    db.commit()
